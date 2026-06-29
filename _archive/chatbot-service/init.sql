-- PACS RAG Chatbot Database Initialization
-- Enable pgvector extension

CREATE EXTENSION IF NOT EXISTS vector;

-- Create tables for chatbot service

-- Conversations table
CREATE TABLE IF NOT EXISTS chatbot_conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(100),
    title VARCHAR(500),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Messages table
CREATE TABLE IF NOT EXISTS chatbot_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES chatbot_conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL, -- 'user' or 'assistant'
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Document embeddings table (pgvector)
CREATE TABLE IF NOT EXISTS document_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content TEXT NOT NULL,
    embedding vector(1024), -- e5-large-medical-vn dimension
    metadata JSONB DEFAULT '{}',
    source VARCHAR(100), -- 'report', 'dicom', 'pdf'
    patient_id VARCHAR(100),
    study_id VARCHAR(100),
    report_id VARCHAR(100),
    chunk_index INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON chatbot_messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON chatbot_messages(created_at);
CREATE INDEX IF NOT EXISTS idx_document_embeddings_patient_id ON document_embeddings(patient_id);
CREATE INDEX IF NOT EXISTS idx_document_embeddings_study_id ON document_embeddings(study_id);
CREATE INDEX IF NOT EXISTS idx_document_embeddings_source ON document_embeddings(source);

-- Create HNSW index for vector similarity search
CREATE INDEX IF NOT EXISTS idx_document_embeddings_embedding 
ON document_embeddings 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Create interaction logs table
CREATE TABLE IF NOT EXISTS interaction_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(100),
    conversation_id UUID,
    question TEXT,
    rewritten_query TEXT,
    answer TEXT,
    intent VARCHAR(50),
    intent_confidence FLOAT,
    num_documents INTEGER,
    used_web_fallback BOOLEAN,
    elapsed_time FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_interaction_logs_user_id ON interaction_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_interaction_logs_created_at ON interaction_logs(created_at);

-- Grant permissions (adjust as needed)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO pacs;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO pacs;
