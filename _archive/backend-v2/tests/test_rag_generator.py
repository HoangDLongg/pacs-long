"""Unit tests for core/rag_generator.py (Task 2.1/2.2 — W2-03)."""

from unittest.mock import patch, MagicMock

import pytest

from core.rag_generator import (
    build_context,
    extract_citations,
    validate_citations,
    _clean_hallucinated_citations,
    summarize,
)


SAMPLE_RETRIEVED = [
    {
        "report_id": 12,
        "findings": "Nốt mờ phổi phải",
        "conclusion": "Theo dõi",
        "patient_name": "Nguyen Van A",
        "modality": "CT",
    },
    {
        "report_id": 47,
        "findings": "Phổi hai bên kém sáng",
        "conclusion": "Viêm phổi nghi ngờ",
        "patient_name": "Tran Thi B",
        "modality": "CR",
    },
]


class TestBuildContext:
    def test_includes_report_ids(self):
        ctx = build_context(SAMPLE_RETRIEVED)
        assert "#12" in ctx
        assert "#47" in ctx

    def test_respects_max_chars(self):
        big = SAMPLE_RETRIEVED * 20
        ctx = build_context(big, max_chars=500)
        assert len(ctx) <= 600


class TestCitations:
    def test_extract_single_and_multi(self):
        text = "Ca nốt phổi [BC #12] và tràn dịch [BC #47, BC #88]."
        ids = extract_citations(text)
        assert 12 in ids
        assert 47 in ids
        assert 88 in ids

    def test_validate_hallucination(self):
        cited = extract_citations("Kết quả [BC #12] và [BC #999].")
        r = validate_citations(cited, [12, 47])
        assert 12 in r["valid"]
        assert 999 in r["hallucinated"]

    def test_clean_hallucinated(self):
        text = "Thông tin [BC #999] không rõ."
        cleaned = _clean_hallucinated_citations(text, [999])
        assert "999" not in cleaned
        assert "[?]" in cleaned


class TestSummarize:
    def test_empty_retrieved(self):
        r = summarize("viêm phổi", [])
        assert r["fallback"] is True
        assert "Không tìm thấy" in r["answer"]

    @patch("core.rag_generator.requests.post")
    def test_ollama_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "response": "Có 2 ca nốt phổi liên quan [BC #12, BC #47]."
        }
        mock_post.return_value = mock_resp

        r = summarize("nốt phổi", SAMPLE_RETRIEVED)
        assert r["fallback"] is False
        assert "BC #12" in r["answer"] or "12" in str(r["citations"])

    @patch("core.rag_generator.requests.post")
    def test_ollama_fallback_on_error(self, mock_post):
        mock_post.side_effect = ConnectionError("Ollama down")

        r = summarize("u gan", SAMPLE_RETRIEVED)
        assert r["fallback"] is True
        assert "Không thể tạo tóm tắt" in r["answer"]
        assert len(r["used_report_ids"]) >= 1

    @patch("core.rag_generator.requests.post")
    def test_ollama_fallback_on_non_200(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 503
        mock_post.return_value = mock_resp

        r = summarize("u gan", SAMPLE_RETRIEVED)
        assert r["fallback"] is True
