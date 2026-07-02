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
from hybrid.context_cases import build_context, select_studies_for_ui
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
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM chatbot_conversations WHERE id = %s", (sid,))
        session = cur.fetchone()
        if not session:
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
        release_db(conn)
        return {"id": session["id"], "title": session["title"], "turns": turns}
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Get session error: {e}")
        raise HTTPException(500, str(e))


@router.delete("/sessions/{sid}")
async def delete_session(sid: str):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM chatbot_conversations WHERE id = %s", (sid,))
        conn.commit()
        cur.close()
        release_db(conn)
        return {"message": "Đã xóa"}
    except Exception:
        raise HTTPException(500, "Error")


@router.post("/sessions/{sid}/messages")
async def send_message(sid: str, body: MessageRequest):
    async def generate():
        try:
            history_text = ""
            try:
                conn = get_db()
                cur = conn.cursor(cursor_factory=RealDictCursor)
                cur.execute("INSERT INTO chatbot_messages (conversation_id, role, content) VALUES (%s, 'user', %s)", (sid, body.message))
                conn.commit()
                
                # Fetch history for context coreference
                cur.execute("""
                    SELECT role, content FROM chatbot_messages 
                    WHERE conversation_id = %s 
                    ORDER BY created_at DESC LIMIT 5
                """, (sid,))
                msgs = cur.fetchall()
                cur.close()
                release_db(conn)
                
                # Exclude the current message, reverse order
                history_msgs = msgs[1:] if msgs else []
                history_text = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in reversed(history_msgs)])
            except Exception as e:
                log.error(f"Error fetching history: {e}")
                pass
            
            start_time = datetime.now()
            log.info(f"\nQuery: {body.message}")
            if history_text:
                log.info(f"Loaded {len(history_msgs)} history messages for context")
            
            context, patients_data, studies, pdf_documents = build_context(body.message, history_text)
            log.info(f"Context size: {len(context)} chars")
            
            from hybrid.llm_stream import get_active_model_name
            log.info(f"LLM: Streaming response from {get_active_model_name()}...")
            
            metadata = {
                'type': 'metadata',
                'studies': [],
                'pdf_documents': pdf_documents,
                'patients': [{
                    'patient_id': p['patient_id'],
                    'full_name': p['full_name'],
                    'birth_date': str(p.get('birth_date', '')),
                    'gender': p.get('gender', ''),
                    'studies_count': len(p.get('studies', []))
                } for p in patients_data] if patients_data else [],
            }
            yield f"data: {json.dumps(metadata, default=str)}\n\n"
            
            raw_response = ""
            buffer = ""
            in_think = False
            async for chunk in ask_llm_stream(body.message, context, history_text):
                raw_response += chunk
                buffer += chunk
                
                while buffer:
                    if not in_think:
                        idx = buffer.find("<think>")
                        if idx != -1:
                            if idx > 0:
                                yield f"data: {json.dumps({'type': 'chunk', 'content': buffer[:idx]})}\n\n"
                            buffer = buffer[idx + 7:]
                            in_think = True
                        else:
                            partial_match = False
                            for i in range(1, len("<think>")):
                                if buffer.endswith("<think>"[:i]):
                                    safe_len = len(buffer) - i
                                    if safe_len > 0:
                                        yield f"data: {json.dumps({'type': 'chunk', 'content': buffer[:safe_len]})}\n\n"
                                    buffer = buffer[safe_len:]
                                    partial_match = True
                                    break
                            
                            if not partial_match:
                                yield f"data: {json.dumps({'type': 'chunk', 'content': buffer})}\n\n"
                                buffer = ""
                            else:
                                break
                    else:
                        idx = buffer.find("</think>")
                        if idx != -1:
                            buffer = buffer[idx + 8:]
                            in_think = False
                            if buffer.startswith('\n'):
                                buffer = buffer[1:]
                        else:
                            if len(buffer) >= 8:
                                buffer = buffer[-7:]
                            break
            
            # For the DB storage, fallback to regex just in case
            full = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL).strip()
            
            display_studies = select_studies_for_ui(
                studies, body.message, history_text, full,
            )
            yield f"data: {json.dumps({'type': 'studies_update', 'studies': display_studies, 'pdf_documents': pdf_documents}, default=str)}\n\n"
            
            from graph.answer_validator import validate_answer, format_validation_message
            validation = validate_answer(body.message, full, context)
            if not validation.is_valid or validation.issues:
                log.warning(f"[Validation] {format_validation_message(validation)}")
            
            try:
                conn = get_db()
                cur = conn.cursor()
                cur.execute("INSERT INTO chatbot_messages (conversation_id, role, content, metadata) VALUES (%s, 'assistant', %s, %s)",
                            (sid, full, json.dumps({
                                'studies': display_studies,
                                'pdf_documents': pdf_documents,
                                'patients': patients_data,
                                'validation_score': validation.score,
                            }, default=str)))
                conn.commit()
                cur.close()
                release_db(conn)
            except Exception:
                pass
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            log.info(f"Done in: {duration:.2f}s\n")
            
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            log.error(f"Error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")
