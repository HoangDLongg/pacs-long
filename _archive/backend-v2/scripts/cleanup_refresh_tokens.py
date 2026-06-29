"""scripts/cleanup_refresh_tokens.py — Xóa refresh tokens hết hạn hoặc revoked.
Task W3-06: Chạy daily 03:00 (cron)

Usage: python scripts/cleanup_refresh_tokens.py
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2

DB_CONN = "host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass"


def main():
    conn = psycopg2.connect(DB_CONN)
    cur = conn.cursor()

    cur.execute("""
        DELETE FROM refresh_tokens
        WHERE expires_at < NOW() OR revoked = true
    """)
    deleted = cur.rowcount
    conn.commit()

    print(f"[Cleanup] Deleted {deleted} expired/revoked refresh tokens.")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
