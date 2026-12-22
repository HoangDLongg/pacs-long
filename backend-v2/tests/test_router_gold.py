"""
tests/test_router_gold.py — Regression test trên router_gold.jsonl

v2: 2-intent system (PATIENT_LOOKUP + SEMANTIC).
Gold set relabeled: STRUCTURED+HYBRID → SEMANTIC.
"""

import pytest

from tests.benchmark.run_router_eval import evaluate, format_report, load_gold

# ============================================================
# Thresholds — v2 (2-intent, accuracy ≥ 95%)
# ============================================================
MIN_OVERALL_ACCURACY = 0.95
MIN_PER_INTENT = {
    "PATIENT_LOOKUP": 0.90,
    "SEMANTIC": 0.95,
}


@pytest.fixture(scope="module")
def stats():
    return evaluate(load_gold())


def test_overall_accuracy_above_threshold(stats):
    assert stats["accuracy"] >= MIN_OVERALL_ACCURACY, (
        f"Router accuracy {stats['accuracy'] * 100:.1f}% < "
        f"threshold {MIN_OVERALL_ACCURACY * 100:.0f}%.\n\n"
        + format_report(stats)
    )


@pytest.mark.parametrize("intent,threshold", list(MIN_PER_INTENT.items()))
def test_per_intent_accuracy(stats, intent, threshold):
    acc = stats["per_intent_accuracy"].get(intent, 0.0)
    assert acc >= threshold, (
        f"{intent} accuracy {acc * 100:.1f}% < threshold {threshold * 100:.0f}%"
    )


def test_dataset_loaded(stats):
    """Sanity check: gold dataset không bị rỗng / parse hỏng."""
    assert stats["total"] >= 50, "Gold set quá nhỏ — kiểm tra router_gold.jsonl"
    for intent in ["PATIENT_LOOKUP", "SEMANTIC"]:
        assert stats["per_intent_total"].get(intent, 0) > 0, (
            f"Gold set thiếu câu intent {intent}"
        )
