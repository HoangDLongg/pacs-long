"""Upload 380 DICOM files (da patch) len Orthanc + tao patient/study/account trong DB."""
import os
import sys
import json
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from core.dicom_parser import DicomParser
from core.orthanc_client import OrthancClient
from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

MANIFEST = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\prepare_manifest.json"


def upload_from_manifest():
    # Load manifest
    with open(MANIFEST, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    upload_count = manifest["upload"]  # 380
    files = manifest["files"][:upload_count]
    print(f"[UPLOAD] {len(files)} files from manifest")

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    count = 0
    errors = 0
    patients_created = set()
    start = time.time()

    for f_info in files:
        filepath = f_info["path"]
        if not os.path.exists(filepath):
            print(f"  SKIP: {filepath} not found")
            errors += 1
            continue

        try:
            with open(filepath, "rb") as fh:
                file_bytes = fh.read()

            # 1. Parse metadata
            metadata = DicomParser.parse(file_bytes)
            if not metadata["patient_id"] or not metadata["study_uid"]:
                errors += 1
                continue

            # 2. Upsert patient
            cursor.execute("""
                INSERT INTO patients (patient_id, full_name, gender)
                VALUES (%s, %s, %s)
                ON CONFLICT (patient_id) DO NOTHING
                RETURNING id
            """, (
                metadata["patient_id"],
                metadata["patient_name"] or f_info.get("name", metadata["patient_id"]),
                metadata["patient_sex"] if metadata["patient_sex"] in ("M", "F") else None
            ))
            result = cursor.fetchone()
            if result:
                patient_db_id = result["id"]
            else:
                cursor.execute("SELECT id FROM patients WHERE patient_id = %s",
                               (metadata["patient_id"],))
                patient_db_id = cursor.fetchone()["id"]

            # 3. Upload to Orthanc
            try:
                orthanc_result = OrthancClient.upload_dicom(file_bytes)
                orthanc_study_id = orthanc_result.get("ParentStudy", "")
            except Exception as oe:
                orthanc_study_id = ""
                # Orthanc reject (invalid UID) - still save to DB

            # 4. Upsert study
            cursor.execute("""
                INSERT INTO studies (study_uid, patient_id, study_date, modality, body_part,
                                   description, orthanc_id, num_instances)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 1)
                ON CONFLICT (study_uid) DO UPDATE SET
                    orthanc_id = EXCLUDED.orthanc_id,
                    num_instances = studies.num_instances + 1
            """, (
                metadata["study_uid"],
                patient_db_id,
                metadata["study_date"],
                metadata["modality"] if metadata["modality"] in ("CR", "CT", "MR", "US", "DX", "MG") else None,
                metadata["body_part"],
                metadata["study_description"],
                orthanc_study_id
            ))

            # 5. Auto-create patient account
            pid = metadata["patient_id"]
            if pid not in patients_created:
                cursor.execute("SELECT id FROM users WHERE username = %s", (pid,))
                if not cursor.fetchone():
                    pw_hash = AuthUtils.hash_password(pid + "@")
                    cursor.execute("""
                        INSERT INTO users (username, password_hash, full_name, role,
                                         linked_patient_id)
                        VALUES (%s, %s, %s, 'patient', %s)
                        ON CONFLICT (username) DO NOTHING
                    """, (pid, pw_hash,
                          metadata["patient_name"] or f_info.get("name", pid),
                          patient_db_id))
                patients_created.add(pid)

            count += 1
            if count % 50 == 0:
                conn.commit()
                elapsed = time.time() - start
                rate = count / elapsed if elapsed > 0 else 0
                print(f"  [{count}/{len(files)}] {rate:.0f} files/s")

        except Exception as e:
            conn.rollback()
            errors += 1
            if errors <= 10:
                print(f"  ERROR: {os.path.basename(filepath)}: {e}")

    conn.commit()
    elapsed = time.time() - start

    cursor.close()
    release_connection(conn)

    print(f"\n{'='*50}")
    print(f"  DONE!")
    print(f"  Files uploaded: {count}")
    print(f"  Errors: {errors}")
    print(f"  Patients created: {len(patients_created)}")
    print(f"  Time: {elapsed:.1f}s ({count/elapsed:.0f} files/s)" if elapsed > 0 else "")
    print(f"{'='*50}")
    print(f"\n  Next: python scripts/seed_reports.py")


if __name__ == "__main__":
    upload_from_manifest()
