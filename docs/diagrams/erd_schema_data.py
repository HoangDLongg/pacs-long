"""Schema ERD — single source of truth (14 bảng, bám init_db.sql + migrations + chatbot-service)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Column:
    name: str
    dtype: str
    note: str = ""  # PK, FK, UK


@dataclass
class Table:
    name: str
    group: str  # pacs | rag | document | chatbot
    columns: list[Column]
    x: float
    y: float


@dataclass
class Relation:
    src: str
    dst: str
    label_src: str = "N"
    label_dst: str = "1"
    dashed: bool = False  # quan hệ logic (không có FK trong DB)


TABLES: dict[str, Table] = {
    "patients": Table(
        "patients", "pacs",
        [
            Column("id", "SERIAL", "PK"),
            Column("patient_id", "VARCHAR(50)", "UK"),
            Column("full_name", "VARCHAR(100)"),
            Column("birth_date", "DATE"),
            Column("gender", "CHAR(1)"),
        ],
        80, 720,
    ),
    "users": Table(
        "users", "pacs",
        [
            Column("id", "SERIAL", "PK"),
            Column("username", "VARCHAR(50)", "UK"),
            Column("password_hash", "VARCHAR(255)"),
            Column("role", "VARCHAR(20)"),
            Column("linked_patient_id", "INT", "FK"),
        ],
        80, 520,
    ),
    "studies": Table(
        "studies", "pacs",
        [
            Column("id", "SERIAL", "PK"),
            Column("study_uid", "VARCHAR(200)", "UK"),
            Column("patient_id", "INT", "FK"),
            Column("modality", "VARCHAR(10)"),
            Column("status", "VARCHAR(20)"),
            Column("technician_id", "INT", "FK"),
        ],
        380, 720,
    ),
    "diagnostic_reports": Table(
        "diagnostic_reports", "pacs",
        [
            Column("id", "SERIAL", "PK"),
            Column("study_id", "INT", "FK UK"),
            Column("doctor_id", "INT", "FK"),
            Column("findings", "TEXT"),
            Column("conclusion", "TEXT"),
            Column("embedding", "vector(1024)"),
        ],
        680, 720,
    ),
    "ai_analysis": Table(
        "ai_analysis", "pacs",
        [
            Column("id", "SERIAL", "PK"),
            Column("patient_id", "VARCHAR(100)"),
            Column("study_id", "INT", "FK*"),
            Column("findings", "JSONB"),
            Column("predictions", "JSONB"),
            Column("confidence", "FLOAT"),
        ],
        680, 520,
    ),
    "refresh_tokens": Table(
        "refresh_tokens", "pacs",
        [
            Column("id", "SERIAL", "PK"),
            Column("user_id", "INT", "FK"),
            Column("token_hash", "VARCHAR(255)", "UK"),
            Column("expires_at", "TIMESTAMPTZ"),
            Column("revoked", "BOOLEAN"),
        ],
        80, 320,
    ),
    "rag_sessions": Table(
        "rag_sessions", "rag",
        [
            Column("id", "SERIAL", "PK"),
            Column("user_id", "INT", "FK"),
            Column("title", "VARCHAR(200)"),
            Column("created_at", "TIMESTAMP"),
        ],
        80, 120,
    ),
    "rag_turns": Table(
        "rag_turns", "rag",
        [
            Column("id", "SERIAL", "PK"),
            Column("session_id", "INT", "FK"),
            Column("turn_number", "INT"),
            Column("question", "TEXT"),
            Column("answer", "TEXT"),
            Column("intent", "VARCHAR(30)"),
        ],
        380, 120,
    ),
    "rag_pipeline_logs": Table(
        "rag_pipeline_logs", "rag",
        [
            Column("id", "SERIAL", "PK"),
            Column("user_id", "INT", "FK"),
            Column("action", "VARCHAR(50)"),
            Column("status", "VARCHAR(20)"),
            Column("details", "JSONB"),
        ],
        680, 120,
    ),
    "rag_documents": Table(
        "rag_documents", "document",
        [
            Column("id", "SERIAL", "PK"),
            Column("filename", "VARCHAR(255)"),
            Column("file_type", "VARCHAR(20)"),
            Column("user_id", "INT", "FK"),
            Column("session_id", "INT", "FK"),
            Column("total_chunks", "INT"),
        ],
        980, 720,
    ),
    "rag_document_chunks": Table(
        "rag_document_chunks", "document",
        [
            Column("id", "SERIAL", "PK"),
            Column("document_id", "INT", "FK"),
            Column("chunk_index", "INT"),
            Column("chunk_text", "TEXT"),
            Column("embedding", "vector(1024)"),
        ],
        980, 520,
    ),
    "chatbot_conversations": Table(
        "chatbot_conversations", "chatbot",
        [
            Column("id", "VARCHAR(36)", "PK"),
            Column("title", "VARCHAR(500)"),
            Column("created_at", "TIMESTAMP"),
        ],
        980, 320,
    ),
    "chatbot_messages": Table(
        "chatbot_messages", "chatbot",
        [
            Column("id", "SERIAL", "PK"),
            Column("conversation_id", "VARCHAR(36)", "FK"),
            Column("role", "VARCHAR(20)"),
            Column("content", "TEXT"),
            Column("metadata", "JSONB"),
        ],
        980, 120,
    ),
    "chatbot_embeddings": Table(
        "chatbot_embeddings", "chatbot",
        [
            Column("id", "SERIAL", "PK"),
            Column("content", "TEXT"),
            Column("chunk_index", "INT"),
            Column("source", "VARCHAR(100)"),
            Column("patient_id", "VARCHAR(100)"),
            Column("metadata", "JSONB"),
        ],
        680, 320,
    ),
}

RELATIONS: list[Relation] = [
    Relation("users", "patients", "N", "1"),
    Relation("studies", "patients", "N", "1"),
    Relation("studies", "users", "N", "1"),  # technician_id
    Relation("diagnostic_reports", "studies", "1", "1"),
    Relation("diagnostic_reports", "users", "N", "1"),  # doctor_id
    Relation("ai_analysis", "studies", "N", "1", dashed=True),  # logic only
    Relation("refresh_tokens", "users", "N", "1"),
    Relation("rag_sessions", "users", "N", "1"),
    Relation("rag_turns", "rag_sessions", "N", "1"),
    Relation("rag_pipeline_logs", "users", "N", "1"),
    Relation("rag_documents", "users", "N", "1"),
    Relation("rag_documents", "rag_sessions", "N", "1"),
    Relation("rag_document_chunks", "rag_documents", "N", "1"),
    Relation("chatbot_messages", "chatbot_conversations", "N", "1"),
]

GROUPS = {
    "pacs": {"label": "PACS — Nghiệp vụ y tế", "fill": "#dae8fc", "stroke": "#6c8ebf"},
    "rag": {"label": "RAG — Phiên chat backend", "fill": "#d5e8d4", "stroke": "#82b366"},
    "document": {"label": "Tài liệu — Ingestion", "fill": "#fff2cc", "stroke": "#d6b656"},
    "chatbot": {"label": "Chatbot — Graph RAG", "fill": "#e1d5e7", "stroke": "#9673a6"},
}

TABLE_W = 220
HEADER_H = 28
ROW_H = 18
PAD = 6
