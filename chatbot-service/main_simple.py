"""
PACS Medical RAG Chatbot v4 — Hybrid RAG + Graph RAG
Uses: Vector search (pgvector) + BM25 + RRF + Knowledge Graph + Ollama LLM
"""

import os
import sys
import json
import uuid
import re
import logging
import time
from datetime import datetime
from typing import Optional, List, Dict

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
import asyncio
import httpx
import psycopg2
from psycopg2.extras import RealDictCursor

# Add backend-v2 to path for embedding model
BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "backend-v2")
sys.path.insert(0, BACKEND_ROOT)

# Add current dir for graph module
sys.path.insert(0, os.path.dirname(__file__))

# Config
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_API_KEYS = [k.strip() for k in os.getenv("GEMINI_API_KEY", "").split(",") if k.strip()]
USE_GEMINI = os.getenv("USE_GEMINI", "true").lower() == "true" and len(GEMINI_API_KEYS) > 0

import random
def get_random_gemini_key():
    return random.choice(GEMINI_API_KEYS) if GEMINI_API_KEYS else ""
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3-32b")
USE_GROQ = os.getenv("USE_GROQ", "true").lower() == "true" and GROQ_API_KEY
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "pacs_db")
DB_USER = os.getenv("DB_USER", "pacs_user")
DB_PASS = os.getenv("DB_PASS", "pacs_pass")
POSTGRES_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
log = logging.getLogger(__name__)

# ── Lazy-load embedding model ──────────────────────────────
_embedding_model = None

def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        try:
            from core.embeddings import EmbeddingModel
            _embedding_model = EmbeddingModel
            log.info("Embedding model loaded")
        except Exception as e:
            log.warning(f"Embedding model not available: {e}")
    return _embedding_model


# ── Lazy-load Knowledge Graph ──────────────────────────────
_knowledge_graph = None

def get_knowledge_graph():
    global _knowledge_graph
    if _knowledge_graph is None:
        try:
            from graph.storage import get_or_build_graph
            start = time.time()
            _knowledge_graph = get_or_build_graph()
            log.info(f"[Graph] Loaded in {time.time()-start:.2f}s: {_knowledge_graph.number_of_nodes()} nodes")
        except Exception as e:
            log.warning(f"Graph not available: {e}")
    return _knowledge_graph


# ── Database ───────────────────────────────────────────────

# H8: Thread-safe connection pool
from psycopg2.pool import ThreadedConnectionPool
import threading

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
    """Return connection to pool."""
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
            DO $$ BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'chatbot_messages' AND column_name = 'metadata'
                ) THEN
                    ALTER TABLE chatbot_messages ADD COLUMN metadata JSONB DEFAULT '{}';
                END IF;
            END $$;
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
        cur.execute("""
            DO $$ BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'chatbot_embeddings' AND column_name = 'embedding'
                ) THEN
                    ALTER TABLE chatbot_embeddings ADD COLUMN embedding vector(1024);
                END IF;
            END $$;
        """)
        cur.execute("""
            DO $$
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_chatbot_embeddings_embedding') THEN
                    IF (SELECT COUNT(*) FROM chatbot_embeddings WHERE embedding IS NOT NULL) >= 10 THEN
                        CREATE INDEX idx_chatbot_embeddings_embedding
                            ON chatbot_embeddings USING ivfflat (embedding vector_cosine_ops)
                            WITH (lists = 10);
                    END IF;
                END IF;
            END $$;
        """)
        conn.commit()
        cur.close()
        release_db(conn)
        log.info("Database OK!")
    except Exception as e:
        log.error(f"DB error: {e}")


# ── AI Analysis ────────────────────────────────────────────

_ai_model = None

def get_ai_model():
    """Get or initialize AI model (singleton)"""
    global _ai_model
    if _ai_model is not None:
        return _ai_model
    try:
        from core.ai_analysis import get_model
        _ai_model = get_model()
        if _ai_model:
            log.info("[AI] Model loaded successfully")
        return _ai_model
    except Exception as e:
        log.warning(f"[AI] Model not available: {e}")
        return None


def run_ai_analysis(study_id: int) -> Optional[Dict]:
    """Get AI analysis results for a specific study from database"""
    try:
        conn = get_db()
        if not conn:
            return None
        
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Query directly by study_id
        cur.execute("""
            SELECT id, patient_id, study_id, findings, predictions, 
                   confidence, model_version, analyzed_at
            FROM ai_analysis 
            WHERE study_id = %s
            ORDER BY analyzed_at DESC LIMIT 1
        """, (study_id,))
        
        row = cur.fetchone()
        cur.close()
        release_db(conn)
        
        if row:
            return {
                "source": "database",
                "results": [{
                    "id": row['id'],
                    "study_id": row['study_id'],
                    "findings": row['findings'] or [],
                    "predictions": row['predictions'] or {},
                    "confidence": row['confidence'] or 0,
                    "model_version": row['model_version'],
                    "analyzed_at": str(row['analyzed_at']) if row['analyzed_at'] else None
                }]
            }
        
        return None
    except Exception as e:
        log.warning(f"[AI] Analysis error: {e}")
        return None


def append_ai_analysis_context(context_parts: list, study_id: int) -> None:
    """Thêm block PHÂN TÍCH AI từ bảng ai_analysis vào context cho LLM."""
    if not study_id:
        return
    ai_result = run_ai_analysis(study_id)
    if not ai_result or not ai_result.get('results'):
        return

    ai_lines = []
    for ai_item in ai_result.get('results', [])[:3]:
        predictions = ai_item.get('predictions', {})
        if predictions:
            for disease, confidence in list(predictions.items())[:5]:
                if confidence > 0.3:
                    ai_lines.append(f"    - {disease}: {confidence:.1%}")
        findings = ai_item.get('findings', [])
        if findings:
            for finding in findings[:3]:
                if isinstance(finding, dict):
                    disease = finding.get('disease', 'N/A')
                    confidence = finding.get('confidence', 0)
                    ai_lines.append(f"    - {disease}: {confidence:.1%}")
                elif isinstance(finding, str):
                    ai_lines.append(f"    - {finding}")
    if ai_lines:
        context_parts.append("  PHÂN TÍCH AI:")
        context_parts.extend(ai_lines)


# ── Models ─────────────────────────────────────────────────

class SessionCreate(BaseModel):
    title: Optional[str] = None

class MessageRequest(BaseModel):
    message: str


# ── RAG Retrieval ──────────────────────────────────────────

def vector_search(query: str, top_k: int = 10) -> List[Dict]:
    """Semantic search via pgvector using local e5-large-instruct model."""
    model = get_embedding_model()
    if model is None:
        return []
    
    try:
        query_vec = model.encode_query(query)
        if query_vec is None:
            return []
        
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("""
            SELECT dr.id AS report_id, dr.study_id, dr.findings, dr.conclusion,
                   dr.recommendation, dr.report_date,
                   s.modality, s.study_date, s.body_part, s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   1 - (dr.embedding <=> %s::vector) AS score
            FROM diagnostic_reports dr
            JOIN studies s ON dr.study_id = s.id
            JOIN patients p ON s.patient_id = p.id
            WHERE dr.embedding IS NOT NULL
            ORDER BY dr.embedding <=> %s::vector
            LIMIT %s
        """, (str(query_vec), str(query_vec), top_k))
        
        results = []
        for row in cur.fetchall():
            d = dict(row)
            score = round(float(d.pop("score", 0)), 4)
            if score >= 0.20:  # Threshold (lowered for better recall)
                d["score"] = score
                d["method"] = "vector"
                results.append(d)
        
        cur.close()
        release_db(conn)
        log.info(f"[Vector] '{query[:30]}' → {len(results)} results, top={results[0]['score'] if results else 0}")
        return results
    except Exception as e:
        log.error(f"Vector search error: {e}")
        return []


def bm25_search(query: str, top_k: int = 10) -> List[Dict]:
    """BM25 keyword search on findings + conclusion with query expansion."""
    try:
        from graph.query_expansion import get_search_keywords
        import unicodedata
        
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get expanded keywords (original + synonyms)
        keywords = get_search_keywords(query)
        if not keywords:
            # Fallback: extract raw words
            words = re.findall(r'[A-Za-zÀ-ỹ]{2,}', query)
            keywords = words[:3]
        
        # Helper: strip Vietnamese diacritics
        def strip_diacritics(text):
            nfd = unicodedata.normalize('NFD', text)
            stripped = ''.join(c for c in nfd if unicodedata.category(c) != 'Mn')
            return stripped.replace('đ', 'd').replace('Đ', 'D')
        
        conditions = []
        params = []
        for kw in keywords[:8]:
            # For patient names: search both with and without diacritics
            # (DB stores names without diacritics)
            kw_no_diacritics = strip_diacritics(kw)
            conditions.append(
                "(dr.findings ILIKE %s OR dr.conclusion ILIKE %s OR "
                "p.full_name ILIKE %s OR p.full_name ILIKE %s)"
            )
            params.extend([f'%{kw}%', f'%{kw}%', f'%{kw}%', f'%{kw_no_diacritics}%'])
        
        where = " OR ".join(conditions) if conditions else "TRUE"
        
        cur.execute(f"""
            SELECT dr.id AS report_id, dr.study_id, dr.findings, dr.conclusion,
                   dr.recommendation, dr.report_date,
                   s.modality, s.study_date, s.body_part, s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   1.0 AS score, 'report' AS section
            FROM diagnostic_reports dr
            JOIN studies s ON dr.study_id = s.id
            JOIN patients p ON s.patient_id = p.id
            WHERE {where}
            ORDER BY s.study_date DESC
            LIMIT %s
        """, (*params, top_k))
        
        results = [dict(r) for r in cur.fetchall()]
        for r in results:
            r["method"] = "bm25"
        
        cur.close()
        release_db(conn)
        log.info(f"[BM25] '{query[:30]}' → {len(results)} results")
        return results
    except Exception as e:
        log.error(f"BM25 error: {e}")
        return []


def hybrid_search(query: str, top_k: int = 10) -> List[Dict]:
    """Hybrid: Vector + BM25 + RRF fusion. Skip vector for name-like queries."""
    # Skip vector search for patient name queries (BM25 is faster and sufficient)
    is_name_query = bool(re.search(r'[A-Z][a-z]+\s+[A-Z][a-z]+', query)) and \
                    not any(w in query.lower() for w in ['ung thư', 'viêm', 'gãy', 'sỏi', 'u ', 'khối'])

    if is_name_query:
        vector_results = []
        bm25_results = bm25_search(query, top_k=top_k * 3)
        log.info(f"[Hybrid] Name query detected, skipping vector search")
    else:
        vector_results = vector_search(query, top_k=top_k*3)
        bm25_results = bm25_search(query, top_k=top_k*3)
    
    # Boost results from relevant sections
    q_lower = query.lower()
    section_boost = {}
    if any(w in q_lower for w in ['kết luận', 'conclusion', 'chẩn đoán']):
        section_boost['conclusion'] = 1.3
    elif any(w in q_lower for w in ['findings', 'mô tả', 'phát hiện']):
        section_boost['findings'] = 1.3
    elif any(w in q_lower for w in ['khuyến nghị', 'recommendation']):
        section_boost['recommendation'] = 1.3
    
    for r in vector_results:
        section = r.get('section', 'general')
        if section in section_boost:
            r['score'] = round(r['score'] * section_boost[section], 4)
    
    # RRF fusion
    rrf_scores = {}
    doc_map = {}
    k = 60
    
    for rank, doc in enumerate(vector_results):
        did = doc["report_id"]
        rrf_scores[did] = rrf_scores.get(did, 0) + 0.6 / (k + rank + 1)
        doc_map[did] = doc
    
    for rank, doc in enumerate(bm25_results):
        did = doc["report_id"]
        rrf_scores[did] = rrf_scores.get(did, 0) + 0.4 / (k + rank + 1)
        if did not in doc_map:
            doc_map[did] = doc
    
    ranked = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    
    results = []
    for did, rrf_score in ranked:
        doc = doc_map[did].copy()
        doc["score"] = round(rrf_score, 4)
        doc["method"] = "hybrid"
        results.append(doc)
    
    log.info(f"[Hybrid] '{query[:30]}' → {len(results)} results (vector={len(vector_results)}, bm25={len(bm25_results)})")
    return results


def vector_search_uploaded_docs(query: str, top_k: int = 8) -> List[Dict]:
    """Semantic search on uploaded PDF chunks via pgvector."""
    try:
        from core.embeddings import EmbeddingModel
        query_vec = EmbeddingModel.encode_query(query)
        if query_vec is None:
            return []

        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT content, metadata, chunk_index,
                   1 - (embedding <=> %s::vector) AS score
            FROM chatbot_embeddings
            WHERE source IN ('upload', 'report') AND embedding IS NOT NULL
            ORDER BY embedding <=> %s::vector
            LIMIT %s
        """, (str(query_vec), str(query_vec), top_k))

        results = []
        for row in cur.fetchall():
            d = dict(row)
            score = round(float(d.pop("score", 0)), 4)
            if score >= 0.20:
                d["score"] = score
                d["method"] = "vector"
                results.append(d)

        cur.close()
        release_db(conn)
        log.info(f"[VectorPDF] '{query[:30]}' → {len(results)} results")
        return results
    except Exception as e:
        log.error(f"Vector PDF search error: {e}")
        return []


def _keyword_search_uploaded_docs_legacy(query: str, limit: int = 5) -> List[Dict]:
    """ILIKE fallback for legacy chunks without embedding vector."""
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        words = re.findall(r'[A-Za-zÀ-ỹ]{3,}', query)
        skip = {'tìm', 'bệnh', 'nhân', 'báo', 'cáo', 'thông', 'tin', 'của',
                'cho', 'xem', 'kiếm', 'có', 'bị', 'ca', 'chụp', 'và', 'hay',
                'hoặc', 'kết', 'luận', 'findings', 'là', 'gì', 'như', 'thế', 'nào'}
        keywords = [w for w in words if w.lower() not in skip]
        if not keywords:
            keywords = words[:3]

        results = []
        for kw in keywords[:5]:
            cur.execute("""
                SELECT content, metadata
                FROM chatbot_embeddings
                WHERE embedding IS NULL
                  AND (content ILIKE %s
                   OR metadata->>'patient_name' ILIKE %s
                   OR metadata->>'patient_id' ILIKE %s)
                ORDER BY
                    CASE WHEN metadata->>'patient_name' ILIKE %s THEN 0 ELSE 1 END,
                    id DESC
                LIMIT %s
            """, (f'%{kw}%', f'%{kw}%', f'%{kw}%', f'%{kw}%', limit))
            for r in cur.fetchall():
                r = dict(r)
                r["method"] = "keyword"
                if not any(c['content'][:100] == r['content'][:100] for c in results):
                    results.append(r)

        cur.close()
        release_db(conn)
        final = results[:limit]
        if final:
            log.info(f"[PDFLegacy] '{query[:30]}' → {len(final)} keyword results")
        return final
    except Exception as e:
        log.error(f"Legacy PDF keyword error: {e}")
        return []


def search_uploaded_docs(query: str, limit: int = 8) -> List[Dict]:
    """Search uploaded PDF chunks: vector first, legacy keyword if no vectors."""
    results = vector_search_uploaded_docs(query, top_k=limit)
    if not results:
        results = _keyword_search_uploaded_docs_legacy(query, limit=limit)
    return results[:limit]


def _append_pdf_chunks(context_parts: list, pdf_results: List[Dict], title: str = None) -> None:
    """Append deduplicated PDF chunk context lines."""
    if not pdf_results:
        return
    if title:
        context_parts.append(title)
    seen = set()
    for doc in pdf_results:
        key = doc.get('content', '')[:100]
        if not key or key in seen:
            continue
        seen.add(key)
        meta = doc.get('metadata', {})
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except Exception:
                meta = {}
        section = meta.get('section', '') if isinstance(meta, dict) else ''
        pn = meta.get('patient_name', '') if isinstance(meta, dict) else ''
        pid = meta.get('patient_id', '') if isinstance(meta, dict) else ''
        header = f"[{section.upper()}]" if section else "[PDF]"
        if pn:
            header += f" BN:{pn}"
        if pid:
            header += f" (ID:{pid})"
        score_note = f" (score={doc['score']})" if doc.get('score') else ""
        context_parts.append(f"{header}{score_note} {doc['content'][:500]}")


def search_patients(query: str) -> List[Dict]:
    """Search patients by name/ID and return their studies."""
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Extract potential patient names
        words = re.findall(r'[A-Za-zÀ-ỹ]{2,}', query)
        skip = {'tìm', 'bệnh', 'nhân', 'báo', 'cáo', 'thông', 'tin', 'của',
                'cho', 'xem', 'kiếm', 'có', 'bị', 'ca', 'chụp', 'và', 'hay', 'hoặc',
                'tiến', 'trình', 'lịch', 'sử', 'nguy', 'cơ', 'tương', 'tự', 'so', 'sánh',
                'giải', 'thích', 'kết', 'luận', 'bất', 'thường', 'chưa', 'đọc'}
        name_parts = [w for w in words if w.lower() not in skip]
        
        if not name_parts:
            return []
        
        patients = []
        
        # Strategy 1: Try full name match (all parts combined)
        full_name_query = ' '.join(name_parts)
        cur.execute("""
            SELECT DISTINCT p.id, p.patient_id, p.full_name, p.birth_date, p.gender, p.phone
            FROM patients p
            WHERE p.full_name ILIKE %s OR p.patient_id ILIKE %s
            LIMIT 5
        """, (f'%{full_name_query}%', f'%{full_name_query}%'))
        patients = [dict(r) for r in cur.fetchall()]
        
        # Strategy 2: If no full match, try AND logic (all words must appear)
        if not patients and len(name_parts) > 1:
            conditions = []
            params = []
            for kw in name_parts[:5]:
                conditions.append("p.full_name ILIKE %s")
                params.append(f'%{kw}%')
            where = " AND ".join(conditions)
            cur.execute(f"""
                SELECT DISTINCT p.id, p.patient_id, p.full_name, p.birth_date, p.gender, p.phone
                FROM patients p
                WHERE {where}
                LIMIT 5
            """, params)
            patients = [dict(r) for r in cur.fetchall()]
        
        # Strategy 3: Fallback to OR logic
        if not patients:
            conditions = []
            params = []
            for kw in name_parts[:5]:
                conditions.append("(p.full_name ILIKE %s OR p.patient_id ILIKE %s)")
                params.extend([f'%{kw}%', f'%{kw}%'])
            where = " OR ".join(conditions)
            cur.execute(f"""
                SELECT DISTINCT p.id, p.patient_id, p.full_name, p.birth_date, p.gender, p.phone
                FROM patients p
                WHERE {where}
                LIMIT 5
            """, params)
            patients = [dict(r) for r in cur.fetchall()]
        
        # Fetch studies for each patient
        for patient in patients:
            cur.execute("""
                SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                       s.description, s.status,
                       dr.id AS report_id, dr.findings, dr.conclusion, dr.recommendation
                FROM studies s
                LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
                WHERE s.patient_id = %s
                ORDER BY s.study_date DESC
                LIMIT 20
            """, (patient['id'],))
            patient['studies'] = [dict(r) for r in cur.fetchall()]
        
        cur.close()
        release_db(conn)
        log.info(f"[PatientSearch] '{query[:30]}' → {len(patients)} patients")
        return patients
    except Exception as e:
        log.error(f"Patient search error: {e}")
        return []


def get_stats(query: str = '') -> Dict:
    stats = {}
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT COUNT(*) as c FROM patients")
        stats['patients'] = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM studies")
        stats['studies'] = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM diagnostic_reports")
        stats['reports'] = cur.fetchone()['c']
        cur.execute("SELECT modality, COUNT(*) as c FROM studies GROUP BY modality ORDER BY c DESC")
        stats['by_modality'] = {r['modality']: r['c'] for r in cur.fetchall() if r['modality']}
        
        # Extract month/year from query
        q_lower = query.lower()
        month_match = re.search(r'tháng\s*(\d{1,2})', q_lower)
        year_match = re.search(r'(\d{4})', query)
        
        if month_match:
            month = int(month_match.group(1))
            year = int(year_match.group(1)) if year_match else None
            if year:
                cur.execute("""
                    SELECT COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s AND EXTRACT(YEAR FROM study_date) = %s
                """, (month, year))
            else:
                cur.execute("""
                    SELECT COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s
                """, (month,))
            stats['filtered_count'] = cur.fetchone()['c']
            stats['filter'] = f"tháng {month}" + (f"/{year}" if year else "")
            
            # Breakdown by modality for that month
            if year:
                cur.execute("""
                    SELECT modality, COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s AND EXTRACT(YEAR FROM study_date) = %s
                    GROUP BY modality ORDER BY c DESC
                """, (month, year))
            else:
                cur.execute("""
                    SELECT modality, COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s
                    GROUP BY modality ORDER BY c DESC
                """, (month,))
            stats['filtered_by_modality'] = {r['modality']: r['c'] for r in cur.fetchall() if r['modality']}
        
        # Check for modality filter
        modality_match = re.search(r'\b(CT|MRI|X-?quang|CR|DR|US|siêu\s*âm|nhũ\s*ảnh)', q_lower, re.IGNORECASE)
        if modality_match and not month_match:
            mod = modality_match.group(1).upper()
            if mod in ['SIÊU ÂM', 'SIÊU']: mod = 'US'
            if mod in ['NHŨ ẢNH']: mod = 'MG'
            cur.execute("SELECT COUNT(*) as c FROM studies WHERE UPPER(modality) = %s", (mod,))
            stats['filtered_count'] = cur.fetchone()['c']
            stats['filter'] = mod
        
        cur.execute("""
            SELECT TO_CHAR(study_date, 'YYYY-MM') as month, COUNT(*) as c
            FROM studies WHERE study_date IS NOT NULL
            GROUP BY TO_CHAR(study_date, 'YYYY-MM') ORDER BY month DESC LIMIT 6
        """)
        stats['by_month'] = {r['month']: r['c'] for r in cur.fetchall()}
        cur.close()
        release_db(conn)
    except Exception as e:
        log.error(f"Stats error: {e}")
    return stats


def get_recent_studies(limit: int = 10) -> List[Dict]:
    """Get recent studies by study_date."""
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                   s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   dr.id AS report_id, dr.conclusion
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE s.study_date IS NOT NULL
            ORDER BY s.study_date DESC
            LIMIT %s
        """, (limit,))
        results = [dict(r) for r in cur.fetchall()]
        cur.close()
        release_db(conn)
        log.info(f"[Recent] → {len(results)} studies")
        return results
    except Exception as e:
        log.error(f"Recent studies error: {e}")
        return []


def get_unread_studies(limit: int = 20) -> List[Dict]:
    """Get studies without a report (unread)."""
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                   s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   dr.id AS report_id, dr.conclusion
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE dr.id IS NULL OR s.status != 'REPORTED'
            ORDER BY s.study_date DESC NULLS LAST
            LIMIT %s
        """, (limit,))
        results = [dict(r) for r in cur.fetchall()]
        cur.close()
        pass
        log.info(f"[Unread] → {len(results)} studies")
        return results
    except Exception as e:
        log.error(f"Unread studies error: {e}")
        return []


def get_studies_by_month(month: int, year: int = None, modality: str = None) -> List[Dict]:
    """Get studies filtered by month (and optionally year/modality)."""
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        conditions = ["EXTRACT(MONTH FROM s.study_date) = %s"]
        params = [month]
        
        if year:
            conditions.append("EXTRACT(YEAR FROM s.study_date) = %s")
            params.append(year)
        
        if modality:
            conditions.append("UPPER(s.modality) = %s")
            params.append(modality.upper())
        
        where = " AND ".join(conditions)
        
        cur.execute(f"""
            SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                   s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   dr.id AS report_id, dr.conclusion
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE {where} AND s.study_date IS NOT NULL
            ORDER BY s.study_date DESC
            LIMIT 50
        """, params)
        
        results = [dict(r) for r in cur.fetchall()]
        cur.close()
        release_db(conn)
        log.info(f"[MonthSearch] tháng {month}/{year or '?'} {modality or ''} → {len(results)} studies")
        return results
    except Exception as e:
        log.error(f"Month search error: {e}")
        return []


# ── Build Context ──────────────────────────────────────────

def build_context(question: str) -> tuple:
    """
    Build context using process_query → route to appropriate handler.
    
    Routing (by intent):
    1. unread     → get_unread_studies
    2. statistics → global_query / get_studies_by_month
    3. recent     → get_recent_studies
    4. search     → local entities + hybrid search
    5. default    → hybrid search
    """
    from graph.query_processor import process_query, has_entities
    from graph.queries import local_query, global_query, _studies_to_worklist
    
    G = get_knowledge_graph()
    pq = process_query(question)
    context_parts = []
    studies = []
    patients_data = []
    
    log.info(f"[Query] intent={pq.intent}, diseases={pq.diseases}, names={pq.patient_names}, "
             f"body_parts={pq.body_parts}, modality={pq.modalities}, month={pq.month}")

    def log_route(route_name, sources):
        log.info(f"[Route] → {route_name} | Sources: {', '.join(sources)}")
    
    # ── Route by intent ──
    
    # 1. UNREAD: ca chưa đọc/chưa có báo cáo
    if pq.intent == 'unread':
        log_route("UNREAD", ["SQL(studies WHERE no report)"])
        unread = get_unread_studies(limit=20)
        if unread:
            context_parts.append(f"CA CHƯA ĐỌC ({len(unread)} ca):")
            for r in unread[:15]:
                line = f"- [{r.get('study_date', '')}] {r['patient_name']} ({r['patient_code']}) - {r['modality']} - {r.get('body_part', '')} - Status: {r.get('status', 'N/A')}"
                context_parts.append(line)
            for r in unread[:4]:
                studies.append({
                    'study_id': r.get('study_id'), 'report_id': r.get('report_id'),
                    'patient_name': r.get('patient_name', ''), 'patient_code': r.get('patient_code', ''),
                    'study_date': str(r.get('study_date', '')), 'modality': r.get('modality', ''),
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'N/A'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            return "\n".join(context_parts), [], studies
        else:
            return "Tất cả ca đã được đọc.", [], []

    # 2. STATISTICS + MONTH: thống kê theo tháng
    if pq.intent == 'statistics' and pq.month:
        log_route("STATS+MONTH", ["SQL(studies.study_date)"])
        month_studies = get_studies_by_month(pq.month, pq.year,
                                              pq.modalities[0] if pq.modalities else None)
        filter_desc = f"tháng {pq.month}" + (f"/{pq.year}" if pq.year else "")
        if pq.modalities:
            filter_desc += f" ({pq.modalities[0]})"

        if month_studies:
            for r in month_studies:
                studies.append({
                    'study_id': r['study_id'], 'report_id': r.get('report_id'),
                    'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                    'study_date': str(r['study_date']), 'modality': r['modality'],
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            mod_count = {}
            for r in month_studies:
                mod = r.get('modality', '?')
                mod_count[mod] = mod_count.get(mod, 0) + 1
            context_parts.append(f"THỐNG KÊ {filter_desc.upper()}: {len(month_studies)} ca")
            context_parts.append("Theo modality: " + ", ".join(f"{k}={v}" for k, v in mod_count.items()))
            context_parts.append(f"\nTop {min(10, len(month_studies))} ca:")
            for r in month_studies[:10]:
                line = f"- [{r['study_date']}] {r['patient_name']} - {r['modality']} - {r.get('body_part', '')}"
                if r.get('conclusion'):
                    line += f" → {r['conclusion'][:100]}"
                context_parts.append(line)
            return "\n".join(context_parts), [], studies[:4]
        else:
            return f"(Không có ca chụp trong {filter_desc})", [], []

    # 3. MONTH (no statistics): danh sách ca theo tháng
    if pq.month:
        log_route("MONTH", ["SQL(studies.study_date)"])
        month_studies = get_studies_by_month(pq.month, pq.year,
                                              pq.modalities[0] if pq.modalities else None)
        filter_desc = f"tháng {pq.month}" + (f"/{pq.year}" if pq.year else "")
        if month_studies:
            context_parts.append(f"CA CHỤP {filter_desc.upper()} ({len(month_studies)} ca):")
            for r in month_studies[:15]:
                line = f"- [{r['study_date']}] {r['patient_name']} ({r['patient_code']}) - {r['modality']} - {r.get('body_part', '')}"
                if r.get('conclusion'):
                    line += f" → {r['conclusion'][:100]}"
                context_parts.append(line)
            for r in month_studies[:4]:
                studies.append({
                    'study_id': r['study_id'], 'report_id': r.get('report_id'),
                    'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                    'study_date': str(r['study_date']), 'modality': r['modality'],
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            return "\n".join(context_parts), [], studies
        else:
            return f"(Không có ca chụp trong {filter_desc})", [], []

    # 4. STATISTICS (no month): global stats
    if pq.intent == 'statistics':
        log_route("GLOBAL", ["SQL(stats)", "Graph(disease_statistics)"])
        result = global_query(G, question, db_stats_fn=get_stats)
        return result['context'], [], []

    # 5. RECENT: ca gần đây
    if pq.intent == 'recent':
        log_route("RECENT", ["SQL(studies.study_date DESC)"])
        limit = pq.limit or 10
        recent = get_recent_studies(limit)
        if recent:
            context_parts.append(f"{len(recent)} CA CHỤP GẦN NHẤT:")
            for r in recent:
                line = f"- [{r['study_date']}] {r['patient_name']} ({r['patient_code']}) - {r['modality']} - {r.get('body_part', '')}"
                if r.get('conclusion'):
                    line += f"\n  Kết luận: {r['conclusion'][:150]}"
                context_parts.append(line)
                studies.append({
                    'study_id': r['study_id'], 'report_id': r.get('report_id'),
                    'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                    'study_date': str(r['study_date']), 'modality': r['modality'],
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            return "\n".join(context_parts), [], studies[:4]

    # 6. COMPARE: so sánh 2 bệnh nhân
    if pq.intent == 'compare' and len(pq.patient_names) >= 2:
        log_route("COMPARE", ["SQL(patients)"])
        for name in pq.patient_names[:2]:
            db_patients = search_patients(name)
            if db_patients:
                p = db_patients[0]
                context_parts.append(f"=== {p['full_name']} (ID: {p['patient_id']}, {p.get('gender', '')}) ===")
                for s in p.get('studies', [])[:5]:
                    line = f"  [{s.get('study_date', '')}] {s.get('modality', '')} - {s.get('body_part', '')}"
                    if s.get('conclusion'):
                        line += f"\n    Kết luận: {s['conclusion'][:200]}"
                    context_parts.append(line)
                    append_ai_analysis_context(context_parts, s.get('study_id'))
                    studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
                patients_data.extend(db_patients)
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # 7. TIMELINE: lịch sử bệnh nhân
    if pq.intent == 'timeline' and pq.patient_names:
        log_route("TIMELINE", ["SQL(patients)"])
        for name in pq.patient_names:
            db_patients = search_patients(name)
            if db_patients:
                p = db_patients[0]
                patients_data.extend(db_patients)
                context_parts.append(f"LỊCH SỬ KHÁM: {p['full_name']} (ID: {p['patient_id']})")
                for i, s in enumerate(p.get('studies', [])[:10], 1):
                    line = f"  {i}. [{s.get('study_date', '')}] {s.get('modality', '')} - {s.get('body_part', '')}"
                    if s.get('conclusion'):
                        line += f"\n     Kết luận: {s['conclusion'][:200]}"
                    context_parts.append(line)
                    append_ai_analysis_context(context_parts, s.get('study_id'))
                    studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # 8. SIMILAR: tìm ca tương tự
    if pq.intent == 'similar' and (pq.diseases or pq.patient_names):
        log_route("SIMILAR", ["Graph", "SQL"])
        if pq.diseases:
            result = local_query(G, None, question, search_fn=None)
            if result.get('context'):
                context_parts.append(result['context'])
                studies.extend(result.get('studies', []))
        if pq.patient_names:
            for name in pq.patient_names:
                db_patients = search_patients(name)
                if db_patients:
                    patients_data.extend(db_patients)
                    for p in db_patients:
                        context_parts.append(f"BN: {p['full_name']} ({p['patient_id']})")
                        for s in p.get('studies', [])[:3]:
                            if s.get('conclusion'):
                                context_parts.append(f"  - [{s.get('study_date', '')}] {s['conclusion'][:150]}")
                            append_ai_analysis_context(context_parts, s.get('study_id'))
                            studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # 9. EXPLAIN: giải thích kết luận
    if pq.intent == 'explain' and pq.patient_names:
        explain_sources = ["Vector(PDF)", "SQL"]
        for name in pq.patient_names:
            uploaded = search_uploaded_docs(name, limit=5)
            _append_pdf_chunks(context_parts, uploaded, f"BÁO CÁO CỦA {name}:")
            db_patients = search_patients(name)
            if db_patients:
                patients_data.extend(db_patients)
                for p in db_patients:
                    for s in p.get('studies', [])[:5]:
                        if s.get('conclusion'):
                            context_parts.append(f"Kết luận [{s.get('study_date', '')}]: {s['conclusion'][:300]}")
                        append_ai_analysis_context(context_parts, s.get('study_id'))
                        studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
        if context_parts:
            context_parts.append("\nHãy giải thích kết luận trên bằng ngôn ngữ dễ hiểu cho bệnh nhân.")
            log_route("HYBRID", explain_sources)
            return "\n".join(context_parts), patients_data, studies

    # 10. SEARCH with entities: patient name, disease, body part
    if has_entities(pq):
        sources = []
        pdf_results = []

        if pq.patient_names:
            for name in pq.patient_names:
                uploaded = search_uploaded_docs(name, limit=8)
                if uploaded:
                    pdf_results.extend(uploaded)
            if pdf_results:
                sources.append("Vector(PDF)")

        if pq.patient_names:
            for name in pq.patient_names:
                db_patients = search_patients(name)
                if db_patients:
                    patients_data.extend(db_patients)
                    for p in db_patients:
                        context_parts.append(f"BN: {p['full_name']} (ID: {p['patient_id']}, {p.get('gender', '')})")
                        for s in p.get('studies', [])[:5]:
                            line = f"  - [{s.get('study_date', '')}] {s.get('modality', '')}"
                            if s.get('conclusion'):
                                line += f" → {s['conclusion'][:150]}"
                            context_parts.append(line)
                            append_ai_analysis_context(context_parts, s.get('study_id'))
                            studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
                    sources.append("SQL(patients)")

        # Graph RAG for diseases/body_parts
        if pq.diseases or pq.body_parts:
            from graph.entities import QueryEntities
            entities = QueryEntities(diseases=pq.diseases, body_parts=pq.body_parts,
                                      patient_names=pq.patient_names, modalities=pq.modalities,
                                      month=pq.month, year=pq.year)
            result = local_query(G, entities, question, search_fn=None)
            if result.get('context') and result['context'] != "Không tìm thấy thông tin phù hợp trong hệ thống.":
                context_parts.append(result['context'])
                studies.extend(result.get('studies', []))
            sources.append("Graph")

        # SQL body_part + abnormal
        if pq.body_parts:
            body_part = pq.body_parts[0]
            try:
                conn = get_db()
                cur = conn.cursor(cursor_factory=RealDictCursor)
                if pq.is_abnormal:
                    cur.execute("""
                        SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                               p.full_name AS patient_name, p.patient_id AS patient_code,
                               dr.id AS report_id, dr.conclusion, dr.findings
                        FROM studies s
                        JOIN patients p ON s.patient_id = p.id
                        LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
                        WHERE s.body_part ILIKE %s
                          AND (dr.conclusion ILIKE '%%bất thường%%' OR dr.conclusion ILIKE '%%abnormal%%'
                               OR dr.findings ILIKE '%%bất thường%%' OR dr.conclusion ILIKE '%%mờ%%'
                               OR dr.conclusion ILIKE '%%không bình thường%%')
                        ORDER BY s.study_date DESC LIMIT 10
                    """, (f'%{body_part}%',))
                else:
                    cur.execute("""
                        SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                               p.full_name AS patient_name, p.patient_id AS patient_code,
                               dr.id AS report_id, dr.conclusion
                        FROM studies s
                        JOIN patients p ON s.patient_id = p.id
                        LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
                        WHERE s.body_part ILIKE %s
                        ORDER BY s.study_date DESC LIMIT 10
                    """, (f'%{body_part}%',))
                sql_results = [dict(r) for r in cur.fetchall()]
                cur.close()
                release_db(conn)
                if sql_results:
                    sources.append("SQL(body_part)")
                    context_parts.append(f"\nCA CHỤP {body_part.upper()} ({len(sql_results)} ca):")
                    for r in sql_results[:8]:
                        line = f"- [{r.get('study_date', '')}] {r['patient_name']} ({r['patient_code']}) - {r['modality']}"
                        if r.get('conclusion'):
                            line += f"\n  Kết luận: {r['conclusion'][:200]}"
                        context_parts.append(line)
                    for r in sql_results[:4]:
                        studies.append({
                            'study_id': r.get('study_id'), 'report_id': r.get('report_id'),
                            'patient_name': r.get('patient_name', ''), 'patient_code': r.get('patient_code', ''),
                            'study_date': str(r.get('study_date', '')), 'modality': r.get('modality', ''),
                            'body_part': r.get('body_part', ''), 'status': 'REPORTED',
                            'conclusion': (r.get('conclusion') or '')[:200],
                        })
            except Exception as e:
                log.error(f"Body part search error: {e}")

        # PDF vector chunks
        if pdf_results:
            _append_pdf_chunks(
                context_parts,
                pdf_results,
                f"\n=== BÁO CÁO PDF ({len(pdf_results)} kết quả) ===",
            )

        log_route("HYBRID", sources or ["Graph"])
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # DEFAULT: Hybrid Vector PDF + Graph + diagnostic_reports
    search_query = question
    route_sources = []

    if G and (pq.diseases or pq.body_parts):
        from graph.entities import QueryEntities
        entities = QueryEntities(
            diseases=pq.diseases, body_parts=pq.body_parts,
            patient_names=pq.patient_names, modalities=pq.modalities,
            month=pq.month, year=pq.year,
        )
        graph_result = local_query(G, entities, question, search_fn=None)
        if graph_result.get('context') and graph_result['context'] != "Không tìm thấy thông tin phù hợp trong hệ thống.":
            context_parts.append(graph_result['context'])
            studies.extend(graph_result.get('studies', []))
            route_sources.append("Graph")

    pdf_results = search_uploaded_docs(search_query, limit=8)
    if pdf_results:
        route_sources.append("Vector(PDF)")
        _append_pdf_chunks(
            context_parts,
            pdf_results,
            f"KẾT QUẢ TỪ BÁO CÁO PDF ({len(pdf_results)} kết quả):",
        )

    rag_results = hybrid_search(search_query, top_k=10)
    if rag_results:
        route_sources.append("Vector+BM25(reports)")
        context_parts.append(f"\nKẾT QUẢ BÁO CÁO PACS ({len(rag_results)} báo cáo):")
        for r in rag_results[:5]:
            line = f"- {r['patient_name']} ({r['patient_code']}) - {r['study_date']} - {r['modality']}"
            if r.get('findings'):
                line += f"\n  Findings: {r['findings'][:300]}"
            if r.get('conclusion'):
                line += f"\n  Kết luận: {r['conclusion'][:200]}"
            context_parts.append(line)
            studies.append({
                'study_id': r['study_id'], 'report_id': r['report_id'],
                'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                'study_date': str(r['study_date']), 'modality': r['modality'],
                'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                'conclusion': (r.get('conclusion') or '')[:200],
                'score': r['score'],
            })

    if route_sources:
        log_route("HYBRID", route_sources)
    elif not context_parts:
        log_route("HYBRID", ["Vector+BM25(reports)"])

    if not context_parts:
        context_parts.append("(Không có dữ liệu PACS cho câu hỏi này)")

    return "\n".join(context_parts), patients_data, studies


# ── LLM ────────────────────────────────────────────────────

SYSTEM_PROMPT = """Bạn là trợ lý AI y khoa PACS, chuyên phân tích báo cáo chẩn đoán hình ảnh.

QUY TẮC TRẢ LỜI:
1. Khi CÓ context (dữ liệu bên dưới) → dựa vào đó để trả lời, không bịa.
2. Khi KHÔNG CÓ context → trả lời dựa trên kiến thức y khoa chung. KHÔNG nói "không có dữ liệu" hay "không tìm thấy".
3. Khi được hỏi về kết luận/báo cáo của bệnh nhân:
   - Trích dẫn NGUYÊN VĂN kết luận (conclusion) và findings từ context
   - Tóm tắt tình trạng bệnh nhân bằng ngôn ngữ dễ hiểu
   - Nếu có bất thường, nêu rõ: vị trí, tính chất, mức độ
4. Khi context có danh sách ca chụp, LIỆT KÊ TẤT CẢ theo thứ tự
5. Nếu context có dữ liệu → TRẢ LỜI trực tiếp, KHÔNG nói "liên hệ ban quản lý"
6. Trả lời bằng tiếng Việt, rõ ràng, có cấu trúc (bullet points)
7. KHÔNG thêm disclaimer dài dòng, chỉ ghi chú ngắn nếu cần

Khi có PHÂN TÍCH AI:
- Nêu rõ: "Theo phân tích hình ảnh DICOM từ AI, bệnh nhân có khả năng mắc:"
- Liệt kê các bệnh với % confidence
- So sánh với kết luận của bác sĩ nếu có
- Nhấn mạnh: "Đây là kết quả hỗ trợ từ AI, cần bác sĩ xác nhận"
- Ưu tiên kết luận bác sĩ hơn AI"""


async def ask_gemini_stream(question: str, context: str):
    """Stream response from Gemini 2.5 Flash."""
    try:
        from google import genai
        from google.genai import types
        
        client = genai.Client(api_key=get_random_gemini_key())
        
        user_msg = f"=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {question}"
        
        log.info(f"[Gemini] Starting... context={len(context)} chars")
        
        # Run blocking Gemini call in thread pool
        def _gemini_generate():
            response = client.models.generate_content_stream(
                model=GEMINI_MODEL,
                contents=user_msg,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=1024,
                    temperature=0.3,
                )
            )
            chunks = []
            for chunk in response:
                if chunk.text:
                    chunks.append(chunk.text)
            return chunks
        
        # Run in thread to avoid blocking event loop
        chunks = await asyncio.to_thread(_gemini_generate)
        
        chunk_count = 0
        for text in chunks:
            chunk_count += 1
            yield text
        
        log.info(f"[Gemini] Done, {chunk_count} chunks")
    except Exception as e:
        log.error(f"[Gemini] Error: {e}")
        raise


async def ask_ollama_stream(question: str, context: str):
    """Stream response from Ollama."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n/no_think"},
        {"role": "user", "content": f"=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {question}"}
    ]
    
    try:
        log.info(f"[Ollama] Starting... model={OLLAMA_MODEL}, context={len(context)} chars")
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0, read=30.0)) as client:
            async with client.stream("POST", f"{OLLAMA_BASE_URL}/api/chat",
                                     json={"model": OLLAMA_MODEL, "messages": messages, "stream": True,
                                           "options": {"num_predict": 1024}}) as resp:
                log.info(f"[Ollama] Connected, status={resp.status_code}")
                chunk_count = 0

                async def iter_with_timeout(aiter, timeout=30.0):
                    while True:
                        try:
                            item = await asyncio.wait_for(aiter.__anext__(), timeout=timeout)
                            yield item
                        except StopAsyncIteration:
                            break
                        except asyncio.TimeoutError:
                            log.warning(f"[Ollama] No data for {timeout}s, aborting stream")
                            return

                async for line in iter_with_timeout(resp.aiter_lines(), timeout=30.0):
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if "message" in data and "content" in data["message"]:
                                content = data["message"]["content"]
                                chunk_count += 1
                                yield content
                        except json.JSONDecodeError:
                            continue
                log.info(f"[Ollama] Done, {chunk_count} chunks")
    except httpx.ReadTimeout:
        log.error("[Ollama] Timeout!")
        yield "\n\n[Timeout: LLM phản hồi quá chậm]"
    except Exception as e:
        log.error(f"[Ollama] Error: {e}")
        yield f"Lỗi: {e}"


async def ask_llm_stream(question: str, context: str):
    """Main LLM entry point - uses Groq > Gemini > Ollama."""
    # Truncate context
    if len(context) > 8000:
        cut = context[:8000].rfind('\n')
        if cut > 6000:
            context = context[:cut] + "\n...(đã cắt bớt)"
        else:
            context = context[:8000] + "\n...(đã cắt bớt)"
    
    user_msg = f"=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {question}"
    
    # Priority: Groq > Gemini > Ollama
    if USE_GROQ:
        log.info(f"[LLM] Using Groq ({GROQ_MODEL})")
        async for chunk in ask_groq_stream(user_msg):
            yield chunk
        return
    
    if USE_GEMINI:
        log.info(f"[LLM] Trying Gemini ({GEMINI_MODEL})...")
        try:
            async for chunk in ask_gemini_stream(question, context):
                yield chunk
            return
        except Exception as e:
            log.warning(f"[LLM] Gemini failed: {e}, trying Ollama...")
        return
    
    log.info(f"[LLM] Using Ollama ({OLLAMA_MODEL})")
    async for chunk in ask_ollama_stream(question, context):
        yield chunk


async def ask_groq_stream(user_msg: str):
    """Stream response from Groq API."""
    try:
        log.info(f"[Groq] Starting... model={GROQ_MODEL}")
        
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0, read=30.0)) as client:
            async with client.stream(
                "POST",
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_msg}
                    ],
                    "max_tokens": 1024,
                    "temperature": 0.3,
                    "stream": True
                }
            ) as resp:
                log.info(f"[Groq] Connected, status={resp.status_code}")
                if resp.status_code != 200:
                    body = await resp.aread()
                    log.error(f"[Groq] Error {resp.status_code}: {body[:200]}")
                    raise Exception(f"Groq API error: {resp.status_code}")
                
                chunk_count = 0
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                chunk_count += 1
                                yield content
                        except json.JSONDecodeError:
                            continue
                log.info(f"[Groq] Done, {chunk_count} chunks")
    except Exception as e:
        log.error(f"[Groq] Error: {e}")
        raise


# ── PDF Upload ─────────────────────────────────────────────

async def extract_pdf(content: bytes, filename: str = "upload.pdf") -> tuple:
    """PyMuPDF trực tiếp; nếu text < 50 ký tự → OCR fallback (PaddleOCR ưu tiên)."""
    try:
        import fitz
        from core.pdf_extractor import extract_text_from_bytes, _detect_ocr_engine

        doc = fitz.open(stream=content, filetype="pdf")
        direct = "".join(page.get_text("text") + "\n" for page in doc)
        doc.close()

        if len(direct.strip()) >= 50:
            log.info(f"[PDF] {filename}: {len(direct.strip())} chars via pymupdf")
            return direct.strip(), "pymupdf"

        engine = _detect_ocr_engine()
        text = extract_text_from_bytes(content, filename)
        method = "paddleocr" if engine == "paddle" else engine
        log.info(f"[PDF] {filename}: {len(text.strip())} chars via {method} (OCR fallback)")
        return text, method
    except Exception as e:
        log.error(f"[PDF] extract failed ({filename}): {e}")
        return "", "error"


def store_pdf(text: str, filename: str) -> Dict:
    from core.chunking import chunk_by_sections
    from core.chunk_store import store_section_chunks

    chunks = chunk_by_sections(text)
    if not chunks:
        return {"total_chunks": 0, "embedded_chunks": 0}

    return store_section_chunks(
        chunks,
        source="upload",
        metadata_base={"filename": filename},
        dedupe_metadata_key="filename",
        dedupe_metadata_value=filename,
    )


# ── FastAPI ────────────────────────────────────────────────

API_KEY = os.getenv("API_KEY", "")

app = FastAPI(title="PACS RAG Chatbot")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def auth_middleware(request, call_next):
    # Skip auth for health check and OPTIONS
    if request.url.path == "/health" or request.method == "OPTIONS":
        return await call_next(request)
    # Check API key if configured
    if API_KEY:
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or auth[7:] != API_KEY:
            return JSONResponse(status_code=401, content={"error": "Invalid API key"})
    return await call_next(request)


@app.get("/health")
async def health():
    return {"status": "ok", "model": OLLAMA_MODEL, "rag": "hybrid (vector+graph+pdf)"}


@app.post("/api/chat/sessions")
async def create_session(body: SessionCreate = None):
    sid = str(uuid.uuid4())
    title = body.title if body and body.title else f"Chat {datetime.now().strftime('%H:%M')}"
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO chatbot_conversations (id, title) VALUES (%s, %s)", (sid, title))
        conn.commit()
        cur.close()
        release_db(conn)
    except Exception as e:
        log.warning(f"[Session] Create failed: {e}")
    return {"id": sid, "title": title, "turn_count": 0}


@app.get("/api/chat/sessions")
async def list_sessions():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT c.id, c.title, c.created_at, COUNT(m.id) as turn_count
            FROM chatbot_conversations c
            LEFT JOIN chatbot_messages m ON c.id = m.conversation_id AND m.role = 'user'
            GROUP BY c.id ORDER BY c.created_at DESC LIMIT 50
        """)
        sessions = [dict(r) for r in cur.fetchall()]
        cur.close()
        release_db(conn)
        return sessions
    except Exception as e:
        log.warning(f"[Session] List failed: {e}")
        return []


@app.get("/api/chat/sessions/{sid}")
async def get_session(sid: str):
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM chatbot_conversations WHERE id = %s", (sid,))
        session = cur.fetchone()
        if not session:
            raise HTTPException(404, "Not found")
        cur.execute("SELECT id, role, content, intent, COALESCE(metadata, '{}') AS metadata, created_at FROM chatbot_messages WHERE conversation_id = %s ORDER BY id", (sid,))
        messages = [dict(r) for r in cur.fetchall()]
        turns, i = [], 0
        while i < len(messages):
            if messages[i]["role"] == "user":
                turn = {"id": messages[i]["id"], "question": messages[i]["content"], "intent": messages[i].get("intent"), "metadata": messages[i].get("metadata"), "created_at": messages[i]["created_at"], "answer": ""}
                if i + 1 < len(messages) and messages[i + 1]["role"] == "assistant":
                    a = messages[i + 1]
                    turn["answer"] = a["content"]
                    turn["intent"] = a.get("intent") or turn["intent"]
                    raw = a.get("metadata")
                    if isinstance(raw, str):
                        try: raw = json.loads(raw)
                        except: raw = None
                    turn["metadata"] = raw or turn["metadata"]
                    i += 2
                else:
                    i += 1
                turns.append(turn)
            else:
                i += 1
        cur.close()
        release_db(conn)
        return {"id": session["id"], "title": session["title"], "turns": turns}
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Get session error: {e}")
        raise HTTPException(500, str(e))


@app.delete("/api/chat/sessions/{sid}")
async def delete_session(sid: str):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM chatbot_conversations WHERE id = %s", (sid,))
        conn.commit()
        cur.close()
        release_db(conn)
        return {"message": "Đã xóa"}
    except Exception:
        raise HTTPException(500, "Error")


@app.post("/api/chat/sessions/{sid}/messages")
async def send_message(sid: str, body: MessageRequest):
    async def generate():
        try:
            try:
                conn = get_db()
                cur = conn.cursor()
                cur.execute("INSERT INTO chatbot_messages (conversation_id, role, content) VALUES (%s, 'user', %s)", (sid, body.message))
                conn.commit()
                cur.close()
                release_db(conn)
            except Exception:
                pass
            
            context, patients_data, studies = build_context(body.message)
            log.info(f"Query: {body.message[:50]} | Patients: {len(patients_data)} | Studies: {len(studies)}")
            
            # Send metadata with studies for worklist display (max 4 for compact UI)
            metadata = {
                'type': 'metadata',
                'studies': studies[:4],
                'patients': [{
                    'patient_id': p['patient_id'],
                    'full_name': p['full_name'],
                    'birth_date': str(p.get('birth_date', '')),
                    'gender': p.get('gender', ''),
                    'studies_count': len(p.get('studies', []))
                } for p in patients_data] if patients_data else [],
            }
            yield f"data: {json.dumps(metadata, default=str)}\n\n"
            
            # Collect full response, strip think tags, then send
            import re
            raw_response = ""
            async for chunk in ask_llm_stream(body.message, context):
                raw_response += chunk
            
            # Strip all <think>...</think> blocks
            full = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL).strip()
            
            # Send clean response as chunks (simulate streaming)
            chunk_size = 20
            for i in range(0, len(full), chunk_size):
                yield f"data: {json.dumps({'type': 'chunk', 'content': full[i:i+chunk_size]})}\n\n"
            
            # Validate answer
            from graph.answer_validator import validate_answer, format_validation_message
            validation = validate_answer(body.message, full, context)
            if not validation.is_valid or validation.issues:
                log.warning(f"[Validation] {format_validation_message(validation)}")
            
            try:
                conn = get_db()
                cur = conn.cursor()
                cur.execute("INSERT INTO chatbot_messages (conversation_id, role, content, metadata) VALUES (%s, 'assistant', %s, %s)",
                            (sid, full, json.dumps({
                                'studies': studies, 
                                'patients': patients_data,
                                'validation_score': validation.score,
                            }, default=str)))
                conn.commit()
                cur.close()
                release_db(conn)
            except Exception:
                pass
            
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            log.error(f"Error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/api/chat/sessions/{sid}/upload")
async def upload_file(sid: str, file: UploadFile = File(...)):
    try:
        content = await file.read()
        name = file.filename.lower()
        if name.endswith(".txt"):
            text = content.decode("utf-8", errors="ignore")
            extract_method = "txt"
        elif name.endswith(".pdf"):
            text, extract_method = await extract_pdf(content, file.filename)
        else:
            raise HTTPException(400, "Chỉ hỗ trợ PDF và TXT")
        if not text or len(text.strip()) < 50:
            raise HTTPException(400, "Không đọc được nội dung")
        store_result = store_pdf(text, file.filename)
        return {
            "message": f"Đã ingest {file.filename}",
            "total_chunks": store_result["total_chunks"],
            "embedded_chunks": store_result["embedded_chunks"],
            "embedding_dim": 1024,
            "extraction_method": extract_method,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/upload/pdf")
async def upload_pdf_standalone(file: UploadFile = File(...)):
    """Upload PDF → OCR → Chunking → store in chatbot_embeddings (no session required)"""
    try:
        content = await file.read()
        name = file.filename.lower()
        if name.endswith(".txt"):
            text = content.decode("utf-8", errors="ignore")
            extract_method = "txt"
        elif name.endswith(".pdf"):
            text, extract_method = await extract_pdf(content, file.filename)
        else:
            raise HTTPException(400, "Chỉ hỗ trợ PDF và TXT")
        if not text or len(text.strip()) < 50:
            raise HTTPException(400, "Không đọc được nội dung")
        store_result = store_pdf(text, file.filename)
        return {
            "message": f"Đã ingest {file.filename}",
            "total_chunks": store_result["total_chunks"],
            "embedded_chunks": store_result["embedded_chunks"],
            "embedding_dim": 1024,
            "filename": file.filename,
            "extraction_method": extract_method,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/upload/pdf/stats")
async def upload_pdf_stats():
    """Get stats about uploaded PDFs"""
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM chatbot_embeddings WHERE source = 'upload'")
        total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(DISTINCT metadata->>'filename') FROM chatbot_embeddings WHERE source = 'upload'")
        files = cur.fetchone()[0]
        cur.close()
        release_db(conn)
        return {"total_chunks": total, "total_files": files}
    except Exception as e:
        return {"error": str(e)}


@app.get("/upload/pdf/chunks")
async def upload_pdf_chunks(filename: str, source: str = "upload"):
    """List stored chunks for an uploaded PDF or ingested report."""
    if not filename or not filename.strip():
        raise HTTPException(400, "filename required")
    try:
        conn = get_db()
        cur = conn.cursor()
        if source == "report":
            cur.execute(
                """
                SELECT id, chunk_index, content, metadata, (embedding IS NOT NULL) AS has_embedding
                FROM chatbot_embeddings
                WHERE source = 'report' AND metadata->>'report_id' = %s
                ORDER BY chunk_index
                """,
                (filename.strip(),),
            )
        else:
            cur.execute(
                """
                SELECT id, chunk_index, content, metadata, (embedding IS NOT NULL) AS has_embedding
                FROM chatbot_embeddings
                WHERE source = 'upload' AND metadata->>'filename' = %s
                ORDER BY chunk_index
                """,
                (filename.strip(),),
            )
        rows = cur.fetchall()
        cur.close()
        release_db(conn)
        chunks = []
        for row in rows:
            meta = row[3]
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except Exception:
                    meta = {}
            content = row[2] or ""
            chunks.append({
                "id": row[0],
                "chunk_index": row[1],
                "section": (meta or {}).get("section", "general"),
                "content": content,
                "char_count": len(content),
                "has_embedding": bool(row[4]),
                "preview": content[:200] + ("…" if len(content) > 200 else ""),
            })
        return {"filename": filename.strip(), "total": len(chunks), "chunks": chunks}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


if __name__ == "__main__":
    import uvicorn
    init_db()
    try:
        r = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5.0)
        if r.status_code == 200:
            log.info(f"Ollama OK: {[m['name'] for m in r.json().get('models', [])]}")
    except Exception:
        log.warning("Ollama not running!")
    
    # Pre-load embedding model
    get_embedding_model()
    
    # Pre-load Knowledge Graph
    get_knowledge_graph()
    
    uvicorn.run(app, host="0.0.0.0", port=8001)
