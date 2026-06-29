"""
BUOC 1: Chon 50 files (1/patient) -> patch ten VN + ngay -> luu ra thu muc moi
"""
import os
import sys
import random
import urllib.request
import subprocess
import shutil
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pydicom
from pydicom.uid import generate_uid

random.seed(2024)

IDC_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\idc_new"
OUT_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\idc_patched"

EXISTING_NAMES = {
    "Ngo Van Thanh","Trinh Van Khoa","Ly Thi Phuong","Dinh Van Son",
    "Duong Thi Lien","Nguyen Van Tuan","Tran Thi Mai","Le Hoang Minh",
    "Pham Thi Lan","Bui Thi Huong","Dang Van Hai","Hoang Thi Nga",
    "Vo Van Duc","Mai Thi Dung","Luong Thi Yen","Cao Van Phuc",
    "Ho Van Tai","Huynh Thi Tam","Phan Van Long","Vu Thi Ha","To Van Binh",
}

SURNAMES = ["Nguyen","Tran","Le","Pham","Hoang","Huynh","Phan","Vu",
            "Vo","Dang","Bui","Do","Ho","Ngo","Duong","Ly",
            "Ha","Truong","Luu","Trinh"]
MIDDLE_M = ["Van","Huu","Duc","Quoc","Minh","Thanh","Xuan","Dinh"]
MIDDLE_F = ["Thi","Ngoc","Thanh","Phuong","Kim","Bich","My","Huong"]


def download_names():
    boys, girls = [], []
    try:
        with urllib.request.urlopen("https://raw.githubusercontent.com/duyet/vietnamese-namedb/master/boy_no_accents.txt", timeout=10) as r:
            boys = [l.decode("utf-8").strip() for l in r if l.strip()]
        print(f"  {len(boys)} boy names")
    except: pass
    try:
        with urllib.request.urlopen("https://raw.githubusercontent.com/duyet/vietnamese-namedb/master/girl_no_accents.txt", timeout=10) as r:
            girls = [l.decode("utf-8").strip() for l in r if l.strip()]
        print(f"  {len(girls)} girl names")
    except: pass
    return boys or ["Tuan","Minh","Hung","Duc","Hoa","Phuc","An","Binh","Nam","Son","Dat","Huy"], \
           girls or ["Lan","Mai","Ha","Nga","Huong","Yen","Dung","Thao","Linh","Trang","Uyen","Nhi"]


def gen_name(boys, girls, used):
    for _ in range(500):
        g = random.choice(["M","F"])
        s = random.choice(SURNAMES)
        m = random.choice(MIDDLE_M if g=="M" else MIDDLE_F)
        n = random.choice(boys if g=="M" else girls)
        full = f"{s} {m} {n}"
        if full not in used:
            used.add(full)
            return full, g
    return f"BN {random.randint(100,999)}", "M"


def find_files():
    r = subprocess.run(
        ["powershell","-Command",
         f'Get-ChildItem -Path "{IDC_DIR}" -Recurse -Filter "*.dcm" -ErrorAction SilentlyContinue | ForEach-Object {{ $_.FullName }}'],
        capture_output=True, text=True)
    return [f.strip() for f in r.stdout.strip().split('\n') if f.strip()]


def select_one_per_patient(all_files):
    """1 file duy nhat cho moi patient (theo StudyInstanceUID)"""
    patients = {}
    for fp in all_files:
        try:
            lfp = "\\\\?\\" + fp
            ds = pydicom.dcmread(lfp, force=True, stop_before_pixels=True)
            pid = str(getattr(ds, 'PatientID', ''))
            if pid and pid not in patients:
                patients[pid] = {
                    'path': fp,
                    'modality': str(getattr(ds, 'Modality', '')),
                    'body': str(getattr(ds, 'BodyPartExamined', '')),
                    'col': fp.replace(IDC_DIR,"").strip(os.sep).split(os.sep)[0]
                }
        except:
            pass
    return patients


def main():
    print("="*60)
    print("  BUOC 1: Patch ten VN + ngay cho 50 patients")
    print("="*60)

    print("\n[1] Tai ten VN tu GitHub...")
    boys, girls = download_names()

    print("\n[2] Tim .dcm files...")
    all_files = find_files()
    print(f"  {len(all_files)} files")

    print("\n[3] Chon 1 file/patient...")
    patients = select_one_per_patient(all_files)
    print(f"  {len(patients)} patients")

    print(f"\n[4] Patch metadata va luu ra {OUT_DIR}")
    os.makedirs(OUT_DIR, exist_ok=True)

    used_names = set(EXISTING_NAMES)
    manifest = []

    for i, (orig_pid, info) in enumerate(patients.items()):
        try:
            lfp = "\\\\?\\" + info['path']
            ds = pydicom.dcmread(lfp, force=True)

            name, gender = gen_name(boys, girls, used_names)
            new_pid = f"IDC{i+1:04d}"

            ds.PatientName = name
            ds.PatientID = new_pid
            ds.PatientSex = gender

            # Ngay chup random 2024-2025
            y = random.choice([2024, 2025])
            m = random.randint(1, 12)
            d = random.randint(1, 28)
            ds.StudyDate = f"{y}{m:02d}{d:02d}"

            # Ngay sinh
            by = random.randint(1955, 2000)
            ds.PatientBirthDate = f"{by}{random.randint(1,12):02d}{random.randint(1,28):02d}"

            # Fix UID
            uid = str(getattr(ds, 'StudyInstanceUID', ''))
            if not uid or not uid[0].isdigit():
                ds.StudyInstanceUID = generate_uid()

            # StudyDescription
            if not getattr(ds, 'StudyDescription', ''):
                body = str(getattr(ds, 'BodyPartExamined', ''))
                desc_map = {
                    'CHEST':'Chup X-quang nguc','PORT CHEST':'Chup X-quang nguc',
                    'LUNG':'Chup CT phoi','BRAIN':'Chup MRI nao',
                    'BREAST':'Chup MRI vu','PANCREAS':'Chup CT tuy',
                    'COLON':'Chup CT dai trang','KIDNEY':'Chup CT than',
                }
                ds.StudyDescription = desc_map.get(body, 'Chup hinh anh y khoa')

            # Luu file
            out_path = os.path.join(OUT_DIR, f"{new_pid}.dcm")
            ds.save_as(out_path)

            manifest.append({
                'file': f"{new_pid}.dcm",
                'patient_id': new_pid,
                'patient_name': name,
                'gender': gender,
                'modality': str(getattr(ds,'Modality','')),
                'body_part': str(getattr(ds,'BodyPartExamined','')),
                'study_date': ds.StudyDate,
                'birth_date': ds.PatientBirthDate,
                'description': str(getattr(ds,'StudyDescription','')),
                'collection': info['col'],
                'original_pid': orig_pid,
            })

            print(f"  [{i+1:>2}] {new_pid} | {name:<25} | {ds.Modality:<3} | {info['body']:<12} | {ds.StudyDate}")

        except Exception as e:
            print(f"  ERROR: {orig_pid}: {e}")

    # Luu manifest
    mf_path = os.path.join(OUT_DIR, "manifest.json")
    with open(mf_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"  XONG! {len(manifest)} files da patch")
    print(f"  Thu muc: {OUT_DIR}")
    print(f"  Manifest: {mf_path}")
    print(f"  => Chay _check_idc.py de kiem tra")
    print(f"  => Chay _upload_patched.py de upload")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
