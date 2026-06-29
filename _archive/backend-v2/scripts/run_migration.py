"""
scripts/run_migration.py — Chạy migration SQL trực tiếp

Chạy: python scripts/run_migration.py migrations/add_pipeline_logs.sql
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_connection, release_connection


def run_migration(sql_path: str):
    if not os.path.exists(sql_path):
        print(f"[ERROR] File không tồn tại: {sql_path}")
        return

    with open(sql_path, "r", encoding="utf-8") as f:
        sql = f.read()

    # Bỏ comment lines
    lines = [l for l in sql.split("\n") if not l.strip().startswith("--")]
    clean_sql = "\n".join(lines).strip()

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(clean_sql)
        conn.commit()
        print(f"[OK] Migration done: {sql_path}")
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] {e}")
    finally:
        cur.close()
        release_connection(conn)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/run_migration.py <sql_file>")
        sys.exit(1)
    run_migration(sys.argv[1])
