import psycopg2
import sys
sys.stdout.reconfigure(encoding='utf-8')

conn = psycopg2.connect('dbname=pacs_db user=pacs_user password=pacs_pass host=localhost')
cur = conn.cursor()

cur.execute("""
    SELECT r.id, r.conclusion, s.modality
    FROM diagnostic_reports r
    JOIN studies s ON r.study_id = s.id
    ORDER BY r.id
""")

for row in cur.fetchall():
    rid, conclusion, modality = row
    conclusion = (conclusion or "").strip()[:150]
    modality = modality or "?"
    print(f"#{rid:3d} [{modality:4s}] {conclusion}")

conn.close()
