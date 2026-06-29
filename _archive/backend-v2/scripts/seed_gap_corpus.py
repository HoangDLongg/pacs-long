"""
seed_gap_corpus.py — Seed reports cho domain gap (W4-02 lite)

Tải text từ VNMedical_bv175, lọc theo keyword gap, gắn vào studies chưa có báo cáo.
Sau chạy: python scripts/embed_existing.py && python -m scripts._probe_gold_keywords

Usage:
    cd backend-v2
    python -m scripts.seed_gap_corpus
    python -m scripts.seed_gap_corpus --dry-run
"""

import argparse
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONN = "host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass"

# Domain gap → keywords (any match in findings+conclusion)
GAPS = [
    {"name": "pneumonia", "keywords": ["viêm phổi", "đông đặc phổi", "pneumonia", "consolidation"], "max": 10, "modality": "CR"},
    {"name": "brain_hemorrhage", "keywords": ["xuất huyết não", "chảy máu não", "hemorrhage brain", "intracranial hemorrhage"], "max": 6, "modality": "CT"},
    {"name": "stroke", "keywords": ["nhồi máu não", "thiếu máu não", "ischemic stroke", "infarct"], "max": 5, "modality": "CT"},
    {"name": "atelectasis", "keywords": ["xẹp phổi", "atelectasis", "đông vững phổi"], "max": 4, "modality": "CR"},
    {"name": "bronchiectasis", "keywords": ["giãn phế quản", "bronchiectasis"], "max": 4, "modality": "CR"},
    {"name": "bone_met", "keywords": ["di căn xương", "tổn thương xương", "bone metastasis"], "max": 5, "modality": None},
    {"name": "prostate", "keywords": ["tuyến tiền liệt", "prostate"], "max": 4, "modality": None},
    {"name": "pulmonary_edema", "keywords": ["phù phổi", "pulmonary edema"], "max": 4, "modality": "CR"},
    {"name": "coronary", "keywords": ["động mạch vành", "hẹp động mạch vành", "coronary stenosis"], "max": 4, "modality": None},
    {"name": "en_lung", "keywords": ["nodule lung", "lung nodule", "pulmonary nodule"], "max": 5, "modality": "CR"},
]

random.seed(42)


def _match_gap(text: str) -> str | None:
    t = text.lower()
    for gap in GAPS:
        for kw in gap["keywords"]:
            if kw.lower() in t:
                return gap["name"]
    return None


def get_studies_without_reports(conn, modality: str | None = None):
    cur = conn.cursor(cursor_factory=RealDictCursor)
    sql = """
        SELECT s.id, s.modality, s.body_part, s.description
        FROM studies s
        LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
        WHERE dr.id IS NULL
    """
    params = []
    if modality:
        sql += " AND s.modality = %s"
        params.append(modality)
    sql += " ORDER BY s.id"
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    return rows


def get_doctor_ids(conn):
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id FROM users WHERE role IN ('doctor', 'admin')")
    doctors = [r["id"] for r in cur.fetchall()]
    cur.close()
    return doctors if doctors else [1]


def download_gap_reports(max_scan: int = 8000):
    try:
        from datasets import load_dataset
    except ImportError:
        print("[ERROR] pip install datasets")
        sys.exit(1)

    print(f"[1/3] Streaming VNMedical_bv175 (max {max_scan} rows)...")
    ds = load_dataset("MilitaryHospital175/VNMedical_bv175", split="train", streaming=True)

    buckets: dict[str, list] = {g["name"]: [] for g in GAPS}

    for i, row in enumerate(ds):
        if i >= max_scan:
            break
        if all(len(buckets[g["name"]]) >= g["max"] for g in GAPS):
            break

        findings = (row.get("findings") or row.get("Findings") or "").strip()
        impressions = (
            row.get("impressions") or row.get("Impressions") or row.get("impression") or ""
        ).strip()
        if not findings and not impressions:
            continue

        full = f"{findings} {impressions}"
        gap_name = _match_gap(full)
        if not gap_name:
            continue
        gap_cfg = next(g for g in GAPS if g["name"] == gap_name)
        if len(buckets[gap_name]) >= gap_cfg["max"]:
            continue

        buckets[gap_name].append({
            "findings": findings,
            "conclusion": impressions,
            "gap": gap_name,
        })

        if (i + 1) % 500 == 0:
            filled = {k: len(v) for k, v in buckets.items() if v}
            print(f"  ... {i+1} rows | filled gaps: {filled}")

    total = sum(len(v) for v in buckets.values())
    print(f"[1/3] Collected {total} reports: " + ", ".join(f"{k}={len(v)}" for k, v in buckets.items() if v))
    return buckets


def insert_reports(conn, buckets: dict, dry_run: bool = False) -> int:
    doctor_ids = get_doctor_ids(conn)
    inserted = 0
    cur = conn.cursor()

    for gap in GAPS:
        reps = buckets.get(gap["name"], [])
        if not reps:
            continue
        studies = get_studies_without_reports(conn, gap.get("modality"))
        if not studies and gap.get("modality"):
            studies = get_studies_without_reports(conn, None)
        random.shuffle(studies)

        for report in reps:
            if not studies:
                print(f"  [WARN] Het studies cho gap {gap['name']}")
                break
            study = studies.pop(0)
            if dry_run:
                print(f"  [DRY] {gap['name']} -> study {study['id']} ({study['modality']})")
                inserted += 1
                continue

            doctor_id = random.choice(doctor_ids)
            recommendation = "Theo dõi định kỳ, tái khám theo chỉ định."
            try:
                cur.execute(
                    """
                    INSERT INTO diagnostic_reports (study_id, doctor_id, findings, conclusion, recommendation)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (study_id) DO NOTHING
                    RETURNING id
                    """,
                    (study["id"], doctor_id, report["findings"], report["conclusion"], recommendation),
                )
                row = cur.fetchone()
                if row:
                    cur.execute(
                        "UPDATE studies SET status = 'REPORTED' WHERE id = %s",
                        (study["id"],),
                    )
                    inserted += 1
                    print(f"  [OK] #{row[0]} gap={gap['name']} study={study['id']}")
                conn.commit()
            except Exception as e:
                print(f"  [WARN] study {study['id']}: {e}")
                conn.rollback()

    cur.close()
    return inserted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--max-scan", type=int, default=8000)
    args = parser.parse_args()

    print("=" * 60)
    print("  PACS++ — Seed Gap Corpus (W4-02 lite)")
    print("=" * 60)

    buckets = download_gap_reports(max_scan=args.max_scan)
    total_avail = sum(len(v) for v in buckets.values())
    if total_avail == 0:
        print("[ERROR] Không tìm thấy report nào khớp gap keywords.")
        sys.exit(1)

    conn = psycopg2.connect(DB_CONN)
    free = len(get_studies_without_reports(conn))
    print(f"\n[DB] Studies chưa có báo cáo: {free}")

    print(f"\n[2/3] Insert {total_avail} reports...")
    n = insert_reports(conn, buckets, dry_run=args.dry_run)

    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT COUNT(*) AS c FROM diagnostic_reports")
    total = cur.fetchone()["c"]
    cur.close()
    conn.close()

    print(f"\n[3/3] Inserted: {n} | Total reports in DB: {total}")
    if not args.dry_run and n > 0:
        print("\nNext:")
        print("  python scripts/embed_existing.py")
        print("  python -m scripts._probe_gold_keywords")
        print("  python -m scripts.annotate_rag_gold --curate --force  # review then promote gold")


if __name__ == "__main__":
    main()
