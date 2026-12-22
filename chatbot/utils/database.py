import os
import logging
import threading
import time
from psycopg2.pool import ThreadedConnectionPool, PoolError
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger(__name__)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "pacs_db")
DB_USER = os.getenv("DB_USER", "pacs_user")
DB_PASS = os.getenv("DB_PASS", "pacs_pass")
POSTGRES_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

_db_pool = None
_pool_lock = threading.Lock()
_borrowed = {}  # id(conn) -> (conn, borrowed_at)
POOL_MAX = int(os.getenv("DB_POOL_MAX", "15"))
LEAK_TIMEOUT_S = 120


def _reclaim_leaked():
    """Tra lai pool cac connection bi giu qua lau (do code path loi khong goi release_db)."""
    now = time.time()
    for key, (conn, ts) in list(_borrowed.items()):
        if now - ts > LEAK_TIMEOUT_S:
            _borrowed.pop(key, None)
            try:
                _db_pool.putconn(conn, close=True)
                log.warning("[DB] Reclaimed leaked connection (held %.0fs)", now - ts)
            except Exception:
                pass


def get_db():
    global _db_pool
    if _db_pool is None:
        with _pool_lock:
            if _db_pool is None:
                try:
                    _db_pool = ThreadedConnectionPool(1, POOL_MAX, POSTGRES_URL)
                    log.info(f"[DB] Connection pool created (min=1, max={POOL_MAX})")
                except Exception as e:
                    log.error(f"DB pool creation failed: {e}")
                    raise
    for _ in range(3):
        try:
            conn = _db_pool.getconn()
        except PoolError:
            with _pool_lock:
                _reclaim_leaked()
            conn = _db_pool.getconn()
        if conn.closed:
            try:
                _db_pool.putconn(conn, close=True)
            except Exception:
                pass
            continue
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
            _borrowed[id(conn)] = (conn, time.time())
            return conn
        except Exception:
            try:
                _db_pool.putconn(conn, close=True)
            except Exception:
                pass
    raise RuntimeError("Unable to acquire healthy PostgreSQL connection")


def release_db(conn):
    global _db_pool
    if _db_pool and conn:
        _borrowed.pop(id(conn), None)
        try:
            if conn.closed:
                _db_pool.putconn(conn, close=True)
            else:
                if getattr(conn, "info", None) and conn.info.transaction_status != 0:
                    conn.rollback()
                _db_pool.putconn(conn)
        except Exception:
            try:
                _db_pool.putconn(conn, close=True)
            except Exception:
                pass

def init_db():
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chatbot_conversations (
                id VARCHAR(36) PRIMARY KEY,
                title VARCHAR(500),
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chatbot_messages (
                id SERIAL PRIMARY KEY,
                conversation_id VARCHAR(36) REFERENCES chatbot_conversations(id) ON DELETE CASCADE,
                role VARCHAR(20) NOT NULL,
                content TEXT NOT NULL,
                intent VARCHAR(50),
                metadata JSONB DEFAULT '{}',
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chatbot_embeddings (
                id SERIAL PRIMARY KEY,
                content TEXT NOT NULL,
                chunk_index INTEGER DEFAULT 0,
                source VARCHAR(100),
                patient_id VARCHAR(100),
                patient_name VARCHAR(200),
                metadata JSONB DEFAULT '{}',
                embedding vector(1024),
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.commit()
        cur.close()
        release_db(conn)
        log.info("Database initialized successfully.")
    except Exception as e:
        log.error(f"DB initialization error: {e}")
