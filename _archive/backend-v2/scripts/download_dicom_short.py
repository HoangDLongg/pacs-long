"""
download_dicom_short.py - Download DICOM tu IDC voi path ngan

Su dung:
  python scripts/download_dicom_short.py
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

DOWNLOAD_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_source"

PRESET = [
    ("covid_19_ny_sbu",     "COVID-19 X-ray",       "CR",  10),
    ("lidc_idri",           "Lung CT",               "CT",  10),
    ("ct_colonography",     "Abdomen CT",            "CT",  10),
    ("tcga_gbm",            "Brain MRI",             "MR",  10),
]


def download_and_flatten(collection_id, label, modality, max_series):
    """Download roi flatten ve path ngan"""
    
    temp_dir = os.path.join(DOWNLOAD_DIR, f"_temp_{collection_id}")
    final_dir = os.path.join(DOWNLOAD_DIR, collection_id)
    
    print(f"\n{'='*60}")
    print(f"  {label} ({modality}) - {max_series} series")
    print(f"{'='*60}")
    
    if os.path.exists(final_dir):
        dcm_count = len([f for f in os.listdir(final_dir) if f.endswith('.dcm')])
        if dcm_count > 0:
            print(f"  Already exists: {dcm_count} files. Skipping.")
            return True
    
    os.makedirs(temp_dir, exist_ok=True)
    
    # Download bang idc-index
    cmd = [
        sys.executable, "-c",
        f"""
import idc_index
client = idc_index.IDCClient()
results = client.download_dicom_series(
    collection="{collection_id}",
    modality="{modality}",
    max_series={max_series},
    download_dir=r"{temp_dir}"
)
print(f"Downloaded: {{len(results) if results else 0}} files")
"""
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        print(result.stdout[-200:] if result.stdout else "No output")
        if result.stderr:
            print(f"  Warning: {result.stderr[-200:]}")
    except subprocess.TimeoutExpired:
        print(f"  TIMEOUT after 600s")
        return False
    except Exception as e:
        print(f"  Error: {e}")
        return False
    
    # Flatten
    print(f"  Flattening...")
    os.makedirs(final_dir, exist_ok=True)
    
    count = 0
    for root, dirs, files in os.walk(temp_dir):
        for f in files:
            if f.lower().endswith('.dcm'):
                src = os.path.join(root, f)
                dst = os.path.join(final_dir, f"{collection_id}_{count:04d}.dcm")
                try:
                    shutil.copy2(src, dst)
                    count += 1
                except:
                    pass
    
    print(f"  Total: {count} files")
    
    # Cleanup temp
    try:
        shutil.rmtree(temp_dir, ignore_errors=True)
    except:
        pass
    
    return count > 0


def main():
    print(f"\nDownload DICOM voi path ngan")
    print(f"Output: {DOWNLOAD_DIR}\n")
    
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    
    success = 0
    for col_id, label, modality, max_series in PRESET:
        try:
            if download_and_flatten(col_id, label, modality, max_series):
                success += 1
        except Exception as e:
            print(f"  FAILED: {e}")
    
    print(f"\n{'='*60}")
    print(f"  DONE: {success}/{len(PRESET)} collections")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
