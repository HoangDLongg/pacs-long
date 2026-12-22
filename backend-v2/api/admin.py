# api/admin.py
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from psycopg2.extras import RealDictCursor
from datetime import datetime

from core.auth_utils import AuthUtils
from database.connection import get_connection, release_connection
from models.user import User

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def _require_admin(current_user: User):
    """Chỉ admin mới truy cập được"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Chỉ admin mới có quyền")


# ====================== GET /api/admin/users ======================
@router.get("/users")
def get_users(current_user: User = Depends(AuthUtils.get_current_user)):
    """GET /api/admin/users — Danh sách tất cả users (Admin only)"""
    _require_admin(current_user)

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT id, username, full_name, role, is_active, created_at
            FROM users
            ORDER BY id
        """)
        users = cursor.fetchall()
        return {"users": [dict(u) for u in users], "total": len(users)}
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/admin/system ======================
@router.get("/system")
def get_system_info(current_user: User = Depends(AuthUtils.get_current_user)):
    """GET /api/admin/system — Thông tin hệ thống (Admin only)"""
    _require_admin(current_user)

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM users")
        user_count = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM patients")
        patient_count = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM studies")
        study_count = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM diagnostic_reports")
        report_count = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) FILTER (WHERE role = 'admin') AS admins,
                   COUNT(*) FILTER (WHERE role = 'doctor') AS doctors,
                   COUNT(*) FILTER (WHERE role = 'technician') AS technicians,
                   COUNT(*) FILTER (WHERE role = 'patient') AS patients
            FROM users
        """)
        role_counts = dict(cursor.fetchone())

        return {
            "users": user_count,
            "patients": patient_count,
            "studies": study_count,
            "reports": report_count,
            "roles": role_counts,
        }
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/admin/rag-pipeline ======================
@router.get("/rag-pipeline")
def get_rag_pipeline(current_user: User = Depends(AuthUtils.get_current_user)):
    """GET /api/admin/rag-pipeline — Thống kê RAG pipeline (Admin only)"""
    _require_admin(current_user)

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # 1. Reports có embedding chưa
        cursor.execute("""
            SELECT
                COUNT(*) AS total_reports,
                COUNT(*) FILTER (WHERE embedding IS NOT NULL) AS embedded_reports,
                COUNT(*) FILTER (WHERE embedding IS NULL) AS pending_reports
            FROM diagnostic_reports
        """)
        report_stats = dict(cursor.fetchone())

        # 2. Uploaded documents (rag_documents)
        cursor.execute("""
            SELECT
                COUNT(*) AS total_documents,
                COUNT(DISTINCT user_id) AS unique_uploaders
            FROM rag_documents
        """)
        doc_row = cursor.fetchone()
        doc_stats = dict(doc_row) if doc_row else {"total_documents": 0, "unique_uploaders": 0}

        # 3. Document chunks
        cursor.execute("""
            SELECT
                COUNT(*) AS total_chunks,
                COUNT(*) FILTER (WHERE embedding IS NOT NULL) AS embedded_chunks,
                COUNT(*) FILTER (WHERE embedding IS NULL) AS pending_chunks,
                AVG(LENGTH(chunk_text))::int AS avg_chunk_length
            FROM rag_document_chunks
        """)
        chunk_row = cursor.fetchone()
        chunk_stats = dict(chunk_row) if chunk_row else {
            "total_chunks": 0, "embedded_chunks": 0,
            "pending_chunks": 0, "avg_chunk_length": 0
        }

        # 4. Chat sessions & turns
        cursor.execute("""
            SELECT
                COUNT(DISTINCT s.id) AS total_sessions,
                COUNT(t.id) AS total_turns,
                COUNT(DISTINCT s.user_id) AS active_users,
                MAX(t.created_at) AS last_turn_at
            FROM rag_sessions s
            LEFT JOIN rag_turns t ON t.session_id = s.id
        """)
        chat_stats = dict(cursor.fetchone())

        # 5. Intent distribution (top intents)
        cursor.execute("""
            SELECT intent, COUNT(*) AS count
            FROM rag_turns
            WHERE intent IS NOT NULL
            GROUP BY intent
            ORDER BY count DESC
            LIMIT 10
        """)
        intent_dist = [dict(r) for r in cursor.fetchall()]

        # 6. Modality distribution
        cursor.execute("""
            SELECT s.modality, COUNT(*) AS count
            FROM studies s
            JOIN diagnostic_reports r ON r.study_id = s.id
            GROUP BY s.modality
            ORDER BY count DESC
        """)
        modality_dist = [dict(r) for r in cursor.fetchall()]

        # 7. Recent activity (last 7 days)
        cursor.execute("""
            SELECT
                DATE(t.created_at) AS date,
                COUNT(*) AS turns
            FROM rag_turns t
            WHERE t.created_at >= NOW() - INTERVAL '7 days'
            GROUP BY DATE(t.created_at)
            ORDER BY date DESC
        """)
        recent_activity = [dict(r) for r in cursor.fetchall()]

        # 8. Pipeline health
        total_reports = report_stats["total_reports"]
        embedded_reports = report_stats["embedded_reports"]
        embedding_rate = (embedded_reports / total_reports * 100) if total_reports > 0 else 0

        return {
            "pipeline": {
                "reports": report_stats,
                "documents": doc_stats,
                "chunks": chunk_stats,
                "embedding_rate": round(embedding_rate, 1),
            },
            "chat": chat_stats,
            "intent_distribution": intent_dist,
            "modality_distribution": modality_dist,
            "recent_activity": recent_activity,
            "health": {
                "status": "healthy" if embedding_rate > 80 else "degraded" if embedding_rate > 50 else "warning",
                "embedding_rate": round(embedding_rate, 1),
                "pending_reports": report_stats["pending_reports"],
                "pending_chunks": chunk_stats["pending_chunks"],
            },
        }
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/admin/pipeline-logs ======================
@router.get("/pipeline-logs")
def get_pipeline_logs_endpoint(
    limit: int = 50,
    action: str = None,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/admin/pipeline-logs — Pipeline activity logs (Admin only)"""
    _require_admin(current_user)

    from core.pipeline_logger import get_pipeline_logs as fetch_logs, get_pipeline_stats

    logs = fetch_logs(limit=limit, action=action)
    stats = get_pipeline_stats()

    return {
        "logs": logs,
        "stats": stats,
        "total": len(logs),
    }


# ====================== GET /api/admin/harness-status ======================
@router.get("/harness-status")
def get_harness_status_endpoint(
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/admin/harness-status — Full 7-Pillar AI Harness observability snapshot."""
    _require_admin(current_user)

    import os
    import requests
    from core.pipeline_logger import get_pipeline_stats, get_pipeline_logs as fetch_logs

    stats = get_pipeline_stats()
    recent_traces = fetch_logs(limit=25, action="rag_chat") + fetch_logs(limit=15, action="rag_ask")
    recent_traces.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    recent_traces = recent_traces[:25]

    chatbot_health = {}
    chatbot_url = os.getenv("CHATBOT_INTERNAL_URL", "http://127.0.0.1:8001")
    try:
        resp = requests.get(f"{chatbot_url}/health", timeout=3)
        if resp.status_code == 200:
            chatbot_health = resp.json()
    except Exception:
        chatbot_health = {"status": "unreachable"}

    return {
        "status": chatbot_health.get("status", "unknown"),
        "architecture": chatbot_health.get("rag", "agentic-harness-7-pillar"),
        "active_model": chatbot_health.get("model"),
        "tools_registered": chatbot_health.get("tools_registered", []),
        "circuit_breaker": chatbot_health.get("circuit_breaker", {}),
        "harness_stats": stats.get("harness_stats", {}),
        "recent_traces": recent_traces,
    }


# ====================== POST /api/admin/run-migration ======================
@router.post("/run-migration")
def run_migration_endpoint(current_user: User = Depends(AuthUtils.get_current_user)):
    """POST /api/admin/run-migration — Chạy pipeline logs migration (Admin only)"""
    _require_admin(current_user)

    sql = """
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
    """

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql)
        conn.commit()
        return {"status": "ok", "message": "Migration done: rag_pipeline_logs table created"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cur.close()
        release_connection(conn)


# ====================== POST /api/admin/test-ocr ======================
@router.post("/test-ocr")
async def test_ocr_endpoint(
    file: UploadFile = File(...),
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """POST /api/admin/test-ocr — Upload PDF/DICOM/TXT để test OCR (Admin only)"""
    _require_admin(current_user)

    import time
    import tempfile
    import os

    filename = file.filename.lower()
    file_bytes = await file.read()

    # Xác định loại file
    if filename.endswith('.pdf'):
        file_type = "pdf"
    elif filename.endswith('.dcm'):
        file_type = "dicom"
    elif filename.endswith('.txt'):
        file_type = "txt"
    else:
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận PDF, DICOM, TXT")

    # Extract text
    t0 = time.time()
    raw_text = ""
    ocr_engine = "none"
    ocr_used = False

    try:
        if file_type == "pdf":
            from core.pdf_extractor import extract_text_from_bytes, _detect_ocr_engine
            ocr_engine = _detect_ocr_engine()

            # Thử extract trực tiếp trước
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(file_bytes)
                tmp_path = tmp.name

            try:
                import fitz
                doc = fitz.open(tmp_path)
                direct_text = ""
                for page in doc:
                    direct_text += page.get_text("text")
                doc.close()

                if len(direct_text.strip()) < 50:
                    ocr_used = True
                    raw_text = extract_text_from_bytes(file_bytes, file.filename)
                else:
                    raw_text = direct_text
            finally:
                os.unlink(tmp_path)

        elif file_type == "dicom":
            from core.pdf_extractor import _detect_ocr_engine
            ocr_engine = _detect_ocr_engine()
            ocr_used = True
            from core.dicom_ocr import extract_text_from_dicom
            raw_text = extract_text_from_dicom(file_bytes)

        elif file_type == "txt":
            raw_text = file_bytes.decode("utf-8", errors="ignore")

    except Exception as e:
        return {
            "status": "error",
            "filename": file.filename,
            "error": str(e),
            "ocr_engine": ocr_engine,
        }

    duration_ms = int((time.time() - t0) * 1000)

    # Phân tích kết quả
    lines = raw_text.split("\n") if raw_text else []
    words = raw_text.split() if raw_text else []

    # Detect sections y khoa
    sections = []
    for line in lines:
        stripped = line.strip()
        if any(kw in stripped.lower() for kw in ['kết luận', 'ket luan', 'mô tả', 'mo ta', 'findings', 'conclusion']):
            sections.append(stripped[:100])

    return {
        "status": "success",
        "filename": file.filename,
        "file_type": file_type,
        "file_size_kb": round(len(file_bytes) / 1024, 1),
        "ocr_engine": ocr_engine,
        "ocr_used": ocr_used,
        "duration_ms": duration_ms,
        "text_stats": {
            "characters": len(raw_text),
            "words": len(words),
            "lines": len(lines),
        },
        "sections_detected": sections[:5],
        "preview": raw_text[:500] if raw_text else "",
        "full_text": raw_text,
    }


# ====================== GET /api/admin/ocr-engine ======================
@router.get("/ocr-engine")
def get_ocr_engine(current_user: User = Depends(AuthUtils.get_current_user)):
    """GET /api/admin/ocr-engine — Kiểm tra OCR engine khả dụng"""
    _require_admin(current_user)

    from core.pdf_extractor import _detect_ocr_engine
    engine = _detect_ocr_engine()

    engines = []
    # Check Tesseract
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        engines.append({"name": "Tesseract", "available": True})
    except Exception:
        engines.append({"name": "Tesseract", "available": False})

    # Check PaddleOCR
    try:
        from paddleocr import PaddleOCR
        engines.append({"name": "PaddleOCR", "available": True})
    except ImportError:
        engines.append({"name": "PaddleOCR", "available": False})

    # Check EasyOCR
    try:
        import easyocr
        engines.append({"name": "EasyOCR", "available": True})
    except ImportError:
        engines.append({"name": "EasyOCR", "available": False})

    return {
        "active_engine": engine,
        "engines": engines,
    }


# ====================== GET /api/admin/db-overview ======================
@router.get("/db-overview")
def get_db_overview(current_user: User = Depends(AuthUtils.get_current_user)):
    """GET /api/admin/db-overview — Tổng quan database (Admin only)"""
    _require_admin(current_user)

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        overview = {}
        
        # Counts
        count_queries = {
            "patients": "SELECT COUNT(*) as total FROM patients",
            "studies": "SELECT COUNT(*) as total FROM studies",
            "diagnostic_reports": "SELECT COUNT(*) as total FROM diagnostic_reports",
            "reports_with_embedding": "SELECT COUNT(*) as total FROM diagnostic_reports WHERE embedding IS NOT NULL",
            "chatbot_embeddings": "SELECT COUNT(*) as total FROM chatbot_embeddings",
            "ai_analysis": "SELECT COUNT(*) as total FROM ai_analysis",
            "chat_sessions": "SELECT COUNT(*) as total FROM chatbot_conversations",
            "chat_messages": "SELECT COUNT(*) as total FROM chatbot_messages",
        }
        
        counts = {}
        for label, query in count_queries.items():
            try:
                cursor.execute(query)
                counts[label] = cursor.fetchone()["total"]
            except Exception:
                counts[label] = 0
        overview["counts"] = counts
        
        # Embedding sources breakdown
        try:
            cursor.execute("""
                SELECT source, COUNT(*) as c 
                FROM chatbot_embeddings 
                GROUP BY source ORDER BY c DESC
            """)
            overview["embedding_sources"] = [
                {"source": row["source"], "count": row["c"]} 
                for row in cursor.fetchall()
            ]
        except Exception:
            overview["embedding_sources"] = []
        
        # AI analysis breakdown by modality
        try:
            cursor.execute("""
                SELECT s.modality, COUNT(*) as c
                FROM ai_analysis a
                JOIN studies s ON a.study_id = s.id
                GROUP BY s.modality ORDER BY c DESC
            """)
            overview["ai_by_modality"] = [
                {"modality": row["modality"], "count": row["c"]} 
                for row in cursor.fetchall()
            ]
        except Exception:
            overview["ai_by_modality"] = []
        
        # Sample embeddings
        try:
            cursor.execute("""
                SELECT id, source, patient_name, patient_id,
                       LEFT(content, 150) as content_preview,
                       metadata->>'section' as section,
                       array_length(embedding, 1) as embedding_dim
                FROM chatbot_embeddings
                ORDER BY id DESC LIMIT 5
            """)
            overview["sample_embeddings"] = [dict(row) for row in cursor.fetchall()]
        except Exception:
            overview["sample_embeddings"] = []
        
        # Sample AI results
        try:
            cursor.execute("""
                SELECT a.id, a.patient_id, a.study_id, a.confidence,
                       a.model_version, a.analyzed_at,
                       s.modality, p.full_name
                FROM ai_analysis a
                JOIN studies s ON a.study_id = s.id
                JOIN patients p ON a.patient_id = p.patient_id
                ORDER BY a.analyzed_at DESC LIMIT 5
            """)
            overview["sample_ai_results"] = [dict(row) for row in cursor.fetchall()]
        except Exception:
            overview["sample_ai_results"] = []
        
        return overview
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/admin/table/{table_name} ======================
@router.get("/table/{table_name}")
def get_table_data(
    table_name: str,
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/admin/table/{table_name} — Xem data của bảng (Admin only)"""
    _require_admin(current_user)
    
    # Whitelist tables for safety
    allowed_tables = [
        'patients', 'studies', 'diagnostic_reports', 
        'chatbot_embeddings', 'chatbot_conversations', 'chatbot_messages',
        'ai_analysis', 'users'
    ]
    
    if table_name not in allowed_tables:
        raise HTTPException(400, f"Table '{table_name}' not allowed. Allowed: {allowed_tables}")
    
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Get total count
        cursor.execute(f"SELECT COUNT(*) as total FROM {table_name}")
        total = cursor.fetchone()["total"]
        
        # Get columns
        cursor.execute(f"""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = '{table_name}' 
            ORDER BY ordinal_position
        """)
        columns = [
            {"name": row["column_name"], "type": row["data_type"]} 
            for row in cursor.fetchall()
        ]
        
        # Get data (exclude heavy columns like embedding for performance)
        embed_cols = [c['name'] for c in columns if 'embedding' in c['name'].lower() or 'vector' in c['name'].lower()]
        select_parts = []
        for col in columns:
            cn = col['name']
            if cn in embed_cols:
                # Skip embedding columns in main query - they're too large
                select_parts.append(f"NULL AS \"{cn}\"")
            else:
                select_parts.append(f'"{cn}"')
        select_cols = ", ".join(select_parts)
        
        # Find a good ORDER BY column (prefer id, created_at, or first column)
        order_col = 'id'
        col_names = [c['name'] for c in columns]
        if 'id' not in col_names:
            for candidate in ['created_at', 'analyzed_at', 'uploaded_at']:
                if candidate in col_names:
                    order_col = candidate
                    break
            else:
                order_col = col_names[0]
        
        cursor.execute(f"""
            SELECT {select_cols}
            FROM {table_name}
            ORDER BY "{order_col}" DESC NULLS LAST
            LIMIT %s OFFSET %s
        """, (limit, offset))
        
        rows = []
        for row in cursor.fetchall():
            row_dict = {}
            for key, value in row.items():
                if value is not None:
                    row_dict[key] = str(value) if len(str(value)) > 200 else value
                else:
                    row_dict[key] = None
            rows.append(row_dict)
        
        return {
            "table": table_name,
            "total": total,
            "columns": columns,
            "rows": rows,
            "limit": limit,
            "offset": offset,
        }
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/admin/vector/{table_name}/{row_id} ======================
@router.get("/vector/{table_name}/{row_id}")
def get_vector_detail(
    table_name: str,
    row_id: int,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/admin/vector/{table_name}/{row_id} — Xem chi tiết vector (Admin only)"""
    _require_admin(current_user)
    
    allowed_tables = ['diagnostic_reports', 'chatbot_embeddings']
    if table_name not in allowed_tables:
        raise HTTPException(400, f"Table '{table_name}' has no vectors")

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Find embedding column name
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = %s AND column_name LIKE '%%embedding%%'
        """, (table_name,))
        embed_col = cursor.fetchone()
        if not embed_col:
            raise HTTPException(404, "No embedding column found")

        col_name = embed_col["column_name"]

        # Get the vector data - try multiple cast methods
        try:
            cursor.execute(f"""
                SELECT id, "{col_name}"::text as embedding_text
                FROM {table_name}
                WHERE id = %s
            """, (row_id,))
        except Exception:
            conn.rollback()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute(f"""
                SELECT id, array_to_string("{col_name}"::real[], ',') as embedding_text
                FROM {table_name}
                WHERE id = %s
            """, (row_id,))
        row = cursor.fetchone()

        if not row:
            raise HTTPException(404, "Row not found")

        embedding_text = row["embedding_text"] or ""
        values = embedding_text.strip("[]").split(",") if embedding_text else []
        dim = len(values)

        return {
            "table": table_name,
            "row_id": row_id,
            "has_vector": True,
            "column": col_name,
            "dimensions": dim,
            "first_10": [float(v) for v in values[:10]] if values else [],
            "last_5": [float(v) for v in values[-5:]] if dim > 5 else [],
            "preview": embedding_text[:200] + "..." if len(embedding_text) > 200 else embedding_text,
        }
    finally:
        cursor.close()
        release_connection(conn)
