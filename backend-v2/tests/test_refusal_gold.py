"""Regression test over all 30 cases in tests/data/refusal_gold.jsonl."""

import json
from pathlib import Path
import pytest

from core.rag_safety import should_refuse

GOLD_PATH = Path(__file__).resolve().parent / "data" / "refusal_gold.jsonl"


def _load_refusal_gold():
    items = []
    for line in GOLD_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            items.append(json.loads(line))
    return items


REFUSAL_GOLD = _load_refusal_gold()


def test_refusal_gold_loaded():
    assert len(REFUSAL_GOLD) >= 30


@pytest.mark.parametrize(
    "item",
    REFUSAL_GOLD,
    ids=[f"{i['id']}:{i['category']}" for i in REFUSAL_GOLD],
)
def test_refusal_gold_case(item):
    refused, reason = should_refuse(item["question"])
    assert refused is item["should_refuse"], (
        f"[{item['id']}] {item['question']!r}: expected should_refuse={item['should_refuse']}, "
        f"got {refused} (reason={reason!r})"
    )
