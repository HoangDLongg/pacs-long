"""Bulk import DICOM files into Orthanc + PostgreSQL.

Same logic as POST /api/dicom/upload (patient upsert, Orthanc upload, study upsert,
auto-create patient account) but without the per-request rate limit and without the
per-file background AI analysis. Safe to re-run (idempotent).

Usage (from backend-v2):
    .\\venv\\Scripts\\python.exe scripts\\import_dicom.py ..\\dicom [--exclude dicom] [--workers 6]
"""
import argparse
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from io import BytesIO

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bcrypt
import psycopg2
import pydicom
import requests

from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS, ORTHANC_URL

ALLOWED_MODALITIES = ("CR", "CT", "MR", "US", "DX", "MG")
session = requests.Session()


def _date(raw):
    raw = str(raw or "").strip()
    if len(raw) == 8 and raw.isdigit():
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    return None


def _long(path):
    """Windows: bypass the 260-char MAX_PATH limit (DICOM UID folder names are long)."""
    p = os.path.abspath(path)
    if os.name == "nt" and not p.startswith("\\\\?\\"):
        p = "\\\\?\\" + p
    return p


def process_file(path):
    with open(_long(path), "rb") as f:
        data = f.read()
    ds = pydicom.dcmread(BytesIO(data), stop_before_pixels=True, force=True)

    def g(tag):
        v = getattr(ds, tag, "")
        return str(v).strip() if v else ""

    meta = {
        "patient_id": g("PatientID"),
        "patient_name": g("PatientName").replace("^", " ").strip(),
        "patient_sex": g("PatientSex"),
        "birth_date": _date(g("PatientBirthDate")),
        "study_uid": g("StudyInstanceUID"),
        "study_date": _date(g("StudyDate")) or _date(g("SeriesDate"))
        or _date(g("AcquisitionDate")) or _date(g("ContentDate")),
        "study_description": g("StudyDescription"),
        "modality": g("Modality"),
        "body_part": g("BodyPartExamined")[:50],
    }
    meta["patient_name"] = meta["patient_name"][:100]
    if not meta["patient_id"] or not meta["study_uid"]:
        return path, meta, None, "missing PatientID/StudyInstanceUID"

    r = session.post(f"{ORTHANC_URL}/instances", data=data,
                     headers={"Content-Type": "application/dicom"}, timeout=120)
    r.raise_for_status()
    return path, meta, r.json(), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--exclude", nargs="*", default=[], help="top-level folder names to skip")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    files = []
    for top in sorted(os.listdir(args.root)):
        if top in args.exclude:
            continue
        for dp, _, fns in os.walk(_long(os.path.join(args.root, top))):
            files += [os.path.join(dp, fn) for fn in fns if fn.lower().endswith(".dcm")]
    print(f"[IMPORT] {len(files)} .dcm files found", flush=True)

    studies = {}                      # study_uid -> meta (first seen)
    instances = defaultdict(set)      # study_uid -> orthanc instance ids
    orthanc_study = {}
    errors, stored, already = [], 0, 0
    t0 = time.time()

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(process_file, p) for p in files]
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                path, meta, res, err = fut.result()
                if err:
                    errors.append((path, err))
                else:
                    uid = meta["study_uid"]
                    studies.setdefault(uid, meta)
                    instances[uid].add(res.get("ID"))
                    orthanc_study[uid] = res.get("ParentStudy", "")
                    if res.get("Status") == "AlreadyStored":
                        already += 1
                    else:
                        stored += 1
            except Exception as e:
                errors.append(("?", str(e)[:200]))
            if i % 500 == 0 or i == len(futs):
                rate = i / max(time.time() - t0, 1e-6)
                print(f"[IMPORT] {i}/{len(futs)} files  ({rate:.1f} files/s, "
                      f"new={stored}, already={already}, errors={len(errors)})", flush=True)

    print(f"[IMPORT] Orthanc done. Writing {len(studies)} studies to PostgreSQL...", flush=True)
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE role='admin' ORDER BY id LIMIT 1")
    row = cur.fetchone()
    tech_id = row[0] if row else None

    patients_new = accounts_new = 0
    for uid, m in studies.items():
        cur.execute(
            """INSERT INTO patients (patient_id, full_name, gender, birth_date)
               VALUES (%s, %s, %s, %s) ON CONFLICT (patient_id) DO NOTHING RETURNING id""",
            (m["patient_id"], m["patient_name"] or m["patient_id"],
             m["patient_sex"] if m["patient_sex"] in ("M", "F") else None, m["birth_date"]))
        r = cur.fetchone()
        if r:
            patient_db_id = r[0]
            patients_new += 1
        else:
            cur.execute("SELECT id FROM patients WHERE patient_id=%s", (m["patient_id"],))
            patient_db_id = cur.fetchone()[0]

        cur.execute(
            """INSERT INTO studies (study_uid, patient_id, study_date, modality, body_part,
                                    description, technician_id, orthanc_id, num_instances)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (study_uid) DO UPDATE SET
                   orthanc_id = EXCLUDED.orthanc_id,
                   num_instances = EXCLUDED.num_instances""",
            (uid, patient_db_id, m["study_date"] or date.today().isoformat(),
             m["modality"] if m["modality"] in ALLOWED_MODALITIES else None,
             m["body_part"] or None, m["study_description"] or None, tech_id,
             orthanc_study.get(uid, ""), len(instances[uid])))

        cur.execute("SELECT 1 FROM users WHERE username=%s", (m["patient_id"],))
        if not cur.fetchone():
            pw = bcrypt.hashpw((m["patient_id"] + "@").encode(), bcrypt.gensalt()).decode()
            cur.execute(
                """INSERT INTO users (username, password_hash, full_name, role,
                                      linked_patient_id, must_change_password)
                   VALUES (%s,%s,%s,'patient',%s,TRUE)""",
                (m["patient_id"], pw, m["patient_name"] or m["patient_id"], patient_db_id))
            accounts_new += 1
    conn.commit()
    cur.close()
    conn.close()

    print(f"[IMPORT] DONE in {time.time() - t0:.0f}s: studies={len(studies)}, "
          f"new patients={patients_new}, new patient accounts={accounts_new}, "
          f"errors={len(errors)}", flush=True)
    for p, e in errors[:20]:
        print(f"  ERROR {p}: {e}")


if __name__ == "__main__":
    main()
