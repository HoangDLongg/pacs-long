"""Unit tests for core/query_parser.py (Task 2.6 — W2-01)."""

import pytest
from datetime import date, timedelta

from core.query_parser import parse_filters


class TestModality:
    @pytest.mark.parametrize("query,expected", [
        ("ca CT phổi", "CT"),
        ("chụp mr não", "MR"),
        ("siêu âm bụng", "US"),
        ("x-quang ngực", "DX"),
    ])
    def test_modality_detected(self, query, expected):
        f = parse_filters(query)
        assert f.modality == expected

    def test_no_false_modality_on_plain_query(self):
        f = parse_filters("tổn thương phổi dạng nốt")
        assert f.modality is None


class TestAnatomy:
    def test_anatomy_phoi(self):
        f = parse_filters("ca CT phổi tuần này")
        assert f.anatomy == "phổi"

    def test_anatomy_gan(self):
        f = parse_filters("u gan")
        assert f.anatomy == "gan"


class TestDate:
    def test_hom_nay(self):
        f = parse_filters("ca chụp hôm nay")
        today = date.today()
        assert f.date_from == today
        assert f.date_to == today

    def test_tuan_nay(self):
        f = parse_filters("ca tuần này")
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        assert f.date_from == monday
        assert f.date_to == today

    def test_thang_number(self):
        f = parse_filters("ca tháng 3")
        assert f.date_from is not None
        assert f.date_from.month == 3


class TestStatus:
    @pytest.mark.parametrize("query,status", [
        ("danh sách ca PENDING", "PENDING"),
        ("ca chưa đọc", "PENDING"),
        ("đã có báo cáo", "REPORTED"),
        ("đã xác nhận", "VERIFIED"),
    ])
    def test_status(self, query, status):
        f = parse_filters(query)
        assert f.status == status


class TestRemainingText:
    def test_strips_ct_and_time(self):
        f = parse_filters("ca CT phổi tuần này")
        assert "ct" not in f.remaining_text.lower() or f.remaining_text == ""
        # anatomy may remain in remaining_text
        assert f.modality == "CT"

    def test_plain_query_unchanged_meaning(self):
        f = parse_filters("viêm phổi")
        assert "viêm" in f.remaining_text or f.remaining_text.strip() != ""
