import psycopg2
from psycopg2.extras import RealDictCursor
conn = psycopg2.connect("host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass")
cur = conn.cursor(cursor_factory=RealDictCursor)

# Check IDC patients
cur.execute("SELECT p.patient_id, p.full_name, s.modality, s.study_date, s.description FROM patients p JOIN studies s ON s.patient_id = p.id WHERE p.patient_id LIKE 'IDC%%' ORDER BY p.patient_id LIMIT 10")
rows = cur.fetchall()
print(f"IDC patients in studies: {len(rows)}")
for r in rows:
    desc = (r["description"] or "")[:35]
    print(f"  {r['patient_id']} | {r['full_name']:<25} | {r['modality']} | {r['study_date']} | {desc}")

cur.execute("SELECT COUNT(*) FROM patients WHERE patient_id LIKE 'IDC%%'")
print(f"\nTotal IDC patients: {cur.fetchone()['count']}")
cur.execute("SELECT COUNT(*) FROM studies s JOIN patients p ON s.patient_id=p.id WHERE p.patient_id LIKE 'IDC%%'")
print(f"Total IDC studies: {cur.fetchone()['count']}")

# Check worklist API query
cur.execute("SELECT COUNT(*) FROM studies")
print(f"\nTotal ALL studies: {cur.fetchone()['count']}")

cur.close()
conn.close()
