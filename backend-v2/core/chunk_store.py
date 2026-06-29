"""
core/chunk_store.py — Store / search section chunks in chatbot_embeddings.

Single storage for PDF upload, report ingest, and chat document upload.
"""

import json
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def store_section_chunks(
    chunks: List[Dict],
    *,
    source: str,
    metadata_base: Dict[str, Any],
    dedupe_metadata_key: str,
    dedupe_metadata_value: str,
) -> Dict:
    """
    Persist section chunks to chatbot_embeddings.

    Deletes prior rows with same source + metadata dedupe key before insert.
    """
    if not chunks:
        return {"total_chunks": 0, "embedded_chunks": 0}

    from database.connection import get_connection, release_connection
    from core.embeddings import EmbeddingModel

    chunk_texts = [c["content"] for c in chunks]
    vectors: List = []
    try:
        vectors = EmbeddingModel.encode_batch(chunk_texts)
    except Exception as e:
        logger.error("[ChunkStore] embed batch failed: %s", e)
        vectors = [None] * len(chunks)

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "DELETE FROM chatbot_embeddings WHERE source = %s AND metadata->>%s = %s",
            (source, dedupe_metadata_key, str(dedupe_metadata_value)),
        )

        embedded = 0
        for i, chunk in enumerate(chunks):
            vec = vectors[i] if i < len(vectors) else None
            meta = {
                **metadata_base,
                "section": chunk.get("section", "general"),
                "chunk_index": i,
            }
            if vec is not None:
                embedded += 1
            cur.execute(
                "INSERT INTO chatbot_embeddings (content, chunk_index, source, metadata, embedding) "
                "VALUES (%s, %s, %s, %s, %s::vector)",
                (
                    chunk["content"],
                    i,
                    source,
                    json.dumps(meta, ensure_ascii=False),
                    str(vec) if vec is not None else None,
                ),
            )
        conn.commit()
        logger.info(
            "[ChunkStore] %s/%s: %d chunks (%d embedded)",
            source,
            dedupe_metadata_value,
            len(chunks),
            embedded,
        )
        return {"total_chunks": len(chunks), "embedded_chunks": embedded}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        release_connection(conn)


def search_section_chunks(
    query_embedding: List[float],
    *,
    top_k: int = 5,
    min_similarity: float = 0.4,
    sources: Optional[List[str]] = None,
) -> List[Dict]:
    """Vector search on chatbot_embeddings (upload + report chunks)."""
    if not query_embedding:
        return []

    from database.connection import get_connection, release_connection
    from psycopg2.extras import RealDictCursor

    srcs = sources or ["upload", "report"]
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        embedding_str = f"[{','.join(str(x) for x in query_embedding)}]"
        cur.execute(
            """
            SELECT
                id,
                content AS chunk_text,
                chunk_index,
                source,
                metadata,
                1 - (embedding <=> %s::vector) AS similarity
            FROM chatbot_embeddings
            WHERE source = ANY(%s)
              AND embedding IS NOT NULL
              AND 1 - (embedding <=> %s::vector) >= %s
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (embedding_str, srcs, embedding_str, min_similarity, embedding_str, top_k),
        )
        rows = cur.fetchall()
        results = []
        for r in rows:
            meta = r.get("metadata") or {}
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except Exception:
                    meta = {}
            results.append({
                "id": r["id"],
                "chunk_text": r["chunk_text"],
                "chunk_index": r["chunk_index"],
                "similarity": float(r["similarity"]),
                "filename": meta.get("filename") or f"report_{meta.get('report_id', '?')}",
                "file_type": r.get("source", "upload"),
                "section": meta.get("section", "general"),
            })
        return results
    except Exception as e:
        logger.error("[ChunkStore] search failed: %s", e)
        return []
    finally:
        cur.close()
        release_connection(conn)
