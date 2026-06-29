"""
services/chatbot/rag_chain.py — Medical RAG Chain cho PACS Chatbot

Adapted from RAGCHATBOTV2 rag_chain_v2.py → Medical domain.

Pipeline:
  1. Intent Detection
  2. Query Rewriting (multi-turn)
  3. Hybrid Search (dense + sparse)
  4. Reranking
  5. LLM Synthesis
  6. Grounding Guard
  7. Response Formatting
"""

from __future__ import annotations

import logging
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

from services.chatbot.intent_detector import (
    detect_intent, get_detector,
    INTENT_PATIENT_LOOKUP, INTENT_STATISTICAL, INTENT_SEMANTIC,
    INTENT_LIST_STUDIES, INTENT_GENERAL,
)
from services.chatbot.llm_client import generate, generate_stream

log = logging.getLogger(__name__)

# Medical system prompt
MEDICAL_SYSTEM_PROMPT = """Bạn là trợ lý AI của hệ thống PACS (Picture Archiving and Communication System).
Nhiệm vụ: Tìm kiếm và tóm tắt thông tin y khoa từ báo cáo trong hệ thống.

QUY TẮC:
1. Chỉ trả lời dựa trên thông tin có trong báo cáo.
2. Không đưa ra chẩn đoán hay tư vấn điều trị.
3. Trích dẫn nguồn: [BC #ID] khi tham khảo báo cáo.
4. Nếu không tìm thấy thông tin, nói rõ.
5. Trả lời bằng tiếng Việt, ngắn gọn, chính xác.

{context}

Câu hỏi: {question}

Trả lời:"""


async def process_message(
    message: str,
    user_id: int,
    session_id: Optional[int] = None,
    history: Optional[List[Dict]] = None,
) -> Dict[str, Any]:
    """Xử lý tin nhắn chat — full RAG pipeline.

    Args:
        message: câu hỏi từ user
        user_id: ID của user
        session_id: ID của chat session
        history: lịch sử hội thoại

    Returns:
        Dict với answer, studies, intent, metadata
    """
    t0 = time.time()

    # 1. Intent Detection
    intent_result = detect_intent(message)
    intent = intent_result.intent
    log.info("[RAGChain] Intent=%s (conf=%.2f) msg='%s'",
             intent, intent_result.confidence, message[:50])

    # 2. Route to handler
    if intent == INTENT_GENERAL:
        result = await _handle_general(message)
    elif intent == INTENT_PATIENT_LOOKUP:
        result = await _handle_patient_lookup(message, user_id)
    elif intent == INTENT_STATISTICAL:
        result = await _handle_statistical(message, user_id)
    elif intent == INTENT_LIST_STUDIES:
        result = await _handle_list_studies(message, user_id)
    else:  # SEMANTIC
        result = await _handle_semantic(message, user_id, history)

    # 3. Add metadata
    result["intent"] = intent
    result["processing_time"] = round(time.time() - t0, 2)

    return result


async def process_message_stream(
    message: str,
    user_id: int,
    session_id: Optional[int] = None,
    history: Optional[List[Dict]] = None,
) -> AsyncGenerator[str, None]:
    """Xử lý tin nhắn chat với streaming.

    Yields:
        SSE tokens
    """
    # For streaming, we process non-streaming first then yield
    # (Ollama streaming is supported but complex for multi-step pipeline)
    result = await process_message(message, user_id, session_id, history)

    # Yield answer in chunks for SSE
    answer = result.get("answer", "")
    chunk_size = 10  # characters per chunk
    for i in range(0, len(answer), chunk_size):
        yield answer[i:i + chunk_size]


# ── Handlers ──────────────────────────────────────────────────────────


async def _handle_general(message: str) -> Dict[str, Any]:
    """Xử lý câu hỏi chung bằng LLM."""
    try:
        system = "Bạn là trợ lý AI của hệ thống PACS. Trả lời ngắn gọn bằng tiếng Việt."
        answer = await generate(message, system=system, temperature=0.5)
        return {"answer": answer, "studies": []}
    except Exception as e:
        log.error("[RAGChain] General handler failed: %s", e)
        return {"answer": f"Lỗi xử lý: {str(e)}", "studies": []}


async def _handle_patient_lookup(message: str, user_id: int) -> Dict[str, Any]:
    """Tìm bệnh nhân theo tên/mã."""
    from core.handlers.patient_handler import handle_patient_lookup
    return await handle_patient_lookup(message, user_id)


async def _handle_statistical(message: str, user_id: int) -> Dict[str, Any]:
    """Thống kê, đếm, số lượng."""
    from core.handlers.statistical_handler import handle_statistical
    return await handle_statistical(message, user_id)


async def _handle_list_studies(message: str, user_id: int) -> Dict[str, Any]:
    """Liệt kê ca chụp."""
    from core.handlers.list_studies_handler import handle_list_studies
    return await handle_list_studies(message, user_id)


async def _handle_semantic(
    message: str,
    user_id: int,
    history: Optional[List[Dict]] = None,
) -> Dict[str, Any]:
    """RAG search + LLM synthesis."""
    from core.handlers.semantic_handler import handle_semantic
    return await handle_semantic(message, user_id)
