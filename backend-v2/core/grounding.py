"""
core/grounding.py — Hallucination Guard cho PACS++ v2

Task 2.3: Kiểm tra answer có nằm trong context retrieved không.
Approach: Embedding-based grounding check (cosine similarity).

Pipeline:
  summarize() → check_grounding() → warn/reject nếu không grounded.
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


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
    Nếu max_sim < 0.5 → cảnh báo.
    Nếu max_sim < 0.3 → reject answer.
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
            "is_grounded": max_sim >= 0.5,
            "method": "embedding",
        }
    except Exception as e:
        logger.error(f"[Grounding] Embed check failed: {e}")
        return {"grounding_score": 0.0, "is_grounded": False, "method": "embed_error"}


def apply_grounding_guard(answer: str, retrieved: List[Dict], context: str = "") -> Dict:
    """Apply grounding guard to answer.

    Returns:
        {
            "answer": str (có thể bị thay nếu reject),
            "grounding": {...},
            "warning": str | None,
        }
    """
    # Dùng keyword check trước (nhanh, không tốn GPU)
    if context:
        grounding = check_grounding_keyword(answer, context)
    else:
        # Build context từ retrieved
        ctx = " ".join(
            f"{r.get('findings', '')} {r.get('conclusion', '')}"
            for r in retrieved
        )
        grounding = check_grounding_keyword(answer, ctx)

    score = grounding["grounding_score"]
    warning = None

    if score < 0.3:
        # Reject answer — quá xa context
        logger.warning(f"[Grounding] REJECTED answer (score={score:.2f})")
        return {
            "answer": "Không tìm thấy thông tin đáng tin cậy trong báo cáo.",
            "grounding": grounding,
            "warning": "Câu trả lời bị từ chối vì không dựa trên báo cáo.",
        }
    elif score < 0.5:
        # Cảnh báo — answer có thể không hoàn toàn grounded
        warning = "Câu trả lời có thể không hoàn toàn dựa trên báo cáo. Vui lòng đối chiếu trực tiếp."
        logger.info(f"[Grounding] WARNING (score={score:.2f})")

    return {
        "answer": answer,
        "grounding": grounding,
        "warning": warning,
    }
