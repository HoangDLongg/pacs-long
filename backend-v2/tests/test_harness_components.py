"""Harness component tests: synonym expansion, CircuitBreaker, chatbot query/validator."""

import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
CHATBOT_ROOT = REPO_ROOT / "chatbot"
if str(CHATBOT_ROOT) not in sys.path:
    sys.path.insert(0, str(CHATBOT_ROOT))

from core.query_rewriter import rewrite
from shared.harness import CircuitBreaker, HarnessTrace
from graph.query_processor import process_query
from graph.answer_validator import validate_answer


# ── 1. Medical Synonym Rewriter ──────────────────────────────────────

@pytest.mark.parametrize("query,expected_sub", [
    ("tích tụ dịch khoang màng phổi", "tràn dịch màng phổi"),
    ("sỏi đường tiết niệu", "sỏi thận"),
    ("tổn thương nhu mô phổi", "phổi"),
    ("bệnh cảm cúm", "cúm"),
])
def test_synonym_rewrite_expands_clinical_terms(query, expected_sub):
    variants = rewrite(query, use_llm=False)
    assert variants[0] == query
    assert len(variants) >= 2, f"Expected synonym expansion for {query!r}, got {variants}"
    joined = " | ".join(variants[1:]).lower()
    assert expected_sub in joined, f"Expected {expected_sub!r} in {variants}"


# ── 2. Circuit Breaker State Machine ─────────────────────────────────

def test_circuit_breaker_trips_and_recovers():
    now = [100.0]
    cb = CircuitBreaker(failure_threshold=3, cooldown_seconds=60.0, clock=lambda: now[0])

    assert cb.is_open("model-a") is False
    assert cb.record_failure("model-a", "503") is False
    assert cb.record_failure("model-a", "503") is False
    assert cb.record_failure("model-a", "429") is True  # 3rd failure trips OPEN

    assert cb.is_open("model-a") is True
    snap = cb.snapshot()
    assert snap["model-a"]["state"] == "open"
    assert snap["model-a"]["total_skipped"] == 1

    # Advance past cooldown -> HALF_OPEN allows 1 probe
    now[0] += 61.0
    assert cb.is_open("model-a") is False

    # Probe succeeds -> CLOSED
    cb.record_success("model-a")
    snap = cb.snapshot()
    assert snap["model-a"]["state"] == "closed"
    assert snap["model-a"]["consecutive_failures"] == 0


def test_harness_trace_records_stages():
    tr = HarnessTrace(action="rag_chat", query="viem phoi")
    tr.set_stage_ms("router_ms", 4)
    tr.set_stage_ms("retrieval_ms", 35)
    tr.meta["route"] = "HYBRID"
    details = tr.to_details()
    assert details["trace_id"].startswith("tr_")
    assert details["timings_ms"]["router_ms"] == 4
    assert details["timings_ms"]["retrieval_ms"] == 35
    assert details["route"] == "HYBRID"


# ── 3. Chatbot Query Processor (unaccented homograph guards) ─────────

def test_unaccented_cam_cum_no_false_head_body_part():
    pq = process_query("BENH CAM CUM DO DAU")
    assert "HEAD" not in pq.body_parts


def test_unaccented_tim_and_gan_no_false_body_parts():
    pq = process_query("tim ca chup gan day")
    assert "CHEST" not in pq.body_parts
    assert "ABDOMEN" not in pq.body_parts


def test_unaccented_pneumonia_extracts_disease():
    pq = process_query("nhung benh nhan bi viem phoi")
    assert "Viêm phổi" in pq.diseases


# ── 4. Chatbot Answer Validator (Hallucination Catch) ────────────────

def test_answer_validator_catches_hallucinated_patient():
    ctx = "Bệnh nhân Nguyễn Văn Tuấn (A000801): Tổn thương phổi kẽ."
    ans = "Bệnh nhân Trần Minh Hoàng bị viêm phổi nặng."
    res = validate_answer("Ai bị bệnh?", ans, ctx)
    assert res.score < 1.0
    assert any("Trần Minh Hoàng" in issue for issue in res.issues)


def test_answer_validator_accepts_grounded_answer():
    ctx = "Bệnh nhân Nguyễn Văn Tuấn (A000801): Tổn thương phổi kẽ, quai động mạch chủ vồng."
    ans = "Bệnh nhân Nguyễn Văn Tuấn (A000801) có tổn thương phổi kẽ và quai động mạch chủ vồng."
    res = validate_answer("Nguyễn Văn Tuấn bị gì?", ans, ctx)
    assert res.is_valid is True
    assert res.score == 1.0
