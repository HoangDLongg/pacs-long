"""Check embedding status in DB"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

conn = get_connection()
cur = conn.cursor(cursor_factory=RealDictCursor)

# 1. Total reports
cur.execute("SELECT COUNT(*) as total FROM diagnostic_reports")
total = cur.fetchone()["total"]

# 2. With embedding
cur.execute("SELECT COUNT(*) as cnt FROM diagnostic_reports WHERE embedding IS NOT NULL")
with_emb = cur.fetchone()["cnt"]

# 3. Without embedding
no_emb = total - with_emb

print(f"Total reports: {total}")
print(f"With embedding: {with_emb}")
print(f"Without embedding (NULL): {no_emb}")

if with_emb > 0:
    # Check dimension
    cur.execute("SELECT id, vector_dims(embedding) as dim FROM diagnostic_reports WHERE embedding IS NOT NULL LIMIT 5")
    rows = cur.fetchall()
    for row in rows:
        print(f"  Report ID={row['id']}: dim={row['dim']}")

    # Quick similarity test with current model
    print("\n--- Similarity test (current model) ---")
    from core.embeddings import EmbeddingModel
    test_query = "ton thuong phoi"
    qvec = EmbeddingModel.encode_query(test_query)
    print(f"Query vector dim: {len(qvec)}")

    cur.execute("""
        SELECT r.id, 1 - (r.embedding <=> %s::vector) AS sim
        FROM diagnostic_reports r
        WHERE r.embedding IS NOT NULL
        ORDER BY r.embedding <=> %s::vector
        LIMIT 10
    """, (str(qvec), str(qvec)))
    rows = cur.fetchall()
    for row in rows:
        sim = float(row["sim"])
        flag = " <<< BELOW 0.70 threshold" if sim < 0.70 else ""
        print(f"  Report ID={row['id']}: similarity={sim:.4f}{flag}")

    # Check what model was used (check config)
    from config import EMBEDDING_MODEL
    print(f"\nCurrent EMBEDDING_MODEL config: {EMBEDDING_MODEL}")
    print(f"Model exists on disk: {os.path.exists(EMBEDDING_MODEL)}")
else:
    print("\n*** NO EMBEDDINGS IN DATABASE ***")
    print("This is why dense search returns 0 results!")
    print("Need to run: python scripts/reseed_reports.py or embed all reports")

# Also check if findings/conclusion exist
cur.execute("SELECT COUNT(*) as cnt FROM diagnostic_reports WHERE findings IS NOT NULL AND findings != ''")
has_findings = cur.fetchone()["cnt"]
cur.execute("SELECT COUNT(*) as cnt FROM diagnostic_reports WHERE conclusion IS NOT NULL AND conclusion != ''")
has_conclusion = cur.fetchone()["cnt"]
print(f"\nReports with findings: {has_findings}/{total}")
print(f"Reports with conclusion: {has_conclusion}/{total}")

# Sample a few reports
cur.execute("SELECT id, LEFT(findings, 80) as f, LEFT(conclusion, 80) as c, (embedding IS NOT NULL) as has_emb FROM diagnostic_reports LIMIT 5")
rows = cur.fetchall()
print("\n--- Sample reports ---")
for row in rows:
    print(f"  ID={row['id']}: has_emb={row['has_emb']}, findings='{row['f']}', conclusion='{row['c']}'")

cur.close()
release_connection(conn)
