"""Xóa báo cáo trùng 100% (findings+conclusion) — giữ report_id nhỏ nhất / nhóm.

Chỉ DELETE diagnostic_reports. Không xóa studies/patients.
Chạy: python scripts/dedup_duplicate_reports.py [--dry-run]
"""
import argparse
import hashlib
import os
import re
import sys
import unicodedata
from collections import defaultdict

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor
from core.study_status import sync_study_status


def norm_text(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFC", s.strip().lower())
    return re.sub(r"\s+", " ", s)


def content_key(findings: str, conclusion: str) -> str:
    return hashlib.sha256(
        (norm_text(findings) + "|||" + norm_text(conclusion)).encode("utf-8")
    ).hexdigest()[:16]


def find_duplicates(cur) -> tuple[list[int], list[tuple[int, list[int]]]]:
    cur.execute("""
        SELECT id AS report_id, findings, conclusion
        FROM diagnostic_reports
        ORDER BY id
    """)
    rows = cur.fetchall()
    by_content: dict[str, list[int]] = defaultdict(list)
    for r in rows:
        by_content[content_key(r["findings"], r["conclusion"])].append(r["report_id"])

    to_delete: list[int] = []
    groups: list[tuple[int, list[int]]] = []
    for ids in by_content.values():
        if len(ids) < 2:
            continue
        ids.sort()
        keep, drop = ids[0], ids[1:]
        groups.append((keep, drop))
        to_delete.extend(drop)
    to_delete.sort()
    return to_delete, groups


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Chỉ in, không xóa")
    args = parser.parse_args()

    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("SELECT COUNT(*) AS n FROM diagnostic_reports")
    before = cur.fetchone()["n"]

    to_delete, groups = find_duplicates(cur)
    if not to_delete:
        print("No exact duplicate reports.")
        cur.close()
        release_connection(conn)
        return

    print(f"Reports now: {before}")
    print(f"Duplicate groups: {len(groups)}, to delete: {len(to_delete)}\n")
    for keep, drop in groups:
        print(f"  keep #{keep}, delete {drop}")

    if args.dry_run:
        print(f"\n[DRY-RUN] Would delete {len(to_delete)}, remain {before - len(to_delete)}")
        cur.close()
        release_connection(conn)
        return

    cur.execute(
        "DELETE FROM diagnostic_reports WHERE id = ANY(%s)",
        (to_delete,),
    )
    deleted = cur.rowcount
    sync = sync_study_status(cur)
    conn.commit()

    cur.execute("SELECT COUNT(*) AS n FROM diagnostic_reports")
    after = cur.fetchone()["n"]
    cur.close()
    release_connection(conn)

    print(f"\nDeleted {deleted} reports. Remaining: {after}")
    print(f"Status sync: {sync['to_pending']} -> PENDING, {sync['to_reported']} -> REPORTED")


if __name__ == "__main__":
    main()
