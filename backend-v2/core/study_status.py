"""Đồng bộ studies.status với diagnostic_reports."""


def sync_study_status(cur) -> dict:
    """PENDING = chưa có báo cáo; REPORTED/VERIFIED = đã có báo cáo."""
    cur.execute("""
        UPDATE studies SET status = 'PENDING'
        WHERE id NOT IN (
            SELECT study_id FROM diagnostic_reports WHERE study_id IS NOT NULL
        )
        AND status <> 'PENDING'
    """)
    to_pending = cur.rowcount

    cur.execute("""
        UPDATE studies SET status = 'REPORTED'
        WHERE id IN (
            SELECT study_id FROM diagnostic_reports WHERE study_id IS NOT NULL
        )
        AND status = 'PENDING'
    """)
    to_reported = cur.rowcount

    return {"to_pending": to_pending, "to_reported": to_reported}
