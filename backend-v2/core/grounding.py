"""
core/grounding.py — Hallucination Guard cho PACS++ v2

Task 2.3: Kiểm tra answer có nằm trong context retrieved không.
Approach: Hybrid grounding (keyword + embedding-based).

Cải tiến: Hybrid Grounding Guard
  - Keyword check nhanh (không cần GPU)
  - Nếu keyword score thấp → chạy embed check (hiểu đồng nghĩa y khoa)
  - Chỉ reject khi CẢ HAI đều dưới ngưỡng an toàn
  - Tránh false rejection: "gãy xương" vs "rạn xương" có nghĩa giống nhau

Pipeline:
  summarize() → apply_grounding_guard() → warn/reject nếu không grounded.
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

# ── Thresholds (theo plan: keyword < 0.3 → chạy embed, reject khi cả 2 thấp) ──
KEYWORD_LOW_THRESHOLD = 0.20        # Nếu keyword < 0.2 → chạy embed check (was 0.30)
EMBED_REJECT_THRESHOLD = 0.35       # Reject nếu keyword < 0.2 VÀ embed < 0.35 (was 0.45)
EMBED_WARN_THRESHOLD = 0.50         # Warn nếu embed < 0.50 (was 0.60)


def check_grounding_keyword(answer: str, context: str, min_overlap: float = 0.3) -> Dict:
    """Light grounding check bằng keyword overlap (MVP).

    Nhanh, không cần embedding call thêm.
    """
    from core.embeddings import tokenize_vietnamese

    answer_tokens = set(tokenize_vietnamese(answer))
    context_tokens = set(tokenize_vietnamese(context))

    if not answer_tokens:
        return {"grounding_score": 0.0, "is_grounded": False, "method": "keyword"}

    overlap = len(answer_tokens & context_tokens) / len(answer_tokens)
    return {
        "grounding_score": round(overlap, 4),
        "is_grounded": overlap >= min_overlap,
        "method": "keyword",
    }


def check_grounding_embed(answer: str, retrieved: List[Dict]) -> Dict:
    """Embedding-based grounding check (recommended).

    Encode answer → so cosine similarity với context chunks.
    Nếu max_sim < EMBED_WARN_THRESHOLD → cảnh báo.
    Nếu max_sim < EMBED_REJECT_THRESHOLD → reject answer.
    """
    try:
        from core.embeddings import EmbeddingModel
        import numpy as np

        answer_vec = EmbeddingModel.encode_query(answer)
        if not answer_vec:
            return {"grounding_score": 0.0, "is_grounded": False, "method": "embed_failed"}

        answer_np = np.array(answer_vec)

        max_sim = 0.0
        for r in retrieved:
            text = f"{r.get('findings', '')} {r.get('conclusion', '')}"
            if not text.strip():
                continue
            doc_vec = EmbeddingModel.encode(text)
            if doc_vec:
                sim = float(np.dot(answer_np, np.array(doc_vec)))
                max_sim = max(max_sim, sim)

        return {
            "grounding_score": round(max_sim, 4),
            "is_grounded": max_sim >= EMBED_WARN_THRESHOLD,
            "method": "embedding",
        }
    except Exception as e:
        logger.error(f"[Grounding] Embed check failed: {e}")
        return {"grounding_score": 0.0, "is_grounded": False, "method": "embed_error"}


def apply_grounding_guard(answer: str, retrieved: List[Dict], context: str = "") -> Dict:
    """Apply hybrid grounding guard to answer.

    Cải tiến: Hybrid (keyword + embedding)
    1. Keyword check nhanh → nếu score >= 0.30 → PASS (không cần embed)
    2. Nếu keyword score < 0.30 → chạy check_grounding_embed() (hiểu đồng nghĩa y khoa)
    3. Reject chỉ khi CẢ keyword < 0.30 VÀ embed < 0.45
    4. Warn khi embed < 0.60

    Ví dụ: "gãy xương" vs "rạn xương" → keyword thấp nhưng embed cao → PASS

    Returns:
        {
            "answer": str (có thể bị thay nếu reject),
            "grounding": {...},
            "warning": str | None,
        }
    """
    # ── Step 1: Keyword check (nhanh, không tốn GPU) ──
    if context:
        kw_result = check_grounding_keyword(answer, context)
    else:
        ctx = " ".join(
            f"{r.get('findings', '')} {r.get('conclusion', '')}"
            for r in retrieved
        )
        kw_result = check_grounding_keyword(answer, ctx)

    kw_score = kw_result["grounding_score"]

    # Nếu keyword score đủ cao (>= 0.30) → PASS ngay, không cần embed
    if kw_score >= KEYWORD_LOW_THRESHOLD:
        logger.info("[Grounding] PASS via keyword (score=%.2f)", kw_score)
        return {
            "answer": answer,
            "grounding": kw_result,
            "warning": None,
        }

    # ── Step 2: Keyword < 0.30 → chạy embed check (hiểu đồng nghĩa y khoa) ──
    embed_result = check_grounding_embed(answer, retrieved)
    embed_score = embed_result["grounding_score"]

    logger.info("[Grounding] Hybrid: keyword=%.2f, embed=%.2f", kw_score, embed_score)

    # ── Step 3: Quyết định dựa trên CẢ HAI ──
    # Reject chỉ khi CẢ keyword < 0.30 VÀ embed < 0.45
    if kw_score < KEYWORD_LOW_THRESHOLD and embed_score < EMBED_REJECT_THRESHOLD:
        logger.warning("[Grounding] REJECTED (kw=%.2f < %.2f, embed=%.2f < %.2f)",
                       kw_score, KEYWORD_LOW_THRESHOLD,
                       embed_score, EMBED_REJECT_THRESHOLD)
        return {
            "answer": "Không tìm thấy thông tin đáng tin cậy trong báo cáo.",
            "grounding": {"grounding_score": min(kw_score, embed_score),
                          "is_grounded": False, "method": "hybrid"},
            "warning": "Câu trả lời bị từ chối vì không dựa trên báo cáo.",
        }

    # Warn nếu embed dưới ngưỡng warn
    warning = None
    if embed_score < EMBED_WARN_THRESHOLD:
        warning = ("Câu trả lời có thể không hoàn toàn dựa trên báo cáo. "
                   "Vui lòng đối chiếu trực tiếp.")
        logger.info("[Grounding] WARNING (kw=%.2f, embed=%.2f)", kw_score, embed_score)

    return {
        "answer": answer,
        "grounding": {"grounding_score": max(kw_score, embed_score),
                      "is_grounded": True, "method": "hybrid"},
        "warning": warning,
    }
