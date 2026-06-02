"""
core/reranker.py — Cross-Encoder Reranking cho PACS++ v2

Task 2.7: Rerank top candidates với cross-encoder.
Tăng nDCG@5 đáng kể (10-30% relative) so với bi-encoder alone.

Model: BAAI/bge-reranker-v2-m3 (multilingual, 512 max_length)
Flag: RERANK_ENABLED (default true)
"""

import os
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

RERANK_ENABLED = os.getenv("RERANK_ENABLED", "false").lower() == "true"

_MODEL = None


def get_reranker():
    """Lazy-load cross-encoder model (singleton)."""
    global _MODEL
    if _MODEL is None:
        logger.info("[Reranker] Loading BAAI/bge-reranker-v2-m3...")
        try:
            from sentence_transformers import CrossEncoder
            _MODEL = CrossEncoder("BAAI/bge-reranker-v2-m3", max_length=512)
            logger.info("[Reranker] Loaded OK")
        except Exception as e:
            logger.error(f"[Reranker] Failed to load: {e}")
            raise
    return _MODEL


def rerank(query: str, candidates: List[Dict], top_k: int = 5) -> List[Dict]:
    """Rerank candidates bằng cross-encoder.

    Args:
        query: search query
        candidates: list of report dicts from hybrid_search
        top_k: number of results to return after reranking

    Returns:
        Top-k candidates sorted by rerank_score
    """
    if not candidates:
        return []

    if not RERANK_ENABLED:
        return candidates[:top_k]

    try:
        model = get_reranker()
    except Exception:
        logger.warning("[Reranker] Model unavailable, returning unranked")
        return candidates[:top_k]

    pairs = [
        (query, f"{c.get('findings', '')} {c.get('conclusion', '')}")
        for c in candidates
    ]

    try:
        scores = model.predict(pairs)
        for c, s in zip(candidates, scores):
            c["rerank_score"] = float(s)

        reranked = sorted(candidates, key=lambda x: x.get("rerank_score", 0), reverse=True)
        logger.info(f"[Reranker] {len(candidates)} → top {top_k}, "
                    f"best={reranked[0].get('rerank_score', 0):.3f}")
        return reranked[:top_k]
    except Exception as e:
        logger.error(f"[Reranker] Predict failed: {e}")
        return candidates[:top_k]
