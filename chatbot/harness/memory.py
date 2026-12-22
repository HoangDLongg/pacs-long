"""
chatbot/harness/memory.py — Working Memory & Session State (Harness Pillar 2).

Loads recent turns of the active chat session from PostgreSQL, tracks active
entities (patient name/code, disease/topic, recent studies), and resolves
anaphoric follow-up queries ("bệnh nhân đó", "kết quả AI của người đó",
"triệu chứng thì sao?") into standalone queries before planning tools.
"""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

log = logging.getLogger(__name__)


def _strip_accents(text: str) -> str:
    if not text:
        return ""
    s = unicodedata.normalize("NFC", text).lower().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# Anaphoric references pointing to the patient/topic from previous turn
_PATIENT_ANAPHORA_RE = re.compile(
    r"\b(?:"
    r"(?:benh nhan|bn|nguoi|ong|ba|anh|chi|co)\s+(?:do|nay|ay|kia|tren|vua roi)"
    r"|cua\s+(?:ho|ong ay|ba ay|anh ay|chi ay|nguoi do|bn do|benh nhan do|benh nhan nay)"
    r"|ca\s+(?:do|nay|ay|tren)"
    r"|ho\s+(?:bi|chup|co|mac)"
    r")\b",
    re.IGNORECASE,
)

# Short topic-continuation follow-ups ("triệu chứng thì sao?", "phòng ngừa thế nào?", "kết quả AI thì sao?")
_TOPIC_FOLLOWUP_RE = re.compile(
    r"^(?:con\s+|vay\s+|the\s+|va\s+)?(?:"
    r"trieu chung|dau hieu|nguyen nhan|dieu tri|cach chua|phong ngua|bien chung|"
    r"ket qua ai|phan tich ai|chup ngay nao|co bao nhieu ca|lan chup|lich su|tien su|ket luan"
    r")\b",
    re.IGNORECASE,
)

_PATIENT_CODE_RE = re.compile(r"\b(?:A\d{3,}|P\d{3,}|[A-Z]{2,4}-[A-Z0-9]*\d[A-Z0-9]+)\b")


@dataclass
class SessionState:
    """In-memory snapshot of the active conversation session."""

    session_id: str
    recent_turns: List[Dict[str, str]] = field(default_factory=list)
    active_patient_name: Optional[str] = None
    active_patient_code: Optional[str] = None
    active_topic: Optional[str] = None
    active_study_ids: List[int] = field(default_factory=list)

    def format_history_block(self, max_turns: int = 3) -> str:
        """Compact multi-turn summary block for the LLM synthesizer."""
        if not self.recent_turns:
            return ""
        lines = ["LỊCH SỬ HỘI THOẠI GẦN ĐÂY (chỉ dùng để hiểu ngữ cảnh câu hỏi nối tiếp):"]
        for t in self.recent_turns[-max_turns:]:
            q = (t.get("question") or "").strip()[:140]
            a = (t.get("answer") or "").strip().replace("\n", " ")[:220]
            if q:
                lines.append(f"- Người dùng: {q}")
            if a:
                lines.append(f"  Trợ lý: {a}")
        if self.active_patient_name or self.active_patient_code:
            p_label = f"{self.active_patient_name or ''} ({self.active_patient_code or ''})".strip()
            lines.append(f"- Đối tượng đang trao đổi: Bệnh nhân {p_label}")
        elif self.active_topic:
            lines.append(f"- Chủ đề đang trao đổi: {self.active_topic}")
        return "\n".join(lines)


def _extract_topic_from_question(question: str) -> Optional[str]:
    """Extract a concise topic phrase from the previous user question."""
    q = (question or "").strip()
    if not q or len(q) < 4:
        return None
    # Strip trailing interrogatives to leave the core disease/topic
    cleaned = re.sub(
        r"\b(?:do\s+đâu|do\s+dau|là\s+gì|la\s+gi|tại\s+sao|tai\s+sao|vì\s+sao|vi\s+sao|"
        r"như\s+thế\s+nào|nhu\s+the\s+nao|có\s+nguy\s+hiểm\s+không|nguyên\s+nhân)\b",
        "",
        q,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"[?!.,:;]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) >= 3:
        return cleaned[:80]
    return q[:80]


def load_session_state(session_id: str, get_db_fn, release_db_fn, max_messages: int = 8) -> SessionState:
    """Load recent turns & entity state for `session_id` from `chatbot_messages`."""
    state = SessionState(session_id=session_id)
    if not session_id or not get_db_fn:
        return state

    conn = None
    try:
        from psycopg2.extras import RealDictCursor

        conn = get_db_fn()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT role, content, COALESCE(metadata, '{}') AS metadata
            FROM chatbot_messages
            WHERE conversation_id = %s
            ORDER BY id DESC
            LIMIT %s
            """,
            (session_id, max_messages),
        )
        rows = list(reversed(cur.fetchall()))
        cur.close()
    except Exception as e:
        log.debug(f"[Memory] Could not load session {session_id}: {e}")
        return state
    finally:
        if conn is not None and release_db_fn is not None:
            try:
                release_db_fn(conn)
            except Exception:
                pass

    # Pair user + assistant messages into turns (exclude the current unsaved or just-saved last user turn)
    turns: List[Dict[str, str]] = []
    i = 0
    while i < len(rows):
        if rows[i].get("role") == "user":
            u_text = rows[i].get("content") or ""
            if i + 1 < len(rows) and rows[i + 1].get("role") == "assistant":
                a_row = rows[i + 1]
                a_text = a_row.get("content") or ""
                meta = a_row.get("metadata")
                if isinstance(meta, str):
                    try:
                        meta = json.loads(meta)
                    except Exception:
                        meta = {}
                turns.append({"question": u_text, "answer": a_text, "metadata": meta or {}})
                i += 2
            else:
                i += 1
        else:
            i += 1

    state.recent_turns = [{"question": t["question"], "answer": t["answer"]} for t in turns[-4:]]

    # Recover most recent active patient / studies / topic from turns (newest first)
    for t in reversed(turns):
        meta = t.get("metadata") or {}
        patients = meta.get("patients") or []
        if patients and not state.active_patient_name:
            p0 = patients[0]
            if isinstance(p0, dict):
                state.active_patient_name = p0.get("full_name") or p0.get("patient_name")
                state.active_patient_code = p0.get("patient_id") or p0.get("patient_code")
        studies = meta.get("studies") or []
        if studies and not state.active_study_ids:
            state.active_study_ids = [
                int(s["study_id"]) for s in studies if isinstance(s, dict) and s.get("study_id")
            ][:5]
            if not state.active_patient_name and len(studies) == 1:
                s0 = studies[0]
                if isinstance(s0, dict) and s0.get("patient_name"):
                    state.active_patient_name = s0.get("patient_name")
                    state.active_patient_code = s0.get("patient_code")
        if not state.active_patient_code:
            m = _PATIENT_CODE_RE.search(t.get("answer", "")) or _PATIENT_CODE_RE.search(t.get("question", ""))
            if m:
                state.active_patient_code = m.group(0)
        if not state.active_topic:
            state.active_topic = _extract_topic_from_question(t.get("question", ""))

    return state


def resolve_followup_query(question: str, state: SessionState) -> Tuple[str, bool]:
    """Resolve anaphoric / short follow-up questions using SessionState.

    Returns:
        (resolved_query, memory_used)
    """
    q = (question or "").strip()
    if not q or not state.recent_turns:
        return q, False

    # Never rewrite if user already supplied a new explicit patient code
    if _PATIENT_CODE_RE.search(q):
        return q, False

    q_ascii = _strip_accents(q)

    # Case 1: Explicit reference to previously discussed patient ("bệnh nhân đó", "người đó", "ca này")
    if _PATIENT_ANAPHORA_RE.search(q_ascii):
        if state.active_patient_name or state.active_patient_code:
            target = " ".join(
                p for p in [state.active_patient_name, state.active_patient_code] if p
            ).strip()
            resolved = f"{q} (Bệnh nhân: {target})"
            log.info(f"[Memory] Resolved patient anaphora: {q!r} -> {resolved!r}")
            return resolved, True
        if state.active_topic:
            resolved = f"{state.active_topic} - {q}"
            log.info(f"[Memory] Resolved topic anaphora: {q!r} -> {resolved!r}")
            return resolved, True

    # Case 2: Short continuation question ("kết quả AI thì sao?", "triệu chứng và phòng ngừa?")
    if len(q.split()) <= 9 and _TOPIC_FOLLOWUP_RE.search(q_ascii):
        if any(k in q_ascii for k in ("ket qua ai", "phan tich ai", "chup ngay nao", "lan chup", "lich su", "ket luan")):
            if state.active_patient_name or state.active_patient_code:
                target = " ".join(
                    p for p in [state.active_patient_name, state.active_patient_code] if p
                ).strip()
                resolved = f"{target}: {q}"
                log.info(f"[Memory] Resolved patient continuation: {q!r} -> {resolved!r}")
                return resolved, True
        if state.active_topic:
            # Avoid duplicating if topic is already inside the question
            topic_ascii = _strip_accents(state.active_topic)
            if topic_ascii not in q_ascii:
                resolved = f"{state.active_topic} - {q}"
                log.info(f"[Memory] Resolved topic continuation: {q!r} -> {resolved!r}")
                return resolved, True

    return q, False
