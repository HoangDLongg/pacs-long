"""
core/rag_engine.py — RAG Search Engine cho PACS++
UC12: Keyword search (ILIKE)
UC13: Dense search (pgvector cosine)
UC14: Hybrid search (Dense + BM25 + RRF + Task 2.6/2.7/2.8 pipeline)

Pattern adapted from 6803_rag/core/rag/hybrid_retriever.py

v2 pipeline (hybrid_search):
  parse_filters → [rewrite] → retrieve (dense+sparse) → RRF
  → metadata post-filter → [rerank] → top_k
"""

import logging
import re
from datetime import date as _date_t, datetime as _datetime_t
from typing import List, Dict, Optional

import numpy as np

from core.embeddings import EmbeddingModel, tokenize_vietnamese, BM25_AVAILABLE
from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

if BM25_AVAILABLE:
    from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)

# Threshold: score < 40% → không trùng, loại khỏi kết quả
# Fine-tuned e5-large-medical-vn cho sim ~0.48-0.65 cho queries liên quan
# (thấp hơn model gốc do vector space đã shift sau fine-tuning)
MIN_SIMILARITY_THRESHOLD = 0.40


# ============================================================
# UC12: Keyword Search (ILIKE)
# ============================================================

def keyword_search(query: str, limit: int = 10) -> List[Dict]:
    """
    Tìm kiếm từ khóa đơn giản bằng ILIKE.
    Spec UC12: WHERE findings ILIKE '%...%' OR conclusion ILIKE '%...%'
    """
    if not query or not query.strip():
        return []

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        pattern = f"%{query.strip()}%"
        cursor.execute("""
            SELECT r.id AS report_id, s.id AS study_id, r.findings, r.conclusion,
                   r.recommendation, r.report_date,
                   s.modality, s.study_date, s.description AS study_description,
                   s.orthanc_id,
                   p.full_name AS patient_name, p.patient_id AS patient_code
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports r ON r.study_id = s.id
            WHERE r.findings ILIKE %s
               OR r.conclusion ILIKE %s
               OR p.full_name ILIKE %s
               OR p.patient_id ILIKE %s
            ORDER BY s.study_date DESC NULLS LAST
            LIMIT %s
        """, (pattern, pattern, pattern, pattern, limit))

        results = []
        for row in cursor.fetchall():
            results.append({**dict(row), "score": 1.0, "method": "keyword"})

        logger.info(f"[Keyword] query='{query[:30]}' → {len(results)} results")
        return results

    finally:
        cursor.close()
        release_connection(conn)


# ============================================================
# Patient Name Search (ILIKE on full_name + patient_id ONLY)
# ============================================================

def patient_search(name: str, limit: int = 20) -> List[Dict]:
    """
    Tìm kiếm theo TÊN bệnh nhân hoặc MÃ bệnh nhân.
    Chỉ match trên p.full_name và p.patient_id — KHÔNG tìm trong nội dung báo cáo.
    """
    if not name or not name.strip():
        return []

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        pattern = f"%{name.strip()}%"
        cursor.execute("""
            SELECT r.id AS report_id, s.id AS study_id, r.findings, r.conclusion,
                   r.recommendation, r.report_date,
                   s.modality, s.study_date, s.description AS study_description,
                   s.orthanc_id,
                   p.full_name AS patient_name, p.patient_id AS patient_code
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports r ON r.study_id = s.id
            WHERE p.full_name ILIKE %s
               OR p.patient_id ILIKE %s
            ORDER BY p.full_name, s.study_date DESC NULLS LAST
            LIMIT %s
        """, (pattern, pattern, limit))

        results = []
        for row in cursor.fetchall():
            results.append({**dict(row), "score": 1.0, "method": "patient_lookup"})

        logger.info(f"[Patient] name='{name[:30]}' → {len(results)} results")
        return results

    finally:
        cursor.close()
        release_connection(conn)


# ============================================================
# UC13: Dense Search (pgvector cosine similarity)
# ============================================================

def dense_search(
    query: str,
    top_k: int = 10,
    min_score: Optional[float] = MIN_SIMILARITY_THRESHOLD,
) -> List[Dict]:
    """
    Tìm kiếm ngữ nghĩa bằng e5-large + pgvector.
    Spec UC13: encode query → cosine similarity → top-K

    min_score: ngưỡng lọc (None hoặc 0 = không lọc, dùng cho hiển thị trong hybrid)
    """
    if not query or not query.strip():
        return []

    # Encode query (prefix "query: " cho e5-large)
    query_vector = EmbeddingModel.encode_query(query)
    if not query_vector:
        return []

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # pgvector: <=> = cosine distance, 1 - distance = similarity
        cursor.execute("""
            SELECT r.id AS report_id, r.study_id, r.findings, r.conclusion,
                   r.recommendation, r.report_date,
                   s.modality, s.study_date, s.description AS study_description,
                   s.orthanc_id,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   1 - (r.embedding <=> %s::vector) AS similarity_score
            FROM diagnostic_reports r
            JOIN studies s ON r.study_id = s.id
            JOIN patients p ON s.patient_id = p.id
            WHERE r.embedding IS NOT NULL
            ORDER BY r.embedding <=> %s::vector
            LIMIT %s
        """, (str(query_vector), str(query_vector), top_k))

        results = []
        for row in cursor.fetchall():
            d = dict(row)
            score = round(float(d.pop("similarity_score", 0)), 4)
            if min_score is not None and score < min_score:
                continue
            d["score"] = score
            d["method"] = "dense"
            results.append(d)

        logger.info(
            f"[Dense] query='{query[:30]}' → {len(results)} results"
            + (f" (>={min_score})" if min_score is not None else " (no threshold)")
            + f", top_score={results[0]['score'] if results else 0}"
        )
        return results

    finally:
        cursor.close()
        release_connection(conn)


def _dense_scores_for_reports(query: str, report_ids: List[int]) -> Dict[int, float]:
    """Cosine similarity cho report cụ thể — chỉ để hiển thị dense_score trên UI."""
    if not query or not query.strip() or not report_ids:
        return {}

    query_vector = EmbeddingModel.encode_query(query)
    if not query_vector:
        return {}

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT r.id AS report_id,
                   1 - (r.embedding <=> %s::vector) AS similarity_score
            FROM diagnostic_reports r
            WHERE r.id = ANY(%s) AND r.embedding IS NOT NULL
        """, (str(query_vector), report_ids))
        return {
            row["report_id"]: round(float(row["similarity_score"]), 4)
            for row in cursor.fetchall()
        }
    finally:
        cursor.close()
        release_connection(conn)


# ============================================================
# UC14: Hybrid Search (Dense + BM25 + RRF)
# Pattern from 6803_rag/core/rag/hybrid_retriever.py
# ============================================================

def _load_all_reports() -> List[Dict]:
    """Load tất cả reports cho BM25 indexing."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT r.id AS report_id, r.study_id, r.findings, r.conclusion,
                   r.recommendation, r.report_date,
                   s.modality, s.study_date, s.description AS study_description,
                   s.orthanc_id,
                   p.full_name AS patient_name, p.patient_id AS patient_code
            FROM diagnostic_reports r
            JOIN studies s ON r.study_id = s.id
            JOIN patients p ON s.patient_id = p.id
            ORDER BY r.id
        """)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        cursor.close()
        release_connection(conn)


# BM25 cache (rebuild khi corpus đổi)
_bm25_cache = {"bm25": None, "reports": None, "fingerprint": None}


def _bm25_corpus_fingerprint():
    """Fingerprint = (count, max(updated_at)). Nhanh hơn full table scan."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COUNT(*), COALESCE(MAX(updated_at), 'epoch')::text
            FROM diagnostic_reports
        """)
        row = cursor.fetchone()
        return (row[0], row[1]) if row else (0, "epoch")
    except Exception:
        # Fallback nếu cột updated_at chưa có
        cursor.execute("SELECT COUNT(*) FROM diagnostic_reports")
        row = cursor.fetchone()
        return (row[0] if row else 0, "unknown")
    finally:
        cursor.close()
        release_connection(conn)


def _get_bm25():
    """Get or build BM25 index. Cache by (count, max(updated_at)) fingerprint."""
    global _bm25_cache

    if not BM25_AVAILABLE:
        return None, []

    fp = _bm25_corpus_fingerprint()

    # Fingerprint khớp → return cached, KHÔNG gọi _load_all_reports()
    if _bm25_cache["fingerprint"] == fp and _bm25_cache["bm25"] is not None:
        return _bm25_cache["bm25"], _bm25_cache["reports"]

    # Fingerprint lệch → rebuild
    logger.info(f"[BM25] fingerprint {_bm25_cache['fingerprint']}→{fp} rebuild")
    reports = _load_all_reports()
    if not reports:
        # Empty corpus (fresh DB): BM25Okapi([]) raises ZeroDivisionError
        logger.info("[BM25] No reports in DB yet - sparse search skipped")
        _bm25_cache.update({"bm25": None, "reports": [], "fingerprint": None})
        return None, []
    texts = [f"{r.get('findings', '')} {r.get('conclusion', '')}" for r in reports]
    tokenized = [tokenize_vietnamese(t) for t in texts]
    _bm25_cache["bm25"] = BM25Okapi(tokenized)
    _bm25_cache["reports"] = reports
    _bm25_cache["fingerprint"] = fp
    logger.info(f"[BM25] Index built OK ({len(reports)} reports)")

    return _bm25_cache["bm25"], _bm25_cache["reports"]


def sparse_search(query: str, top_k: int = 10) -> List[Dict]:
    """
    BM25 sparse keyword search.
    Copy from 6803_rag/core/rag/hybrid_retriever.py
    """
    if not BM25_AVAILABLE:
        logger.warning("[Sparse] BM25 not available, falling back to keyword search")
        return keyword_search(query, top_k)

    bm25, reports = _get_bm25()
    if not bm25 or not reports:
        return []

    query_tokens = tokenize_vietnamese(query)
    scores = bm25.get_scores(query_tokens)

    # Get top-k indices
    top_indices = np.argsort(scores)[::-1][:top_k]
    max_score = max(scores) if max(scores) > 0 else 1

    results = []
    for idx in top_indices:
        if scores[idx] > 0:
            doc = reports[idx].copy()
            doc["score"] = round(float(scores[idx] / max_score), 4)
            doc["method"] = "sparse"
            results.append(doc)

    logger.info(f"[Sparse] query='{query[:30]}' → {len(results)} results")
    return results


def _normalize_study_date(value) -> Optional[_date_t]:
    """Convert study_date field (str|date|datetime|None) → date or None."""
    if value is None:
        return None
    if isinstance(value, _datetime_t):
        return value.date()
    if isinstance(value, _date_t):
        return value
    if isinstance(value, str):
        try:
            return _datetime_t.fromisoformat(value).date()
        except ValueError:
            try:
                return _datetime_t.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                return None
    return None


def _apply_metadata_filters(results: List[Dict], filters) -> List[Dict]:
    """Post-filter results by metadata (modality, date, status).

    Anatomy is NOT filtered hard — used for rerank hints only.
    """
    if filters is None:
        return results

    filtered = []
    for r in results:
        if filters.modality and (r.get("modality") or "").upper() != filters.modality:
            continue
        if filters.status and (r.get("status") or "").upper() != filters.status:
            # study status not always in result dict; skip filter if missing
            if r.get("status") is not None:
                continue
        if filters.date_from or filters.date_to:
            sd = _normalize_study_date(r.get("study_date"))
            if sd is None:
                continue
            if filters.date_from and sd < filters.date_from:
                continue
            if filters.date_to and sd > filters.date_to:
                continue
        filtered.append(r)
    return filtered


def hybrid_search(
    query: str,
    top_k: int = 10,
    dense_weight: float = 0.6,
    sparse_weight: float = 0.4,
    filters=None,
    use_reranker: Optional[bool] = None,
    use_rewriter: bool = True,
) -> List[Dict]:
    """
    Hybrid search: Dense (pgvector) + Sparse (BM25) + RRF + filter + rerank
    + optional multi-query rewriting.

    Copy RRF pattern from 6803_rag/core/rag/hybrid_retriever.py

    Spec UC14:
        score = dense_weight/(k + rank_dense) + sparse_weight/(k + rank_bm25)
        k = 60 (RRF constant)

    Task 2.6 (metadata filter):
        If `filters` is None, auto-parse via query_parser.parse_filters.
        Post-filter results by modality/date/status.

    Task 2.7 (cross-encoder rerank):
        use_reranker None → use config.RERANK_ENABLED (default true).
        Retrieve top_k*4 → rerank → top_k. Fallback to RRF on error.

    Task 2.8 (multi-query rewriting):
        use_rewriter True → expand via synonyms (free, ~5ms), retrieve for
        each variant, accumulate RRF across all variants. Docs appearing in
        multiple variants score higher (consensus boost).
    """
    if not query or not query.strip():
        return []

    # Task 2.6: Parse metadata filters (modality/date/status/anatomy)
    if filters is None:
        try:
            from core.query_parser import parse_filters
            filters = parse_filters(query)
        except Exception as e:
            logger.warning(f"[Hybrid] parse_filters failed: {e}")
            filters = None

    # Task 2.7: Resolve reranker enable flag (param > config > default True)
    if use_reranker is None:
        try:
            import config as _config
            use_reranker = getattr(_config, "RERANK_ENABLED", True)
        except Exception:
            use_reranker = False

    search_text = (filters.remaining_text if (filters and filters.remaining_text) else query) or query

    # Short queries (≤3 tokens): boost BM25 — "u gan", "sỏi thận" match keyword better than dense
    n_tokens = len(tokenize_vietnamese(search_text))
    if n_tokens <= 3:
        dense_weight, sparse_weight = 0.5, 0.5
        logger.info(f"[Hybrid] short query ({n_tokens} tokens) → dense/sparse=0.5/0.5")

    has_active_filter = bool(
        filters and (filters.modality or filters.date_from or filters.date_to or filters.status)
    )
    # Retrieve more candidates when filtering OR reranking
    retrieve_k = top_k * 4 if use_reranker else (top_k * 3 if has_active_filter else top_k * 2)

    # Task 2.8: Multi-query rewriting (synonym expansion only — LLM rewrite opt-in elsewhere)
    queries_to_run = [search_text]
    if use_rewriter:
        try:
            from core.query_rewriter import rewrite
            variants = rewrite(search_text, use_llm=False)
            if variants and len(variants) > 1:
                queries_to_run = variants
                logger.info(f"[Hybrid] rewrite expanded: {search_text!r} → {variants}")
        except Exception as e:
            logger.warning(f"[Hybrid] rewriter failed: {e}")

    # 1+2. Retrieve dense + sparse; dedupe keeping max score.
    # Run BM25 on all synonym variants (~0.3ms each), but cap dense_search to
    # primary query (+ 1 top synonym variant) to avoid redundant CPU embeddings.
    dense_by_id: Dict = {}
    dense_raw_scores: Dict[int, float] = {}
    sparse_by_id: Dict = {}
    dense_variants = queries_to_run[:2]
    for variant in dense_variants:
        for d in dense_search(variant, top_k=retrieve_k, min_score=None):
            d_id = d["report_id"]
            dense_raw_scores[d_id] = max(dense_raw_scores.get(d_id, 0), d.get("score", 0))
            if d.get("score", 0) < MIN_SIMILARITY_THRESHOLD:
                continue
            if d_id not in dense_by_id or d.get("score", 0) > dense_by_id[d_id].get("score", 0):
                dense_by_id[d_id] = d
    for variant in queries_to_run:
        for s in sparse_search(variant, top_k=retrieve_k):
            s_id = s["report_id"]
            if s_id not in sparse_by_id or s.get("score", 0) > sparse_by_id[s_id].get("score", 0):
                sparse_by_id[s_id] = s

    # Sort by score so rank-based RRF still makes sense (best score = rank 0)
    dense_results = sorted(dense_by_id.values(), key=lambda x: x.get("score", 0), reverse=True)
    sparse_results = sorted(sparse_by_id.values(), key=lambda x: x.get("score", 0), reverse=True)

    # 3. RRF fusion (from 6803_rag)
    rrf_scores = {}
    doc_map = {}
    k_rrf = 60  # RRF constant (same as 6803)

    # Dense rank scores
    for rank, doc in enumerate(dense_results):
        doc_id = doc["report_id"]
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + dense_weight / (k_rrf + rank + 1)
        doc_map[doc_id] = doc

    # Sparse rank scores
    for rank, doc in enumerate(sparse_results):
        doc_id = doc["report_id"]
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + sparse_weight / (k_rrf + rank + 1)
        if doc_id not in doc_map:
            doc_map[doc_id] = doc

    # Sort by RRF score
    ranked = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

    results = []
    for doc_id, rrf_score in ranked:
        doc = doc_map[doc_id].copy()
        dense_score = dense_raw_scores.get(
            doc_id,
            next((d["score"] for d in dense_results if d["report_id"] == doc_id), 0),
        )
        sparse_score = next((d["score"] for d in sparse_results if d["report_id"] == doc_id), 0)

        # Weighted score (pattern 6805) — normalize khi 1 component rỗng
        # Nếu sparse=0 → dùng dense_score trực tiếp (không bị phạt)
        has_dense = dense_score > 0
        has_sparse = sparse_score > 0
        if has_dense and has_sparse:
            # Cả 2 có kết quả → weighted trung bình
            weighted_score = round(dense_score * dense_weight + sparse_score * sparse_weight, 4)
        elif has_dense:
            # Chỉ dense → dùng dense score
            weighted_score = round(dense_score, 4)
        elif has_sparse:
            # Chỉ sparse → dùng sparse score
            weighted_score = round(sparse_score, 4)
        else:
            weighted_score = 0

        # Threshold: dense < 40% VÀ sparse < 15% → loại (không đủ liên quan)
        if dense_score < MIN_SIMILARITY_THRESHOLD and sparse_score < 0.15:
            continue

        doc["score"] = weighted_score
        doc["method"] = "hybrid"
        doc["dense_score"] = dense_score
        doc["sparse_score"] = sparse_score
        results.append(doc)

    # Báo cáo chỉ vào qua BM25 (ngoài top-K dense) — bổ sung sim thật để UI không hiện 0% gây hiểu nhầm
    missing_dense = [r["report_id"] for r in results if r.get("dense_score", 0) == 0]
    if missing_dense:
        extra_dense = _dense_scores_for_reports(search_text, missing_dense)
        for r in results:
            if r.get("dense_score", 0) == 0 and r["report_id"] in extra_dense:
                r["dense_score"] = extra_dense[r["report_id"]]

    # Re-sort by weighted score
    results.sort(key=lambda x: x["score"], reverse=True)

    # Task 2.6: metadata post-filter
    pre_filter_count = len(results)
    if has_active_filter:
        results = _apply_metadata_filters(results, filters)
        logger.info(
            f"[Hybrid] metadata filter: {pre_filter_count} → {len(results)} "
            f"(modality={filters.modality}, date={filters.date_from}-{filters.date_to}, status={filters.status})"
        )

    # Task 2.7: cross-encoder rerank (uses query text, not stripped search_text)
    if use_reranker and results:
        try:
            from core.reranker import rerank as _rerank
            results = _rerank(query, results, top_k=top_k)
        except Exception as e:
            logger.warning(f"[Hybrid] rerank failed: {e}, falling back to RRF order")
            results = results[:top_k]
    else:
        results = results[:top_k]

    logger.info(
        f"[Hybrid] query='{query[:30]}' → {len(results)} results "
        f"(dense={len(dense_results)}, sparse={len(sparse_results)}, "
        f"variants={len(queries_to_run)}, filtered={has_active_filter}, reranked={use_reranker})"
    )
    return results


# ============================================================
# Document Search (Uploaded files via RAG pipeline)
# ============================================================

def search_uploaded_documents(
    query: str,
    top_k: int = 5,
    min_score: float = 0.4,
) -> List[Dict]:
    """
    Search uploaded document chunks bằng dense embedding.
    
    Args:
        query: User query
        top_k: Số kết quả
        min_score: Ngưỡng similarity
        
    Returns:
        List document chunks matching query
    """
    if not query or not query.strip():
        return []
    
    try:
        from core.document_ingestion import search_document_chunks
    except ImportError:
        logger.warning("Document ingestion module not available")
        return []
    
    query_vector = EmbeddingModel.encode_query(query)
    if not query_vector:
        return []
    
    results = search_document_chunks(
        query_embedding=query_vector,
        top_k=top_k,
        min_similarity=min_score,
    )
    
    # Normalize format
    formatted = []
    for r in results:
        formatted.append({
            "source": "uploaded_document",
            "filename": r.get("filename", ""),
            "file_type": r.get("file_type", ""),
            "chunk_text": r.get("chunk_text", ""),
            "chunk_index": r.get("chunk_index", 0),
            "score": round(float(r.get("similarity", 0)), 4),
            "method": "document_dense",
        })
    
    logger.info(f"[DocSearch] query='{query[:30]}' → {len(formatted)} chunks")
    return formatted
