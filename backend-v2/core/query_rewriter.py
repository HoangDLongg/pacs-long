"""
core/query_rewriter.py — Query Rewriting cho PACS++ v2

Task 2.8: LLM-based query rewriting (multi-query expansion).
Task 2.9: Medical synonym dictionary VN (integrated).

"k phổi" → ["k phổi", "ung thư phổi", "carcinoma phổi"]
"""

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import List

import requests

import config

logger = logging.getLogger(__name__)


# ============================================================
# Task 2.9: Medical synonym dictionary VN
# ============================================================

def _load_synonyms() -> dict:
    """Load medical synonym dictionary."""
    syn_path = Path(__file__).parent.parent / "config" / "medical_synonyms.json"
    try:
        with open(syn_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning(f"[Rewriter] medical_synonyms.json not found at {syn_path}")
        return {}


_SYNONYMS = _load_synonyms()


def expand_synonyms(query: str) -> List[str]:
    """Expand query bằng synonym dictionary (nhanh, không cần LLM).

    Args:
        query: search query

    Returns:
        List of expanded queries (bao gồm bản gốc)
    """
    q = query.lower()
    results = {query}

    for canonical, synonyms in _SYNONYMS.items():
        # canonical → synonym
        if canonical in q:
            for s in synonyms:
                results.add(q.replace(canonical, s))
        # synonym → canonical
        for s in synonyms:
            if s in q:
                results.add(q.replace(s, canonical))

    expanded = list(results)[:5]
    if len(expanded) > 1:
        logger.info(f"[Rewriter] Synonym expansion: {query} → {expanded}")
    return expanded


# ============================================================
# Task 2.8: LLM-based query rewriting
# ============================================================

REWRITE_PROMPT = """Bạn là trợ lý tìm kiếm y khoa. Viết lại câu hỏi sau thành 3 biến thể
để tìm trong báo cáo X-quang tiếng Việt. Bao gồm:
- Bản gốc
- Mở rộng viết tắt (K → ung thư, BN → bệnh nhân, ...)
- Đồng nghĩa y khoa (ung thư ↔ carcinoma ↔ ác tính)

Trả về JSON: {{"variants": ["...", "...", "..."]}}
Câu hỏi: {q}"""


@lru_cache(maxsize=256)
def rewrite_llm(query: str) -> List[str]:
    """LLM-based query rewriting (cached).

    Returns:
        List of query variants including original
    """
    try:
        resp = requests.post(
            f"{config.OLLAMA_URL}/api/generate",
            json={
                "model": config.OLLAMA_SUMMARIZE_MODEL,
                "format": "json",
                "prompt": REWRITE_PROMPT.format(q=query),
                "stream": False,
            },
            timeout=10,
        )
        if resp.status_code == 200:
            data = json.loads(resp.json().get("response", "{}"))
            variants = data.get("variants", [])
            result = [query] + [v for v in variants[:2] if v != query]
            logger.info(f"[Rewriter] LLM rewrite: {query} → {result}")
            return result
    except Exception as e:
        logger.warning(f"[Rewriter] LLM rewrite failed: {e}")

    return [query]


def rewrite(query: str, use_llm: bool = True) -> List[str]:
    """Full query rewriting: synonyms first (free), then LLM (if enabled).

    Args:
        query: original search query
        use_llm: whether to also use LLM rewriting

    Returns:
        Deduplicated list of query variants
    """
    variants = set(expand_synonyms(query))

    if use_llm:
        llm_variants = rewrite_llm(query)
        variants.update(llm_variants)

    return list(variants)[:5]
