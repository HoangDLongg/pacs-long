import os
import logging
import threading
from psycopg2.pool import ThreadedConnectionPool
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

def get_db():
    global _db_pool
    if _db_pool is None:
        with _pool_lock:
            if _db_pool is None:
                try:
                    _db_pool = ThreadedConnectionPool(1, 5, POSTGRES_URL)
                    log.info("[DB] Connection pool created (min=1, max=5)")
                except Exception as e:
                    log.error(f"DB pool creation failed: {e}")
                    raise
    return _db_pool.getconn()

def release_db(conn):
    global _db_pool
    if _db_pool and conn:
        try:
            _db_pool.putconn(conn)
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
