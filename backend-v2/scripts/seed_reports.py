"""
seed_reports.py -- Tai bao cao y te tieng Viet tu VNMedical_bv175
va gan vao studies DUNG theo modality (X-quang nguc / CT nao).

Chi seed 300 reports, 80 studies con lai khong co bao cao.
"""
import sys
import os
import random

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONN = "host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass"

REPORTS_TARGET = 300

# Keywords de phan loai bao cao
CHEST_KW = ["phoi", "nguc", "tim", "trung that", "mang phoi", "x-quang", "lung",
            "rib", "suon", "hoan", "pha", "cung dong mach", "khi quan",
            "phe quan", "bong tim", "dong mach chu"]
BRAIN_KW = ["nao", "so", "mach mau nao", "xuat huyet", "nhi thung",
            "brain", "skull", "thung nao", "man nao", "nao that",
            "cau nao", "tieu nao", "than nao", "duong giua"]


def classify_report(text):
    """Phan loai bao cao: chest / brain / unknown"""
    t = text.lower()
    chest_score = sum(1 for kw in CHEST_KW if kw in t)
    brain_score = sum(1 for kw in BRAIN_KW if kw in t)
    if chest_score > brain_score and chest_score > 0:
        return "chest"
    elif brain_score > chest_score and brain_score > 0:
        return "brain"
    return "unknown"


def get_studies_without_reports(conn):
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("""
        SELECT s.id, s.modality, s.body_part, s.description
        FROM studies s
        LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
        WHERE dr.id IS NULL
        ORDER BY s.id
    """)
    studies = cur.fetchall()
    cur.close()
    return studies


def get_doctor_ids(conn):
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id FROM users WHERE role IN ('doctor', 'admin')")
    doctors = [r["id"] for r in cur.fetchall()]
    cur.close()
    return doctors if doctors else [1]


def download_reports(max_reports=500):
    """Tai text tu VNMedical_bv175 (streaming, chi text)"""
    try:
        from datasets import load_dataset
    except ImportError:
        print("[ERROR] Can cai: pip install datasets")
        sys.exit(1)

    print("[1/3] Dang tai VNMedical_bv175 (chi text, streaming)...")

    ds = load_dataset(
        "MilitaryHospital175/VNMedical_bv175",
        split="train",
        streaming=True,
    )

    chest_reports = []
    brain_reports = []
    other_reports = []

    for i, row in enumerate(ds):
        if len(chest_reports) + len(brain_reports) >= max_reports:
            break

        findings = row.get("findings") or row.get("Findings") or ""
        impressions = row.get("impressions") or row.get("Impressions") or row.get("impression") or ""

        if not findings.strip() and not impressions.strip():
            continue

        report = {
            "findings": findings.strip(),
            "conclusion": impressions.strip(),
        }

        # Phan loai
        full_text = findings + " " + impressions
        cat = classify_report(full_text)

        if cat == "chest":
            chest_reports.append(report)
        elif cat == "brain":
            brain_reports.append(report)
        else:
            other_reports.append(report)

        if (i + 1) % 100 == 0:
            print(f"  ... {i+1} rows | chest={len(chest_reports)} brain={len(brain_reports)} other={len(other_reports)}")

    print(f"[1/3] Hoan tat: chest={len(chest_reports)}, brain={len(brain_reports)}, other={len(other_reports)}")
    return chest_reports, brain_reports, other_reports


def seed_reports(conn, studies, chest_reps, brain_reps, other_reps, doctor_ids, target=300):
    cur = conn.cursor()
    inserted = 0

    # Tach studies theo modality
    chest_studies = [s for s in studies if s["modality"] == "CR" or (s.get("body_part") or "").upper() == "CHEST"]
    brain_studies = [s for s in studies if s["modality"] == "CT" or (s.get("body_part") or "").upper() == "HEAD"]
    other_studies = [s for s in studies if s not in chest_studies and s not in brain_studies]

    random.shuffle(chest_reps)
    random.shuffle(brain_reps)
    random.shuffle(other_reps)

    # Tinh so luong: chia deu target cho 2 loai
    chest_target = min(len(chest_studies), len(chest_reps), target // 2 + 50)
    brain_target = min(len(brain_studies), len(brain_reps), target - chest_target)
    # Bo sung tu other neu thieu
    remaining = target - chest_target - brain_target

    pairs = []
    for i in range(chest_target):
        pairs.append((chest_studies[i], chest_reps[i]))
    for i in range(brain_target):
        pairs.append((brain_studies[i], brain_reps[i]))
    # Gan other reports cho studies con lai
    other_idx = 0
    for s in other_studies[:remaining]:
        if other_idx < len(other_reps):
            pairs.append((s, other_reps[other_idx]))
            other_idx += 1

    random.shuffle(pairs)

    for study, report in pairs:
        if inserted >= target:
            break

        doctor_id = random.choice(doctor_ids)
        recommendation = "Theo doi dinh ky, chup lai sau 3-6 thang neu can."
        c = report["conclusion"].lower()
        if "u" in c or "khoi" in c:
            recommendation = "De nghi chup CT co tiem thuoc can quang de danh gia them."
        elif "viem" in c:
            recommendation = "De nghi dieu tri noi khoa va tai kham sau 2 tuan."

        try:
            cur.execute("""
                INSERT INTO diagnostic_reports (study_id, doctor_id, findings, conclusion, recommendation)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (study_id) DO NOTHING
            """, (
                study["id"],
                doctor_id,
                report["findings"],
                report["conclusion"],
                recommendation,
            ))
            cur.execute(
                "UPDATE studies SET status = 'REPORTED' WHERE id = %s AND status = 'PENDING'",
                (study["id"],)
            )
            inserted += 1
        except Exception as e:
            print(f"  [WARN] Study {study['id']}: {e}")
            conn.rollback()
            continue

    conn.commit()
    cur.close()
    return inserted


def main():
    print("=" * 60)
    print("  PACS++ -- Seed Diagnostic Reports")
    print("=" * 60)

    conn = psycopg2.connect(DB_CONN)
    studies = get_studies_without_reports(conn)
    doctor_ids = get_doctor_ids(conn)

    print(f"\n[DB] Studies chua co bao cao: {len(studies)}")
    print(f"[DB] Doctor IDs: {doctor_ids}")

    if not studies:
        print("[OK] Tat ca studies da co bao cao.")
        conn.close()
        return

    # Count modalities
    chest_count = sum(1 for s in studies if s["modality"] == "CR")
    brain_count = sum(1 for s in studies if s["modality"] == "CT")
    print(f"[DB] Chest (CR): {chest_count}, Brain (CT): {brain_count}")

    # Download
    max_dl = min(len(studies) + 100, 600)
    chest_reps, brain_reps, other_reps = download_reports(max_reports=max_dl)

    if not chest_reps and not brain_reps and not other_reps:
        print("[ERROR] Khong tai duoc bao cao")
        conn.close()
        return

    # Seed
    print(f"\n[2/3] Dang seed {REPORTS_TARGET} bao cao (matched by modality)...")
    inserted = seed_reports(conn, studies, chest_reps, brain_reps, other_reps,
                           doctor_ids, target=REPORTS_TARGET)

    # Verify
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT COUNT(*) as total FROM diagnostic_reports")
    total = cur.fetchone()["total"]
    cur.execute("SELECT COUNT(*) as no_report FROM studies s LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id WHERE dr.id IS NULL")
    no_report = cur.fetchone()["no_report"]
    cur.close()

    print(f"\n[3/3] Ket qua:")
    print(f"  Da insert: {inserted} bao cao")
    print(f"  Tong reports trong DB: {total}")
    print(f"  Studies khong co bao cao: {no_report}")

    conn.close()
    print("\n[DONE] Seed hoan tat!")


if __name__ == "__main__":
    main()
