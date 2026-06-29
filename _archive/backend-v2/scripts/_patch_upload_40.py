"""
Patch metadata (ten VN, ngay) + upload 40 DICOM files moi len Orthanc.
- Ten VN lay tu GitHub (duyet/vietnamese-namedb)
- Khong trung voi 21 patients da co trong DB
- Chon 40 files tu idc_new/ (da dang collections)
"""
import os
import sys
import json
import random
import time
import urllib.request
import subprocess

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pydicom
from pydicom.uid import generate_uid

random.seed(2024)

# ============================================================
# CONFIG
# ============================================================
IDC_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\idc_new"
UPLOAD_COUNT = 40

# Ten da co trong DB — KHONG duoc trung
EXISTING_NAMES = {
    "Ngo Van Thanh", "Trinh Van Khoa", "Ly Thi Phuong", "Dinh Van Son",
    "Duong Thi Lien", "Nguyen Van Tuan", "Tran Thi Mai", "Le Hoang Minh",
    "Pham Thi Lan", "Bui Thi Huong", "Dang Van Hai", "Hoang Thi Nga",
    "Vo Van Duc", "Mai Thi Dung", "Luong Thi Yen", "Cao Van Phuc",
    "Ho Van Tai", "Huynh Thi Tam", "Phan Van Long", "Vu Thi Ha",
    "To Van Binh",
}

SURNAMES = [
    "Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu",
    "Vo", "Dang", "Bui", "Do", "Ho", "Ngo", "Duong", "Ly",
    "Ha", "Truong", "Luu", "Trinh",
]
MIDDLE_MALE = ["Van", "Huu", "Duc", "Quoc", "Minh", "Thanh", "Xuan", "Dinh"]
MIDDLE_FEMALE = ["Thi", "Ngoc", "Thanh", "Phuong", "Kim", "Bich", "My", "Huong"]


def download_vn_names():
    """Tai ten VN khong dau tu GitHub"""
    boy_url = "https://raw.githubusercontent.com/duyet/vietnamese-namedb/master/boy_no_accents.txt"
    girl_url = "https://raw.githubusercontent.com/duyet/vietnamese-namedb/master/girl_no_accents.txt"
    boys, girls = [], []
    try:
        with urllib.request.urlopen(boy_url, timeout=10) as r:
            boys = [line.decode("utf-8").strip() for line in r if line.strip()]
        print(f"  Downloaded {len(boys)} boy names")
    except Exception as e:
        print(f"  WARN: {e}")
    try:
        with urllib.request.urlopen(girl_url, timeout=10) as r:
            girls = [line.decode("utf-8").strip() for line in r if line.strip()]
        print(f"  Downloaded {len(girls)} girl names")
    except Exception as e:
        print(f"  WARN: {e}")
    return boys or ["Tuan","Minh","Hung","Duc","Hoa","Phuc","An","Binh","Nam","Son"], \
           girls or ["Lan","Mai","Ha","Nga","Huong","Yen","Dung","Thao","Linh","Trang"]


def gen_name(boys, girls, used):
    """Sinh ten VN KHONG trung"""
    for _ in range(200):
        gender = random.choice(["M", "F"])
        surname = random.choice(SURNAMES)
        if gender == "M":
            middle = random.choice(MIDDLE_MALE)
            given = random.choice(boys)
        else:
            middle = random.choice(MIDDLE_FEMALE)
            given = random.choice(girls)
        name = f"{surname} {middle} {given}"
        if name not in used:
            used.add(name)
            return name, gender
    return f"Benh Nhan {random.randint(100,999)}", "M"


def find_dcm_files():
    """Tim .dcm files bang PowerShell (fix Windows long path)"""
    result = subprocess.run(
        ["powershell", "-Command",
         f'Get-ChildItem -Path "{IDC_DIR}" -Recurse -Filter "*.dcm" -ErrorAction SilentlyContinue | ForEach-Object {{ $_.FullName }}'],
        capture_output=True, text=True
    )
    return [f.strip() for f in result.stdout.strip().split('\n') if f.strip()]


def select_40_files(all_files):
    """Chon 40 files da dang tu cac collections khac nhau"""
    # Group by collection
    by_col = {}
    for fp in all_files:
        rel = fp.replace(IDC_DIR, "").strip(os.sep)
        col = rel.split(os.sep)[0]
        if col not in by_col:
            by_col[col] = []
        by_col[col].append(fp)

    print(f"\n  Collections co san:")
    for col, files in by_col.items():
        print(f"    {col}: {len(files)} files")

    # Chia deu cho moi collection
    selected = []
    n_cols = len(by_col)
    per_col = max(1, UPLOAD_COUNT // n_cols)

    for col, files in by_col.items():
        # Lay 1 file/study (group by StudyInstanceUID de da dang)
        studies = {}
        for fp in files:
            try:
                long_fp = "\\\\?\\" + fp if not fp.startswith("\\\\?\\") else fp
                ds = pydicom.dcmread(long_fp, force=True, stop_before_pixels=True)
                uid = str(getattr(ds, 'StudyInstanceUID', ''))
                if uid and uid not in studies:
                    studies[uid] = fp
            except:
                pass

        # Random chon
        study_files = list(studies.values())
        random.shuffle(study_files)
        take = min(per_col, len(study_files))
        selected.extend(study_files[:take])

    # Neu chua du 40, lay them
    random.shuffle(selected)
    return selected[:UPLOAD_COUNT]


def patch_and_upload(files, boys, girls):
    """Patch metadata + upload Orthanc"""
    from core.orthanc_client import OrthancClient
    from core.auth_utils import AuthUtils
    from database.connection import get_connection, release_connection
    from psycopg2.extras import RealDictCursor

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    used_names = set(EXISTING_NAMES)
    count = 0
    errors = 0
    start = time.time()

    for i, fp in enumerate(files):
        try:
            long_fp = "\\\\?\\" + fp if not fp.startswith("\\\\?\\") else fp
            ds = pydicom.dcmread(long_fp, force=True)

            # 1. Patch ten VN
            name, gender = gen_name(boys, girls, used_names)
            pid = f"IDC{i+1:04d}"
            ds.PatientName = name
            ds.PatientID = pid
            ds.PatientSex = gender

            # 2. Patch ngay (random 2024-2025)
            year = random.choice([2024, 2025])
            month = random.randint(1, 12)
            day = random.randint(1, 28)
            ds.StudyDate = f"{year}{month:02d}{day:02d}"

            # BirthDate
            by = random.randint(1955, 2000)
            bm = random.randint(1, 12)
            bd = random.randint(1, 28)
            ds.PatientBirthDate = f"{by}{bm:02d}{bd:02d}"

            # Fix StudyInstanceUID neu can
            study_uid = str(getattr(ds, 'StudyInstanceUID', ''))
            if not study_uid or not study_uid[0].isdigit():
                ds.StudyInstanceUID = generate_uid()

            # Modality
            modality = str(getattr(ds, 'Modality', ''))
            body = str(getattr(ds, 'BodyPartExamined', ''))

            # StudyDescription
            if not getattr(ds, 'StudyDescription', ''):
                desc_map = {
                    'CHEST': 'Chup X-quang nguc',
                    'PORT CHEST': 'Chup X-quang nguc',
                    'LUNG': 'Chup CT phoi',
                    'BRAIN': 'Chup MRI nao',
                    'BREAST': 'Chup MRI vu',
                    'PANCREAS': 'Chup CT tuy',
                    'COLON': 'Chup CT dai trang',
                    'KIDNEY': 'Chup CT than',
                }
                ds.StudyDescription = desc_map.get(body, 'Chup hinh anh y khoa')

            # Save to bytes
            from io import BytesIO
            buf = BytesIO()
            ds.save_as(buf)
            file_bytes = buf.getvalue()

            # 3. Upload Orthanc
            try:
                orthanc_result = OrthancClient.upload_dicom(file_bytes)
                orthanc_study_id = orthanc_result.get("ParentStudy", "")
            except:
                orthanc_study_id = ""

            # 4. Upsert patient
            cursor.execute("""
                INSERT INTO patients (patient_id, full_name, gender, birth_date)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (patient_id) DO NOTHING
                RETURNING id
            """, (pid, name, gender, ds.PatientBirthDate))
            result = cursor.fetchone()
            if result:
                patient_db_id = result["id"]
            else:
                cursor.execute("SELECT id FROM patients WHERE patient_id = %s", (pid,))
                patient_db_id = cursor.fetchone()["id"]

            # 5. Upsert study
            cursor.execute("""
                INSERT INTO studies (study_uid, patient_id, study_date, modality, body_part,
                                   description, orthanc_id, num_instances)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 1)
                ON CONFLICT (study_uid) DO UPDATE SET
                    orthanc_id = EXCLUDED.orthanc_id,
                    num_instances = studies.num_instances + 1
            """, (
                str(ds.StudyInstanceUID),
                patient_db_id,
                ds.StudyDate,
                modality if modality in ("CR","CT","MR","US","DX","MG") else None,
                body,
                str(getattr(ds, 'StudyDescription', '')),
                orthanc_study_id
            ))

            # 6. Auto-create patient account
            cursor.execute("SELECT id FROM users WHERE username = %s", (pid,))
            if not cursor.fetchone():
                pw_hash = AuthUtils.hash_password(pid + "@")
                cursor.execute("""
                    INSERT INTO users (username, password_hash, full_name, role, linked_patient_id)
                    VALUES (%s, %s, %s, 'patient', %s)
                    ON CONFLICT (username) DO NOTHING
                """, (pid, pw_hash, name, patient_db_id))

            count += 1
            conn.commit()

            mod_short = modality or "?"
            print(f"  [{count:>2}/{UPLOAD_COUNT}] {pid} | {name:<25} | {mod_short:<3} | {body:<12} | {ds.StudyDate}")

        except Exception as e:
            conn.rollback()
            errors += 1
            if errors <= 5:
                print(f"  ERROR [{i}]: {e}")

    cursor.close()
    release_connection(conn)

    elapsed = time.time() - start
    print(f"\n{'='*60}")
    print(f"  HOAN TAT!")
    print(f"  Uploaded : {count} files")
    print(f"  Errors   : {errors}")
    print(f"  Time     : {elapsed:.0f}s")
    print(f"{'='*60}")


def main():
    print("=" * 60)
    print(f"  Patch + Upload {UPLOAD_COUNT} DICOM moi len Orthanc")
    print("=" * 60)

    # 1. Download VN names
    print("\n[1/4] Tai ten VN tu GitHub...")
    boys, girls = download_vn_names()

    # 2. Tim files
    print("\n[2/4] Tim .dcm files...")
    all_files = find_dcm_files()
    print(f"  Tim thay: {len(all_files)} files")

    # 3. Chon 40 files da dang
    print(f"\n[3/4] Chon {UPLOAD_COUNT} files da dang...")
    selected = select_40_files(all_files)
    print(f"  Da chon: {len(selected)} files")

    # 4. Patch + Upload
    print(f"\n[4/4] Patch metadata + Upload Orthanc...")
    patch_and_upload(selected, boys, girls)


if __name__ == "__main__":
    main()
