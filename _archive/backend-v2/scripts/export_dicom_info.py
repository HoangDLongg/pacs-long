"""
export_dicom_info.py — Xuất thông tin DICOM trước khi upload

Phân tích folder DICOM đã download, hiển thị:
- Mỗi series có bao nhiêu slices (ảnh)
- Modality, Body Part, Patient info
- Kích thước file, tổng dung lượng
- Xuất ra CSV/Markdown để review

Sử dụng:
  python scripts/export_dicom_info.py
  python scripts/export_dicom_info.py --input ./dataset/download_10_per_type
  python scripts/export_dicom_info.py --export csv
"""

import os
import sys
import argparse
from pathlib import Path
from collections import defaultdict
from datetime import datetime

# Default input directory
DEFAULT_INPUT = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\download_10_per_type"


def scan_dicom_folder(input_dir):
    """Scan folder, group DICOM files by series"""
    
    series_map = defaultdict(list)
    total_files = 0
    
    print(f"\n🔍 Scanning: {input_dir}\n")
    
    for root, dirs, files in os.walk(input_dir):
        for f in files:
            if not f.lower().endswith('.dcm'):
                continue
            
            filepath = os.path.join(root, f)
            total_files += 1
            
            try:
                import pydicom
                ds = pydicom.dcmread(filepath, stop_before_pixels=True)  # Fast read
                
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
                print(f"  ⚠️ Error reading {f}: {e}")
    
    print(f"  Total DICOM files: {total_files}")
    print(f"  Total series: {len(series_map)}")
    
    return series_map


def display_series_info(series_map):
    """Hiển thị thông tin từng series"""
    
    print(f"\n{'='*80}")
    print(f"  DICOM SERIES INFORMATION")
    print(f"{'='*80}")
    
    total_size = 0
    total_slices = 0
    
    for i, (uid, files) in enumerate(series_map.items(), 1):
        info = files[0]  # Lấy info từ file đầu
        n_slices = len(files)
        series_size = sum(f['file_size'] for f in files)
        
        total_size += series_size
        total_slices += n_slices
        
        # Format date
        study_date = info['study_date']
        if study_date and study_date != 'N/A':
            try:
                study_date = f"{study_date[:4]}-{study_date[4:6]}-{study_date[6:]}"
            except:
                pass
        
        print(f"\n  [{i}] Series {uid[:30]}...")
        print(f"  {'─'*70}")
        print(f"  Patient:      {info['patient_name']} (ID: {info['patient_id']})")
        print(f"  Modality:     {info['modality']}")
        print(f"  Body Part:    {info['body_part']}")
        print(f"  Study Date:   {study_date}")
        print(f"  Institution:  {info['institution']}")
        print(f"  Description:  {info['study_desc']}")
        print(f"  Series Desc:  {info['series_desc']}")
        print(f"  Image Size:   {info['rows']} × {info['cols']} px")
        print(f"  Bits:         {info['bits']}-bit")
        print(f"  Slices:       {n_slices} ảnh")
        print(f"  Total Size:   {series_size / (1024*1024):.1f} MB")
        print(f"  Folder:       {Path(files[0]['file']).parent}")
    
    print(f"\n{'='*80}")
    print(f"  TỔNG KẾT")
    print(f"{'='*80}")
    print(f"  Series:    {len(series_map)}")
    print(f"  Slices:    {total_slices} ảnh")
    print(f"  Dung lượng: {total_size / (1024*1024):.0f} MB ({total_size / (1024*1024*1024):.2f} GB)")
    print(f"{'='*80}\n")


def export_csv(series_map, output_file):
    """Xuất ra CSV"""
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
    
    print(f"  ✅ Đã xuất CSV: {output_file}")


def export_markdown(series_map, output_file):
    """Xuất ra Markdown"""
    
    lines = [
        "# DICOM Series Information",
        "",
        f"**Quét lúc:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Tổng quan",
        "",
        f"| Metric | Value |",
        f"|---|---|",
        f"| Total Series | {len(series_map)} |",
        f"| Total Slices | {sum(len(f) for f in series_map.values())} |",
        f"| Total Size | {sum(sum(ff['file_size'] for ff in f) for f in series_map.values()) / (1024*1024):.0f} MB |",
        "",
        "## Chi tiết từng Series",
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
            f"| Series Desc | {info['series_desc']} |",
            f"| Image Size | {info['rows']} × {info['cols']} px |",
            f"| Bits | {info['bits']}-bit |",
            f"| **Slices** | **{n_slices} ảnh** |",
            f"| Size | {size_mb:.1f} MB |",
            f"| Folder | `{Path(files[0]['file']).parent}` |",
            "",
        ])
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    print(f"  ✅ Đã xuất Markdown: {output_file}")


def main():
    parser = argparse.ArgumentParser(description="Xuất thông tin DICOM trước khi upload")
    parser.add_argument("--input", type=str, default=DEFAULT_INPUT,
                        help=f"Thư mục DICOM (default: {DEFAULT_INPUT})")
    parser.add_argument("--export", type=str, choices=['csv', 'md', 'both'], default='both',
                        help="Xuất format: csv, md, hoặc both (default: both)")
    parser.add_argument("--output", type=str, default=None,
                        help="Thư mục output (default: same as input)")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"❌ Thư mục không tồn tại: {args.input}")
        print(f"\n💡 Download DICOM trước:")
        print(f"   python scripts/download_10_per_modality.py")
        sys.exit(1)
    
    # Scan
    series_map = scan_dicom_folder(args.input)
    
    if not series_map:
        print("❌ Không tìm thấy file DICOM nào")
        sys.exit(1)
    
    # Display
    display_series_info(series_map)
    
    # Export
    output_dir = args.output or args.input
    
    if args.export in ('csv', 'both'):
        csv_file = os.path.join(output_dir, "dicom_info.csv")
        export_csv(series_map, csv_file)
    
    if args.export in ('md', 'both'):
        md_file = os.path.join(output_dir, "dicom_info.md")
        export_markdown(series_map, md_file)
    
    print(f"\n📋 Tiếp theo:")
    print(f"   1. Review file dicom_info.md/csv")
    print(f"   2. Upload lên Orthanc:")
    print(f"      python scripts/bulk_upload.py")
    print(f"   3. Hoặc upload folder cụ thể:")
    print(f"      python scripts/bulk_upload.py --input {args.input}")


if __name__ == "__main__":
    main()
