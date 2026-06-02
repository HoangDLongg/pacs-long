"""Kiem tra PatientName, PatientID, Modality cua DICOM trong dataset/dicom/"""
import os
import pydicom

DICOM_ROOT = r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom"

for folder in sorted(os.listdir(DICOM_ROOT)):
    folder_path = os.path.join(DICOM_ROOT, folder)
    if not os.path.isdir(folder_path) or folder == "metadata":
        continue

    # Lay 3 file mau
    samples = []
    for root, dirs, files in os.walk(folder_path):
        for f in files:
            if len(samples) >= 3:
                break
            samples.append(os.path.join(root, f))
        if len(samples) >= 3:
            break

    print(f"\n=== {folder} ({len(samples)} samples) ===")
    for fpath in samples:
        try:
            ds = pydicom.dcmread(fpath, stop_before_pixels=True, force=True)
            name = str(getattr(ds, "PatientName", "MISSING"))
            pid = str(getattr(ds, "PatientID", "MISSING"))
            mod = str(getattr(ds, "Modality", "MISSING"))
            body = str(getattr(ds, "BodyPartExamined", "MISSING"))
            desc = str(getattr(ds, "StudyDescription", "MISSING"))
            print(f"  Name={name[:30]:30} PID={pid[:20]:20} Mod={mod:5} Body={body[:15]:15} Desc={desc[:30]}")
        except Exception as e:
            print(f"  ERROR: {e}")
