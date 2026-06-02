"""
api/ask.py — Hỏi đáp API cho PACS++ v2

v2: Router 2-intent (PATIENT_LOOKUP + SEMANTIC).
  - PATIENT_LOOKUP → patient_search()
  - SEMANTIC → hybrid_search() + LLM summarize (Phase 2.1)
  - NL2SQL deprecated, gated behind NL2SQL_ENABLED flag

Rate limit: 10 requests/minute/IP (tốn tài nguyên LLM)
"""

import os
import re
import sys
import logging

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from slowapi import Limiter
from slowapi.util import get_remote_address

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from core.audit_logger import log_action, AuditAction
from models.user import User
import config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Ask"])
limiter = Limiter(key_func=get_remote_address)


class AskRequest(BaseModel):
    """Câu hỏi tự nhiên"""
    question: str = Field(..., min_length=1, description="Câu hỏi (VD: 'tổn thương phổi dạng nốt')")
    summarize: bool = Field(
        default=True,
        description="False = chỉ hybrid search, không gọi Ollama (nhanh ~2-5s)",
    )


@router.post("/ask")
@limiter.limit("10/minute")
def ask_endpoint(
    request: Request,
    body: AskRequest,
    current_user: User = Depends(AuthUtils.require_roles("admin", "doctor")),
):
    """POST /api/ask — Hỏi đáp tự nhiên

    v2 Pipeline:
      1. query_router.classify() → PATIENT_LOOKUP / SEMANTIC
      2. PATIENT_LOOKUP → patient_search() (ILIKE tên/mã BN)
      3. SEMANTIC → hybrid_search() + (Phase 2.1: LLM summarize)
      4. NL2SQL deprecated — chỉ chạy khi NL2SQL_ENABLED=true

    Returns:
      intent, confidence, answer, rag_results[], router_debug
    """
    question = body.question.strip()
    if not question:
        return {"intent": None, "answer": "Vui lòng nhập câu hỏi."}

    # Step 1: Classify
    from core.query_router import classify
    intent, confidence, debug_info = classify(question)
    logger.info(f"[Ask] Intent: {intent} (conf={confidence:.2f})")

    result = {
        "intent": intent,
        "confidence": round(confidence, 4),
        "question": question,
        "sql": None,
        "source": None,
        "data": [],
        "answer": "",
        "rag_results": [],
        "router_debug": debug_info,
    }

    # Step 1.5: Refusal check (Task 2.4) — before any processing
    from core.rag_safety import should_refuse, get_refusal_result
    refused, refusal_reason = should_refuse(question)
    if refused:
        log_action(request, AuditAction.RAG_REFUSAL, detail=f"question={question[:100]}",
                   user_id=current_user.id, username=current_user.username, role=current_user.role)
        return get_refusal_result(question, refusal_reason)

    if intent == "PATIENT_LOOKUP":
        from core.rag_engine import patient_search
        # Trích xuất tên (bỏ prefix "tìm", "bệnh nhân"...)
        name_query = re.sub(
            r'^(?:tìm|tim|benh nhan|bệnh nhân|tên|ten|hồ sơ|ho so)\s+',
            '', question, flags=re.IGNORECASE
        ).strip()
        patient_results = patient_search(name_query, limit=20)
        result["rag_results"] = patient_results
        result["source"] = "patient_lookup"
        if patient_results:
            result["answer"] = f'Tìm thấy **{len(patient_results)}** kết quả cho bệnh nhân "{name_query}".'
        else:
            result["answer"] = f'Không tìm thấy bệnh nhân có tên "{name_query}".'

    elif intent == "SEMANTIC":
        from core.rag_engine import hybrid_search
        from core.rag_generator import summarize, build_context
        from core.grounding import apply_grounding_guard

        # Step 2: Retrieve
        rag_results = hybrid_search(question, top_k=10)
        result["rag_results"] = rag_results
        result["source"] = "hybrid_search"
        result["rag_pipeline"] = "retrieve"  # R: hybrid search

        # Step 3: Generate — bỏ qua Ollama khi summarize=False (search nhanh)
        if body.summarize:
            result["rag_pipeline"] = "retrieve_augment_generate"  # RAG đủ: R + A + G
            gen = summarize(question, rag_results)
            result["answer"] = gen["answer"]
            result["used_report_ids"] = gen.get("used_report_ids", [])
            result["citations"] = gen.get("citations", {})
            result["model"] = gen.get("model")
            result["fallback"] = gen.get("fallback", False)

            if not gen.get("fallback"):
                context = build_context(rag_results[:5])
                guard = apply_grounding_guard(gen["answer"], rag_results[:5], context)
                result["answer"] = guard["answer"]
                result["grounding"] = guard["grounding"]
                if guard.get("warning"):
                    result["warning"] = guard["warning"]
        else:
            n = len(rag_results)
            ids_preview = ", ".join(f"#{r['report_id']}" for r in rag_results)
            result["answer"] = (
                f"Tìm thấy **{n}** báo cáo liên quan"
                + (f" ({ids_preview})" if ids_preview else "")
                + ". Xem danh sách đầy đủ bên dưới."
                + " Bấm «Tóm tắt AI» nếu cần phân tích chi tiết."
            )
            result["used_report_ids"] = [r["report_id"] for r in rag_results]
            result["fallback"] = True
            result["fast_search"] = True

    # Legacy NL2SQL path — deprecated, gated behind flag
    elif intent == "STRUCTURED" and config.NL2SQL_ENABLED:
        logger.warning("[Ask] NL2SQL legacy path triggered (deprecated)")
        from core.nl2sql_engine import llm_nl2sql, execute_sql, generate_answer
        nl2sql_result = llm_nl2sql(question)
        if nl2sql_result:
            result["sql"] = nl2sql_result["sql"]
            result["source"] = nl2sql_result.get("source", "unknown")
            sql_result = execute_sql(nl2sql_result["sql"])
            result["data"] = sql_result.get("data", [])
            result["answer"] = generate_answer(question, intent, sql_result=sql_result)
        else:
            result["answer"] = "Không thể tạo truy vấn từ câu hỏi này."

    # Audit log for every ask request
    log_action(request, AuditAction.RAG_QUERY, detail=f"intent={intent} question={question[:100]}",
               user_id=current_user.id, username=current_user.username, role=current_user.role)

    return result

