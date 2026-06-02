"""
reembed_all.py — Re-embed tat ca reports bang model hien tai (e5-large-medical-vn)
Fix: model mismatch giua embedding cu (e5-large goc) va model moi (fine-tuned)
"""
import sys, os, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor
from core.embeddings import EmbeddingModel

print("=" * 60)
print("  RE-EMBED: Cap nhat embedding bang model fine-tuned")
print("=" * 60)

# 1. Load model
print("\n[1/4] Loading embedding model...")
t0 = time.perf_counter()
model = EmbeddingModel.get_model()
from config import EMBEDDING_MODEL
print(f"  Model: {EMBEDDING_MODEL}")
print(f"  Loaded in {time.perf_counter() - t0:.1f}s")

# 2. Fetch all reports
conn = get_connection()
cur = conn.cursor(cursor_factory=RealDictCursor)

cur.execute("SELECT id, findings, conclusion FROM diagnostic_reports ORDER BY id")
reports = cur.fetchall()
print(f"\n[2/4] Found {len(reports)} reports to re-embed")

# 3. Batch encode
print("\n[3/4] Encoding...")
texts = []
ids = []
for r in reports:
    text = EmbeddingModel.make_report_text(r["findings"] or "", r["conclusion"] or "")
    if text.strip():
        texts.append(text)
        ids.append(r["id"])
    else:
        print(f"  SKIP report #{r['id']}: empty text")

t0 = time.perf_counter()
vectors = EmbeddingModel.encode_batch(texts)
t_encode = time.perf_counter() - t0
print(f"  Encoded {len(vectors)} reports in {t_encode:.1f}s ({t_encode/len(vectors)*1000:.0f}ms/report)")

# 4. Update DB
print("\n[4/4] Updating database...")
t0 = time.perf_counter()
updated = 0
for rid, vec in zip(ids, vectors):
    cur.execute(
        "UPDATE diagnostic_reports SET embedding = %s::vector WHERE id = %s",
        (str(vec), rid)
    )
    updated += 1

conn.commit()
t_db = time.perf_counter() - t0
print(f"  Updated {updated} rows in {t_db:.1f}s")

# 5. Verify - quick similarity test
print("\n--- Verification ---")
test_queries = [
    "ton thuong phoi dang mo kinh",
    "bong tim to kem dich mang phoi",
    "thoat vi dia dem cot song",
]

for q in test_queries:
    qvec = EmbeddingModel.encode_query(q)
    cur.execute("""
        SELECT r.id, LEFT(r.conclusion, 60) as conclusion,
               1 - (r.embedding <=> %s::vector) AS sim
        FROM diagnostic_reports r
        WHERE r.embedding IS NOT NULL
        ORDER BY r.embedding <=> %s::vector
        LIMIT 3
    """, (str(qvec), str(qvec)))
    rows = cur.fetchall()
    print(f"\n  Query: \"{q}\"")
    for row in rows:
        sim = float(row["sim"])
        flag = " OK" if sim >= 0.70 else " LOW"
        print(f"    #{row['id']} sim={sim:.4f}{flag} | {row['conclusion']}")

cur.close()
release_connection(conn)
print("\n[DONE] Re-embed hoan tat!")
