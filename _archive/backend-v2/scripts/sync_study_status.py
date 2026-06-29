"""Đồng bộ studies.status với diagnostic_reports."""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.study_status import sync_study_status
from database.connection import get_connection, release_connection


def main():
    conn = get_connection()
    cur = conn.cursor()
    try:
        result = sync_study_status(cur)
        conn.commit()

        cur.execute("SELECT COUNT(*) FROM studies")
        total_studies = cur.fetchone()[0]
        cur.execute("""
            SELECT COUNT(*) FROM studies s
            WHERE EXISTS (SELECT 1 FROM diagnostic_reports r WHERE r.study_id = s.id)
        """)
        with_report = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM studies WHERE status = 'PENDING'")
        pending = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM studies WHERE status = 'REPORTED'")
        reported = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM studies WHERE status = 'VERIFIED'")
        verified = cur.fetchone()[0]

        print(f"sync: {result['to_pending']} -> PENDING, {result['to_reported']} -> REPORTED")
        print(f"studies={total_studies} | co bao cao={with_report} | PENDING={pending} REPORTED={reported} VERIFIED={verified}")
    finally:
        cur.close()
        release_connection(conn)


if __name__ == "__main__":
    main()
