"""
core/reranker.py — Cross-Encoder Reranking cho PACS++ v2

Task 2.7: Rerank top candidates với cross-encoder.
Tăng nDCG@5 đáng kể (10-30% relative) so với bi-encoder alone.

Cải tiến: Hỗ trợ 2 chế độ:
  - LIGHTWEIGHT (default): cross-encoder/ms-marco-MiniLM-L-6-v2
    + Nhẹ (~80MB), chạy CPU < 300ms, tăng accuracy 15-20%
  - FULL: BAAI/bge-reranker-v2-m3 (multilingual, 512 max_length)
    + Nặng hơn, cần GPU để nhanh

Config:
  RERANK_ENABLED=true  → bật reranking
  RERANK_MODEL=lightweight|full → chọn model (default: lightweight)
"""

import os
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

RERANK_ENABLED = os.getenv("RERANK_ENABLED", "true").lower() == "true"
RERANK_MODEL = os.getenv("RERANK_MODEL", "lightweight").lower()

_MODEL = None


# ── Model configs ──
_MODELS = {
    "lightweight": {
        "name": "cross-encoder/ms-marco-MiniLM-L-6-v2",
        "max_length": 256,
        "desc": "MiniLM-L-6 (~80MB, CPU <300ms)",
    },
    "full": {
        "name": "BAAI/bge-reranker-v2-m3",
        "max_length": 512,
        "desc": "BGE-v2-m3 (multilingual, ~2GB, GPU recommended)",
    },
}


def get_reranker():
    """Lazy-load cross-encoder model (singleton)."""
    global _MODEL
    if _MODEL is None:
        model_config = _MODELS.get(RERANK_MODEL, _MODELS["lightweight"])
        model_name = model_config["name"]
        max_len = model_config["max_length"]
        logger.info("[Reranker] Loading %s (%s)...", model_name, model_config["desc"])
        try:
            from sentence_transformers import CrossEncoder
            _MODEL = CrossEncoder(model_name, max_length=max_len)
            logger.info("[Reranker] Loaded OK: %s", model_name)
        except Exception as e:
            logger.error(f"[Reranker] Failed to load {model_name}: {e}")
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

    # Guard: lightweight reranker (ms-marco-MiniLM-L-6-v2) is English-only.
    # A/B ablation on live Vietnamese PACS reports proved it degrades Hit@5 by -11.8%
    # and MRR by -0.081 vs fine-tuned multilingual-e5-large + BM25 RRF.
    if RERANK_MODEL == "lightweight":
        import re as _re
        if _re.search(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", query.lower()):
            return candidates[:top_k]

    if os.getenv("AI_GRPC_TARGET", "").strip():
        try:
            import sys, time
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            if repo_root not in sys.path:
                sys.path.insert(0, repo_root)
            from shared import ai_grpc_client

            t0 = time.time()
            indexed = [
                (str(i), f"{c.get('findings', '')} {c.get('conclusion', '')}")
                for i, c in enumerate(candidates)
            ]
            ranked = ai_grpc_client.rerank(query, indexed, top_k=top_k)
            elapsed_ms = (time.time() - t0) * 1000
            out = []
            for idx_str, score in ranked:
                item = candidates[int(idx_str)]
                item["rerank_score"] = float(score)
                out.append(item)
            if out:
                logger.info("[Reranker-gRPC] %d → top %d, best=%.3f (%.0fms)",
                            len(candidates), len(out), out[0].get("rerank_score", 0), elapsed_ms)
                return out
        except Exception as e:
            logger.warning("[Reranker-gRPC] Failed (%s), returning unranked", e)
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
        import time
        t0 = time.time()
        scores = model.predict(pairs)
        elapsed_ms = (time.time() - t0) * 1000

        for c, s in zip(candidates, scores):
            c["rerank_score"] = float(s)

        reranked = sorted(candidates, key=lambda x: x.get("rerank_score", 0), reverse=True)
        logger.info("[Reranker] %d → top %d, best=%.3f (%.0fms, %s)",
                    len(candidates), top_k, reranked[0].get("rerank_score", 0),
                    elapsed_ms, RERANK_MODEL)
        return reranked[:top_k]
    except Exception as e:
        logger.error(f"[Reranker] Predict failed: {e}")
        return candidates[:top_k]
