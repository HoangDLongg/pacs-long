"""
export_patient_info.py - Xuat thong tin benh nhan tu DICOM

Su dung:
  python scripts/export_patient_info.py
"""

import os
import sys
import csv
from pathlib import Path
from collections import defaultdict
from datetime import datetime

DATASET_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset"


def scan_all_dicom():
    """Scan tat ca DICOM trong dataset"""
    
    all_series = []
    
    # Scan all subdirectories
    for root, dirs, files in os.walk(DATASET_DIR):
        for f in files:
            if not f.lower().endswith('.dcm'):
                continue
            
            filepath = os.path.join(root, f)
            
            try:
                import pydicom
                ds = pydicom.dcmread(filepath, stop_before_pixels=True)
                
                # Get collection name from path
                rel_path = os.path.relpath(filepath, DATASET_DIR)
                parts = Path(rel_path).parts
                collection = parts[0] if len(parts) > 1 else "unknown"
                
                # Get patient info
                patient_id = getattr(ds, 'PatientID', 'N/A')
                patient_name = str(getattr(ds, 'PatientName', 'N/A'))
                modality = getattr(ds, 'Modality', 'N/A')
                body_part = getattr(ds, 'BodyPartExamined', 'N/A')
                study_date = getattr(ds, 'StudyDate', 'N/A')
                study_desc = getattr(ds, 'StudyDescription', 'N/A')
                series_desc = getattr(ds, 'SeriesDescription', 'N/A')
                institution = getattr(ds, 'InstitutionName', 'N/A')
                series_uid = getattr(ds, 'SeriesInstanceUID', 'N/A')
                
                # Format date
                if study_date and study_date != 'N/A':
                    try:
                        study_date = f"{study_date[:4]}-{study_date[4:6]}-{study_date[6:]}"
                    except:
                        pass
                
                all_series.append({
                    'collection': collection,
                    'patient_id': patient_id,
                    'patient_name': patient_name,
                    'modality': modality,
                    'body_part': body_part,
                    'study_date': study_date,
                    'study_desc': study_desc,
                    'series_desc': series_desc,
                    'institution': institution,
                    'series_uid': series_uid,
                    'file_path': filepath,
                    'file_size': os.path.getsize(filepath),
                })
                
            except Exception as e:
                pass
    
    return all_series


def group_by_series(all_series):
    """Group by series UID"""
    series_map = defaultdict(list)
    
    for item in all_series:
        uid = item['series_uid']
        series_map[uid].append(item)
    
    return series_map


def display_summary(series_map):
    """Hien thi tong hop"""
    
    total_files = sum(len(files) for files in series_map.values())
    total_size = sum(sum(f['file_size'] for f in files) for files in series_map.values())
    
    # Group by collection
    collections = defaultdict(lambda: {'series': 0, 'files': 0, 'size': 0})
    for uid, files in series_map.items():
        col = files[0]['collection']
        collections[col]['series'] += 1
        collections[col]['files'] += len(files)
        collections[col]['size'] += sum(f['file_size'] for f in files)
    
    # Group by modality
    modalities = defaultdict(lambda: {'series': 0, 'files': 0})
    for uid, files in series_map.items():
        mod = files[0]['modality']
        modalities[mod]['series'] += 1
        modalities[mod]['files'] += len(files)
    
    # Group by patient
    patients = defaultdict(lambda: {'studies': set(), 'series': 0, 'files': 0})
    for uid, files in series_map.items():
        pid = files[0]['patient_id']
        patients[pid]['studies'].add(files[0]['study_desc'])
        patients[pid]['series'] += 1
        patients[pid]['files'] += len(files)
    
    print(f"\n{'='*70}")
    print(f"  TONG HOP DATA DICOM")
    print(f"{'='*70}")
    print(f"  Tong series:    {len(series_map)}")
    print(f"  Tong files:     {total_files}")
    print(f"  Tong dung luong: {total_size / (1024*1024):.0f} MB ({total_size / (1024*1024*1024):.2f} GB)")
    
    print(f"\n  THEO COLLECTION:")
    for col, info in sorted(collections.items()):
        print(f"    {col}: {info['series']} series, {info['files']} files, {info['size']/(1024*1024):.0f} MB")
    
    print(f"\n  THEO MODALITY:")
    for mod, info in sorted(modalities.items()):
        print(f"    {mod}: {info['series']} series, {info['files']} files")
    
    print(f"\n  THEO BENH NHAN:")
    print(f"    Tong: {len(patients)} benh nhan")
    
    for pid, info in sorted(patients.items()):
        studies = ', '.join(info['studies']) if info['studies'] else 'N/A'
        print(f"    {pid}: {info['series']} series, {info['files']} files")
    
    print(f"{'='*70}\n")


def display_patient_table(series_map):
    """Hien thi bang thong tin benh nhan"""
    
    print(f"\n{'='*100}")
    print(f"  BANG THONG TIN BENH NHAN")
    print(f"{'='*100}")
    print(f"{'STT':<5} {'Patient ID':<25} {'Collection':<20} {'Modality':<10} {'Body Part':<12} {'Series':<8} {'Files':<8} {'Size':<10}")
    print(f"{'-'*100}")
    
    # Group by patient + collection
    patient_col = defaultdict(lambda: {'series': 0, 'files': 0, 'size': 0, 'modality': '', 'body_part': ''})
    
    for uid, files in series_map.items():
        info = files[0]
        key = (info['patient_id'], info['collection'])
        patient_col[key]['series'] += 1
        patient_col[key]['files'] += len(files)
        patient_col[key]['size'] += sum(f['file_size'] for f in files)
        patient_col[key]['modality'] = info['modality']
        patient_col[key]['body_part'] = info['body_part']
    
    for i, ((pid, col), info) in enumerate(sorted(patient_col.items()), 1):
        size_mb = info['size'] / (1024*1024)
        print(f"{i:<5} {pid:<25} {col:<20} {info['modality']:<10} {info['body_part']:<12} {info['series']:<8} {info['files']:<8} {size_mb:<10.1f} MB")
    
    print(f"{'-'*100}")
    
    total_series = sum(info['series'] for info in patient_col.values())
    total_files = sum(info['files'] for info in patient_col.values())
    total_size = sum(info['size'] for info in patient_col.values()) / (1024*1024)
    print(f"{'':5} {'TONG':25} {'':20} {'':10} {'':12} {total_series:<8} {total_files:<8} {total_size:<10.1f} MB")
    print(f"{'='*100}\n")


def export_csv(series_map, output_file):
    """Xuat ra CSV"""
    
    rows = []
    for uid, files in series_map.items():
        info = files[0]
        rows.append({
            'series_uid': uid,
            'patient_id': info['patient_id'],
            'patient_name': info['patient_name'],
            'collection': info['collection'],
            'modality': info['modality'],
            'body_part': info['body_part'],
            'study_date': info['study_date'],
            'study_desc': info['study_desc'],
            'series_desc': info['series_desc'],
            'institution': info['institution'],
            'slices': len(files),
            'total_size_mb': round(sum(f['file_size'] for f in files) / (1024*1024), 1),
        })
    
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"  CSV exported: {output_file}")


def export_markdown(series_map, output_file):
    """Xuat ra Markdown"""
    
    lines = [
        "# DICOM Patient Information",
        "",
        f"**Export time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Summary",
        "",
        f"| Metric | Value |",
        f"|---|---|",
        f"| Total Series | {len(series_map)} |",
        f"| Total Slices | {sum(len(f) for f in series_map.values())} |",
        f"| Total Size | {sum(sum(ff['file_size'] for ff in f) for f in series_map.values()) / (1024*1024):.0f} MB |",
        "",
        "## Patient Details",
        "",
    ]
    
    # Group by patient
    patients = defaultdict(list)
    for uid, files in series_map.items():
        pid = files[0]['patient_id']
        patients[pid].append((uid, files))
    
    for pid, series_list in sorted(patients.items()):
        total_files = sum(len(files) for _, files in series_list)
        total_size = sum(sum(f['file_size'] for f in files) for _, files in series_list) / (1024*1024)
        
        lines.extend([
            f"### Patient: {pid}",
            "",
            f"| Field | Value |",
            f"|---|---|",
            f"| Collection | {series_list[0][1][0]['collection']} |",
            f"| Modality | {series_list[0][1][0]['modality']} |",
            f"| Body Part | {series_list[0][1][0]['body_part']} |",
            f"| Series Count | {len(series_list)} |",
            f"| Total Slices | {total_files} |",
            f"| Total Size | {total_size:.1f} MB |",
            "",
            "**Series:**",
            "",
        ])
        
        for uid, files in series_list:
            info = files[0]
            lines.append(f"- {info['study_desc']} ({info['series_desc']}) - {len(files)} slices")
        
        lines.append("")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    print(f"  Markdown exported: {output_file}")


def main():
    print(f"\nScanning DICOM in: {DATASET_DIR}")
    
    # Scan
    all_series = scan_all_dicom()
    
    if not all_series:
        print("ERROR: No DICOM files found!")
        sys.exit(1)
    
    # Group by series
    series_map = group_by_series(all_series)
    
    # Display
    display_summary(series_map)
    display_patient_table(series_map)
    
    # Export
    csv_file = os.path.join(DATASET_DIR, "patient_info.csv")
    md_file = os.path.join(DATASET_DIR, "patient_info.md")
    
    export_csv(series_map, csv_file)
    export_markdown(series_map, md_file)


if __name__ == "__main__":
    main()
