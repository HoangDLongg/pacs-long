"""
fix_long_path.py - Bat Windows Long Path Support va flatten DICOM

Su dung:
  python scripts/fix_long_path.py
  # Chay voi quyen Administrator
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

INPUT_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_new"
OUTPUT_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_flat"


def enable_long_paths():
    """Bat Windows Long Path Support qua Registry"""
    print("Checking Windows Long Path Support...")
    
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\FileSystem",
            0, winreg.KEY_READ
        )
        value, _ = winreg.QueryValueEx(key, "LongPathsEnabled")
        winreg.CloseKey(key)
        
        if value == 1:
            print("  Long paths already enabled!")
            return True
        else:
            print("  Long paths disabled. Enabling...")
    except FileNotFoundError:
        print("  Long paths key not found. Enabling...")
    
    try:
        # Try to enable via registry
        subprocess.run([
            "reg", "add",
            r"HKLM\SYSTEM\CurrentControlSet\Control\FileSystem",
            "/v", "LongPathsEnabled", "/t", "REG_DWORD", "/d", "1", "/f"
        ], capture_output=True, check=True)
        print("  Long paths enabled! (may need restart)")
        return True
    except Exception as e:
        print(f"  Cannot enable: {e}")
        print("  Run this script as Administrator, or enable manually:")
        print("  1. Open regedit")
        print("  2. Go to HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\FileSystem")
        print("  3. Set LongPathsEnabled to 1")
        return False


def flatten_with_long_paths(input_dir, output_dir):
    """Flatten DICOM files using \\\\?\\ prefix for long paths"""
    
    print(f"\nFlattening DICOM files...")
    print(f"  Input:  {input_dir}")
    print(f"  Output: {output_dir}")
    
    # Use \\\\?\\ prefix to bypass path length limit
    input_unc = "\\\\?\\" + os.path.abspath(input_dir)
    
    # Find all .dcm files
    dcm_files = []
    print("  Scanning for .dcm files...")
    
    for root, dirs, files in os.walk(input_unc):
        for f in files:
            if f.lower().endswith('.dcm'):
                # Get the real path (without \\\\?\\)
                full_path = os.path.join(root, f)
                real_path = full_path[4:]  # Remove \\\\?\\ prefix
                dcm_files.append((full_path, real_path))
    
    print(f"  Found {len(dcm_files)} DICOM files")
    
    if not dcm_files:
        print("  No DICOM files found!")
        return
    
    # Group by collection (parent folder name)
    collections = {}
    for full_path, real_path in dcm_files:
        # Extract collection name from path
        parts = Path(real_path).parts
        # Find the collection folder (after dicom_new)
        try:
            idx = parts.index("dicom_new")
            collection = parts[idx + 1] if idx + 1 < len(parts) else "unknown"
        except ValueError:
            collection = "unknown"
        
        if collection not in collections:
            collections[collection] = []
        collections[collection].append(full_path)
    
    print(f"  Collections: {list(collections.keys())}")
    
    # Copy files to flat structure
    total_copied = 0
    
    for collection, files in collections.items():
        col_dir = os.path.join(output_dir, collection)
        os.makedirs(col_dir, exist_ok=True)
        
        print(f"\n  Copying {collection} ({len(files)} files)...")
        
        for i, src in enumerate(files):
            dst_name = f"{collection}_{i:04d}.dcm"
            dst = os.path.join(col_dir, dst_name)
            
            try:
                shutil.copy2(src, dst)
                total_copied += 1
            except Exception as e:
                if i < 3:  # Only show first 3 errors
                    print(f"    Error: {e}")
            
            if (i + 1) % 100 == 0:
                print(f"    {i + 1}/{len(files)} copied")
        
        print(f"    Done: {len(files)} files")
    
    print(f"\n{'='*60}")
    print(f"  HOAN TAT!")
    print(f"  Total copied: {total_copied}")
    print(f"  Output: {output_dir}")
    print(f"{'='*60}")


def main():
    if not os.path.exists(INPUT_DIR):
        print(f"ERROR: Input dir not found: {INPUT_DIR}")
        sys.exit(1)
    
    # Step 1: Enable long paths
    enable_long_paths()
    
    # Step 2: Flatten files
    flatten_with_long_paths(INPUT_DIR, OUTPUT_DIR)


if __name__ == "__main__":
    main()
