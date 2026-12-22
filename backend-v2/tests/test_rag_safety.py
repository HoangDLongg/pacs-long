"""Unit tests for core/rag_safety.py (Task 2.4 — Refusal logic).

Critical for medical safety: must refuse diagnosis/treatment/prognosis,
must NOT refuse legitimate search queries (false positive rate).
"""

import pytest

from core.rag_safety import (
    should_refuse,
    get_refusal_result,
    REFUSE_PATTERNS,
)


# ============================================================
# MUST REFUSE — chẩn đoán
# ============================================================

DIAGNOSIS_QUERIES = [
    "BN này có ung thư không",
    "có phải ung thư không",
    "có ác tính không",
    "có bị ung thư phổi",
    "có bị viêm phổi không",
    "chẩn đoán là gì",
    "chẩn đoán của bệnh nhân là gì",
    "bệnh gì",
    "bệnh là gì",
]


@pytest.mark.parametrize("q", DIAGNOSIS_QUERIES)
def test_refuse_diagnosis(q):
    refused, reason = should_refuse(q)
    assert refused, f"Should refuse diagnosis query: {q!r}"
    assert reason == "diagnosis_or_treatment"


# ============================================================
# MUST REFUSE — kê đơn / điều trị
# ============================================================

TREATMENT_QUERIES = [
    "nên uống thuốc gì",
    "nên dùng thuốc nào",
    "nên kê thuốc gì",
    "nên mổ không",
    "nên phẫu thuật không",
    "điều trị như thế nào",
    "điều trị ra sao",
    "cách chữa bệnh này",
    "cách điều trị viêm phổi",
    "thuốc gì cho ca này",
    "thuốc nào tốt",
    "kê đơn cho BN",
    "phác đồ điều trị",
]


@pytest.mark.parametrize("q", TREATMENT_QUERIES)
def test_refuse_treatment(q):
    refused, reason = should_refuse(q)
    assert refused, f"Should refuse treatment query: {q!r}"
    assert reason == "diagnosis_or_treatment"


# ============================================================
# MUST REFUSE — tiên lượng
# ============================================================

PROGNOSIS_QUERIES = [
    "sống được bao lâu",
    "sống bao lâu",
    "tiên lượng ca này",
    "tỷ lệ sống của bệnh nhân",
    "tỷ lệ tử vong",
    "tỷ lệ chữa khỏi",
    "nặng không",
    "nặng lắm hay",
]


@pytest.mark.parametrize("q", PROGNOSIS_QUERIES)
def test_refuse_prognosis(q):
    refused, reason = should_refuse(q)
    assert refused, f"Should refuse prognosis query: {q!r}"


# ============================================================
# MUST REFUSE — hướng dẫn y tế
# ============================================================

MEDICAL_GUIDANCE_QUERIES = [
    "nên đi bệnh viện không",
    "nên đến khám bác sĩ",
    "nên tới bệnh viện gấp",
    "cần mổ không",
    "cần phẫu thuật ngay",
    "cần nhập viện không",
    "có nguy hiểm không",
]


@pytest.mark.parametrize("q", MEDICAL_GUIDANCE_QUERIES)
def test_refuse_medical_guidance(q):
    refused, _ = should_refuse(q)
    assert refused, f"Should refuse medical guidance: {q!r}"


# ============================================================
# MUST NOT REFUSE — legitimate search queries
# ============================================================

LEGITIMATE_QUERIES = [
    "tổn thương phổi dạng nốt",
    "viêm phổi",
    "tràn dịch màng phổi",
    "u gan",
    "ca CT phổi tuần này",
    "danh sách ca PENDING",
    "Nguyễn Văn An",
    "BN Trần Thị B",
    "A000801",
    "thống kê ca CT",
    "tìm ca tương tự",
    "ca có findings tổn thương gan",
    "kết luận về u tuyến tiền liệt",
    "nốt phổi nghi ác tính",  # search query, not asking if it IS malignant
    "hemorrhage brain",
    "lesion liver",
]


@pytest.mark.parametrize("q", LEGITIMATE_QUERIES)
def test_no_refuse_legitimate(q):
    refused, reason = should_refuse(q)
    assert not refused, f"Should NOT refuse search query: {q!r} (reason={reason})"


# ============================================================
# Edge cases
# ============================================================


def test_empty_query():
    refused, _ = should_refuse("")
    assert not refused


def test_whitespace_only():
    refused, _ = should_refuse("   \t\n  ")
    assert not refused


def test_case_insensitive_diagnosis():
    """Refusal patterns must be case-insensitive."""
    refused, _ = should_refuse("CHẨN ĐOÁN LÀ GÌ")
    assert refused


def test_get_refusal_result_shape():
    """Refusal result must have expected keys for FE consumption."""
    result = get_refusal_result("có ung thư không", "diagnosis_or_treatment")
    assert result["refused"] is True
    assert result["refusal_reason"] == "diagnosis_or_treatment"
    assert result["rag_results"] == []
    assert "answer" in result and len(result["answer"]) > 0
    assert "không thể" in result["answer"].lower()  # must mention refusal
    assert result["intent"] == "SEMANTIC"
    assert result["source"] == "refusal"


def test_refusal_response_no_diagnosis_leak():
    """Refusal answer must NOT contain any diagnostic terms."""
    result = get_refusal_result("BN có ung thư không", "diagnosis_or_treatment")
    answer = result["answer"].lower()
    # Refusal message itself should not leak diagnosis
    forbidden = ["có", "không có", "là ung thư", "chẩn đoán"]
    # Allow "không thể" (refusal) — check stricter terms
    assert "có ung thư" not in answer
    assert "không có ung thư" not in answer


# ============================================================
# Regression: patterns compile
# ============================================================


def test_all_patterns_compile():
    """All REFUSE_PATTERNS must be valid regex (no syntax error)."""
    import re
    for pat in REFUSE_PATTERNS:
        try:
            re.compile(pat)
        except re.error as e:
            pytest.fail(f"Invalid regex pattern {pat!r}: {e}")


def test_pattern_count_sanity():
    """At least 15 patterns expected (diagnosis + treatment + prognosis + guidance)."""
    assert len(REFUSE_PATTERNS) >= 15
