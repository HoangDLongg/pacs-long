"""Rollback: xoa data VN moi, giu lai 75 data ban dau."""
import psycopg2
from psycopg2.extras import RealDictCursor

conn = psycopg2.connect("host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass")
cur = conn.cursor(cursor_factory=RealDictCursor)

# Count before
cur.execute("SELECT COUNT(*) as c FROM studies"); print(f"Before - Studies: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) as c FROM patients"); print(f"Before - Patients: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) as c FROM diagnostic_reports"); print(f"Before - Reports: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) as c FROM users"); print(f"Before - Users: {cur.fetchone()['c']}")

# Find new VN patient IDs
cur.execute("SELECT id FROM patients WHERE patient_id LIKE 'VN%'")
vn_patient_ids = [r["id"] for r in cur.fetchall()]
print(f"\nNew VN patients to delete: {len(vn_patient_ids)}")

if vn_patient_ids:
    # Delete reports linked to VN studies
    cur.execute("""
        DELETE FROM diagnostic_reports
        WHERE study_id IN (SELECT id FROM studies WHERE patient_id = ANY(%s))
    """, (vn_patient_ids,))
    print(f"  Deleted reports: {cur.rowcount}")

    # Delete studies
    cur.execute("DELETE FROM studies WHERE patient_id = ANY(%s)", (vn_patient_ids,))
    print(f"  Deleted studies: {cur.rowcount}")

    # Delete user accounts
    cur.execute("DELETE FROM users WHERE linked_patient_id = ANY(%s)", (vn_patient_ids,))
    print(f"  Deleted user accounts: {cur.rowcount}")

    # Delete patients
    cur.execute("DELETE FROM patients WHERE id = ANY(%s)", (vn_patient_ids,))
    print(f"  Deleted patients: {cur.rowcount}")

    conn.commit()

# Count after
cur.execute("SELECT COUNT(*) as c FROM studies"); print(f"\nAfter - Studies: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) as c FROM patients"); print(f"After - Patients: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) as c FROM diagnostic_reports"); print(f"After - Reports: {cur.fetchone()['c']}")
cur.execute("SELECT COUNT(*) as c FROM users"); print(f"After - Users: {cur.fetchone()['c']}")

cur.close()
conn.close()
print("\nDONE - Rolled back to original data")
