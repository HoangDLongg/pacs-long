"""Handler cho intent SEMANTIC — RAG pipeline tìm kiếm ngữ nghĩa y khoa.

Pipeline:
  0. RAG safety check → từ chối chẩn đoán/điều trị
  1. hybrid_search → lấy top reports
  2. rerank → cross-encoder reranking
  3. search_uploaded_documents → lấy từ tài liệu upload
  4. summarize → LLM tổng hợp câu trả lời y khoa có citation
  5. apply_grounding_guard → chống ảo giác
"""

import logging
import time
from typing import Any, Dict

logger = logging.getLogger(__name__)


async def handle_semantic(message: str, user_id: int, **kwargs) -> Dict[str, Any]:
    """Xử lý câu hỏi semantic search bằng RAG engine + LLM synthesis + Grounding Guard."""
    t0 = time.time()
    try:
        from core.rag_engine import hybrid_search, search_uploaded_documents
        from core.rag_generator import summarize
        from core.grounding import apply_grounding_guard

        # ── 0. RAG Safety Check (chống chẩn đoán/điều trị) ──
        try:
            from core.rag_safety import should_refuse
            refused, refusal_reason = should_refuse(message)
            if refused:
                logger.info("[ChatSemantic] REFUSED: '%s' reason=%s", message[:50], refusal_reason)
                return {
                    "answer": (
                        "Tôi không thể đưa ra chẩn đoán hay tư vấn điều trị. "
                        "Tôi chỉ tìm và tóm tắt báo cáo đã có trong hệ thống. "
                        "Vui lòng tham khảo bác sĩ chuyên khoa."
                    ),
                    "studies": [],
                }
        except Exception as e:
            logger.debug("[ChatSemantic] Safety check skipped: %s", e)

        # ── 1. Search trong database reports ──
        logger.info("[ChatSemantic] Searching for: '%s'", message[:80])
        raw_results = hybrid_search(message, top_k=10)
        logger.info("[ChatSemantic] hybrid_search returned %d results (%.1fs)",
                    len(raw_results), time.time() - t0)

        # ── 1b. Rerank (lightweight cross-encoder) ──
        results = raw_results
        try:
            from core.reranker import rerank as rerank_results, RERANK_ENABLED
            if RERANK_ENABLED and raw_results:
                results = rerank_results(message, raw_results, top_k=5)
                logger.info("[ChatSemantic] Reranked to %d results", len(results))
        except Exception as e:
            logger.debug("[ChatSemantic] Reranker skipped: %s", e)
            results = raw_results[:5]

        # ── 2. Search trong uploaded documents ──
        doc_results = search_uploaded_documents(message, top_k=3)

        if not results and not doc_results:
            logger.info("[ChatSemantic] No results found, falling back to GENERAL for: '%s'", message[:50])
            try:
                from core.handlers.pdf_handler import handle_general
                return await handle_general(message, user_id)
            except Exception as e:
                logger.warning("[ChatSemantic] GENERAL fallback failed: %s", e)
                return {
                    "answer": (
                        "Không tìm thấy thông tin liên quan trong hệ thống. "
                        "Bạn có thể thử:\n"
                        "- Tìm theo tên bệnh nhân: 'bệnh nhân Nguyễn Văn A'\n"
                        "- Tìm theo triệu chứng: 'viêm phổi', 'sỏi thận'\n"
                        "- Xem danh sách ca chụp: 'cho xem 10 ca chụp'\n"
                        "- Thống kê: 'tháng 5 có bao nhiêu ca chụp?'"
                    ),
                    "studies": [],
                }

        # ── 3. LLM Synthesis — tổng hợp câu trả lời y khoa ──
        llm_answer = None
        if results or doc_results:
            try:
                summarize_result = summarize(message, results, pdf_chunks=doc_results)
                llm_answer = summarize_result.get("answer", "")
                logger.info("[ChatSemantic] LLM summarize OK (model=%s, fallback=%s)",
                            summarize_result.get("model"), summarize_result.get("fallback"))
            except Exception as e:
                logger.warning("[ChatSemantic] LLM summarize failed: %s", e)

        # ── 4. Grounding Guard — chống ảo giác ──
        final_answer = llm_answer
        grounding_warning = None

        # Only apply grounding guard if LLM generated an answer AND results have content
        has_report_content = any(
            (r.get('findings') or r.get('conclusion'))
            for r in results
        )
        
        has_any_content = has_report_content or bool(doc_results)
        
        if llm_answer and results and has_report_content:
            try:
                grounding_result = apply_grounding_guard(llm_answer, results)
                final_answer = grounding_result["answer"]
                grounding_warning = grounding_result.get("warning")
                logger.info("[ChatSemantic] Grounding score=%.2f (method=%s)",
                            grounding_result["grounding"]["grounding_score"],
                            grounding_result["grounding"]["method"])
            except Exception as e:
                logger.warning("[ChatSemantic] Grounding guard failed: %s", e)
        elif llm_answer and not has_any_content:
            # No report content and no PDF content - use LLM answer but add disclaimer
            logger.info("[ChatSemantic] No content found, using LLM answer with disclaimer")
            grounding_warning = "Chưa có báo cáo bác sĩ hoặc tài liệu nào trong hệ thống cho câu hỏi này."

        # ── 5. Build answer (fallback nếu LLM không chạy) ──
        answer_lines = []

        if final_answer:
            answer_lines.append(final_answer)
        else:
            if results:
                answer_lines.append(f"Tìm thấy {len(results)} báo cáo liên quan:")
                for i, r in enumerate(results[:5], 1):
                    conclusion = (r.get('conclusion', '') or '').strip()
                    findings = (r.get('findings', '') or '').strip()
                    snippet = conclusion or findings
                    snippet = " ".join(snippet.split())[:150]
                    answer_lines.append(
                        f"{i}. **{r.get('patient_name', 'N/A')}** "
                        f"({r.get('modality', '')}): {snippet}"
                    )

        # Thêm thông tin từ uploaded documents
        if doc_results:
            answer_lines.append(f"\n**Từ tài liệu đã upload ({len(doc_results)} kết quả):**")
            for i, r in enumerate(doc_results[:3], 1):
                answer_lines.append(
                    f"{i}. [{r.get('filename', 'N/A')}]\n"
                    f"   {r.get('chunk_text', '')[:150]}..."
                )

        if grounding_warning:
            answer_lines.append(f"\n⚠️ {grounding_warning}")

        # ── 6. Build studies cho worklist ──
        studies = []
        for r in results[:5]:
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
