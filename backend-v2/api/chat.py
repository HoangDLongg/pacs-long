"""
api/chat.py — Chat orchestrator với SSE streaming + conversation CRUD.

Tính năng:
- Multi-turn conversation với history
- Intent classification (5 loại)
- SSE streaming responses
- Tích hợp RAG, NL2SQL, PDF extraction

Endpoints:
- POST /api/chat/sessions — Tạo session mới
- GET /api/chat/sessions — Liệt kê sessions
- GET /api/chat/sessions/{id} — Lấy session + turns
- DELETE /api/chat/sessions/{id} — Xóa session
- POST /api/chat/sessions/{id}/messages — Gửi message (SSE stream)
- POST /api/chat/sessions/{id}/upload — Upload PDF
"""

import os
import re
import json
import logging
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime

import sys
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from psycopg2.extras import RealDictCursor

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from models.user import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])

# ── Intent Types ────────────────────────────────────────────────────────────
INTENT_PATIENT_LOOKUP = "PATIENT_LOOKUP"
INTENT_STATISTICAL = "STATISTICAL"
INTENT_SEMANTIC = "SEMANTIC"
INTENT_LIST_STUDIES = "LIST_STUDIES"
INTENT_PDF_QUERY = "PDF_QUERY"
INTENT_GENERAL = "GENERAL"


# ── Schemas ─────────────────────────────────────────────────────────────────
class ChatMessage(BaseModel):
    message: str
    pdf_text: Optional[str] = None  # Text từ PDF upload (nếu có)


class SessionCreate(BaseModel):
    title: Optional[str] = None


# ── Intent Classification ───────────────────────────────────────────────────
_VN_NAME_RE = re.compile(
    r'^[A-ZÀ-Ỹ][a-zà-ỹ]+\s+[A-ZÀ-Ỹ][a-zà-ỹ]+(\s+[A-ZÀ-Ỹ][a-zà-ỹ]+)?$'
)

def classify_intent(message: str) -> str:
    """
    Phân loại ý định câu hỏi.
    
    Returns: INTENT_PATIENT_LOOKUP | INTENT_STATISTICAL | INTENT_SEMANTIC | INTENT_GENERAL
    """
    msg_lower = message.lower().strip()
    msg_stripped = message.strip()
    
    # 1. LIST_STUDIES — Ưu tiên cao: "xem", "liệt kê", "danh sách" + ca chụp
    list_keywords = [
        'cho xem', 'cho toi xem', 'cho tôi xem', 'hiện cho tôi', 'hien cho toi',
        'liệt kê', 'liet ke', 'danh sách', 'danh sach', 'show me', 'list all',
        'xem danh sách', 'xem danh sach', 'xem cac ca', 'xem các ca',
        'xem ca chup', 'xem ca chụp', 'xem studies',
    ]
    for kw in list_keywords:
        if kw in msg_lower:
            return INTENT_LIST_STUDIES
    if re.search(r'(xem|cho\s+xem|liet\s+ke|danh\s+sach)\s+\d+\s+ca', msg_lower):
        return INTENT_LIST_STUDIES
    
    # 2. STATISTICAL — Thống kê, đếm, số lượng
    stat_keywords = [
        'bao nhiêu', 'so luong', 'số lượng', 'thống kê', 'thong ke',
        'đếm', 'dem', 'count', 'total', 'tổng', 'tong',
        'tỷ lệ', 'ty le', 'phần trăm', 'phan tram', 'percent',
        'nhiều nhất', 'nhieu nhat', 'ít nhất', 'it nhat',
        'cao nhất', 'thấp nhất', 'top ',
    ]
    stat_patterns = [
        r'\b(thang|tháng)\s+\d+',
        r'\bn[ăa]m\s+(20\d{2})',
        r'\b(trong|cua|của)\s+(thang|tháng|n[ăa]m|quý|quy)',
    ]
    for kw in stat_keywords:
        if kw in msg_lower:
            return INTENT_STATISTICAL
    for pattern in stat_patterns:
        if re.search(pattern, msg_lower):
            return INTENT_STATISTICAL
    
    # 3. PATIENT_LOOKUP — Tìm bệnh nhân cụ thể (tên riêng)
    patient_prefixes = ['bệnh nhân', 'benh nhan', 'bn ', 'patient ', 'tên ', 'ten ', 'ma bn', 'mã bn']
    for prefix in patient_prefixes:
        if msg_lower.startswith(prefix) or prefix in msg_lower:
            return INTENT_PATIENT_LOOKUP
    
    # Check: câu ngắn (<=6 từ) và viết hoa → có thể là tên bệnh nhân
    words = msg_stripped.split()
    if 2 <= len(words) <= 6 and _VN_NAME_RE.match(msg_stripped):
        return INTENT_PATIENT_LOOKUP
    # Tên không dấu: "Nguyen Van A"
    if 2 <= len(words) <= 6 and all(w[0:1].isupper() for w in words if w.isalpha()):
        # Chỉ match nếu có ít nhất 2 từ bắt đầu bằng chữ hoa liên tiếp
        alpha_words = [w for w in words if w.isalpha()]
        if len(alpha_words) >= 2 and all(w[0:1].isupper() for w in alpha_words):
            # Loại trừ câu có keyword khác
            has_other_intent = any(kw in msg_lower for kw in ['tìm', 'tim', 'search', 'bao nhiêu', 'thống kê'])
            if not has_other_intent:
                return INTENT_PATIENT_LOOKUP
    
    # 4. SEMANTIC — Tìm kiếm theo nội dung y tế
    semantic_keywords = [
        'tìm', 'tim', 'search', 'tìm kiếm', 'tim kiem', 'liên quan', 'lien quan',
        'bệnh', 'benh', 'chẩn đoán', 'chan doan', 'diagnosis',
        'phổi', 'phoi', 'lung', 'gan', 'liver', 'tim mach', 'tim mạch',
        'não', 'nao', 'brain', 'x-quang', 'xquang', 'ct', 'mri',
        'siêu âm', 'sieu am', 'ultrasound', 'khám', 'kham', 'chụp', 'chup',
        'báo cáo', 'bao cao', 'report', 'kết luận', 'ket luan',
        'ca chụp', 'ca chup', 'study', 'studies',
    ]
    for kw in semantic_keywords:
        if kw in msg_lower:
            return INTENT_SEMANTIC
    
    # 4. GENERAL — Mặc định
    return INTENT_GENERAL


# ── Intent Handlers ─────────────────────────────────────────────────────────
def _row_to_serializable(row: dict) -> dict:
    """Convert psycopg2 RealDictRow to JSON-serializable dict."""
    out = {}
    for k, v in row.items():
        if isinstance(v, (datetime,)):
            out[k] = v.isoformat()
        elif hasattr(v, "isoformat"):  # date, time objects
            out[k] = v.isoformat()
        elif isinstance(v, (list, tuple)):
            out[k] = list(v)
        else:
            out[k] = v
    return out


async def handle_patient_lookup(message: str, user_id: int) -> Dict[str, Any]:
    """Xử lý câu hỏi về bệnh nhân cụ thể."""
    from database.connection import get_connection, release_connection
    
    conn = get_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Tìm bệnh nhân theo tên
        cursor.execute("""
            SELECT p.id, p.patient_id, p.full_name, p.birth_date, p.gender,
                   COUNT(s.id) as study_count,
                   MAX(s.study_date) as last_study_date
            FROM patients p
            LEFT JOIN studies s ON s.patient_id = p.id
            WHERE p.full_name ILIKE %s
            GROUP BY p.id
            LIMIT 10
        """, (f"%{message}%",))
        
        patients = cursor.fetchall()
        
        if not patients:
            return {
                "answer": f"Không tìm thấy bệnh nhân nào với tên '{message}'.",
                "studies": [],
            }
        
        # Lấy studies cho bệnh nhân đầu tiên
        patient = patients[0]
        cursor.execute("""
            SELECT s.id as study_id, s.study_date, s.modality, s.body_part, s.description, s.status,
                   r.findings, r.conclusion,
                   p.full_name as patient_name
            FROM studies s
            LEFT JOIN diagnostic_reports r ON r.study_id = s.id
            LEFT JOIN patients p ON s.patient_id = p.id
            WHERE s.patient_id = %s
            ORDER BY s.study_date DESC
            LIMIT 10
        """, (patient["id"],))
        
        studies = cursor.fetchall()
        
        # Format answer
        answer_lines = [f"Tìm thấy **{len(patients)}** bệnh nhân:"]
        for p in patients[:5]:
            answer_lines.append(
                f"- {p['full_name']} (Mã: {p['patient_id']}, "
                f"Giới tính: {'Nam' if p['gender'] == 'M' else 'Nữ'}, "
                f"Số ca chụp: {p['study_count']})"
            )
        
        return {
            "answer": "\n".join(answer_lines),
            "studies": [_row_to_serializable(s) for s in studies],
        }
        
    finally:
        release_connection(conn)


async def handle_statistical(message: str, user_id: int) -> Dict[str, Any]:
    """Xử lý câu hỏi thống kê bằng NL2SQL."""
    from core.nl2sql_chat import get_nl2sql_engine
    
    engine = get_nl2sql_engine()
    result = await engine.process_question(message)
    
    return {
        "answer": result["answer"],
        "sql": result.get("sql"),
        "data": result.get("data"),
        "studies": [],  # Statistical queries không trả studies
    }


async def handle_semantic(message: str, user_id: int) -> Dict[str, Any]:
    """Xử lý câu hỏi semantic search bằng RAG engine + uploaded documents."""
    try:
        from core.rag_engine import hybrid_search, search_uploaded_documents
        
        # Search trong database reports
        results = hybrid_search(message, top_k=5)
        
        # Search trong uploaded documents
        doc_results = search_uploaded_documents(message, top_k=3)
        
        # Merge kết quả
        answer_lines = []
        studies = []
        
        if results:
            answer_lines.append(f"**Từ báo cáo hệ thống ({len(results)} kết quả):**")
            for i, r in enumerate(results[:5], 1):
                answer_lines.append(
                    f"{i}. **{r.get('patient_name', 'N/A')}** "
                    f"({r.get('modality', '')})\n"
                    f"   Kết luận: {r.get('conclusion', 'N/A')[:100]}..."
                )
                
                studies.append({
                    "id": r.get("study_id"),
                    "study_id": r.get("study_id"),
                    "patient_name": r.get("patient_name"),
                    "modality": r.get("modality"),
                    "study_date": str(r.get("study_date", "")),
                    "description": r.get("study_description"),
                    "conclusion": r.get("conclusion"),
                    "score": r.get("score", 0),
                })
        
        if doc_results:
            answer_lines.append(f"\n**Từ tài liệu đã upload ({len(doc_results)} kết quả):**")
            for i, r in enumerate(doc_results[:3], 1):
                answer_lines.append(
                    f"{i}. [{r.get('filename', 'N/A')}]\n"
                    f"   {r.get('chunk_text', '')[:150]}..."
                )
        
        if not results and not doc_results:
            return {
                "answer": "Không tìm thấy thông tin liên quan.",
                "studies": [],
            }
        
        return {
            "answer": "\n".join(answer_lines),
            "studies": studies,
        }
        
    except Exception as e:
        logger.error("Semantic search failed: %s", e)
        return {
            "answer": f"Lỗi tìm kiếm: {str(e)}",
            "studies": [],
        }


async def handle_list_studies(message: str, user_id: int) -> Dict[str, Any]:
    """Xử lý yêu cầu xem/liệt kê ca chụp."""
    from database.connection import get_connection, release_connection
    
    msg_lower = message.lower()
    
    # Parse số lượng từ câu hỏi
    limit = 10
    num_match = re.search(r'(\d+)\s*ca', msg_lower)
    if num_match:
        limit = min(int(num_match.group(1)), 50)
    
    # Parse tháng/năm
    month_filter = None
    year_filter = None
    month_match = re.search(r'th[áa]ng\s*(\d{1,2})', msg_lower)
    if month_match:
        month_filter = int(month_match.group(1))
    year_match = re.search(r'n[ăa]m\s*(20\d{2})', msg_lower)
    if year_match:
        year_filter = int(year_match.group(1))
    
    # Parse modality
    modality_filter = None
    for mod in ['ct', 'mr', 'us', 'cr', 'dx', 'mg']:
        if re.search(r'\b' + mod + r'\b', msg_lower):
            modality_filter = mod.upper()
            break
    
    conn = get_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        where_clauses = []
        params = []
        
        if month_filter:
            if year_filter:
                where_clauses.append(f"EXTRACT(MONTH FROM s.study_date) = %s AND EXTRACT(YEAR FROM s.study_date) = %s")
                params.extend([month_filter, year_filter])
            else:
                where_clauses.append(f"EXTRACT(MONTH FROM s.study_date) = %s")
                params.append(month_filter)
        
        if modality_filter:
            where_clauses.append("s.modality = %s")
            params.append(modality_filter)
        
        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
        
        cursor.execute(f"""
            SELECT s.id as study_id, s.study_date, s.modality, s.body_part, s.description, s.status,
                   p.full_name as patient_name, p.patient_id as patient_code
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            {where_sql}
            ORDER BY s.study_date DESC
            LIMIT %s
        """, params + [limit])
        
        studies = [_row_to_serializable(s) for s in cursor.fetchall()]
        
        if not studies:
            return {
                "answer": "Không tìm thấy ca chụp nào phù hợp.",
                "studies": [],
            }
        
        # Build answer
        parts = [f"Tìm thấy **{len(studies)}** ca chụp"]
        if month_filter:
            parts.append(f"trong tháng {month_filter}")
        if year_filter:
            parts.append(f"năm {year_filter}")
        if modality_filter:
            parts.append(f"({modality_filter})")
        parts.append(":")
        
        answer_lines = [" ".join(parts)]
        for i, s in enumerate(studies[:10], 1):
            answer_lines.append(
                f"{i}. {s.get('patient_name', 'N/A')} - {s.get('modality', '')} "
                f"- {s.get('study_date', 'N/A')}"
            )
        
        return {
            "answer": "\n".join(answer_lines),
            "studies": studies,
        }
        
    except Exception as e:
        logger.error("List studies failed: %s", e)
        return {
            "answer": f"Lỗi truy vấn: {str(e)}",
            "studies": [],
        }
    finally:
        release_connection(conn)


async def handle_pdf_query(message: str, pdf_text: str, user_id: int) -> Dict[str, Any]:
    """Xử lý câu hỏi về PDF đã upload."""
    if not pdf_text:
        return {
            "answer": "Không có nội dung PDF để phân tích.",
            "studies": [],
        }
    
    try:
        import httpx
        
        ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
        
        prompt = f"""Bạn là trợ lý y tế. Hãy trả lời câu hỏi dựa trên nội dung PDF được cung cấp.

## Nội dung PDF

{pdf_text[:3000]}

## Câu hỏi

{message}

## Trả lời ngắn gọn bằng tiếng Việt:"""
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{ollama_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3, "num_predict": 500},
                },
            )
            response.raise_for_status()
            result = response.json()
        
        answer = result.get("response", "Không thể phân tích nội dung PDF.")
        
        return {
            "answer": answer,
            "studies": [],
        }
        
    except Exception as e:
        logger.error("PDF query failed: %s", e)
        return {
            "answer": f"Lỗi phân tích PDF: {str(e)}",
            "studies": [],
        }


async def handle_general(message: str, user_id: int) -> Dict[str, Any]:
    """Xử lý câu hỏi chung bằng LLM."""
    try:
        import httpx
        
        ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
        
        prompt = f"""Bạn là trợ lý AI của hệ thống PACS (Picture Archiving and Communication System).
Hãy trả lời câu hỏi của người dùng một cách ngắn gọn và hữu ích.

## Câu hỏi

{message}

## Trả lời bằng tiếng Việt:"""
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{ollama_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.5, "num_predict": 300},
                },
            )
            response.raise_for_status()
            result = response.json()
        
        answer = result.get("response", "Xin lỗi, tôi không thể trả lời câu hỏi này.")
        
        return {
            "answer": answer,
            "studies": [],
        }
        
    except Exception as e:
        logger.error("General query failed: %s", e)
        return {
            "answer": f"Lỗi xử lý: {str(e)}",
            "studies": [],
        }


# ── SSE Streaming ───────────────────────────────────────────────────────────
class _DateEncoder(json.JSONEncoder):
    """Handle date/datetime serialization."""
    def default(self, obj):
        if isinstance(obj, (datetime,)):
            return obj.isoformat()
        if isinstance(obj, __import__("datetime").date):
            return obj.isoformat()
        if isinstance(obj, (list, tuple)):
            return list(obj)
        return super().default(obj)


def _json_dumps(data):
    return json.dumps(data, ensure_ascii=False, cls=_DateEncoder)


async def stream_response(handler_result: Dict[str, Any]):
    """Stream response dưới dạng SSE."""
    # Gửi metadata trước
    metadata = {
        "type": "metadata",
        "studies": handler_result.get("studies", []),
        "sql": handler_result.get("sql"),
    }
    yield f"data: {_json_dumps(metadata)}\n\n"
    
    # Stream answer từng phần
    answer = handler_result.get("answer", "")
    chunk_size = 20  # Ký tự mỗi chunk
    
    for i in range(0, len(answer), chunk_size):
        chunk = answer[i:i + chunk_size]
        yield f"data: {_json_dumps({'type': 'chunk', 'content': chunk})}\n\n"
        await asyncio.sleep(0.02)  # Giả lập streaming
    
    # Gửi done signal
    yield f"data: {_json_dumps({'type': 'done'})}\n\n"


# ── Endpoints ───────────────────────────────────────────────────────────────
@router.post("/sessions")
def create_session(
    body: SessionCreate = None,
    current_user = Depends(AuthUtils.get_current_user),
):
    """Tạo chat session mới."""
    from database.connection import get_connection, release_connection
    
    conn = get_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        title = body.title if body and body.title else f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        
        cursor.execute("""
            INSERT INTO rag_sessions (user_id, title)
            VALUES (%s, %s)
            RETURNING id, title, created_at
        """, (current_user.id, title))
        
        session = cursor.fetchone()
        conn.commit()
        
        return dict(session)
        
    finally:
        release_connection(conn)


@router.get("/sessions")
def list_sessions(
    current_user = Depends(AuthUtils.get_current_user),
):
    """Liệt kê chat sessions của user."""
    from database.connection import get_connection, release_connection
    
    conn = get_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("""
            SELECT s.id, s.title, s.created_at, s.updated_at,
                   COUNT(t.id) as turn_count,
                   MAX(t.created_at) as last_message_at
            FROM rag_sessions s
            LEFT JOIN rag_turns t ON t.session_id = s.id
            WHERE s.user_id = %s
            GROUP BY s.id
            ORDER BY s.updated_at DESC
            LIMIT 50
        """, (current_user.id,))
        
        sessions = cursor.fetchall()
        return [dict(s) for s in sessions]
        
    finally:
        release_connection(conn)


@router.get("/sessions/{session_id}")
def get_session(
    session_id: int,
    current_user = Depends(AuthUtils.get_current_user),
):
    """Lấy session chi tiết với tất cả turns."""
    from database.connection import get_connection, release_connection
    
    conn = get_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Kiểm tra quyền
        cursor.execute("""
            SELECT id, title, created_at FROM rag_sessions
            WHERE id = %s AND user_id = %s
        """, (session_id, current_user.id))
        
        session = cursor.fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="Session không tồn tại")
        
        # Lấy turns
        cursor.execute("""
            SELECT id, turn_number, question, answer, intent, report_ids, created_at
            FROM rag_turns
            WHERE session_id = %s
            ORDER BY turn_number ASC
        """, (session_id,))
        
        turns = cursor.fetchall()
        
        return {
            "session": dict(session),
            "turns": [dict(t) for t in turns],
        }
        
    finally:
        release_connection(conn)


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    current_user = Depends(AuthUtils.get_current_user),
):
    """Xóa session và tất cả turns."""
    from database.connection import get_connection, release_connection
    
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        # Kiểm tra quyền
        cursor.execute("""
            DELETE FROM rag_sessions
            WHERE id = %s AND user_id = %s
            RETURNING id
        """, (session_id, current_user.id))
        
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Session không tồn tại")
        
        conn.commit()
        return {"message": "Đã xóa session"}
        
    finally:
        release_connection(conn)


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: int,
    body: ChatMessage,
    current_user = Depends(AuthUtils.get_current_user),
):
    """Gửi message và nhận response qua SSE stream."""
    from database.connection import get_connection, release_connection
    
    # Kiểm tra session tồn tại
    conn = get_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT id FROM rag_sessions
            WHERE id = %s AND user_id = %s
        """, (session_id, current_user.id))
        
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Session không tồn tại")
        
        # Đếm turn number
        cursor.execute("""
            SELECT COALESCE(MAX(turn_number), 0) + 1 as next_turn
            FROM rag_turns WHERE session_id = %s
        """, (session_id,))
        turn_number = cursor.fetchone()["next_turn"]
        
    finally:
        release_connection(conn)
    
    # Classify intent
    intent = classify_intent(body.message)
    
    # Route to handler
    if intent == INTENT_PATIENT_LOOKUP:
        result = await handle_patient_lookup(body.message, current_user.id)
    elif intent == INTENT_STATISTICAL:
        result = await handle_statistical(body.message, current_user.id)
    elif intent == INTENT_LIST_STUDIES:
        result = await handle_list_studies(body.message, current_user.id)
    elif intent == INTENT_SEMANTIC:
        result = await handle_semantic(body.message, current_user.id)
    elif intent == INTENT_PDF_QUERY and body.pdf_text:
        result = await handle_pdf_query(body.message, body.pdf_text, current_user.id)
    else:
        result = await handle_general(body.message, current_user.id)
    
    # Lưu turn vào database
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO rag_turns (session_id, turn_number, question, answer, intent, report_ids)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            session_id,
            turn_number,
            body.message,
            result["answer"],
            intent,
            [s.get("study_id") for s in result.get("studies", []) if s.get("study_id")],
        ))
        
        # Update session timestamp
        cursor.execute("""
            UPDATE rag_sessions SET updated_at = NOW() WHERE id = %s
        """, (session_id,))
        
        conn.commit()
    finally:
        release_connection(conn)
    
    # Stream response
    return StreamingResponse(
        stream_response(result),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Intent": intent,
        },
    )


@router.post("/sessions/{session_id}/upload")
async def upload_file(
    session_id: int,
    file: UploadFile = File(...),
    current_user = Depends(AuthUtils.get_current_user),
):
    """Upload PDF/DICOM/TXT → Extract → Chunk → Embed → Store cho RAG."""
    from database.connection import get_connection, release_connection
    
    # Kiểm tra session
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id FROM rag_sessions
            WHERE id = %s AND user_id = %s
        """, (session_id, current_user.id))
        
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Session không tồn tại")
    finally:
        release_connection(conn)
    
    # Xác định loại file
    filename = file.filename.lower()
    file_type = None
    if filename.endswith('.pdf'):
        file_type = "pdf"
    elif filename.endswith('.dcm'):
        file_type = "dicom"
    elif filename.endswith('.txt'):
        file_type = "txt"
    
    if not file_type:
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận file PDF, DICOM (.dcm), hoặc TXT")
    
    # Ingest document
    try:
        from core.document_ingestion import ingest_document
        
        file_bytes = await file.read()
        result = ingest_document(
            file_bytes=file_bytes,
            filename=file.filename,
            file_type=file_type,
            user_id=current_user.id,
            session_id=session_id,
        )
        
        if not result["success"]:
            return {
                "message": result["message"],
                "text": "",
                "filename": file.filename,
                "document_id": None,
                "total_chunks": 0,
            }
        
        return {
            "message": f"Đã ingest {result['total_chunks']} chunks từ {file.filename}. Bạn có thể hỏi về nội dung.",
            "filename": file.filename,
            "document_id": result["document_id"],
            "total_chunks": result["total_chunks"],
        }
        
    except Exception as e:
        logger.error("Document upload failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý file: {str(e)}")


# ── Health Check ────────────────────────────────────────────────────────────
@router.get("/health")
def health_check():
    """Health check cho chat service."""
    return {
        "status": "ok",
        "intents": [
            INTENT_PATIENT_LOOKUP,
            INTENT_STATISTICAL,
            INTENT_SEMANTIC,
            INTENT_PDF_QUERY,
            INTENT_GENERAL,
        ],
    }
