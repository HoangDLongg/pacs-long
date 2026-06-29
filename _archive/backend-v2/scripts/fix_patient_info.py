"""
fix_patient_info.py - Sua thong tin benh nhan theo dung series

Mỗi series = 1 bệnh nhân riêng biệt

Su dung:
  python scripts/fix_patient_info.py
"""

import os
import random
from datetime import datetime, timedelta

DATANEW_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\datanew"

LAST_NAMES = [
    "Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh", "Phan", "Vu",
    "Vo", "Dang", "Bui", "Do", "Ho", "Ngo", "Duong", "Dinh"
]

MIDDLE_NAMES_MALE = ["Van", "Duc", "Hoang", "Minh", "Quoc", "Tuan", "Huu", "Dinh"]
MIDDLE_NAMES_FEMALE = ["Thi", "Ngoc", "Thuy", "Linh", "Phuong", "Ha", "My", "Huong"]

FIRST_NAMES_MALE = [
    "An", "Binh", "Cuong", "Dung", "Duc", "Dat", "Giang", "Hai",
    "Hung", "Khoa", "Khanh", "Long", "Linh", "Minh", "Nam", "Nghia",
    "Phong", "Quang", "Son", "Tai", "Thang", "Tuan", "Viet", "Hau"
]

FIRST_NAMES_FEMALE = [
    "Anh", "Bich", "Cam", "Dao", "Duong", "Giang", "Hanh", "Hoa",
    "Huong", "Lan", "Lien", "Mai", "Ngoc", "Nhung", "Oanh", "Phuong",
    "Quyen", "Thao", "Thu", "Trang", "Tuyet", "Van", "Xuan", "Yen"
]


def generate_random_patient(index):
    """Tao thong tin benh nhan ngau nhien"""
    
    gender = random.choice(["M", "F"])
    last = random.choice(LAST_NAMES)
    
    if gender == "M":
        middle = random.choice(MIDDLE_NAMES_MALE)
        first = random.choice(FIRST_NAMES_MALE)
    else:
        middle = random.choice(MIDDLE_NAMES_FEMALE)
        first = random.choice(FIRST_NAMES_FEMALE)
    
    name = f"{last} {middle} {first}"
    
    # Random birth date (18-80 years old)
    today = datetime.now()
    age = random.randint(18, 80)
    birth_year = today.year - age
    birth_month = random.randint(1, 12)
    birth_day = random.randint(1, 28)
    birth_date = f"{birth_year}{birth_month:02d}{birth_day:02d}"
    
    # Random study date (within last 2 years)
    study_days_ago = random.randint(1, 730)
    study_date_dt = today - timedelta(days=study_days_ago)
    study_date = study_date_dt.strftime("%Y%m%d")
    
    patient_id = f"VN{index:04d}"
    
    return {
        'patient_id': patient_id,
        'patient_name': name,
        'birth_date': birth_date,
        'study_date': study_date,
        'gender': gender,
    }


def main():
    print(f"\nFix patient info - each series = 1 patient")
    print(f"Folder: {DATANEW_DIR}\n")
    
    # Get DICOM files
    dcm_files = [f for f in os.listdir(DATANEW_DIR) if f.lower().endswith('.dcm')]
    print(f"Found {len(dcm_files)} DICOM files")
    
    # Group by series (using SeriesInstanceUID)
    from collections import defaultdict
    series_map = defaultdict(list)
    
    print("Reading DICOM metadata...")
    for i, fname in enumerate(dcm_files):
        fpath = os.path.join(DATANEW_DIR, fname)
        try:
            import pydicom
            ds = pydicom.dcmread(fpath, stop_before_pixels=True)
            series_uid = getattr(ds, 'SeriesInstanceUID', f'unknown_{i}')
            series_map[series_uid].append(fpath)
        except Exception as e:
            print(f"  Error reading {fname}: {e}")
    
    print(f"Found {len(series_map)} unique series\n")
    
    # Assign patient to each series
    patient_index = 1
    total_modified = 0
    
    for series_uid, files in series_map.items():
        # Generate patient for this series
        patient = generate_random_patient(patient_index)
        patient_index += 1
        
        # Read modality from first file
        try:
            ds = pydicom.dcmread(files[0], stop_before_pixels=True)
            modality = getattr(ds, 'Modality', 'CT')
            body_part = getattr(ds, 'BodyPartExamined', 'N/A')
        except:
            modality = 'CT'
            body_part = 'N/A'
        
        print(f"  [{patient_index-1}] {patient['patient_name']} ({patient['patient_id']})")
        print(f"      {modality} {body_part} - {len(files)} files")
        
        # Modify files
        for fpath in files:
            try:
                ds = pydicom.dcmread(fpath)
                ds.PatientID = patient['patient_id']
                ds.PatientName = patient['patient_name']
                ds.PatientBirthDate = patient['birth_date']
                ds.PatientSex = patient['gender']
                ds.StudyDate = patient['study_date']
                ds.save_as(fpath)
                total_modified += 1
            except Exception as e:
                pass
    
    print(f"\n{'='*50}")
    print(f"  DONE: {len(series_map)} patients, {total_modified} files")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
