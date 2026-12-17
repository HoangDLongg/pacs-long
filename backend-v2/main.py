# main.py
import logging
import uvicorn

# Configure logging to show AI analysis logs
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
import os

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from database.connection import (
    init_db,
    close_all_connections,
    get_connection,
    release_connection,
)
from api import auth, worklist, dicom, report, dicom_editor, admin, search, ask, stats, export, chat
from api import ai_analysis
from services.chatbot import router as chatbot_router
from config import ORTHANC_URL
from core.auth_utils import AuthUtils
from models.user import User


# ====================== Auto Migration ======================
def run_auto_migrations():
    """Chạy tất cả migration khi startup — idempotent (CREATE IF NOT EXISTS)."""
    migrations = [
        # (name, sql)
        (
            "rag_pipeline_logs",
            """
            CREATE TABLE IF NOT EXISTS rag_pipeline_logs (
                id SERIAL PRIMARY KEY,
                action VARCHAR(50) NOT NULL,
                filename VARCHAR(500),
                file_type VARCHAR(20),
                status VARCHAR(20) NOT NULL,
                user_id INTEGER REFERENCES users(id),
                details JSONB,
                error_message TEXT,
                duration_ms INTEGER,
                created_at TIMESTAMP DEFAULT NOW()
            );
            CREATE INDEX IF NOT EXISTS idx_pipeline_logs_action ON rag_pipeline_logs(action);
            CREATE INDEX IF NOT EXISTS idx_pipeline_logs_status ON rag_pipeline_logs(status);
            CREATE INDEX IF NOT EXISTS idx_pipeline_logs_created ON rag_pipeline_logs(created_at DESC);
            """,
        ),
        (
            "ai_analysis",
            """
            CREATE TABLE IF NOT EXISTS ai_analysis (
                id SERIAL PRIMARY KEY,
                patient_id VARCHAR(100) NOT NULL,
                study_id INTEGER,
                findings JSONB NOT NULL DEFAULT '[]',
                predictions JSONB NOT NULL DEFAULT '{}',
                confidence FLOAT DEFAULT 0.0,
                model_version VARCHAR(100),
                analyzed_at TIMESTAMP DEFAULT NOW(),
                created_at TIMESTAMP DEFAULT NOW()
            );
            CREATE INDEX IF NOT EXISTS idx_ai_analysis_patient ON ai_analysis(patient_id);
            CREATE INDEX IF NOT EXISTS idx_ai_analysis_study ON ai_analysis(study_id);
            CREATE INDEX IF NOT EXISTS idx_ai_analysis_date ON ai_analysis(analyzed_at DESC);
            """,
        ),
    ]

    conn = get_connection()
    cur = conn.cursor()
    for name, sql in migrations:
        try:
            cur.execute(sql)
            conn.commit()
            print(f"[PACS++] Migration OK: {name}")
        except Exception as e:
            conn.rollback()
            print(f"[PACS++] Migration SKIP ({name}): {e}")
    cur.close()
    release_connection(conn)


# ====================== Lifespan (thay on_event deprecated) ======================
@asynccontextmanager
async def lifespan(app):
    """Startup → yield → Shutdown"""
    print("[PACS++] Starting server...")
    try:
        init_db()
        print("[PACS++] Database initialized successfully!")
        run_auto_migrations()
    except Exception as e:
        print(f"[PACS++] Database initialization failed: {e}")
    yield
    print("[PACS++] Shutting down server...")
    close_all_connections()
    print("[PACS++] All database connections closed.")


# ====================== Rate Limiter ======================
limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])

# Tạo FastAPI app
app = FastAPI(
    title="PACS++ API",
    version="2.0",
    description="Backend cho hệ thống PACS với Auth + DICOM + RAG",
    lifespan=lifespan,
)

# Gắn rate limiter vào app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS - Nên giới hạn origin ở production
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",      # React dev
        "http://127.0.0.1:3000",
        "http://localhost:5173",      # Vite default
        "http://127.0.0.1:5173",
        "http://localhost:4173",      # Vite preview
        "http://127.0.0.1:4173",
        "https://pacs.noaceee.online",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ====================== Đăng ký Routers ======================
# Lưu ý: mỗi router đã có prefix riêng — KHÔNG thêm prefix ở đây
app.include_router(auth.router)          # prefix=/api/auth (trong auth.py)
app.include_router(worklist.router)      # prefix=/api/worklist
app.include_router(dicom.router)         # prefix=/api/dicom
app.include_router(report.router)        # prefix=/api/report
app.include_router(dicom_editor.router)  # prefix=/api/editor
app.include_router(admin.router)         # prefix=/api/admin
app.include_router(search.router)        # prefix=/api/search (UC12-14)
app.include_router(ask.router)           # prefix=/api/ask (UC15)
app.include_router(stats.router)         # prefix=/api/stats (Task 1.C)
app.include_router(export.router)        # prefix=/api/export (Task 2.12)
app.include_router(chat.router)          # prefix=/api/chat (Chat RAG)
app.include_router(chatbot_router)       # prefix=/api/chatbot (New Chatbot)
app.include_router(ai_analysis.router)   # prefix=/api/ai (AI DICOM Analysis)


# ====================== Vector Detail (direct route for debugging) ======================
@app.get("/api/admin/vector/{table_name}/{row_id}")
def get_vector_detail_direct(
    table_name: str,
    row_id: int,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """Debug: xem chi tiết vector"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    from psycopg2.extras import RealDictCursor
    
    allowed_tables = ['diagnostic_reports', 'chatbot_embeddings']
    if table_name not in allowed_tables:
        raise HTTPException(400, f"Table '{table_name}' has no vectors")
    
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Find embedding column
        cursor.execute(f"""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = '{table_name}' AND column_name LIKE '%%embedding%%'
        """)
        embed_col = cursor.fetchone()
        if not embed_col:
            raise HTTPException(404, "No embedding column found")
        
        col_name = embed_col["column_name"]
        
        # Try to get vector as text
        try:
            cursor.execute(f'SELECT id, "{col_name}"::text as embedding_text FROM {table_name} WHERE id = %s', (row_id,))
        except Exception:
            conn.rollback()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute(f'SELECT id, array_to_string("{col_name}"::real[], \',\') as embedding_text FROM {table_name} WHERE id = %s', (row_id,))
        
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, "Row not found")
        
        embedding_text = row["embedding_text"] or ""
        values = embedding_text.strip("[]").split(",") if embedding_text else []
        dim = len(values)
        
        return {
            "table": table_name,
            "row_id": row_id,
            "column": col_name,
            "dimensions": dim,
            "first_10": [float(v) for v in values[:10]] if values else [],
            "last_5": [float(v) for v in values[-5:]] if dim > 5 else [],
            "preview": embedding_text[:200] + "..." if len(embedding_text) > 200 else embedding_text,
        }
    finally:
        cursor.close()
        release_connection(conn)


# ====================== Health Check ======================
def _check_database() -> dict:
    """Ping PostgreSQL bằng SELECT 1."""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        return {"status": "ok"}
    except Exception as e:
        return {"status": "down", "error": str(e)[:200]}
    finally:
        if conn is not None:
            release_connection(conn)


def _check_orthanc() -> dict:
    """Ping Orthanc REST API. Orthanc tùy chọn → 'degraded' thay vì 'down'."""
    try:
        import requests
        resp = requests.get(f"{ORTHANC_URL}/system", timeout=2)
        if resp.ok:
            return {"status": "ok"}
        return {"status": "degraded", "http": resp.status_code}
    except Exception as e:
        return {"status": "degraded", "error": str(e)[:200]}


@app.get("/health")
def health_check():
    """Health check: DB bắt buộc OK, Orthanc optional.

    Returns 200 nếu DB OK (kể cả Orthanc degraded).
    Returns 503 nếu DB down.
    """
    db = _check_database()
    orthanc = _check_orthanc()

    overall_ok = db["status"] == "ok"
    body = {
        "status": "ok" if overall_ok else "degraded",
        "service": "PACS++ API v2",
        "version": "2.0",
        "checks": {
            "database": db,
            "orthanc": orthanc,
        },
    }
    return JSONResponse(status_code=200 if overall_ok else 503, content=body)


# ====================== Editor Page ======================
@app.get("/api/cv")
def get_cv_pdf():
    """Serve CV PDF without COEP headers so Chrome's built-in PDF viewer renders it inline."""
    cv_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "frontend-react", "public", "cv.pdf")
    )
    if not os.path.exists(cv_path):
        raise HTTPException(status_code=404, detail="CV not found")
    return FileResponse(
        cv_path,
        media_type="application/pdf",
        headers={"Content-Disposition": "inline; filename=Hoang_Duc_Long_CV.pdf"},
    )


@app.get("/editor")
def editor_page():
    """Trang DICOM Name Editor"""
    html_path = os.path.join(os.path.dirname(__file__), "templates", "editor.html")
    if os.path.exists(html_path):
        return FileResponse(html_path, media_type="text/html")
    return {"error": "editor.html not found"}


# ====================== Run Server ======================
if __name__ == "__main__":
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=True,
        log_level="info"
    )