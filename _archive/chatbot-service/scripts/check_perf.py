"""Check DB performance bottlenecks."""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.stdout.reconfigure(encoding='utf-8')

import psycopg2

DB = dict(host='localhost', port=5432, dbname='pacs_db', user='pacs_user', password='pacs_pass')

def main():
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()
    
    # 1. Check indexes
    print("=== INDEXES ===")
    cur.execute("""
        SELECT indexname, tablename 
        FROM pg_indexes 
        WHERE tablename IN ('diagnostic_reports', 'chatbot_embeddings', 'patients', 'studies')
        ORDER BY tablename, indexname
    """)
    for row in cur.fetchall():
        print(f"  {row[0]} on {row[1]}")
    
    # 2. Vector index
    print("\n=== VECTOR INDEXES ===")
    cur.execute("SELECT indexname, indexdef FROM pg_indexes WHERE indexdef LIKE '%%vector%%'")
    rows = cur.fetchall()
    if rows:
        for r in rows:
            print(f"  {r[0]}: {r[1][:100]}")
    else:
        print("  NO VECTOR INDEX FOUND!")
    
    # 3. Row counts
    print("\n=== ROW COUNTS ===")
    for t in ['diagnostic_reports', 'chatbot_embeddings', 'patients', 'studies']:
        cur.execute(f'SELECT COUNT(*) FROM {t}')
        print(f"  {t}: {cur.fetchone()[0]}")
    
    cur.execute('SELECT COUNT(*) FROM diagnostic_reports WHERE embedding IS NOT NULL')
    print(f"  reports with embedding: {cur.fetchone()[0]}")
    
    # 4. Test vector search speed
    print("\n=== VECTOR SEARCH SPEED ===")
    cur.execute("""
        SELECT dr.id, 1 - (dr.embedding <=> (SELECT embedding FROM diagnostic_reports WHERE embedding IS NOT NULL LIMIT 1)::vector) AS score
        FROM diagnostic_reports dr
        WHERE dr.embedding IS NOT NULL
        ORDER BY dr.embedding <=> (SELECT embedding FROM diagnostic_reports WHERE embedding IS NOT NULL LIMIT 1)::vector
        LIMIT 10
    """)
    t0 = time.time()
    cur.fetchall()
    print(f"  Vector search (no index): {(time.time()-t0)*1000:.0f}ms")
    
    # 5. Test BM25 speed
    print("\n=== BM25 SEARCH SPEED ===")
    t0 = time.time()
    cur.execute("""
        SELECT dr.id FROM diagnostic_reports dr
        JOIN studies s ON dr.study_id = s.id
        JOIN patients p ON s.patient_id = p.id
        WHERE dr.findings ILIKE '%%phổi%%' OR dr.conclusion ILIKE '%%phổi%%'
        LIMIT 10
    """)
    cur.fetchall()
    print(f"  BM25 ILIKE: {(time.time()-t0)*1000:.0f}ms")
    
    # 6. Check table sizes
    print("\n=== TABLE SIZES ===")
    for t in ['diagnostic_reports', 'chatbot_embeddings']:
        cur.execute(f"SELECT pg_size_pretty(pg_total_relation_size('{t}'))")
        print(f"  {t}: {cur.fetchone()[0]}")
    
    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
