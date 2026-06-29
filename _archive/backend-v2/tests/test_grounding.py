"""Unit tests for core/grounding.py (Task 2.3 — W2-02)."""

import pytest

from core.grounding import (
    check_grounding_keyword,
    apply_grounding_guard,
)


CONTEXT = (
    "Findings: Nốt mờ thùy trên phổi phải kích thước 8mm. "
    "Kết luận: Hình ảnh tổn thương phổi dạng nốt."
)

RETRIEVED = [
    {
        "report_id": 77,
        "findings": "Nốt mờ thùy trên phổi phải",
        "conclusion": "tổn thương phổi dạng nốt",
    }
]


class TestKeywordGrounding:
    def test_high_overlap_grounded(self):
        answer = "Có nốt phổi thùy trên phổi phải theo báo cáo [BC #77]."
        r = check_grounding_keyword(answer, CONTEXT, min_overlap=0.3)
        assert r["is_grounded"] is True
        assert r["grounding_score"] >= 0.3

    def test_low_overlap_not_grounded(self):
        answer = "Bệnh nhân nên uống kháng sinh và nghỉ ngơi tại nhà."
        r = check_grounding_keyword(answer, CONTEXT, min_overlap=0.3)
        assert r["is_grounded"] is False

    def test_empty_answer(self):
        r = check_grounding_keyword("", CONTEXT)
        assert r["grounding_score"] == 0.0
        assert r["is_grounded"] is False


class TestApplyGroundingGuard:
    def test_good_answer_passes(self):
        answer = "Tìm thấy nốt phổi thùy trên phổi phải [BC #77]."
        r = apply_grounding_guard(answer, RETRIEVED, CONTEXT)
        assert "nốt" in r["answer"].lower() or "phổi" in r["answer"].lower()
        assert r.get("warning") is None or "đối chiếu" in (r.get("warning") or "")

    def test_hallucinated_answer_rejected(self):
        answer = "Khuyên phẫu thuật ngay và kê đơn kháng sinh mạnh."
        r = apply_grounding_guard(answer, RETRIEVED, CONTEXT)
        assert "Không tìm thấy thông tin" in r["answer"] or r.get("warning")
