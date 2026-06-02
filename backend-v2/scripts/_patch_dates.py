"""Patch BirthDate, StudyDate, Sex cho DICOM files trong dataset/dicom/"""
import os
import random
import pydicom

DICOM_ROOT = r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom"

random.seed(42)

# Sinh BirthDate per patient (1950-1995)
def random_birthdate():
    y = random.randint(1980, 2000)
    m = random.randint(1, 12)
    d = random.randint(1, 28)
    return f"{y}{m:02d}{d:02d}"

# Sinh StudyDate (2024-2025)
def random_studydate():
    y = random.choice([2024, 2025])
    m = random.randint(1, 12)
    d = random.randint(1, 28)
    return f"{y}{m:02d}{d:02d}"

# Xac dinh gioi tinh tu ten VN
def detect_sex(name):
    name = str(name).lower()
    if " thi " in name:
        return "F"
    return "M"

# Luu birthdate va studydate per patient (nhat quan)
patient_birth = {}
patient_sex = {}
# Moi patient co the co nhieu studies, moi study 1 ngay khac
patient_study_dates = {}

# Pass 1: thu thap patient list
print("[1/2] Scanning patients...")
for folder in sorted(os.listdir(DICOM_ROOT)):
    folder_path = os.path.join(DICOM_ROOT, folder)
    if not os.path.isdir(folder_path) or folder == "metadata":
        continue
    for root, dirs, files in os.walk(folder_path):
        for f in files:
            try:
                ds = pydicom.dcmread(os.path.join(root, f), stop_before_pixels=True, force=True)
                pid = str(getattr(ds, "PatientID", ""))
                name = str(getattr(ds, "PatientName", ""))
                study_uid = str(getattr(ds, "StudyInstanceUID", ""))
                if pid and pid not in patient_birth:
                    patient_birth[pid] = random_birthdate()
                    patient_sex[pid] = detect_sex(name)
                if study_uid and study_uid not in patient_study_dates:
                    patient_study_dates[study_uid] = random_studydate()
            except:
                pass

print(f"  {len(patient_birth)} patients, {len(patient_study_dates)} studies")

# Pass 2: patch files
print("[2/2] Patching files...")
patched = 0
errors = 0

for folder in sorted(os.listdir(DICOM_ROOT)):
    folder_path = os.path.join(DICOM_ROOT, folder)
    if not os.path.isdir(folder_path) or folder == "metadata":
        continue

    folder_count = 0
    for root, dirs, files in os.walk(folder_path):
        for f in files:
            fpath = os.path.join(root, f)
            try:
                ds = pydicom.dcmread(fpath, force=True)
                pid = str(getattr(ds, "PatientID", ""))
                study_uid = str(getattr(ds, "StudyInstanceUID", ""))

                changed = False

                # Patch BirthDate
                if pid in patient_birth:
                    ds.PatientBirthDate = patient_birth[pid]
                    changed = True

                # Patch Sex
                if pid in patient_sex:
                    ds.PatientSex = patient_sex[pid]
                    changed = True

                # Patch StudyDate
                if study_uid in patient_study_dates:
                    ds.StudyDate = patient_study_dates[study_uid]
                    changed = True

                if changed:
                    ds.save_as(fpath)
                    folder_count += 1
                    patched += 1
            except Exception as e:
                errors += 1

    print(f"  {folder:25} patched {folder_count} files")

print(f"\nDone: {patched} patched, {errors} errors")

# Verify
print("\nVerify:")
for folder in sorted(os.listdir(DICOM_ROOT)):
    folder_path = os.path.join(DICOM_ROOT, folder)
    if not os.path.isdir(folder_path) or folder == "metadata":
        continue
    seen = set()
    for root, dirs, files in os.walk(folder_path):
        for f in files:
            try:
                ds = pydicom.dcmread(os.path.join(root, f), stop_before_pixels=True, force=True)
                pid = str(getattr(ds, "PatientID", ""))
                if pid in seen:
                    continue
                seen.add(pid)
                name = str(getattr(ds, "PatientName", ""))
                bd = str(getattr(ds, "PatientBirthDate", ""))
                sex = str(getattr(ds, "PatientSex", ""))
                sd = str(getattr(ds, "StudyDate", ""))
                print(f"  {name:25} Birth={bd} Sex={sex} Study={sd}")
            except:
                pass
