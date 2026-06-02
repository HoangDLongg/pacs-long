"""
prepare_dataset.py — Chuyen bi 400 DICOM tu 3 thu muc, patch metadata, upload Orthanc, seed reports

Plan:
  - 400 DICOM files tu xray_chest_200 + ct_brain_200 + ct_abdomen_200
  - Patch: PatientID, PatientName (VN khong dau), Modality, BodyPart, StudyUID
  - Upload 380 len Orthanc
  - Giu lai 20 file local (10 co bao cao, 10 khong) -> dataset/demo_dicom/
  - Seed 300 bao cao tieng Viet tu VNMedical_bv175
  - 100 studies khong co bao cao

Usage:
  python scripts/prepare_dataset.py
"""

import os
import sys
import json
import random
import shutil
import uuid
import urllib.request

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pydicom
from pydicom.uid import generate_uid

random.seed(42)

# ============================================================
# CONFIG
# ============================================================
DATASET_BASE = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset"
DICOM_DIRS = [
    ("xray_chest_200", "CR", "CHEST"),
    ("ct_brain_200", "CT", "HEAD"),
]
TOTAL_FILES = 400
UPLOAD_COUNT = 380          # upload to Orthanc
DEMO_COUNT = 20             # keep local (10 with report, 10 without)
REPORTS_COUNT = 300         # studies with reports
DEMO_DIR = os.path.join(DATASET_BASE, "demo_dicom")

# Vietnamese surnames (top 20 real)
SURNAMES = [
    "Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu",
    "Vo", "Dang", "Bui", "Do", "Ho", "Ngo", "Duong", "Ly",
    "Ha", "Truong", "Luu", "Trinh",
]

MIDDLE_MALE = ["Van", "Huu", "Duc", "Quoc", "Minh", "Thanh", "Xuan", "Dinh"]
MIDDLE_FEMALE = ["Thi", "Ngoc", "Thanh", "Phuong", "Kim", "Bich", "My", "Huong"]


def download_vn_names():
    """Tai ten VN khong dau tu GitHub duyet/vietnamese-namedb"""
    boy_url = "https://raw.githubusercontent.com/duyet/vietnamese-namedb/master/boy_no_accents.txt"
    girl_url = "https://raw.githubusercontent.com/duyet/vietnamese-namedb/master/girl_no_accents.txt"

    boys, girls = [], []
    try:
        with urllib.request.urlopen(boy_url) as r:
            boys = [line.decode("utf-8").strip() for line in r if line.strip()]
        print(f"  Downloaded {len(boys)} boy names")
    except Exception as e:
        print(f"  WARN: Cannot download boy names: {e}")

    try:
        with urllib.request.urlopen(girl_url) as r:
            girls = [line.decode("utf-8").strip() for line in r if line.strip()]
        print(f"  Downloaded {len(girls)} girl names")
    except Exception as e:
        print(f"  WARN: Cannot download girl names: {e}")

    return boys, girls


def generate_full_name(boys, girls, gender=None):
    """Sinh ten VN day du: Ho + Ten dem + Ten"""
    if gender is None:
        gender = random.choice(["M", "F"])

    surname = random.choice(SURNAMES)
    if gender == "M":
        middle = random.choice(MIDDLE_MALE)
        given = random.choice(boys) if boys else "Nam"
    else:
        middle = random.choice(MIDDLE_FEMALE)
        given = random.choice(girls) if girls else "Ngan"

    return f"{surname} {middle} {given}", gender


def collect_dicom_files():
    """Thu thap 400 DICOM files tu 3 thu muc"""
    all_files = []
    for dirname, modality, body_part in DICOM_DIRS:
        dirpath = os.path.join(DATASET_BASE, dirname)
        if not os.path.isdir(dirpath):
            print(f"  WARN: {dirpath} not found, skipping")
            continue
        for fn in sorted(os.listdir(dirpath)):
            if fn.endswith(".dcm"):
                all_files.append({
                    "path": os.path.join(dirpath, fn),
                    "filename": fn,
                    "source_dir": dirname,
                    "modality": modality,
                    "body_part": body_part,
                })
    random.shuffle(all_files)
    selected = all_files[:TOTAL_FILES]
    print(f"  Collected {len(selected)} / {len(all_files)} DICOM files")
    return selected


def patch_dicom(filepath, patient_id, patient_name, gender, modality, body_part):
    """Patch DICOM metadata neu thieu"""
    ds = pydicom.dcmread(filepath, force=True)

    # PatientID
    if not getattr(ds, "PatientID", "").strip():
        ds.PatientID = patient_id

    # PatientName
    ds.PatientName = patient_name

    # StudyInstanceUID - fix invalid UIDs
    study_uid = str(getattr(ds, "StudyInstanceUID", ""))
    if not study_uid or not study_uid[0].isdigit():
        ds.StudyInstanceUID = generate_uid()

    # Modality
    if not getattr(ds, "Modality", "").strip():
        ds.Modality = modality

    # BodyPartExamined
    if not getattr(ds, "BodyPartExamined", "").strip():
        ds.BodyPartExamined = body_part

    # StudyDate
    if not getattr(ds, "StudyDate", "").strip() or ds.StudyDate == "19010101":
        # Random date 2023-2024
        year = random.choice([2023, 2024])
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        ds.StudyDate = f"{year}{month:02d}{day:02d}"

    # PatientSex
    if not getattr(ds, "PatientSex", "").strip():
        ds.PatientSex = gender

    # StudyDescription
    if not getattr(ds, "StudyDescription", "").strip():
        desc_map = {
            "CHEST": "Chup X-quang nguc thang",
            "HEAD": "Chup CT so nao",
            "ABDOMEN": "Chup CT bung",
        }
        ds.StudyDescription = desc_map.get(body_part, "Chup hinh anh y khoa")

    ds.save_as(filepath)
    return str(ds.PatientID), str(ds.StudyInstanceUID)


def main():
    print("=" * 60)
    print("  PACS++ — Prepare 400 DICOM Dataset")
    print("=" * 60)

    # 1. Download Vietnamese names
    print("\n[1/4] Downloading Vietnamese names...")
    boys, girls = download_vn_names()
    if not boys:
        boys = ["Tuan", "Minh", "Hung", "Duc", "Hoa", "Phuc", "An", "Binh"]
    if not girls:
        girls = ["Lan", "Mai", "Ha", "Nga", "Huong", "Yen", "Dung", "Thao"]

    # 2. Collect DICOM files
    print("\n[2/4] Collecting DICOM files...")
    files = collect_dicom_files()
    if len(files) < TOTAL_FILES:
        print(f"  WARN: Only {len(files)} files available (need {TOTAL_FILES})")

    # 3. Patch metadata
    print("\n[3/4] Patching DICOM metadata...")
    used_names = set()
    patched_files = []

    for i, f in enumerate(files):
        # Generate unique name
        name, gender = generate_full_name(boys, girls)
        while name in used_names:
            name, gender = generate_full_name(boys, girls)
        used_names.add(name)

        # Generate patient ID
        pid = f"VN{i+1:04d}"

        patient_id, study_uid = patch_dicom(
            f["path"], pid, name, gender, f["modality"], f["body_part"]
        )
        f["patient_id"] = patient_id
        f["patient_name"] = name
        f["study_uid"] = study_uid
        f["gender"] = gender
        patched_files.append(f)

        if (i + 1) % 100 == 0:
            print(f"  Patched {i+1}/{len(files)}")

    print(f"  Patched {len(patched_files)} files")

    # 4. Split: 380 upload + 20 demo
    print("\n[4/4] Splitting files...")
    upload_files = patched_files[:UPLOAD_COUNT]
    demo_files = patched_files[UPLOAD_COUNT:UPLOAD_COUNT + DEMO_COUNT]

    # Create demo directory
    os.makedirs(DEMO_DIR, exist_ok=True)
    demo_with_report = os.path.join(DEMO_DIR, "with_report")
    demo_without_report = os.path.join(DEMO_DIR, "without_report")
    os.makedirs(demo_with_report, exist_ok=True)
    os.makedirs(demo_without_report, exist_ok=True)

    # Copy demo files
    for i, f in enumerate(demo_files):
        dest_dir = demo_with_report if i < 10 else demo_without_report
        shutil.copy2(f["path"], os.path.join(dest_dir, f["filename"]))

    print(f"  Upload: {len(upload_files)} files")
    print(f"  Demo: {len(demo_files)} files (10 with report + 10 without)")
    print(f"  Demo dir: {DEMO_DIR}")

    # 5. Summary
    print(f"\n{'='*60}")
    print(f"  DONE — Metadata patched for {len(patched_files)} files")
    print(f"  {len(upload_files)} ready for bulk_upload.py")
    print(f"  {len(demo_files)} saved to {DEMO_DIR}")
    print(f"\n  Next steps:")
    print(f"  1. Run: python scripts/bulk_upload.py --max {UPLOAD_COUNT}")
    print(f"  2. Run: python scripts/seed_reports.py  (seeds {REPORTS_COUNT} reports)")
    print(f"  3. Run: python scripts/edit_names.py  (already patched in DICOM)")
    print(f"{'='*60}")

    # Save manifest
    manifest = {
        "total": len(patched_files),
        "upload": len(upload_files),
        "demo": len(demo_files),
        "reports_target": REPORTS_COUNT,
        "files": [
            {"path": f["path"], "pid": f["patient_id"], "name": f["patient_name"],
             "modality": f["modality"], "body_part": f["body_part"]}
            for f in patched_files
        ],
    }
    manifest_path = os.path.join(DATASET_BASE, "prepare_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fp:
        json.dump(manifest, fp, ensure_ascii=False, indent=2)
    print(f"\n  Manifest saved: {manifest_path}")


if __name__ == "__main__":
    main()
