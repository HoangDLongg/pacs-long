"""
core/database.py — DatabaseManager context manager cho PACS++ v2

Thay thế pattern get_connection/try/finally/release_connection rải rác.
Sử dụng:
    from core.database import db_cursor
    with db_cursor() as cur:
        cur.execute("SELECT ...")
        rows = cur.fetchall()
"""

import logging
from contextlib import contextmanager
from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)


@contextmanager
def db_cursor(commit: bool = True, dict_cursor: bool = True):
    """Context manager cho database cursor.

    Args:
        commit: tự động commit nếu True (default)
        dict_cursor: sử dụng RealDictCursor nếu True (default)

    Usage:
        with db_cursor() as cur:
            cur.execute("INSERT INTO ... RETURNING id")
            result = cur.fetchone()
        # auto commit + auto release

        with db_cursor(commit=False) as cur:
            cur.execute("SELECT ...")
            rows = cur.fetchall()
        # no commit, auto release
    """
    from database.connection import get_connection, release_connection

    conn = get_connection()
    try:
        cursor_factory = RealDictCursor if dict_cursor else None
        cursor = conn.cursor(cursor_factory=cursor_factory)
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


@contextmanager
def db_transaction(dict_cursor: bool = True):
    """Alias cho db_cursor(commit=True) — rõ ràng hơn khi cần transaction."""
    with db_cursor(commit=True, dict_cursor=dict_cursor) as cur:
        yield cur
