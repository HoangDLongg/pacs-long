"""
Shared database connection module
"""

import os
from psycopg2.pool import ThreadedConnectionPool
from contextlib import contextmanager

# PostgreSQL connection pool
_pool = None


def get_pool():
    global _pool
    if _pool is None:
        _pool = ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "pacs_db"),
            user=os.getenv("DB_USER", "pacs_user"),
            password=os.getenv("DB_PASS", "pacs_pass"),
        )
    return _pool


@contextmanager
def get_connection():
    """Get a connection from the pool"""
    pool = get_pool()
    conn = pool.getconn()
    try:
        yield conn
    finally:
        pool.putconn(conn)


@contextmanager
def get_cursor(commit=False):
    """Get a cursor from a connection"""
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            yield cur
            if commit:
                conn.commit()
        finally:
            cur.close()


def close_pool():
    """Close all connections in the pool"""
    global _pool
    if _pool is not None:
        _pool.closeall()
        _pool = None
