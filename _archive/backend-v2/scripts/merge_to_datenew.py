"""
merge_to_datenew.py - Gop data moi vao folder datanew

Su dung:
  python scripts/merge_to_datenew.py
"""

import os
import shutil

SOURCES = [
    r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_flat\covid_19_ny_sbu",
    r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_flat\lidc_idri",
    r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_flat\nsclc_radiomics",
    r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom_flat\ct_colonography",
]

OUTPUT = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\datanew"


def main():
    os.makedirs(OUTPUT, exist_ok=True)
    
    total = 0
    
    for src_dir in SOURCES:
        if not os.path.exists(src_dir):
            print(f"  Skip (not found): {src_dir}")
            continue
        
        collection = os.path.basename(src_dir)
        print(f"  Copying {collection}...")
        
        count = 0
        for f in os.listdir(src_dir):
            if f.lower().endswith('.dcm'):
                src = os.path.join(src_dir, f)
                dst = os.path.join(OUTPUT, f)
                
                # Avoid overwrite
                if os.path.exists(dst):
                    name, ext = os.path.splitext(f)
                    dst = os.path.join(OUTPUT, f"{name}_{count}{ext}")
                
                shutil.copy2(src, dst)
                count += 1
        
        print(f"    {count} files copied")
        total += count
    
    print(f"\n{'='*50}")
    print(f"  DONE: {total} files")
    print(f"  Folder: {OUTPUT}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
