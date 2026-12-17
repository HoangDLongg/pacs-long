"""
api/chat.py — Chat API Routes (thin layer) cho PACS++ v2

Chỉ chứa:
  - Pydantic schemas
  - FastAPI endpoints (routes)
  - SSE streaming logic

Business logic nằm trong:
  - core/intent_classifier.py — phân loại intent
  - core/chat_orchestrator.py — điều phối handler
  - core/handlers/*.py — xử lý từng intent
"""

import json
import logging
import asyncio
from typing import Optional
from datetime import datetime

import sys
import os
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from core.database import db_cursor
from core.chat_orchestrator import get_orchestrator
from core.intent_classifier import (
    classify_intent,  # backward-compatible for tests
    INTENT_PATIENT_LOOKUP, INTENT_STATISTICAL, INTENT_SEMANTIC,
    INTENT_LIST_STUDIES, INTENT_PDF_QUERY, INTENT_GENERAL,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


# ── Schemas ──────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    message: str
    pdf_text: Optional[str] = None


class SessionCreate(BaseModel):
    title: Optional[str] = None


# ── SSE Streaming ───────────────────────────────────────────────────────

class _DateEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, "isoformat"):
            return obj.isoformat()
        if isinstance(obj, (list, tuple)):
            return list(obj)
        return super().default(obj)


def _json_dumps(data):
    return json.dumps(data, ensure_ascii=False, cls=_DateEncoder)


async def stream_response(result: dict):
    """Stream response dưới dạng SSE."""
    # Metadata (studies, sql, etc.)
    metadata = {
        "type": "metadata",
        "studies": result.get("studies", []),
        "sql": result.get("sql"),
        "intent": result.get("intent"),
    }
    yield f"data: {_json_dumps(metadata)}\n\n"

    # Stream answer chunks
    answer = result.get("answer", "")
    chunk_size = 20
    for i in range(0, len(answer), chunk_size):
        chunk = answer[i:i + chunk_size]
        yield f"data: {_json_dumps({'type': 'chunk', 'content': chunk})}\n\n"
        await asyncio.sleep(0.02)

    # Done signal
    yield f"data: {_json_dumps({'type': 'done'})}\n\n"


# ── Endpoints ───────────────────────────────────────────────────────────

@router.post("/sessions")
def create_session(
    body: SessionCreate = None,
    current_user=Depends(AuthUtils.get_current_user),
):
    """Tạo chat session mới."""
    title = body.title if body and body.title else f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"

    with db_cursor() as cur:
        cur.execute("""
            INSERT INTO rag_sessions (user_id, title)
            VALUES (%s, %s)
            RETURNING id, title, created_at
        """, (current_user.id, title))
        session = cur.fetchone()

    return dict(session)


@router.get("/sessions")
def list_sessions(current_user=Depends(AuthUtils.get_current_user)):
    """Liệt kê chat sessions của user."""
    with db_cursor(commit=False) as cur:
        cur.execute("""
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
        sessions = cur.fetchall()

    return [dict(s) for s in sessions]


@router.get("/sessions/{session_id}")
def get_session(
    session_id: int,
    current_user=Depends(AuthUtils.get_current_user),
):
    """Lấy session chi tiết với tất cả turns."""
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT id, title, created_at FROM rag_sessions
            WHERE id = %s AND user_id = %s
        """, (session_id, current_user.id))
        session = cur.fetchone()

        if not session:
            raise HTTPException(status_code=404, detail="Session không tồn tại")

        cur.execute("""
            SELECT id, turn_number, question, answer, intent, report_ids, created_at
            FROM rag_turns WHERE session_id = %s
            ORDER BY turn_number ASC
        """, (session_id,))
        turns = cur.fetchall()

    return {"session": dict(session), "turns": [dict(t) for t in turns]}


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    current_user=Depends(AuthUtils.get_current_user),
):
    """Xóa session và tất cả turns."""
    with db_cursor() as cur:
        cur.execute("""
            DELETE FROM rag_sessions
            WHERE id = %s AND user_id = %s
            RETURNING id
        """, (session_id, current_user.id))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Session không tồn tại")

    return {"message": "Đã xóa session"}


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: int,
    body: ChatMessage,
    current_user=Depends(AuthUtils.get_current_user),
):
    """Gửi message và nhận response qua SSE stream."""
    # Kiểm tra session tồn tại
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT id FROM rag_sessions
            WHERE id = %s AND user_id = %s
        """, (session_id, current_user.id))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Session không tồn tại")

    # Delegate to orchestrator
    orchestrator = get_orchestrator()
    result = await orchestrator.process_message(
        session_id=session_id,
        message=body.message,
        user_id=current_user.id,
        pdf_text=body.pdf_text,
    )

    # Stream response
    return StreamingResponse(
        stream_response(result),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Intent": result.get("intent", ""),
        },
    )


@router.post("/sessions/{session_id}/upload")
async def upload_file(
    session_id: int,
    file: UploadFile = File(...),
    current_user=Depends(AuthUtils.get_current_user),
):
    """Upload PDF/DICOM/TXT → Extract → Chunk → Embed → Store cho RAG."""
    # Kiểm tra session
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT id FROM rag_sessions
            WHERE id = %s AND user_id = %s
        """, (session_id, current_user.id))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Session không tồn tại")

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
        raise HTTPException(
            status_code=400,
            detail="Chỉ chấp nhận file PDF, DICOM (.dcm), hoặc TXT"
        )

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
            "message": f"Đã ingest {result['total_chunks']} chunks từ {file.filename}.",
            "filename": file.filename,
            "document_id": result["document_id"],
            "total_chunks": result["total_chunks"],
        }

    except Exception as e:
        logger.error("Document upload failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý file: {str(e)}")


# ── Health Check ────────────────────────────────────────────────────────

@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "intents": [
            INTENT_PATIENT_LOOKUP, INTENT_STATISTICAL, INTENT_SEMANTIC,
            INTENT_LIST_STUDIES, INTENT_PDF_QUERY, INTENT_GENERAL,
        ],
    }
