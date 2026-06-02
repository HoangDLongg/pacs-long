"""Dem tong so benh nhan (unique PatientID) trong dataset/dicom/"""
import os
import pydicom

DICOM_ROOT = r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom"

all_patients = {}  # pid -> {name, folder, modalities}
total_files = 0

for folder in sorted(os.listdir(DICOM_ROOT)):
    folder_path = os.path.join(DICOM_ROOT, folder)
    if not os.path.isdir(folder_path) or folder == "metadata":
        continue

    folder_patients = set()
    folder_files = 0

    for root, dirs, files in os.walk(folder_path):
        for f in files:
            fpath = os.path.join(root, f)
            try:
                ds = pydicom.dcmread(fpath, stop_before_pixels=True, force=True)
                pid = str(getattr(ds, "PatientID", ""))
                name = str(getattr(ds, "PatientName", ""))
                mod = str(getattr(ds, "Modality", ""))
                if pid:
                    folder_patients.add(pid)
                    if pid not in all_patients:
                        all_patients[pid] = {"name": name, "folder": folder, "modalities": set()}
                    all_patients[pid]["modalities"].add(mod)
                folder_files += 1
            except:
                pass

    total_files += folder_files
    print(f"{folder:25} {folder_files:5} files, {len(folder_patients):3} patients")

print(f"\n{'TONG':25} {total_files:5} files, {len(all_patients):3} patients")
print(f"\nDanh sach benh nhan:")
for pid, info in sorted(all_patients.items()):
    mods = ",".join(sorted(info["modalities"]))
    print(f"  {pid:20} {info['name']:30} {info['folder']:20} {mods}")
