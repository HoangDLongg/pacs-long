"""Kiem tra StudyDate, PatientBirthDate, PatientSex cua DICOM"""
import os
import pydicom

DICOM_ROOT = r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom"

for folder in sorted(os.listdir(DICOM_ROOT)):
    folder_path = os.path.join(DICOM_ROOT, folder)
    if not os.path.isdir(folder_path) or folder == "metadata":
        continue

    # Lay 1 file mau per patient
    seen_pids = set()
    print(f"\n=== {folder} ===")
    for root, dirs, files in os.walk(folder_path):
        for f in files:
            fpath = os.path.join(root, f)
            try:
                ds = pydicom.dcmread(fpath, stop_before_pixels=True, force=True)
                pid = str(getattr(ds, "PatientID", ""))
                if pid in seen_pids:
                    continue
                seen_pids.add(pid)
                name = str(getattr(ds, "PatientName", "MISSING"))
                bdate = str(getattr(ds, "PatientBirthDate", "MISSING"))
                sex = str(getattr(ds, "PatientSex", "MISSING"))
                sdate = str(getattr(ds, "StudyDate", "MISSING"))
                print(f"  {name:25} BirthDate={bdate:10} Sex={sex:3} StudyDate={sdate}")
            except:
                pass
