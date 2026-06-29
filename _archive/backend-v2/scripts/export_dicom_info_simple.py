"""
export_dicom_info_simple.py - Xuat thong tin DICOM (khong co emoji)

Su dung:
  python scripts/export_dicom_info_simple.py
  python scripts/export_dicom_info_simple.py --input ./dataset/dicom_flat
"""

import os
import sys
import argparse
from pathlib import Path
from collections import defaultdict
from datetime import datetime

DEFAULT_INPUT = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_flat"


def scan_dicom_folder(input_dir):
    """Scan folder, group DICOM files by series"""
    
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
                    'series_desc': getattr(ds, 'SeriesDescription', 'N/A'),
                    'institution': getattr(ds, 'InstitutionName', 'N/A'),
                    'rows': getattr(ds, 'Rows', 0),
                    'cols': getattr(ds, 'Columns', 0),
                    'bits': getattr(ds, 'BitsAllocated', 0),
                    'file_size': os.path.getsize(filepath),
                })
                
            except Exception as e:
                if total_files <= 5:  # Chi hien 5 loi dau
                    print(f"  Warning: Error reading {f}: {e}")
    
    print(f"  Total DICOM files: {total_files}")
    print(f"  Total series: {len(series_map)}")
    
    return series_map


def display_series_info(series_map):
    """Hien thi thong tin tung series"""
    
    print(f"\n{'='*80}")
    print(f"  DICOM SERIES INFORMATION")
    print(f"{'='*80}")
    
    total_size = 0
    total_slices = 0
    
    for i, (uid, files) in enumerate(series_map.items(), 1):
        info = files[0]
        n_slices = len(files)
        series_size = sum(f['file_size'] for f in files)
        
        total_size += series_size
        total_slices += n_slices
        
        study_date = info['study_date']
        if study_date and study_date != 'N/A':
            try:
                study_date = f"{study_date[:4]}-{study_date[4:6]}-{study_date[6:]}"
            except:
                pass
        
        print(f"\n  [{i}] Series {uid[:30]}...")
        print(f"  {'-'*70}")
        print(f"  Patient:      {info['patient_name']} (ID: {info['patient_id']})")
        print(f"  Modality:     {info['modality']}")
        print(f"  Body Part:    {info['body_part']}")
        print(f"  Study Date:   {study_date}")
        print(f"  Institution:  {info['institution']}")
        print(f"  Description:  {info['study_desc']}")
        print(f"  Series Desc:  {info['series_desc']}")
        print(f"  Image Size:   {info['rows']} x {info['cols']} px")
        print(f"  Bits:         {info['bits']}-bit")
        print(f"  Slices:       {n_slices} images")
        print(f"  Total Size:   {series_size / (1024*1024):.1f} MB")
    
    print(f"\n{'='*80}")
    print(f"  SUMMARY")
    print(f"{'='*80}")
    print(f"  Series:    {len(series_map)}")
    print(f"  Slices:    {total_slices} images")
    print(f"  Size:      {total_size / (1024*1024):.0f} MB ({total_size / (1024*1024*1024):.2f} GB)")
    print(f"{'='*80}\n")


def export_csv(series_map, output_file):
    """Xuat ra CSV"""
    import csv
    
    rows = []
    for uid, files in series_map.items():
        info = files[0]
        rows.append({
            'series_uid': uid,
            'patient_id': info['patient_id'],
            'patient_name': info['patient_name'],
            'modality': info['modality'],
            'body_part': info['body_part'],
            'study_date': info['study_date'],
            'study_desc': info['study_desc'],
            'series_desc': info['series_desc'],
            'institution': info['institution'],
            'rows': info['rows'],
            'columns': info['cols'],
            'bits': info['bits'],
            'slices': len(files),
            'total_size_mb': round(sum(f['file_size'] for f in files) / (1024*1024), 1),
            'folder': str(Path(files[0]['file']).parent),
        })
    
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"  CSV exported: {output_file}")


def export_markdown(series_map, output_file):
    """Xuat ra Markdown"""
    
    lines = [
        "# DICOM Series Information",
        "",
        f"**Scan time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Summary",
        "",
        f"| Metric | Value |",
        f"|---|---|",
        f"| Total Series | {len(series_map)} |",
        f"| Total Slices | {sum(len(f) for f in series_map.values())} |",
        f"| Total Size | {sum(sum(ff['file_size'] for ff in f) for f in series_map.values()) / (1024*1024):.0f} MB |",
        "",
        "## Series Details",
        "",
    ]
    
    for i, (uid, files) in enumerate(series_map.items(), 1):
        info = files[0]
        n_slices = len(files)
        size_mb = sum(f['file_size'] for f in files) / (1024*1024)
        
        study_date = info['study_date']
        if study_date and study_date != 'N/A':
            try:
                study_date = f"{study_date[:4]}-{study_date[4:6]}-{study_date[6:]}"
            except:
                pass
        
        lines.extend([
            f"### {i}. {info['modality']} - {info['body_part']}",
            "",
            f"| Field | Value |",
            f"|---|---|",
            f"| Patient | {info['patient_name']} ({info['patient_id']}) |",
            f"| Modality | {info['modality']} |",
            f"| Body Part | {info['body_part']} |",
            f"| Study Date | {study_date} |",
            f"| Institution | {info['institution']} |",
            f"| Description | {info['study_desc']} |",
            f"| Image Size | {info['rows']} x {info['cols']} px |",
            f"| Bits | {info['bits']}-bit |",
            f"| **Slices** | **{n_slices} images** |",
            f"| Size | {size_mb:.1f} MB |",
            "",
        ])
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    print(f"  Markdown exported: {output_file}")


def main():
    parser = argparse.ArgumentParser(description="Export DICOM info (no emoji)")
    parser.add_argument("--input", type=str, default=DEFAULT_INPUT,
                        help=f"DICOM folder (default: {DEFAULT_INPUT})")
    parser.add_argument("--export", type=str, choices=['csv', 'md', 'both'], default='both',
                        help="Export format (default: both)")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"ERROR: Folder not found: {args.input}")
        sys.exit(1)
    
    # Scan
    series_map = scan_dicom_folder(args.input)
    
    if not series_map:
        print("ERROR: No DICOM files found")
        sys.exit(1)
    
    # Display
    display_series_info(series_map)
    
    # Export
    if args.export in ('csv', 'both'):
        csv_file = os.path.join(args.input, "dicom_info.csv")
        export_csv(series_map, csv_file)
    
    if args.export in ('md', 'both'):
        md_file = os.path.join(args.input, "dicom_info.md")
        export_markdown(series_map, md_file)


if __name__ == "__main__":
    main()
