"""
services/chatbot/router.py — Chat API Router cho PACS Chatbot

Endpoints:
  POST /api/chatbot/message        — Gửi tin nhắn (non-streaming)
  POST /api/chatbot/message/stream — Gửi tin nhắn (SSE streaming)
  GET  /api/chatbot/sessions       — Danh sách sessions
  POST /api/chatbot/sessions       — Tạo session mới
  GET  /api/chatbot/sessions/{id}/messages — Lịch sử tin nhắn
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from core.auth_utils import AuthUtils
from core.database import db_cursor
from models.user import User
from services.chatbot.rag_chain import process_message, process_message_stream

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chatbot", tags=["Chatbot"])


# ── Schemas ──────────────────────────────────────────────────────────


class MessageRequest(BaseModel):
    message: str
    session_id: Optional[int] = None


class SessionCreate(BaseModel):
    title: Optional[str] = None


# ── Endpoints ────────────────────────────────────────────────────────


@router.post("/message")
async def send_message(
    body: MessageRequest,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """Gửi tin nhắn — non-streaming response."""
    try:
        # Create session if not provided
        session_id = body.session_id
        if not session_id:
            with db_cursor(commit=True) as cur:
                cur.execute(
                    "INSERT INTO rag_sessions (user_id, title) VALUES (%s, %s) RETURNING id",
                    (current_user.id, body.message[:50]),
                )
                session_id = cur.fetchone()["id"]

        # Get history for context
        history = []
        with db_cursor(commit=False) as cur:
            cur.execute(
                "SELECT question, answer FROM rag_turns WHERE session_id = %s ORDER BY turn_number DESC LIMIT 6",
                (session_id,),
            )
            for row in cur.fetchall():
                history.append({"role": "user", "content": row["question"] or ""})
                history.append({"role": "assistant", "content": row["answer"] or ""})

        # Process message
        result = await process_message(
            message=body.message,
            user_id=current_user.id,
            session_id=session_id,
            history=history,
        )

        # Save turn
        with db_cursor(commit=True) as cur:
            cur.execute(
                "SELECT COALESCE(MAX(turn_number), 0) + 1 as next FROM rag_turns WHERE session_id = %s",
                (session_id,),
            )
            turn_number = cur.fetchone()["next"]
            cur.execute(
                """INSERT INTO rag_turns (session_id, turn_number, question, answer, intent, report_ids)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (
                    session_id, turn_number, body.message,
                    result.get("answer", ""), result.get("intent", ""),
                    [s.get("study_id") for s in result.get("studies", [])],
                ),
            )

        return {
            "session_id": session_id,
            "answer": result.get("answer", ""),
            "studies": result.get("studies", []),
            "intent": result.get("intent", ""),
            "processing_time": result.get("processing_time", 0),
        }

    except Exception as e:
        log.error("Chat error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/message/stream")
async def send_message_stream(
    body: MessageRequest,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """Gửi tin nhắn — SSE streaming response."""
    try:
        # Create session if not provided
        session_id = body.session_id
        if not session_id:
            with db_cursor(commit=True) as cur:
                cur.execute(
                    "INSERT INTO rag_sessions (user_id, title) VALUES (%s, %s) RETURNING id",
                    (current_user.id, body.message[:50]),
                )
                session_id = cur.fetchone()["id"]

        # Get history
        history = []
        with db_cursor(commit=False) as cur:
            cur.execute(
                "SELECT question, answer FROM rag_turns WHERE session_id = %s ORDER BY turn_number DESC LIMIT 6",
                (session_id,),
            )
            for row in cur.fetchall():
                history.append({"role": "user", "content": row["question"] or ""})
                history.append({"role": "assistant", "content": row["answer"] or ""})

        async def event_stream():
            full_answer = ""
            async for chunk in process_message_stream(
                message=body.message,
                user_id=current_user.id,
                session_id=session_id,
                history=history,
            ):
                full_answer += chunk
                yield f"data: {json.dumps({'text': chunk})}\n\n"

            # Save turn after streaming
            with db_cursor(commit=True) as cur:
                cur.execute(
                    "SELECT COALESCE(MAX(turn_number), 0) + 1 as next FROM rag_turns WHERE session_id = %s",
                    (session_id,),
                )
                turn_number = cur.fetchone()["next"]
                cur.execute(
                    """INSERT INTO rag_turns (session_id, turn_number, question, answer, intent)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (session_id, turn_number, body.message, full_answer, "SEMANTIC"),
                )

            yield "data: [DONE]\n\n"

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    except Exception as e:
        log.error("Chat stream error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions")
def list_sessions(
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """Danh sách chat sessions."""
    with db_cursor(commit=False) as cur:
        cur.execute(
            """SELECT s.id, s.title, s.created_at,
                      COUNT(t.id) as turn_count,
                      MAX(t.created_at) as last_message_at
               FROM rag_sessions s
               LEFT JOIN rag_turns t ON t.session_id = s.id
               WHERE s.user_id = %s
               GROUP BY s.id
               ORDER BY last_message_at DESC NULLS LAST
               LIMIT 50""",
            (current_user.id,),
        )
        sessions = cur.fetchall()

    return [
        {
            "id": s["id"],
            "title": s["title"],
            "turn_count": s["turn_count"],
            "created_at": s["created_at"].isoformat() if s["created_at"] else None,
            "last_message_at": s["last_message_at"].isoformat() if s["last_message_at"] else None,
        }
        for s in sessions
    ]


@router.post("/sessions")
def create_session(
    body: SessionCreate,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """Tạo session mới."""
    title = body.title or f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    with db_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO rag_sessions (user_id, title) VALUES (%s, %s) RETURNING id, created_at",
            (current_user.id, title),
        )
        row = cur.fetchone()

    return {
        "id": row["id"],
        "title": title,
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    }


@router.get("/sessions/{session_id}/messages")
def get_messages(
    session_id: int,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """Lấy lịch sử tin nhắn của session."""
    with db_cursor(commit=False) as cur:
        # Verify ownership
        cur.execute(
            "SELECT user_id FROM rag_sessions WHERE id = %s",
            (session_id,),
        )
        session = cur.fetchone()
        if not session or session["user_id"] != current_user.id:
            raise HTTPException(status_code=403, detail="Không có quyền truy cập session này")

        cur.execute(
            """SELECT turn_number, question, answer, intent, report_ids, created_at
               FROM rag_turns
               WHERE session_id = %s
               ORDER BY turn_number""",
            (session_id,),
        )
        messages = cur.fetchall()

    return [
        {
            "turn": m["turn_number"],
            "question": m["question"],
            "answer": m["answer"],
            "intent": m["intent"],
            "report_ids": m["report_ids"],
            "created_at": m["created_at"].isoformat() if m["created_at"] else None,
        }
        for m in messages
    ]
