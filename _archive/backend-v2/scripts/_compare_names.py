"""So sanh ten benh nhan trong reports_data.json vs DICOM files"""
import json
import os
import pydicom

# 1. Ten trong reports_data.json
data = json.load(open("scripts/reports_data.json", "r", encoding="utf-8"))
report_names = set(r.get("patient_name", "") for r in data if r.get("patient_name"))
print(f"reports_data.json: {len(report_names)} unique names")
for n in sorted(report_names):
    print(f"  {n}")

# 2. Ten trong DICOM
print(f"\nDICOM files:")
dicom_root = r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom"
dicom_names = {}
for folder in sorted(os.listdir(dicom_root)):
    fp = os.path.join(dicom_root, folder)
    if not os.path.isdir(fp) or folder == "metadata":
        continue
    seen = set()
    for root, dirs, files in os.walk(fp):
        for f in files:
            try:
                ds = pydicom.dcmread(os.path.join(root, f), stop_before_pixels=True, force=True)
                pid = str(getattr(ds, "PatientID", ""))
                name = str(getattr(ds, "PatientName", ""))
                if pid not in seen:
                    seen.add(pid)
                    dicom_names[pid] = name
            except:
                pass

for pid, name in sorted(dicom_names.items()):
    match = "OK" if name in report_names else "MISMATCH"
    print(f"  {pid:20} {name:30} {match}")

# 3. Ten trong report khong co trong DICOM
missing = report_names - set(dicom_names.values())
if missing:
    print(f"\nTen trong reports KHONG co trong DICOM:")
    for n in sorted(missing):
        print(f"  {n}")
