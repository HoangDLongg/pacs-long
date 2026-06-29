"""
core/chat_orchestrator.py — Chat Orchestrator Service Layer cho PACS++ v2

Centralized orchestration: classify → rewrite → route → handler → save turn.
Api/chat.py chỉ cần gọi orchestrator.process_message().

Usage:
    from core.chat_orchestrator import ChatOrchestrator
    orchestrator = ChatOrchestrator()
    result = await orchestrator.process_message(session_id, message, user_id, pdf_text)
"""

import logging
from typing import Dict, Any, Optional, List

from core.intent_classifier import (
    IntentClassifier, IntentResult, get_classifier,
    INTENT_PATIENT_LOOKUP, INTENT_STATISTICAL, INTENT_SEMANTIC,
    INTENT_LIST_STUDIES, INTENT_PDF_QUERY, INTENT_GENERAL,
)
from core.database import db_cursor

logger = logging.getLogger(__name__)


class ChatOrchestrator:
    """Service layer cho chat — điều phối classify → rewrite → handler → save.

    Attributes:
        classifier: IntentClassifier instance
    """

    def __init__(self, classifier: Optional[IntentClassifier] = None):
        self.classifier = classifier or get_classifier()

    # ── Public API ─────────────────────────────────────────────────────

    async def process_message(
        self,
        session_id: int,
        message: str,
        user_id: int,
        pdf_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Xử lý tin nhắn chat: classify → rewrite → route → handler → save.

        Args:
            session_id: ID của chat session
            message: câu hỏi từ user
            user_id: ID của user
            pdf_text: text từ PDF upload (nếu có)

        Returns:
            {
                "answer": str,
                "studies": list,
                "intent": str,
                "query_used": str (sau rewrite),
            }
        """
        # ── 1. Query Rewriting (multi-turn) ──
        query_for_rag = await self._rewrite_query(session_id, message)

        # ── 2. Classify Intent ──
        intent_result = self.classifier.classify(
            query_for_rag, has_pdf=bool(pdf_text)
        )
        intent = intent_result.intent
        logger.info("[Orchestrator] Intent=%s (conf=%.2f) query='%s'",
                    intent, intent_result.confidence,
                    query_for_rag[:80])

        # ── 3. Route to Handler ──
        result = await self._route_to_handler(
            intent, query_for_rag, user_id, pdf_text=pdf_text
        )

        # ── 4. Save Turn ──
        await self._save_turn(session_id, message, result, intent)

        return {
            "answer": result.get("answer", ""),
            "studies": result.get("studies", []),
            "intent": intent,
            "query_used": query_for_rag,
            "sql": result.get("sql"),
            "warning": result.get("warning"),
        }

    # ── Query Rewriting ────────────────────────────────────────────────

    async def _rewrite_query(self, session_id: int, message: str) -> str:
        """Rewrite multi-turn query thành standalone query.
        
        Chỉ rewrite khi có past turns VÀ query chứa pronoun references.
        Skip LLM rewrite nếu rule-based đã xử lý được.
        """
        try:
            from core.query_rewriter import rewrite_query

            with db_cursor(commit=False) as cur:
                cur.execute("""
                    SELECT question, answer FROM rag_turns
                    WHERE session_id = %s ORDER BY turn_number DESC LIMIT 6
                """, (session_id,))
                past_turns = cur.fetchall()

            if not past_turns:
                return message

            history = []
            for t in reversed(past_turns):
                history.append({"role": "user", "content": t["question"] or ""})
                history.append({"role": "assistant", "content": t["answer"] or ""})

            rewritten = rewrite_query(message, history)
            if rewritten != message:
                logger.info("[Orchestrator] Query rewritten: '%s' → '%s'",
                            message[:50], rewritten[:50])
            return rewritten

        except Exception as e:
            logger.debug("[Orchestrator] Query rewrite skipped: %s", e)
            return message

    # ── Handler Routing ────────────────────────────────────────────────

    async def _route_to_handler(
        self,
        intent: str,
        message: str,
        user_id: int,
        **kwargs,
    ) -> Dict[str, Any]:
        """Route intent đến handler tương ứng."""
        from core.handlers.patient_handler import handle_patient_lookup
        from core.handlers.statistical_handler import handle_statistical
        from core.handlers.semantic_handler import handle_semantic
        from core.handlers.list_studies_handler import handle_list_studies
        from core.handlers.pdf_handler import handle_pdf_query, handle_general

        handlers = {
            INTENT_PATIENT_LOOKUP: handle_patient_lookup,
            INTENT_STATISTICAL: handle_statistical,
            INTENT_SEMANTIC: handle_semantic,
            INTENT_LIST_STUDIES: handle_list_studies,
        }

        handler = handlers.get(intent)
        if handler:
            return await handler(message, user_id)

        # PDF_QUERY
        if intent == INTENT_PDF_QUERY and kwargs.get("pdf_text"):
            return await handle_pdf_query(message, user_id, pdf_text=kwargs["pdf_text"])

        # GENERAL fallback
        return await handle_general(message, user_id)

    # ── Save Turn ──────────────────────────────────────────────────────

    async def _save_turn(
        self,
        session_id: int,
        original_message: str,
        result: Dict[str, Any],
        intent: str,
    ) -> None:
        """Lưu turn vào database."""
        try:
            with db_cursor(commit=True) as cur:
                # Get next turn number
                cur.execute("""
                    SELECT COALESCE(MAX(turn_number), 0) + 1 as next_turn
                    FROM rag_turns WHERE session_id = %s
                """, (session_id,))
                turn_number = cur.fetchone()["next_turn"]

                # Insert turn
                cur.execute("""
                    INSERT INTO rag_turns
                    (session_id, turn_number, question, answer, intent, report_ids)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    session_id, turn_number, original_message,
                    result.get("answer", ""), intent,
                    [s.get("study_id") for s in result.get("studies", [])
                     if s.get("study_id")],
                ))

                # Update session timestamp
                cur.execute("""
                    UPDATE rag_sessions SET updated_at = NOW() WHERE id = %s
                """, (session_id,))

        except Exception as e:
            logger.error("[Orchestrator] Failed to save turn: %s", e)


# ── Singleton ────────────────────────────────────────────────────────────

_orchestrator: Optional[ChatOrchestrator] = None


def get_orchestrator() -> ChatOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ChatOrchestrator()
    return _orchestrator
