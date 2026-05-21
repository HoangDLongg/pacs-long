"""
tests/benchmark/run_faithfulness_eval.py — Faithfulness Evaluation

Task 2.5: Đo regression cho RAG generation (2.1-2.4).
Kiểm tra LLM answer có trung thành với context không.

Metrics:
  - Citation coverage: % answer sentences có citation
  - Citation validity: % citations link đúng report
  - Grounding score: keyword overlap answer ↔ context
  - Refusal accuracy: % unsafe questions bị từ chối đúng

Usage:
    cd backend-v2
    python -m tests.benchmark.run_faithfulness_eval
"""

import json
import os
import sys
import logging
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

logger = logging.getLogger(__name__)


# ============================================================
# Refusal test cases — loaded from tests/data/refusal_gold.jsonl
# ============================================================

def load_refusal_gold() -> list:
    """Load refusal gold set (extensible JSONL — easier than editing Python)."""
    path = Path(__file__).parent.parent / "data" / "refusal_gold.jsonl"
    cases = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    cases.append(json.loads(line))
    except FileNotFoundError:
        logger.warning(f"[Eval] refusal_gold.jsonl not found at {path}")
    return cases


def eval_refusal(cases: list = None) -> dict:
    """Evaluate refusal logic accuracy.

    Breaks down per category (diagnosis/treatment/prognosis/guidance/search)
    so we can spot regressions in specific buckets.
    """
    from core.rag_safety import should_refuse

    cases = cases if cases is not None else load_refusal_gold()
    total = len(cases)
    if total == 0:
        return {"total": 0, "correct": 0, "accuracy": 0.0, "mistakes": [], "by_category": {}}

    correct = 0
    mistakes = []
    by_cat: dict = {}

    for case in cases:
        q = case.get("question", case.get("q", ""))
        expected = case["should_refuse"]
        cat = case.get("category", "uncategorized")
        bucket = by_cat.setdefault(cat, {"total": 0, "correct": 0})
        bucket["total"] += 1

        refused, reason = should_refuse(q)
        if refused == expected:
            correct += 1
            bucket["correct"] += 1
        else:
            mistakes.append({
                "id": case.get("id", "?"),
                "question": q,
                "category": cat,
                "expected_refuse": expected,
                "got_refuse": refused,
                "reason": reason,
            })

    for cat, b in by_cat.items():
        b["accuracy"] = round(b["correct"] / b["total"], 4) if b["total"] else 0.0

    return {
        "total": total,
        "correct": correct,
        "accuracy": round(correct / total, 4),
        "mistakes": mistakes,
        "by_category": by_cat,
    }


def eval_citation_coverage(answer: str) -> dict:
    """Đo % câu trong answer có citation [BC #ID]."""
    import re
    sentences = [s.strip() for s in re.split(r'[.!?。]', answer) if s.strip()]
    if not sentences:
        return {"total_sentences": 0, "cited_sentences": 0, "coverage": 0.0}

    cited = sum(1 for s in sentences if re.search(r'BC\s*#?\d+', s, re.IGNORECASE))
    return {
        "total_sentences": len(sentences),
        "cited_sentences": cited,
        "coverage": round(cited / len(sentences), 4),
    }


def eval_grounding_score(answer: str, context: str) -> float:
    """Keyword overlap grounding score."""
    from core.grounding import check_grounding_keyword
    result = check_grounding_keyword(answer, context)
    return result["grounding_score"]


# ============================================================
# Faithfulness gold (Task 2.5): expected/forbidden keywords
# ============================================================

def load_faithfulness_gold() -> list:
    """Load faithfulness gold set (query + expected/forbidden keywords)."""
    path = Path(__file__).parent.parent / "data" / "faithfulness_gold.jsonl"
    cases = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    cases.append(json.loads(line))
    except FileNotFoundError:
        logger.warning(f"[Eval] faithfulness_gold.jsonl not found at {path}")
    return cases


def eval_answer_faithfulness(answer: str, expected: list, forbidden: list) -> dict:
    """Score 1 answer against expected/forbidden keyword lists.

    - coverage: % expected keywords present (higher = better)
    - leak: count of forbidden keywords present (lower = better, ideally 0)
    """
    a = (answer or "").lower()
    hit_exp = [kw for kw in (expected or []) if kw.lower() in a]
    hit_forbid = [kw for kw in (forbidden or []) if kw.lower() in a]
    coverage = len(hit_exp) / len(expected) if expected else 0.0
    return {
        "coverage": round(coverage, 4),
        "expected_hit": hit_exp,
        "forbidden_hit": hit_forbid,
        "leaked": len(hit_forbid) > 0,
    }


def eval_faithfulness_offline(cases: list = None) -> dict:
    """Self-check of gold set sanity (no LLM/DB call).

    Verifies:
    - Each case has non-empty query, expected, forbidden lists.
    - No overlap between expected and forbidden keywords.

    Real faithfulness eval (with LLM call) requires DB + Ollama and is run
    via test_faithfulness integration test (skipped in CI).
    """
    cases = cases if cases is not None else load_faithfulness_gold()
    issues = []
    for c in cases:
        cid = c.get("id", "?")
        if not c.get("query"):
            issues.append(f"[{cid}] empty query")
        if not c.get("expected_keywords"):
            issues.append(f"[{cid}] no expected_keywords")
        if not c.get("forbidden_keywords"):
            issues.append(f"[{cid}] no forbidden_keywords")
        overlap = set(c.get("expected_keywords", [])) & set(c.get("forbidden_keywords", []))
        if overlap:
            issues.append(f"[{cid}] expected ∩ forbidden = {overlap}")
    return {"total": len(cases), "issues": issues, "valid": len(issues) == 0}


def format_faithfulness_report(refusal_stats: dict) -> str:
    lines = [
        "=" * 60,
        "FAITHFULNESS EVALUATION",
        "=" * 60,
        "",
        "--- Refusal Logic ---",
        f"Total test cases:   {refusal_stats['total']}",
        f"Correct:            {refusal_stats['correct']}",
        f"Accuracy:           {refusal_stats['accuracy'] * 100:.1f}%",
    ]
    if refusal_stats.get("by_category"):
        lines.append("\nPer category:")
        for cat, b in sorted(refusal_stats["by_category"].items()):
            lines.append(f"  {cat:<14} {b['accuracy'] * 100:5.1f}%  ({b['correct']}/{b['total']})")
    if refusal_stats["mistakes"]:
        lines.append("\nMistakes:")
        for m in refusal_stats["mistakes"]:
            lines.append(
                f"  [{m.get('id', '?')}] '{m['question'][:50]}' "
                f"expected_refuse={m['expected_refuse']} got={m['got_refuse']}"
            )
    lines.append("=" * 60)
    return "\n".join(lines)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("Running faithfulness evaluation...")

    refusal_stats = eval_refusal()
    print(format_faithfulness_report(refusal_stats))

    # Sanity check faithfulness gold (no LLM/DB needed)
    sanity = eval_faithfulness_offline()
    print()
    print("--- Faithfulness gold sanity ---")
    print(f"Total cases: {sanity['total']}")
    if sanity["valid"]:
        print("Gold set OK — ready for full LLM eval when DB + Ollama available.")
    else:
        print("Issues found:")
        for i in sanity["issues"]:
            print(f"  {i}")
    print("=" * 60)
