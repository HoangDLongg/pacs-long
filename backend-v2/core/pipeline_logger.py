"""
core/pipeline_logger.py — Pipeline Activity Logger cho PACS RAG

Ghi log mọi hoạt động: ingest, OCR, embed, report_ingest.
Dùng để hiển thị trong Admin dashboard.

Usage:
    from core.pipeline_logger import log_pipeline
    log_pipeline("ingest", "report.pdf", "pdf", "success", user_id=1,
                 details={"chunks": 5, "ocr_used": True, "chars": 3000})
"""

import logging
import json
import time
from typing import Optional, Dict
from contextlib import contextmanager

from database.connection import get_connection, release_connection

logger = logging.getLogger(__name__)


def log_pipeline(
    action: str,
    filename: str = None,
    file_type: str = None,
    status: str = "success",
    user_id: int = None,
    details: Dict = None,
    error_message: str = None,
    duration_ms: int = None,
) -> None:
    """Ghi một pipeline log entry."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO rag_pipeline_logs
            (action, filename, file_type, status, user_id, details, error_message, duration_ms)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            action, filename, file_type, status, user_id,
            json.dumps(details) if details else None,
            error_message, duration_ms,
        ))
        conn.commit()
        cursor.close()
        release_connection(conn)
    except Exception as e:
        logger.debug("Pipeline log failed: %s", e)


@contextmanager
def track_pipeline(action: str, filename: str = None, file_type: str = None,
                   user_id: int = None):
    """Context manager tự động track thời gian và log success/fail.

    Usage:
        with track_pipeline("ingest", "report.pdf", "pdf", user_id=1) as ctx:
            # ... do work ...
            ctx["details"] = {"chunks": 5, "ocr_used": True}
    """
    ctx = {"details": {}, "error": None}
    start = time.time()
    try:
        yield ctx
        duration = int((time.time() - start) * 1000)
        log_pipeline(
            action=action, filename=filename, file_type=file_type,
            status="success", user_id=user_id,
            details=ctx.get("details"), duration_ms=duration,
        )
    except Exception as e:
        duration = int((time.time() - start) * 1000)
        log_pipeline(
            action=action, filename=filename, file_type=file_type,
            status="failed", user_id=user_id,
            details=ctx.get("details"),
            error_message=str(e), duration_ms=duration,
        )
        raise


def get_pipeline_logs(limit: int = 50, action: str = None) -> list:
    """Lấy pipeline logs cho admin dashboard."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        if action:
            cursor.execute("""
                SELECT id, action, filename, file_type, status, user_id,
                       details, error_message, duration_ms, created_at
                FROM rag_pipeline_logs
                WHERE action = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (action, limit))
        else:
            cursor.execute("""
                SELECT id, action, filename, file_type, status, user_id,
                       details, error_message, duration_ms, created_at
                FROM rag_pipeline_logs
                ORDER BY created_at DESC
                LIMIT %s
            """, (limit,))

        rows = cursor.fetchall()
        cursor.close()
        release_connection(conn)

        logs = []
        for row in rows:
            logs.append({
                "id": row[0],
                "action": row[1],
                "filename": row[2],
                "file_type": row[3],
                "status": row[4],
                "user_id": row[5],
                "details": row[6] if isinstance(row[6], dict) else (json.loads(row[6]) if row[6] else {}),
                "error_message": row[7],
                "duration_ms": row[8],
                "created_at": row[9].isoformat() if row[9] else None,
            })
        return logs

    except Exception as e:
        logger.error("Failed to get pipeline logs: %s", e)
        return []


def get_pipeline_stats() -> dict:
    """Thống kê pipeline activity."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Stats theo action
        cursor.execute("""
            SELECT action, status, COUNT(*) AS count
            FROM rag_pipeline_logs
            WHERE created_at >= NOW() - INTERVAL '7 days'
            GROUP BY action, status
            ORDER BY action, status
        """)
        by_action = {}
        for row in cursor.fetchall():
            action = row[0]
            if action not in by_action:
                by_action[action] = {}
            by_action[action][row[1]] = row[2]

        # OCR stats
        cursor.execute("""
            SELECT
                COUNT(*) FILTER (WHERE action = 'ocr' AND status = 'success') AS ocr_success,
                COUNT(*) FILTER (WHERE action = 'ocr' AND status = 'failed') AS ocr_failed,
                COUNT(*) FILTER (WHERE action = 'ingest') AS total_ingest,
                COUNT(*) FILTER (WHERE action = 'report_ingest') AS total_report_ingest,
                AVG(duration_ms)::int AS avg_duration_ms
            FROM rag_pipeline_logs
            WHERE created_at >= NOW() - INTERVAL '7 days'
        """)
        row = cursor.fetchone()
        ocr_stats = {
            "ocr_success": row[0] or 0,
            "ocr_failed": row[1] or 0,
            "total_ingest": row[2] or 0,
            "total_report_ingest": row[3] or 0,
            "avg_duration_ms": row[4] or 0,
        }

        # Recent errors
        cursor.execute("""
            SELECT id, action, filename, error_message, created_at
            FROM rag_pipeline_logs
            WHERE status = 'failed'
            ORDER BY created_at DESC
            LIMIT 5
        """)
        errors = []
        for row in cursor.fetchall():
            errors.append({
                "id": row[0],
                "action": row[1],
                "filename": row[2],
                "error_message": row[3],
                "created_at": row[4].isoformat() if row[4] else None,
            })

        # Aggregate totals + RAG Harness telemetry (last 7 days)
        total_cnt = 0
        success_cnt = 0
        error_cnt = 0
        for statuses in by_action.values():
            for st, cnt in statuses.items():
                total_cnt += cnt
                if st == "success":
                    success_cnt += cnt
                else:
                    error_cnt += cnt

        cursor.execute("""
            SELECT
                COUNT(*) AS rag_turns,
                AVG(duration_ms)::int AS avg_total_ms,
                AVG((details->'timings_ms'->>'retrieval_ms')::numeric)::int AS avg_retrieval_ms,
                AVG((details->'timings_ms'->>'llm_ttft_ms')::numeric)::int AS avg_ttft_ms,
                COUNT(*) FILTER (WHERE (details->>'refused')::boolean IS TRUE) AS refused_count
            FROM rag_pipeline_logs
            WHERE action IN ('rag_chat', 'rag_ask')
              AND created_at >= NOW() - INTERVAL '7 days'
        """)
        hrow = cursor.fetchone()
        harness_stats = {
            "rag_turns": hrow[0] or 0,
            "avg_total_ms": hrow[1] or 0,
            "avg_retrieval_ms": hrow[2] or 0,
            "avg_ttft_ms": hrow[3] or 0,
            "refused_count": hrow[4] or 0,
        }

        cursor.close()
        release_connection(conn)

        return {
            "total": total_cnt,
            "success": success_cnt,
            "error": error_cnt,
            "by_action": by_action,
            "ocr_stats": ocr_stats,
            "harness_stats": harness_stats,
            "recent_errors": errors,
        }

    except Exception as e:
        logger.error("Failed to get pipeline stats: %s", e)
        return {"by_action": {}, "ocr_stats": {}, "recent_errors": []}
