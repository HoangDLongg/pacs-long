import json
import uuid
import logging
import re
from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from psycopg2.extras import RealDictCursor

from utils.database import get_db, release_db
from hybrid.context_cases import build_context
from hybrid.llm_stream import ask_llm_stream

log = logging.getLogger(__name__)

router = APIRouter()

class SessionCreate(BaseModel):
    title: Optional[str] = None

class MessageRequest(BaseModel):
    message: str


@router.post("/sessions")
async def create_session(body: SessionCreate = None):
    sid = str(uuid.uuid4())
    title = body.title if body and body.title else f"Chat {datetime.now().strftime('%H:%M')}"
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO chatbot_conversations (id, title) VALUES (%s, %s)", (sid, title))
        conn.commit()
        cur.close()
        release_db(conn)
    except Exception as e:
        log.warning(f"[Session] Create failed: {e}")
    return {"id": sid, "title": title, "turn_count": 0}


@router.get("/sessions")
async def list_sessions():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT c.id, c.title, c.created_at, COUNT(m.id) as turn_count
            FROM chatbot_conversations c
            LEFT JOIN chatbot_messages m ON c.id = m.conversation_id AND m.role = 'user'
            GROUP BY c.id ORDER BY c.created_at DESC LIMIT 50
        """)
        sessions = [dict(r) for r in cur.fetchall()]
        cur.close()
        release_db(conn)
        return sessions
    except Exception as e:
        log.warning(f"[Session] List failed: {e}")
        return []


@router.get("/sessions/{sid}")
async def get_session(sid: str):
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM chatbot_conversations WHERE id = %s", (sid,))
        session = cur.fetchone()
        if not session:
            cur.close()
            raise HTTPException(404, "Not found")
        cur.execute("SELECT id, role, content, intent, COALESCE(metadata, '{}') AS metadata, created_at FROM chatbot_messages WHERE conversation_id = %s ORDER BY id", (sid,))
        messages = [dict(r) for r in cur.fetchall()]
        turns, i = [], 0
        while i < len(messages):
            if messages[i]["role"] == "user":
                turn = {"id": messages[i]["id"], "question": messages[i]["content"], "intent": messages[i].get("intent"), "metadata": messages[i].get("metadata"), "created_at": messages[i]["created_at"], "answer": ""}
                if i + 1 < len(messages) and messages[i + 1]["role"] == "assistant":
                    a = messages[i + 1]
                    turn["answer"] = a["content"]
                    turn["intent"] = a.get("intent") or turn["intent"]
                    raw = a.get("metadata")
                    if isinstance(raw, str):
                        try: raw = json.loads(raw)
                        except: raw = None
                    turn["metadata"] = raw or turn["metadata"]
                    i += 2
                else:
                    i += 1
                turns.append(turn)
            else:
                i += 1
        cur.close()
        return {"id": session["id"], "title": session["title"], "turns": turns}
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Get session error: {e}")
        raise HTTPException(500, str(e))
    finally:
        if conn is not None:
            release_db(conn)


@router.delete("/sessions/{sid}")
async def delete_session(sid: str):
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM chatbot_conversations WHERE id = %s", (sid,))
        conn.commit()
        cur.close()
        return {"message": "Đã xóa"}
    except Exception:
        raise HTTPException(500, "Error")
    finally:
        if conn is not None:
            release_db(conn)


@router.post("/sessions/{sid}/messages")
async def send_message(sid: str, body: MessageRequest):
    async def generate():
        try:
            conn_u = None
            try:
                conn_u = get_db()
                cur = conn_u.cursor()
                cur.execute("INSERT INTO chatbot_messages (conversation_id, role, content) VALUES (%s, 'user', %s)", (sid, body.message))
                conn_u.commit()
                cur.close()
            except Exception:
                pass
            finally:
                if conn_u is not None:
                    release_db(conn_u)
            
            context, patients_data, studies = build_context(body.message)
            log.info(f"Query: {body.message[:50]} | Patients: {len(patients_data)} | Studies: {len(studies)}")
            
            metadata = {
                'type': 'metadata',
                'studies': studies[:4],
                'patients': [{
                    'patient_id': p['patient_id'],
                    'full_name': p['full_name'],
                    'birth_date': str(p.get('birth_date', '')),
                    'gender': p.get('gender', ''),
                    'studies_count': len(p.get('studies', []))
                } for p in patients_data] if patients_data else [],
            }
            yield f"data: {json.dumps(metadata, default=str)}\n\n"
            
            # Real-time streaming with on-the-fly <think>...</think> stripping
            full_parts = []
            in_think = False
            pending = ""
            async for chunk in ask_llm_stream(body.message, context):
                pending += chunk
                while pending:
                    if in_think:
                        end_idx = pending.find("</think>")
                        if end_idx != -1:
                            pending = pending[end_idx + len("</think>"):]
                            in_think = False
                        else:
                            pending = pending[-8:]
                            break
                    else:
                        start_idx = pending.find("<think>")
                        if start_idx != -1:
                            emit = pending[:start_idx]
                            if emit:
                                full_parts.append(emit)
                                yield f"data: {json.dumps({'type': 'chunk', 'content': emit})}\n\n"
                            pending = pending[start_idx + len("<think>"):]
                            in_think = True
                        else:
                            hold = 0
                            for k in range(1, min(7, len(pending) + 1)):
                                if "<think>".startswith(pending[-k:]):
                                    hold = k
                                    break
                            emit = pending[:-hold] if hold else pending
                            pending = pending[-hold:] if hold else ""
                            if emit:
                                full_parts.append(emit)
                                yield f"data: {json.dumps({'type': 'chunk', 'content': emit})}\n\n"
                            break

            if pending and not in_think:
                full_parts.append(pending)
                yield f"data: {json.dumps({'type': 'chunk', 'content': pending})}\n\n"

            full = "".join(full_parts).strip()

            from graph.answer_validator import validate_answer, format_validation_message
            validation = validate_answer(body.message, full, context)
            if not validation.is_valid or validation.issues:
                log.warning(f"[Validation] {format_validation_message(validation)}")

            conn_a = None
            try:
                conn_a = get_db()
                cur = conn_a.cursor()
                cur.execute("INSERT INTO chatbot_messages (conversation_id, role, content, metadata) VALUES (%s, 'assistant', %s, %s)",
                            (sid, full, json.dumps({
                                'studies': studies,
                                'patients': patients_data,
                                'validation_score': validation.score,
                            }, default=str)))
                conn_a.commit()
                cur.close()
            except Exception:
                pass
            finally:
                if conn_a is not None:
                    release_db(conn_a)

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            log.error(f"Error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
