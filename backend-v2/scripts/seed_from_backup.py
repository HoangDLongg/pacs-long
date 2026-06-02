"""
seed_from_backup.py — Seed 75 reports tu reports_data.json vao DB
Match report voi study theo patient_name + modality/body_part
"""
import os
import sys
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONN = "host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass"


def main():
    print("=" * 60)
    print("  SEED REPORTS tu reports_data.json")
    print("=" * 60)

    conn = psycopg2.connect(DB_CONN)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # 1. Load reports_data.json
    reports_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports_data.json")
    with open(reports_file, "r", encoding="utf-8") as f:
        reports = json.load(f)
    print(f"\nLoaded {len(reports)} reports from reports_data.json")

    # 2. Lay studies + patient info
    cur.execute("""
        SELECT s.id as study_id, s.modality, s.body_part, s.description,
               p.full_name as patient_name, p.patient_id
        FROM studies s
        JOIN patients p ON s.patient_id = p.id
        ORDER BY s.id
    """)
    studies = cur.fetchall()
    print(f"Studies in DB: {len(studies)}")

    # 3. Lay doctor IDs
    cur.execute("SELECT id FROM users WHERE role IN ('doctor', 'admin') ORDER BY id")
    doctor_ids = [r["id"] for r in cur.fetchall()]
    if not doctor_ids:
        doctor_ids = [1]
    print(f"Doctors: {len(doctor_ids)}")

    # 4. Match report -> study by patient_name + description
    inserted = 0
    used_studies = set()

    for report in reports:
        rname = report.get("patient_name", "")
        rmod = report.get("modality", "")
        rbody = report.get("body_part", "")
        rdesc = report.get("description", "")

        # Tim study khop
        best_study = None
        for s in studies:
            if s["study_id"] in used_studies:
                continue
            # Match by patient name
            if s["patient_name"] != rname:
                continue
            # Match by description (best) or modality+body_part
            if rdesc and s["description"] and rdesc.lower() == s["description"].lower():
                best_study = s
                break
            if rmod and s["modality"] == rmod:
                if rbody and s["body_part"] and rbody.lower() == s["body_part"].lower():
                    best_study = s
                    break
                if not best_study:
                    best_study = s

        if not best_study:
            # Fallback: match by name only
            for s in studies:
                if s["study_id"] in used_studies:
                    continue
                if s["patient_name"] == rname:
                    best_study = s
                    break

        if not best_study:
            continue

        used_studies.add(best_study["study_id"])
        doctor_id = doctor_ids[inserted % len(doctor_ids)]

        findings = report.get("findings", "")
        conclusion = report.get("conclusion", "")
        recommendation = report.get("recommendation", "")

        try:
            cur.execute("""
                INSERT INTO diagnostic_reports (study_id, doctor_id, findings, conclusion, recommendation)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (study_id) DO NOTHING
            """, (best_study["study_id"], doctor_id, findings, conclusion, recommendation))

            if cur.rowcount > 0:
                cur.execute("UPDATE studies SET status = 'REPORTED' WHERE id = %s", (best_study["study_id"],))
                inserted += 1
        except Exception as e:
            conn.rollback()
            continue

    conn.commit()

    # 5. Verify
    cur.execute("SELECT COUNT(*) as c FROM diagnostic_reports")
    total = cur.fetchone()["c"]
    cur.execute("SELECT COUNT(*) as c FROM studies WHERE status = 'REPORTED'")
    reported = cur.fetchone()["c"]

    print(f"\nKet qua:")
    print(f"  Inserted: {inserted} reports")
    print(f"  Total reports: {total}")
    print(f"  Studies REPORTED: {reported}")
    print(f"  Studies PENDING: {len(studies) - reported}")

    cur.close()
    conn.close()
    print("\n[DONE]")


if __name__ == "__main__":
    main()
