"""Check corpus coverage for viêm phổi thùy"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

conn = get_connection()
cur = conn.cursor(cursor_factory=RealDictCursor)

# Check corpus for pneumonia-related terms
terms = ["viêm phổi", "viêm", "thùy", "đông đặc", "phổi", "phế quản"]
print("=== Term coverage in corpus ===")
for t in terms:
    cur.execute("SELECT COUNT(*) as cnt FROM diagnostic_reports WHERE findings ILIKE %s OR conclusion ILIKE %s",
                (f"%{t}%", f"%{t}%"))
    cnt = cur.fetchone()["cnt"]
    print(f'  "{t}": {cnt} reports')

# Show all lung-related conclusions
print("\n=== All reports with 'phoi' in conclusion ===")
cur.execute("SELECT id, LEFT(conclusion, 120) as c FROM diagnostic_reports WHERE conclusion ILIKE '%phổi%' ORDER BY id")
for r in cur.fetchall():
    print(f"  #{r['id']}: {r['c']}")

# Check total unique conclusions
print("\n=== Unique conclusion patterns ===")
cur.execute("SELECT DISTINCT LEFT(conclusion, 80) as c, COUNT(*) as cnt FROM diagnostic_reports GROUP BY LEFT(conclusion, 80) ORDER BY cnt DESC LIMIT 20")
for r in cur.fetchall():
    print(f"  x{r['cnt']}: {r['c']}")

# Test diacritics restoration
print("\n=== Diacritics test ===")
from core.embeddings import restore_diacritics
for q in ["viem phoi thuy phai", "viem phoi", "dong dac thuy phai"]:
    print(f'  "{q}" -> "{restore_diacritics(q)}"')

cur.close()
release_connection(conn)
