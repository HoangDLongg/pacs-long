"""
_full_rollback.py — Khoi phuc DB ve trang thai ban dau (truoc khi upload 380 DICOM)

Trang thai ban dau:
  - 3 patients (P001001, P001002, P001003)
  - 5 studies
  - 7 users (admin, dr.nam, dr.lan, tech.hung, tech.mai, P001001, P001002)
  - 75 reports (tu reports_data.json, co embedding)

Script nay:
  1. Xoa TOAN BO data moi (diagnostic_reports, studies, users, patients)
  2. Re-seed data goc tu seed_data.py
  3. Khoi phuc 75 reports tu reports_data.json
  4. Khong xoa Orthanc (chi xoa PostgreSQL)
"""
import os
import sys
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from psycopg2.extras import RealDictCursor
from core.auth_utils import AuthUtils
from database.connection import get_connection, release_connection

DB_CONN = "host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass"


def main():
    print("=" * 60)
    print("  FULL ROLLBACK - Khoi phuc ve trang thai ban dau")
    print("=" * 60)

    conn = psycopg2.connect(DB_CONN)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # === STEP 0: Count before ===
    print("\n[BEFORE]")
    for t in ["patients", "studies", "diagnostic_reports", "users"]:
        cur.execute(f"SELECT COUNT(*) as c FROM {t}")
        print(f"  {t}: {cur.fetchone()['c']}")

    # === STEP 1: Xoa TOAN BO data ===
    print("\n[1/4] Xoa toan bo data...")
    cur.execute("DELETE FROM diagnostic_reports")
    print(f"  Deleted reports: {cur.rowcount}")
    cur.execute("DELETE FROM studies")
    print(f"  Deleted studies: {cur.rowcount}")
    cur.execute("DELETE FROM users")
    print(f"  Deleted users: {cur.rowcount}")
    cur.execute("DELETE FROM patients")
    print(f"  Deleted patients: {cur.rowcount}")
    conn.commit()

    # === STEP 2: Re-seed data goc (tu seed_data.py) ===
    print("\n[2/4] Re-seed data goc...")

    # Staff users
    staff = [
        ("admin",      "admin123",   "Quan tri vien",       "admin",       None),
        ("dr.nam",     "doctor123",  "BS. Nguyen Van Nam",  "doctor",      None),
        ("dr.lan",     "doctor123",  "BS. Tran Thi Lan",    "doctor",      None),
        ("tech.hung",  "tech123",    "KTV. Le Van Hung",    "technician",  None),
        ("tech.mai",   "tech123",    "KTV. Pham Thi Mai",   "technician",  None),
    ]

    for username, password, full_name, role, linked in staff:
        ph = AuthUtils.hash_password(password)
        cur.execute("""
            INSERT INTO users (username, password_hash, full_name, role, linked_patient_id)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (username) DO NOTHING
        """, (username, ph, full_name, role, linked))
        print(f"  [{role}] {username}")

    # Patients
    patients = [
        ("P001001", "Nguyen Thi Hoa",  "1985-03-12", "F", "0901111111"),
        ("P001002", "Tran Van Minh",   "1970-07-24", "M", "0902222222"),
        ("P001003", "Le Thi Bich",     "1990-11-05", "F", "0903333333"),
    ]

    patient_ids = {}
    for pid, name, bdate, gender, phone in patients:
        cur.execute("""
            INSERT INTO patients (patient_id, full_name, birth_date, gender, phone)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (patient_id) DO UPDATE SET full_name = EXCLUDED.full_name
            RETURNING id
        """, (pid, name, bdate, gender, phone))
        db_id = cur.fetchone()["id"]
        patient_ids[pid] = db_id
        print(f"  Patient: {pid} / {name}")

    # Patient accounts
    patient_accounts = [
        ("P001001", "Nguyen Thi Hoa"),
        ("P001002", "Tran Van Minh"),
    ]
    for pid, name in patient_accounts:
        ph = AuthUtils.hash_password(f"{pid}@")
        linked = patient_ids.get(pid)
        cur.execute("""
            INSERT INTO users (username, password_hash, full_name, role, linked_patient_id)
            VALUES (%s, %s, %s, 'patient', %s)
            ON CONFLICT (username) DO NOTHING
        """, (pid, ph, name, linked))
        print(f"  [patient] {pid}")

    # Lay technician id
    cur.execute("SELECT id FROM users WHERE username = 'tech.hung'")
    tech_row = cur.fetchone()
    tech_id = tech_row["id"] if tech_row else None

    # Studies
    studies_data = [
        ("1.2.3.4.001", "P001001", "2026-04-01", "CT", "Chest", "CT Nguc thang",       "PENDING"),
        ("1.2.3.4.002", "P001001", "2026-03-20", "MR", "Brain", "MRI Nao khong thuoc", "REPORTED"),
        ("1.2.3.4.003", "P001002", "2026-04-05", "CT", "Abdomen","CT Bung co thuoc",   "PENDING"),
        ("1.2.3.4.004", "P001002", "2026-02-14", "CR", "Chest", "X-Quang Nguc thang",  "VERIFIED"),
        ("1.2.3.4.005", "P001003", "2026-04-07", "US", "Abdomen","Sieu am Bung tong quat","PENDING"),
    ]

    for study_uid, pid, date, modality, body_part, desc, status in studies_data:
        pt_id = patient_ids.get(pid)
        if not pt_id:
            continue
        cur.execute("""
            INSERT INTO studies (study_uid, patient_id, study_date, modality,
                                 body_part, description, status, technician_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (study_uid) DO NOTHING
        """, (study_uid, pt_id, date, modality, body_part, desc, status, tech_id))
        print(f"  Study: {study_uid} - {pid} - {modality}")

    conn.commit()
    print("  Seed data goc: OK")

    # === STEP 3: Khoi phuc 75 reports ===
    print("\n[3/4] Khoi phuc 75 reports...")

    reports_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports_data.json")
    if os.path.exists(reports_file):
        with open(reports_file, "r", encoding="utf-8") as f:
            reports = json.load(f)
        print(f"  Loaded {len(reports)} reports from reports_data.json")

        # Lay study IDs hien co
        cur.execute("SELECT id FROM studies ORDER BY id")
        study_ids = [r["id"] for r in cur.fetchall()]

        # Lay doctor IDs
        cur.execute("SELECT id FROM users WHERE role IN ('doctor', 'admin')")
        doctor_ids = [r["id"] for r in cur.fetchall()] or [1]

        imported = 0
        for i, report in enumerate(reports):
            if not study_ids:
                # Het study thi dung
                break

            # Round-robin study assignment
            study_id = study_ids[i % len(study_ids)]
            doctor_id = doctor_ids[i % len(doctor_ids)]

            findings = report.get("findings", "")
            conclusion = report.get("conclusion", "")
            recommendation = report.get("recommendation", "")

            try:
                cur.execute("""
                    INSERT INTO diagnostic_reports (study_id, doctor_id, findings, conclusion, recommendation)
                    VALUES (%s, %s, %s, %s, %s)
                """, (study_id, doctor_id, findings, conclusion, recommendation))
                imported += 1
            except Exception as e:
                conn.rollback()
                # Skip duplicate study_id
                continue

        conn.commit()
        print(f"  Imported: {imported} reports")
    else:
        print(f"  WARNING: {reports_file} not found, skipping reports")

    # === STEP 4: Update study status ===
    print("\n[4/4] Update study status...")
    cur.execute("""
        UPDATE studies SET status = 'REPORTED'
        WHERE id IN (SELECT study_id FROM diagnostic_reports)
    """)
    print(f"  Updated {cur.rowcount} studies to REPORTED")
    conn.commit()

    # === VERIFY ===
    print("\n[AFTER]")
    for t in ["patients", "studies", "diagnostic_reports", "users"]:
        cur.execute(f"SELECT COUNT(*) as c FROM {t}")
        print(f"  {t}: {cur.fetchone()['c']}")

    cur.execute("SELECT COUNT(*) as c FROM diagnostic_reports WHERE embedding IS NOT NULL")
    print(f"  reports with embedding: {cur.fetchone()['c']}")

    cur.close()
    conn.close()
    print("\n" + "=" * 60)
    print("  ROLLBACK HOAN TAT!")
    print("  Luu y: Orthanc van giu data DICOM cu (khong anh huong)")
    print("  Embedding can re-run: python scripts/embed_existing.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
