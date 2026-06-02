"""scripts/_debug_dense.py — Print raw cosine similarity scores for dense search."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from core.embeddings import EmbeddingModel
from psycopg2.extras import RealDictCursor

QUERIES = ["u gan", "sỏi thận", "tổn thương phổi dạng nốt", "gan to nốt"]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    for q in QUERIES:
        v = EmbeddingModel.encode_query(q)
        print(f"\n=== Query: {q!r} (dim={len(v)}) ===")

        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT r.id, LEFT(r.conclusion, 80) AS concl,
                   1 - (r.embedding <=> %s::vector) AS sim
            FROM diagnostic_reports r
            WHERE r.embedding IS NOT NULL
            ORDER BY r.embedding <=> %s::vector
            LIMIT 5
            """,
            (str(v), str(v)),
        )
        for row in cur.fetchall():
            print(f"  id={row['id']:3d}  sim={float(row['sim']):.4f}  {row['concl']}")
        cur.close()
        release_connection(conn)


if __name__ == "__main__":
    main()
