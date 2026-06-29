"""Count patients in dicom/ folder"""
import os
from collections import defaultdict

DICOM_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom"

patients = defaultdict(lambda: {'series': 0, 'files': 0, 'name': '', 'modality': ''})

for root, dirs, files in os.walk(DICOM_DIR):
    for f in files:
        if not f.lower().endswith('.dcm'):
            continue
        filepath = os.path.join(root, f)
        try:
            import pydicom
            ds = pydicom.dcmread(filepath, stop_before_pixels=True)
            pid = getattr(ds, 'PatientID', 'N/A')
            pname = str(getattr(ds, 'PatientName', 'N/A'))
            mod = getattr(ds, 'Modality', 'N/A')
            patients[pid]['series'] += 1
            patients[pid]['files'] += 1
            patients[pid]['name'] = pname
            patients[pid]['modality'] = mod
        except:
            pass

print(f"\nTong benh nhan trong dicom/: {len(patients)}")
print(f"\n{'STT':<5} {'Patient ID':<20} {'Name':<25} {'Modality':<8} {'Files':<8}")
print('-'*70)

for i, (pid, info) in enumerate(sorted(patients.items()), 1):
    print(f"{i:<5} {pid:<20} {info['name']:<25} {info['modality']:<8} {info['files']:<8}")
