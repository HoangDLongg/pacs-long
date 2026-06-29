"""View DICOM patient info from download folder."""
import os
import sys
from collections import defaultdict

DEFAULT_INPUT = r"E:\HoangDucLong_javisai\pacs_rag_system\_archive\dataset\download_10_per_type"


def scan_dicom_folder(input_dir):
    series_map = defaultdict(list)
    total_files = 0

    print(f"\nScanning: {input_dir}\n")

    for root, dirs, files in os.walk(input_dir):
        for f in files:
            if not f.lower().endswith('.dcm'):
                continue

            filepath = os.path.join(root, f)
            total_files += 1

            try:
                import pydicom
                ds = pydicom.dcmread(filepath, stop_before_pixels=True)
                series_uid = getattr(ds, 'SeriesInstanceUID', 'unknown')
                series_map[series_uid].append({
                    'file': filepath,
                    'filename': f,
                    'patient_id': getattr(ds, 'PatientID', 'N/A'),
                    'patient_name': str(getattr(ds, 'PatientName', 'N/A')),
                    'modality': getattr(ds, 'Modality', 'N/A'),
                    'body_part': getattr(ds, 'BodyPartExamined', 'N/A'),
                    'study_date': getattr(ds, 'StudyDate', 'N/A'),
                    'study_desc': getattr(ds, 'StudyDescription', 'N/A'),
                    'rows': getattr(ds, 'Rows', 0),
                    'cols': getattr(ds, 'Columns', 0),
                    'file_size': os.path.getsize(filepath),
                })
            except Exception as e:
                if total_files <= 5:
                    print(f"  Warning: {f}: {e}")

    print(f"  Total DICOM files: {total_files}")
    print(f"  Total series: {len(series_map)}")
    return series_map


def display_info(series_map):
    print(f"\n{'='*100}")
    print(f"  DICOM PATIENT LIST")
    print(f"{'='*100}")

    total_size = 0
    patients = {}

    for i, (uid, files) in enumerate(series_map.items(), 1):
        info = files[0]
        n_slices = len(files)
        series_size = sum(f['file_size'] for f in files)
        total_size += series_size

        pid = info['patient_id']
        if pid not in patients:
            patients[pid] = {
                'name': info['patient_name'],
                'studies': []
            }
        patients[pid]['studies'].append({
            'modality': info['modality'],
            'body_part': info['body_part'],
            'date': info['study_date'],
            'desc': info['study_desc'],
            'slices': n_slices,
            'size_mb': series_size / (1024*1024),
            'folder': os.path.basename(os.path.dirname(files[0]['file'])),
        })

    # Display by patient
    for i, (pid, pdata) in enumerate(patients.items(), 1):
        print(f"\n  [{i}] Patient: {pdata['name']} (ID: {pid})")
        print(f"  {'-'*80}")
        for study in pdata['studies']:
            date = study['date']
            if date and date != 'N/A' and len(date) >= 8:
                date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
            print(f"    {study['modality']:<6} | {study['body_part']:<15} | {date} | {study['slices']} slices | {study['size_mb']:.1f}MB | {study['desc'][:40]}")
            print(f"           Folder: {study['folder']}")

    print(f"\n{'='*100}")
    print(f"  SUMMARY: {len(patients)} patients, {len(series_map)} series, {total_size/(1024*1024):.0f} MB")
    print(f"{'='*100}\n")


if __name__ == "__main__":
    input_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT
    if not os.path.exists(input_dir):
        print(f"ERROR: Folder not found: {input_dir}")
        sys.exit(1)
    series_map = scan_dicom_folder(input_dir)
    if series_map:
        display_info(series_map)
    else:
        print("No DICOM files found!")
