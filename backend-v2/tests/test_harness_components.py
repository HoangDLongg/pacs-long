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


# ── 5. Pillar 2: Session Working Memory & Follow-up Resolution ───────

def test_session_memory_resolves_patient_anaphora():
    from harness.memory import SessionState, resolve_followup_query

    state = SessionState(
        session_id="sess-1",
        recent_turns=[{"question": "Nguyen Van Tuan bi benh gi?", "answer": "BN A000801 bị tổn thương phổi kẽ."}],
        active_patient_name="Nguyễn Văn Tuấn",
        active_patient_code="A000801",
    )
    resolved, used = resolve_followup_query("kết quả AI của bệnh nhân đó thế nào?", state)
    assert used is True
    assert "A000801" in resolved
    assert "Nguyễn Văn Tuấn" in resolved


def test_session_memory_resolves_topic_continuation():
    from harness.memory import SessionState, resolve_followup_query

    state = SessionState(
        session_id="sess-2",
        recent_turns=[{"question": "BENH CAM CUM DO DAU", "answer": "Bệnh cúm do vi rút Influenza..."}],
        active_topic="BENH CAM CUM",
    )
    resolved, used = resolve_followup_query("triệu chứng và phòng ngừa?", state)
    assert used is True
    assert "BENH CAM CUM" in resolved


def test_session_memory_keeps_standalone_query_unchanged():
    from harness.memory import SessionState, resolve_followup_query

    state = SessionState(
        session_id="sess-3",
        recent_turns=[{"question": "Nguyen Van Tuan bi benh gi?", "answer": "BN A000801..."}],
        active_patient_name="Nguyễn Văn Tuấn",
        active_patient_code="A000801",
    )
    resolved, used = resolve_followup_query("Hồ sơ bệnh nhân AP-95DK", state)
    assert used is False
    assert resolved == "Hồ sơ bệnh nhân AP-95DK"


# ── 6. Pillar 3: Tool Registry & MCP JSON-RPC 2.0 Server ─────────────

def test_tool_registry_exposes_six_readonly_clinical_tools():
    from harness.tools import get_tool_registry

    reg = get_tool_registry()
    names = {s.name for s in reg.list_specs()}
    assert {
        "lookup_patient",
        "query_medical_graph",
        "get_pacs_stats",
        "get_studies_list",
        "search_reports_hybrid",
        "search_medical_kb",
    }.issubset(names)
    assert all(s.read_only for s in reg.list_specs())

    bad = reg.execute("nonexistent_tool", {})
    assert bad.ok is False
    assert "Unknown tool" in (bad.error or "")


def test_mcp_server_jsonrpc_protocol():
    from harness.mcp_server import handle_mcp_request

    init = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init["result"]["serverInfo"]["name"] == "pacs-mini-harness"

    tools_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert len(tools_resp["result"]["tools"]) >= 6

    res_list = handle_mcp_request({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})
    assert any(r["uri"] == "pacs://policy/harness" for r in res_list["result"]["resources"])

    policy = handle_mcp_request({
        "jsonrpc": "2.0", "id": 4, "method": "resources/read",
        "params": {"uri": "pacs://policy/harness"},
    })
    assert "PACS++ Mini" in policy["result"]["contents"][0]["text"]

    err = handle_mcp_request({"jsonrpc": "2.0", "id": 5, "method": "unknown/method"})
    assert err["error"]["code"] == -32601


# ── 7. Pillar 5 & 6: Orchestrator Parallel Fan-Out & Verification Retry ──

def test_orchestrator_parallel_fanout_and_retry_loop():
    from harness.tools import ToolRegistry, ToolSpec, ToolResult
    from harness.orchestrator import AgenticOrchestrator

    calls = []
    reg = ToolRegistry()

    def _kb(args):
        calls.append(("search_medical_kb", args["query"]))
        # First pass returns empty to verify runtime Context Grader triggers retry #1
        if len(calls) == 1:
            return ToolResult(tool="search_medical_kb", ok=True, hit_count=0, strong_hit=False)
        return ToolResult(
            tool="search_medical_kb",
            ok=True,
            hit_count=2,
            strong_hit=True,
            context_block="Bệnh cảm cúm do vi rút Influenza gây ra.",
        )

    def _rep(args):
        calls.append(("search_reports_hybrid", args["query"]))
        return ToolResult(tool="search_reports_hybrid", ok=True, hit_count=0, strong_hit=False)

    reg.register(ToolSpec("search_medical_kb", "kb", {}, _kb))
    reg.register(ToolSpec("search_reports_hybrid", "rep", {}, _rep))

    orch = AgenticOrchestrator(registry=reg)
    res = orch.run("BENH CAM CUM DO DAU")
    assert res.route == "agent_knowledge"
    assert res.retries == 1
    assert res.context_grade == "strong"
    assert "Influenza" in res.context


def test_orchestrator_does_not_fabricate_nonexistent_patient():
    from harness.tools import ToolRegistry, ToolSpec, ToolResult
    from harness.orchestrator import AgenticOrchestrator

    reg = ToolRegistry()
    reg.register(ToolSpec(
        "lookup_patient", "lp", {},
        lambda args: ToolResult(tool="lookup_patient", ok=True, hit_count=0, strong_hit=False),
    ))
    orch = AgenticOrchestrator(registry=reg)
    res = orch.run("Hồ sơ bệnh nhân ZZZ_KHONG_TON_TAI_999")
    assert res.route == "agent_patient_lookup"
    assert res.retries == 0
    assert "Không tìm thấy bệnh nhân" in res.context

