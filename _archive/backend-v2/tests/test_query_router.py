"""
tests/test_query_router.py — Test Query Router intent classification

v2: 2-intent system (PATIENT_LOOKUP + SEMANTIC).
Kiểm tra:
  - _detect_vn_name() — heuristic phát hiện tên người Việt
  - classify()         — phân loại intent end-to-end
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.query_router import _detect_vn_name, classify


# ============================================================
# Heuristic phát hiện tên người Việt
# ============================================================

class TestDetectVnName:
    """Test heuristic tên người Việt (_detect_vn_name)."""

    # ── TRUE — đúng là tên ───────────────────────────────
    @pytest.mark.parametrize("name", [
        "Nguyen Van A",
        "Tran Thi Mai Lan",
        "tìm Nguyen Van A",
        "bệnh nhân Pham Thi Lan",
        "Ho Van Tai",
        "Cao Van Phuc",
    ])
    def test_is_vn_name(self, name):
        assert _detect_vn_name(name) is True

    # ── FALSE — không phải tên ───────────────────────────
    @pytest.mark.parametrize("text", [
        "tổn thương phổi",
        "bao nhiêu ca CT",
        "viêm",
        "",
    ])
    def test_not_vn_name(self, text):
        assert _detect_vn_name(text) is False


# ============================================================
# Phân loại intent end-to-end (classify) — 2 intent
# ============================================================

class TestClassify:
    """Test classify() — 2-intent system (PL + SEMANTIC)."""

    def test_patient_lookup_full_name(self):
        intent, conf, _ = classify("Nguyen Van A")
        assert intent == "PATIENT_LOOKUP"
        assert conf > 0

    def test_patient_lookup_with_prefix(self):
        intent, _, _ = classify("tìm bệnh nhân Tran Thi Mai")
        assert intent == "PATIENT_LOOKUP"

    def test_patient_id(self):
        intent, _, _ = classify("A000801")
        assert intent == "PATIENT_LOOKUP"

    def test_semantic_medical(self):
        """Câu y khoa → SEMANTIC (không còn HYBRID)."""
        intent, _, _ = classify("tổn thương phổi dạng nốt")
        assert intent == "SEMANTIC"

    def test_semantic_counting(self):
        """Câu thống kê → SEMANTIC (không còn STRUCTURED, dùng UI filter)."""
        intent, _, _ = classify("bao nhiêu ca CT hôm nay")
        assert intent == "SEMANTIC"

    def test_semantic_listing(self):
        """Câu danh sách → SEMANTIC (không còn STRUCTURED)."""
        intent, _, _ = classify("danh sách ca chưa đọc")
        assert intent == "SEMANTIC"

    def test_returns_debug_info(self):
        _, _, debug = classify("Nguyen Van A")
        assert isinstance(debug, dict)
        assert "scores" in debug
        assert debug["method"] == "2_intent_v2"

    def test_empty_query_does_not_crash(self):
        intent, conf, _ = classify("")
        assert intent in ("PATIENT_LOOKUP", "SEMANTIC")
        assert isinstance(conf, float)

    def test_only_two_intents_exist(self):
        """Verify router chỉ trả 2 intent (không còn STRUCTURED/HYBRID)."""
        test_queries = [
            "Nguyen Van A",
            "bao nhiêu ca CT",
            "tổn thương phổi",
            "danh sách ca CT phổi tuần này",
            "hello world",
        ]
        for q in test_queries:
            intent, _, _ = classify(q)
            assert intent in ("PATIENT_LOOKUP", "SEMANTIC"), (
                f"Query '{q}' returned unexpected intent '{intent}'"
            )
