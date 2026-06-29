"""
flatten_dicom.py - Di chuyen DICOM files ve thu muc ngan hon

IDC download tao thu muc rat sau, vuot qua gioi han 260 ky tu tren Windows.
Script nay di chuyen tat ca .dcm files ve thu muc phang hon.

Su dung:
  python scripts/flatten_dicom.py
  python scripts/flatten_dicom.py --input ./dataset/download_10_per_type
"""

import os
import sys
import shutil
from pathlib import Path

DEFAULT_INPUT = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\download_10_per_type"
DEFAULT_OUTPUT = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_flat"


def flatten_dicom(input_dir, output_dir, max_per_folder=500):
    """Di chuyen tat ca .dcm files ve thu muc phang"""
    
    print(f"Input:  {input_dir}")
    print(f"Output: {output_dir}")
    print(f"Max files per folder: {max_per_folder}")
    print()
    
    # Tim tat ca .dcm files
    dcm_files = []
    for root, dirs, files in os.walk(input_dir):
        for f in files:
            if f.lower().endswith('.dcm'):
                dcm_files.append(os.path.join(root, f))
    
    print(f"Found {len(dcm_files)} DICOM files")
    
    if not dcm_files:
        print("No DICOM files found!")
        return
    
    # Tao thu muc output
    os.makedirs(output_dir, exist_ok=True)
    
    # Tao sub-folder theo collection
    collections = {}
    for fpath in dcm_files:
        # Lay collection name tu path
        rel_path = os.path.relpath(fpath, input_dir)
        parts = Path(rel_path).parts
        collection = parts[0] if len(parts) > 1 else "unknown"
        
        if collection not in collections:
            collections[collection] = []
        collections[collection].append(fpath)
    
    print(f"\nCollections found:")
    for col, files in collections.items():
        print(f"  {col}: {len(files)} files")
    
    # Copy files
    total_copied = 0
    
    for collection, files in collections.items():
        col_dir = os.path.join(output_dir, collection)
        os.makedirs(col_dir, exist_ok=True)
        
        print(f"\nCopying {collection}...")
        
        for i, src in enumerate(files):
            # Tao ten file ngan: collection_0001.dcm
            dst_name = f"{collection}_{i:04d}.dcm"
            dst = os.path.join(col_dir, dst_name)
            
            try:
                shutil.copy2(src, dst)
                total_copied += 1
            except Exception as e:
                print(f"  Error copying {src}: {e}")
            
            if (i + 1) % 100 == 0:
                print(f"  {i + 1}/{len(files)} copied")
        
        print(f"  Done: {len(files)} files")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"  HOAN TAT!")
    print(f"  Total copied: {total_copied}")
    print(f"  Output: {output_dir}")
    print(f"{'='*60}")


def main():
    input_dir = DEFAULT_INPUT
    output_dir = DEFAULT_OUTPUT
    
    # Parse args
    for i, arg in enumerate(sys.argv):
        if arg == "--input" and i + 1 < len(sys.argv):
            input_dir = sys.argv[i + 1]
        if arg == "--output" and i + 1 < len(sys.argv):
            output_dir = sys.argv[i + 1]
    
    if not os.path.exists(input_dir):
        print(f"ERROR: Input dir not found: {input_dir}")
        sys.exit(1)
    
    flatten_dicom(input_dir, output_dir)


if __name__ == "__main__":
    main()
