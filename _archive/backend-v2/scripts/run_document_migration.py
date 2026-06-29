"""Run migration to create document tables for RAG."""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection

def run_migration():
    """Create rag_documents and rag_document_chunks tables."""
    migration_sql = """
    -- Bảng documents: metadata của file upload
    CREATE TABLE IF NOT EXISTS rag_documents (
        id SERIAL PRIMARY KEY,
        filename VARCHAR(255) NOT NULL,
        file_type VARCHAR(20) NOT NULL,
        user_id INTEGER REFERENCES users(id),
        session_id INTEGER REFERENCES rag_sessions(id),
        total_chunks INTEGER DEFAULT 0,
        raw_text TEXT,
        created_at TIMESTAMP DEFAULT NOW()
    );

    -- Bảng document_chunks: text chunks với embeddings
    CREATE TABLE IF NOT EXISTS rag_document_chunks (
        id SERIAL PRIMARY KEY,
        document_id INTEGER REFERENCES rag_documents(id) ON DELETE CASCADE,
        chunk_index INTEGER NOT NULL,
        chunk_text TEXT NOT NULL,
        embedding vector(1024),
        created_at TIMESTAMP DEFAULT NOW()
    );

    -- Indexes
    CREATE INDEX IF NOT EXISTS idx_doc_chunks_document_id ON rag_document_chunks(document_id);
    CREATE INDEX IF NOT EXISTS idx_doc_chunks_embedding ON rag_document_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);
    CREATE INDEX IF NOT EXISTS idx_rag_documents_user_id ON rag_documents(user_id);
    CREATE INDEX IF NOT EXISTS idx_rag_documents_session_id ON rag_documents(session_id);
    """
    
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(migration_sql)
        conn.commit()
        print("Migration completed successfully!")
        print("Created tables: rag_documents, rag_document_chunks")
    except Exception as e:
        print(f"Migration failed: {e}")
        conn.rollback()
    finally:
        release_connection(conn)

if __name__ == "__main__":
    run_migration()
