"""Test similarity with Vietnamese diacritics vs without"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.embeddings import EmbeddingModel
from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

model = EmbeddingModel.get_model()
conn = get_connection()
cur = conn.cursor(cursor_factory=RealDictCursor)

def test_queries(label, queries):
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")
    for q in queries:
        qvec = EmbeddingModel.encode_query(q)
        cur.execute("""
            SELECT r.id, LEFT(r.conclusion, 70) as conclusion,
                   1 - (r.embedding <=> %s::vector) AS sim
            FROM diagnostic_reports r
            WHERE r.embedding IS NOT NULL
            ORDER BY r.embedding <=> %s::vector
            LIMIT 3
        """, (str(qvec), str(qvec)))
        rows = cur.fetchall()
        print(f'\nQuery: "{q}"')
        for row in rows:
            sim = float(row["sim"])
            if sim >= 0.50: flag = " PASS"
            elif sim >= 0.30: flag = " MARGINAL"
            else: flag = " FAIL"
            print(f"  #{row['id']} sim={sim:.4f}{flag} | {row['conclusion']}")

test_queries("WITHOUT DIACRITICS (khong dau)", [
    "ton thuong phoi dang mo kinh",
    "bong tim to kem dich mang phoi",
    "thoat vi dia dem cot song",
    "viem phoi thuy phai",
    "gay xuong suon ben trai",
])

test_queries("WITH DIACRITICS (co dau)", [
    "tổn thương phổi dạng mờ kính",
    "bóng tim to kèm dịch màng phổi",
    "thoát vị đĩa đệm cột sống",
    "viêm phổi thùy phải",
    "gãy xương sườn bên trái",
])

cur.close()
release_connection(conn)
print("\n[DONE]")
