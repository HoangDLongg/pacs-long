"""Quick diagnostic: DB + Orthanc counts."""
import json
import requests
import psycopg2
from psycopg2.extras import RealDictCursor

DB = "host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass"
ORTHANC = "http://localhost:8042"

print("=== PostgreSQL ===")
conn = psycopg2.connect(DB)
cur = conn.cursor(cursor_factory=RealDictCursor)
for t in ["patients", "studies", "diagnostic_reports", "users"]:
    cur.execute(f"SELECT COUNT(*) AS c FROM {t}")
    print(f"  {t}: {cur.fetchone()['c']}")

cur.execute("SELECT COUNT(*) AS c FROM patients WHERE patient_id LIKE 'VN%'")
print(f"  patients VN%: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) AS c FROM patients WHERE patient_id LIKE 'P00%'")
print(f"  patients P00%: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) AS c FROM diagnostic_reports WHERE embedding IS NOT NULL")
print(f"  reports with embedding: {cur.fetchone()['c']}")

cur.execute("""
    SELECT LEFT(p.patient_id, 4) AS prefix, COUNT(*) AS c
    FROM patients p GROUP BY 1 ORDER BY c DESC LIMIT 10
""")
print("  patient_id prefixes:")
for r in cur.fetchall():
    print(f"    {r['prefix']}: {r['c']}")

cur.close()
conn.close()

print("\n=== Orthanc ===")
try:
    stats = requests.get(f"{ORTHANC}/statistics", timeout=10).json()
    print(f"  CountPatients: {stats.get('CountPatients')}")
    print(f"  CountStudies: {stats.get('CountStudies')}")
    print(f"  CountSeries: {stats.get('CountSeries')}")
    print(f"  CountInstances: {stats.get('CountInstances')}")
    print(f"  TotalDiskSizeMB: {round(stats.get('TotalDiskSizeMB', 0), 1)}")
except Exception as e:
    print(f"  ERROR: {e}")
