"""Sync 2 studies thieu tu Orthanc vao PostgreSQL"""
import requests
import psycopg2
from psycopg2.extras import RealDictCursor

conn = psycopg2.connect("host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass")
cur = conn.cursor(cursor_factory=RealDictCursor)

# Lay study UIDs tu PostgreSQL
cur.execute("SELECT study_uid FROM studies")
pg_uids = set(r["study_uid"] for r in cur.fetchall())
print(f"PostgreSQL studies: {len(pg_uids)}")

# Lay studies tu Orthanc
orthanc_studies = requests.get("http://localhost:8042/studies").json()
print(f"Orthanc studies: {len(orthanc_studies)}")

missing = 0
for oid in orthanc_studies:
    info = requests.get(f"http://localhost:8042/studies/{oid}").json()
    main = info.get("MainDicomTags", {})
    study_uid = main.get("StudyInstanceUID", "")

    if study_uid not in pg_uids:
        missing += 1
        pid_tag = info.get("PatientMainDicomTags", {}).get("PatientID", "")
        mod = main.get("ModalitiesInStudy", "")
        desc = main.get("StudyDescription", "")
        date_raw = main.get("StudyDate", "")
        date = f"{date_raw[:4]}-{date_raw[4:6]}-{date_raw[6:8]}" if len(date_raw) == 8 else None

        # Find patient DB id
        cur.execute("SELECT id FROM patients WHERE patient_id = %s", (pid_tag,))
        row = cur.fetchone()
        if not row:
            print(f"  SKIP {study_uid} - patient {pid_tag} not in DB")
            continue
        patient_db_id = row["id"]

        # Determine modality (first one)
        modality = mod.split("\\")[0] if mod else None

        # Get body part from series
        series = info.get("Series", [])
        body_part = ""
        if series:
            s_info = requests.get(f"http://localhost:8042/series/{series[0]}").json()
            body_part = s_info.get("MainDicomTags", {}).get("BodyPartExamined", "")

        num_inst = info.get("Statistics", {}).get("CountInstances", 0) if "Statistics" in info else len(series)

        cur.execute("""
            INSERT INTO studies (study_uid, patient_id, study_date, modality, body_part,
                               description, orthanc_id, num_instances)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (study_uid) DO NOTHING
        """, (study_uid, patient_db_id, date, modality, body_part, desc, oid, num_inst))
        print(f"  ADDED: {study_uid} | {pid_tag} | {modality} | {desc[:40]}")

conn.commit()
cur.execute("SELECT COUNT(*) as c FROM studies")
print(f"\nPostgreSQL studies now: {cur.fetchone()['c']}")
cur.close()
conn.close()
