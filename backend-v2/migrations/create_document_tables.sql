-- Tạo bảng cho uploaded documents và chunks
-- Chạy script này để thêm document storage cho RAG

-- Bảng documents: metadata của file upload
CREATE TABLE IF NOT EXISTS rag_documents (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(20) NOT NULL,  -- 'pdf', 'dicom', 'txt', 'docx'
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
    embedding vector(1024),  -- e5-large-medical-vn dimension
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_doc_chunks_document_id ON rag_document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_doc_chunks_embedding ON rag_document_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);
CREATE INDEX IF NOT EXISTS idx_rag_documents_user_id ON rag_documents(user_id);
CREATE INDEX IF NOT EXISTS idx_rag_documents_session_id ON rag_documents(session_id);
