"""
api/stats.py — Dashboard Stats API cho PACS++ v2

Task 1.C: Thay NL2SQL bằng API thống kê hardcoded (an toàn).
SQL cố định, parametrized — không có LLM sinh SQL.
"""

import os
import sys
import logging
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from psycopg2.extras import RealDictCursor

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from models.user import User
from database.connection import get_connection, release_connection

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/stats", tags=["Stats"])


@router.get("/summary")
def get_summary(
    current_user: User = Depends(AuthUtils.require_roles("admin", "doctor")),
):
    """GET /api/stats/summary — Tổng quan hệ thống.

    Returns: total patients, studies, reports, pending count, modality distribution.
    """
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM patients) AS total_patients,
                (SELECT COUNT(*) FROM studies) AS total_studies,
                (SELECT COUNT(*) FROM diagnostic_reports) AS total_reports,
                (SELECT COUNT(*) FROM studies WHERE status = 'PENDING') AS pending_count
        """)
        summary = dict(cursor.fetchone())

        cursor.execute("""
            SELECT modality, COUNT(*) AS count
            FROM studies
            WHERE modality IS NOT NULL
            GROUP BY modality
            ORDER BY count DESC
        """)
        summary["modality_distribution"] = [dict(r) for r in cursor.fetchall()]

        return summary
    finally:
        cursor.close()
        release_connection(conn)


@router.get("/by-date")
def get_stats_by_date(
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(AuthUtils.require_roles("admin", "doctor")),
):
    """GET /api/stats/by-date?days=30 — Số ca theo ngày."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT study_date, COUNT(*) AS count
            FROM studies
            WHERE study_date >= CURRENT_DATE - %s * INTERVAL '1 day'
            GROUP BY study_date
            ORDER BY study_date
        """, (days,))
        return {"days": days, "data": [dict(r) for r in cursor.fetchall()]}
    finally:
        cursor.close()
        release_connection(conn)


@router.get("/by-modality")
def get_stats_by_modality(
    modality: str = Query(default=None, description="Filter modality (CT, MR, ...)"),
    status: str = Query(default=None, description="Filter status (PENDING, REPORTED, VERIFIED)"),
    date_from: date = Query(default=None, description="YYYY-MM-DD"),
    date_to: date = Query(default=None, description="YYYY-MM-DD"),
    current_user: User = Depends(AuthUtils.require_roles("admin", "doctor")),
):
    """GET /api/stats/by-modality — Thống kê theo modality (có filter)."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        conditions = []
        params = []

        if modality:
            conditions.append("s.modality = %s")
            params.append(modality.upper())
        if status:
            conditions.append("s.status = %s")
            params.append(status.upper())
        if date_from:
            conditions.append("s.study_date >= %s")
            params.append(date_from)
        if date_to:
            conditions.append("s.study_date <= %s")
            params.append(date_to)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        cursor.execute(f"""
            SELECT s.modality, s.status, COUNT(*) AS count
            FROM studies s
            {where}
            GROUP BY s.modality, s.status
            ORDER BY s.modality, s.status
        """, tuple(params))

        return {"data": [dict(r) for r in cursor.fetchall()]}
    finally:
        cursor.close()
        release_connection(conn)
