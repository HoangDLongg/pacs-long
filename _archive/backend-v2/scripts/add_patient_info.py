"""
add_patient_info.py - Them thong tin benh nhan Viet Nam vao DICOM

Su dung:
  python scripts/add_patient_info.py
"""

import os
import random
from datetime import datetime, timedelta

DATANEW_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\datanew"

# Danh sach ten Viet Nam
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

BODY_PARTS = {
    "covid_19_ny_sbu": "CHEST",
    "lidc_idri": "CHEST",
    "nsclc_radiomics": "LUNG",
    "ct_colonography": "ABDOMEN",
}

MODALITIES = {
    "covid_19_ny_sbu": "CR",
    "lidc_idri": "CT",
    "nsclc_radiomics": "CT",
    "ct_colonography": "CT",
}


def generate_patient_info(index, collection):
    """Tao thong tin benh nhan gia"""
    
    gender = random.choice(["M", "F"])
    
    if gender == "M":
        last = random.choice(LAST_NAMES)
        middle = random.choice(MIDDLE_NAMES_MALE)
        first = random.choice(FIRST_NAMES_MALE)
    else:
        last = random.choice(LAST_NAMES)
        middle = random.choice(MIDDLE_NAMES_FEMALE)
        first = random.choice(FEMALE_NAMES if 'FEMALE_NAMES' in dir() else FIRST_NAMES_FEMALE)
    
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
    
    # Patient ID
    patient_id = f"VN{index:04d}"
    
    return {
        'patient_id': patient_id,
        'patient_name': name,
        'birth_date': birth_date,
        'study_date': study_date,
        'gender': gender,
        'modality': MODALITIES.get(collection, 'CT'),
        'body_part': BODY_PARTS.get(collection, 'CHEST'),
    }


def main():
    print(f"\nAdding Vietnamese patient info to DICOM files...")
    print(f"Folder: {DATANEW_DIR}\n")
    
    # Get list of DICOM files
    dcm_files = []
    for f in os.listdir(DATANEW_DIR):
        if f.lower().endswith('.dcm'):
            dcm_files.append(os.path.join(DATANEW_DIR, f))
    
    print(f"Found {len(dcm_files)} DICOM files")
    
    # Group by collection
    collections = {}
    for fpath in dcm_files:
        fname = os.path.basename(fpath)
        collection = fname.split('_')[0]
        if collection not in collections:
            collections[collection] = []
        collections[collection].append(fpath)
    
    print(f"Collections: {list(collections.keys())}")
    
    # Process each collection
    patient_index = 1
    total_modified = 0
    
    for collection, files in collections.items():
        print(f"\n  Processing {collection} ({len(files)} files)...")
        
        # Generate patient info for this collection
        patient_info = generate_patient_info(patient_index, collection)
        patient_index += 1
        
        print(f"    Patient: {patient_info['patient_name']} (ID: {patient_info['patient_id']})")
        print(f"    Birth: {patient_info['birth_date']}, Study: {patient_info['study_date']}")
        
        # Modify DICOM files
        try:
            import pydicom
            
            for i, fpath in enumerate(files):
                try:
                    ds = pydicom.dcmread(fpath)
                    
                    # Add patient info
                    ds.PatientID = patient_info['patient_id']
                    ds.PatientName = patient_info['patient_name']
                    ds.PatientBirthDate = patient_info['birth_date']
                    ds.PatientSex = patient_info['gender']
                    ds.StudyDate = patient_info['study_date']
                    ds.Modality = patient_info['modality']
                    ds.BodyPartExamined = patient_info['body_part']
                    
                    # Save
                    ds.save_as(fpath)
                    total_modified += 1
                    
                except Exception as e:
                    if i < 3:
                        print(f"    Error: {e}")
                
                if (i + 1) % 500 == 0:
                    print(f"    {i + 1}/{len(files)} processed")
            
            print(f"    Done: {len(files)} files")
            
        except ImportError:
            print(f"    Error: pydicom not installed")
            return
    
    print(f"\n{'='*50}")
    print(f"  DONE: {total_modified} files modified")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
