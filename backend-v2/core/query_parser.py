"""
core/query_parser.py — Metadata Filter Parser cho PACS++ v2

Task 2.6: Parse modality/date/status/anatomy từ query trước khi search.
VD: "ca CT phổi tuần này" → modality=CT, anatomy=phổi, date=this_week
"""

import re
import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class QueryFilters:
    modality: Optional[str] = None
    anatomy: Optional[str] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    status: Optional[str] = None
    remaining_text: str = ""  # phần sau khi strip filter


def parse_filters(query: str) -> QueryFilters:
    """Parse metadata filters từ query tự nhiên."""
    q = query.lower().strip()
    filters = QueryFilters()

    # Modality
    modality_map = {
        "ct": "CT", "chụp ct": "CT",
        "mr": "MR", "mri": "MR", "chụp mr": "MR",
        "us": "US", "siêu âm": "US",
        "dx": "DX", "x-quang": "DX", "xquang": "DX",
        "mg": "MG", "mammography": "MG",
        "cr": "CR",
    }
    for term, mod in modality_map.items():
        if re.search(rf'\b{re.escape(term)}\b', q):
            filters.modality = mod
            q = re.sub(rf'\b{re.escape(term)}\b', '', q)
            break

    # Time
    today = date.today()
    time_patterns = [
        (r'hôm nay|today', today, today),
        (r'hôm qua|yesterday', today - timedelta(days=1), today - timedelta(days=1)),
        (r'tuần này|this week', today - timedelta(days=today.weekday()), today),
        (r'tuần trước|last week', today - timedelta(days=today.weekday() + 7),
         today - timedelta(days=today.weekday() + 1)),
        (r'tháng này|this month', today.replace(day=1), today),
        (r'7 ngày qua|7 ngày gần đây', today - timedelta(days=7), today),
        (r'30 ngày qua', today - timedelta(days=30), today),
    ]
    for pattern, d_from, d_to in time_patterns:
        if re.search(pattern, q):
            filters.date_from = d_from
            filters.date_to = d_to
            q = re.sub(pattern, '', q)
            break

    # Date format: ngày 1/5, tháng 1
    date_match = re.search(r'ngày\s+(\d{1,2})/(\d{1,2})', q)
    if date_match and not filters.date_from:
        day, month = int(date_match.group(1)), int(date_match.group(2))
        try:
            filters.date_from = filters.date_to = date(today.year, month, day)
            q = re.sub(r'ngày\s+\d{1,2}/\d{1,2}', '', q)
        except ValueError:
            pass

    month_match = re.search(r'tháng\s+(\d{1,2})', q)
    if month_match and not filters.date_from:
        month = int(month_match.group(1))
        try:
            filters.date_from = date(today.year, month, 1)
            if month == 12:
                filters.date_to = date(today.year, 12, 31)
            else:
                filters.date_to = date(today.year, month + 1, 1) - timedelta(days=1)
            q = re.sub(r'tháng\s+\d{1,2}', '', q)
        except ValueError:
            pass

    # Status
    status_map = {
        "pending": "PENDING", "chưa đọc": "PENDING", "chưa có báo cáo": "PENDING",
        "reported": "REPORTED", "đã đọc": "REPORTED", "đã có báo cáo": "REPORTED",
        "verified": "VERIFIED", "đã xác nhận": "VERIFIED",
    }
    for term, status in status_map.items():
        if term in q:
            filters.status = status
            q = q.replace(term, '')
            break

    # Anatomy (light parse — dùng cho re-rank, không filter cứng)
    anatomy_terms = ["phổi", "gan", "não", "tim", "thận", "xương", "bụng",
                     "ngực", "đầu", "cổ", "cột sống", "khớp"]
    for a in anatomy_terms:
        if a in q:
            filters.anatomy = a
            break

    filters.remaining_text = re.sub(r'\s+', ' ', q).strip()
    logger.debug(f"[Parser] filters={filters}")
    return filters
