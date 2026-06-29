"""Integration tests for POST /api/ask (Task W2-05).

8 tests with mocked dependencies (no DB, no Ollama needed).
Note: ask.py imports modules INSIDE the function body (lazy imports),
so we must patch at the source module level.
"""

import pytest
from unittest.mock import patch, MagicMock
from starlette.testclient import TestClient


# ── Fixtures ──────────────────────────────────────────────────

MOCK_RAG_RESULTS = [
    {
        "report_id": 1, "study_id": 10, "patient_name": "Nguyen Van A",
        "modality": "CR", "findings": "Nốt mờ phổi phải 8mm",
        "conclusion": "Tổn thương phổi dạng nốt",
        "score": 0.92, "dense_score": 0.90, "sparse_score": 0.85,
        "method": "hybrid",
    }
]

MOCK_SUMMARIZE_OK = {
    "answer": "Tìm thấy nốt phổi 8mm [BC #1].",
    "used_report_ids": [1], "citations": {"1": "Nốt mờ"}, "model": "gemma4:e4b",
    "fallback": False,
}

MOCK_SUMMARIZE_FALLBACK = {
    "answer": "Không thể tạo tóm tắt.",
    "used_report_ids": [], "citations": {}, "model": None, "fallback": True,
}

MOCK_GROUNDING_OK = {
    "answer": "Nốt phổi 8mm [BC #1].",
    "grounding": {"is_grounded": True, "grounding_score": 0.8}, "warning": None,
}

MOCK_GROUNDING_FAIL = {
    "answer": "⚠️ Không tìm thấy thông tin.",
    "grounding": {"is_grounded": False, "grounding_score": 0.1},
    "warning": "Cần đối chiếu thêm.",
}


def _mock_user(role="doctor"):
    u = MagicMock()
    u.id = 1; u.role = role; u.username = "dr.test"
    return u


def _call_ask(question, patches=None):
    """Helper: call ask_endpoint directly with mocked user + patches applied."""
    from api.ask import ask_endpoint
    body = MagicMock()
    body.question = MagicMock(return_value=question)
    # Make body.question behave as str property
    type(body).question = property(lambda self: question)

    # Use starlette Request mock
    from starlette.requests import Request
    from starlette.datastructures import Headers
    scope = {"type": "http", "method": "POST", "path": "/api/ask",
             "headers": [], "query_string": b""}
    request = Request(scope)

    return ask_endpoint(request=request, body=body, current_user=_mock_user())


# ── Tests ─────────────────────────────────────────────────────

class TestAskSemantic:
    @patch("core.grounding.apply_grounding_guard", return_value=MOCK_GROUNDING_OK)
    @patch("core.rag_generator.summarize", return_value=MOCK_SUMMARIZE_OK)
    @patch("core.rag_engine.hybrid_search", return_value=MOCK_RAG_RESULTS)
    @patch("core.rag_safety.should_refuse", return_value=(False, None))
    @patch("core.query_router.classify", return_value=("SEMANTIC", 0.5, {}))
    def test_semantic_returns_rag_results(self, *mocks):
        result = _call_ask("tổn thương phổi dạng nốt")
        assert result["intent"] == "SEMANTIC"
        assert len(result["rag_results"]) >= 1
        assert result["source"] == "hybrid_search"


class TestAskPatientLookup:
    @patch("core.rag_engine.patient_search", return_value=[{"report_id": 2, "patient_name": "Tran Thi Mai"}])
    @patch("core.rag_safety.should_refuse", return_value=(False, None))
    @patch("core.query_router.classify", return_value=("PATIENT_LOOKUP", 0.9, {}))
    def test_patient_lookup_returns_results(self, *mocks):
        result = _call_ask("Tran Thi Mai")
        assert result["intent"] == "PATIENT_LOOKUP"
        assert len(result["rag_results"]) >= 1


class TestAskRefusal:
    @patch("core.rag_safety.get_refusal_result", return_value={
        "intent": "REFUSED", "refused": True,
        "answer": "Tôi chỉ hỗ trợ chẩn đoán.", "rag_results": [],
    })
    @patch("core.rag_safety.should_refuse", return_value=(True, "off_topic"))
    @patch("core.query_router.classify", return_value=("SEMANTIC", 0.5, {}))
    def test_refusal_returns_refused(self, *mocks):
        result = _call_ask("thời tiết hôm nay")
        assert result["refused"] is True
        assert result["rag_results"] == []


class TestAskGroundingWarning:
    @patch("core.grounding.apply_grounding_guard", return_value=MOCK_GROUNDING_FAIL)
    @patch("core.rag_generator.summarize", return_value=MOCK_SUMMARIZE_OK)
    @patch("core.rag_engine.hybrid_search", return_value=MOCK_RAG_RESULTS)
    @patch("core.rag_safety.should_refuse", return_value=(False, None))
    @patch("core.query_router.classify", return_value=("SEMANTIC", 0.5, {}))
    def test_grounding_fail_has_warning(self, *mocks):
        result = _call_ask("u gan di căn")
        assert result.get("warning") is not None


class TestAskEmptyQuestion:
    @patch("core.rag_safety.should_refuse", return_value=(False, None))
    @patch("core.query_router.classify", return_value=("SEMANTIC", 0.5, {}))
    def test_empty_returns_hint(self, *mocks):
        result = _call_ask("   ")
        assert "Vui lòng" in result.get("answer", "")


class TestAskOllamaFallback:
    @patch("core.rag_generator.summarize", return_value=MOCK_SUMMARIZE_FALLBACK)
    @patch("core.rag_engine.hybrid_search", return_value=MOCK_RAG_RESULTS)
    @patch("core.rag_safety.should_refuse", return_value=(False, None))
    @patch("core.query_router.classify", return_value=("SEMANTIC", 0.5, {}))
    def test_ollama_fallback_keeps_rag_results(self, *mocks):
        result = _call_ask("tổn thương phổi")
        assert result["fallback"] is True
        assert len(result["rag_results"]) >= 1


class TestAskPatientLookupEmpty:
    @patch("core.rag_engine.patient_search", return_value=[])
    @patch("core.rag_safety.should_refuse", return_value=(False, None))
    @patch("core.query_router.classify", return_value=("PATIENT_LOOKUP", 0.8, {}))
    def test_no_patient_found(self, *mocks):
        result = _call_ask("Xyz Abc Def")
        assert result["intent"] == "PATIENT_LOOKUP"
        assert "Không tìm thấy" in result["answer"]


class TestAskSemanticNoResults:
    @patch("core.rag_generator.summarize", return_value=MOCK_SUMMARIZE_FALLBACK)
    @patch("core.rag_engine.hybrid_search", return_value=[])
    @patch("core.rag_safety.should_refuse", return_value=(False, None))
    @patch("core.query_router.classify", return_value=("SEMANTIC", 0.5, {}))
    def test_semantic_no_results(self, *mocks):
        result = _call_ask("extremely rare disease xyz123")
        assert result["intent"] == "SEMANTIC"
        assert result["rag_results"] == []
