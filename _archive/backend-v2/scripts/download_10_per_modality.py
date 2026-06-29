"""
download_10_per_modality.py - Tai 10 DICOM cho moi loai modality

Su dung:
  python scripts/download_10_per_modality.py --dry-run    # Xem truoc
  python scripts/download_10_per_modality.py              # Tai that
"""

import os
import sys
import time

DATASET_BASE = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset"
DOWNLOAD_DIR = os.path.join(DATASET_BASE, "download_10_per_type")

# Moi modality: (collection_id, mo ta, modality, so series)
PRESET = [
    # X-quang nguc (CR) - Cho AI analysis
    ("covid_19_ny_sbu",     "COVID-19 X-ray",       "CR",  10),
    
    # CT phoi (CT) - Cho AI analysis + lung CT
    ("lidc_idri",           "Lung CT (LIDC-IDRI)",   "CT",  10),
    
    # CT bung (CT)
    ("ct_colonography",     "Abdomen CT",            "CT",  10),
    
    # MRI nao (MR)
    ("tcga_gbm",            "Brain MRI (Glioblastoma)", "MR", 10),
    
    # CT nguc ung thu (CT)
    ("nsclc_radiomics",     "Lung Cancer CT",        "CT",  10),
]


def download_collection(client, collection_id, description, modality, limit, download_dir, dry_run=False):
    """Download 1 collection"""
    print(f"\n{'='*60}")
    print(f"  {'[DRY-RUN]' if dry_run else '[DOWNLOAD]'} {description}")
    print(f"  Collection: {collection_id} | Modality: {modality} | Limit: {limit}")
    print(f"{'='*60}")
    
    col_dir = os.path.join(download_dir, collection_id)
    
    try:
        # Query series
        mod_filter = f"AND Modality = '{modality}'" if modality else ""
        query = f"""
            SELECT DISTINCT SeriesInstanceUID, Modality,
                   PatientID, BodyPartExamined, SeriesDescription
            FROM index
            WHERE collection_id = '{collection_id}'
            {mod_filter}
            LIMIT {limit}
        """
        
        result = client.sql_query(query)
        
        if result is None or len(result) == 0:
            print(f"  [WARN] Khong tim thay data")
            return 0
        
        series_count = len(result)
        series_uids = result['SeriesInstanceUID'].tolist()
        
        # Hien thi info
        print(f"\n  Series tim thay: {series_count}")
        for _, row in result.iterrows():
            mod = row.get('Modality', '?')
            body = row.get('BodyPartExamined', '?')
            pid = row.get('PatientID', '?')
            desc = str(row.get('SeriesDescription', ''))[:40]
            print(f"    - Patient={pid}, {mod}, {body}, {desc}")
        
        # Uoc tinh dung luong
        if modality in ('CR', 'DX', 'MG'):
            est_mb = series_count * 15
        elif modality == 'MR':
            est_mb = series_count * 50
        else:
            est_mb = series_count * 80
        
        print(f"\n  Est. size: ~{est_mb} MB ({est_mb/1024:.1f} GB)")
        
        if dry_run:
            print(f"  DRY-RUN - khong tai")
            return 0
        
        # Download
        os.makedirs(col_dir, exist_ok=True)
        print(f"\n  Dang tai...")
        
        start = time.time()
        client.download_from_selection(
            seriesInstanceUID=series_uids,
            downloadDir=col_dir
        )
        elapsed = time.time() - start
        
        # Dem files
        dcm_count = 0
        total_bytes = 0
        for root, dirs, files in os.walk(col_dir):
            for f in files:
                if f.endswith('.dcm'):
                    dcm_count += 1
                    total_bytes += os.path.getsize(os.path.join(root, f))
        
        size_mb = total_bytes / (1024 * 1024)
        print(f"  Done! {dcm_count} files, {size_mb:.0f} MB, {elapsed:.0f}s")
        return dcm_count
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return 0


def main():
    # Parse args
    dry_run = "--dry-run" in sys.argv
    custom_limit = None
    
    for i, arg in enumerate(sys.argv):
        if arg == "--limit" and i + 1 < len(sys.argv):
            custom_limit = int(sys.argv[i + 1])
        if arg == "--output" and i + 1 < len(sys.argv):
            global DOWNLOAD_DIR
            DOWNLOAD_DIR = sys.argv[i + 1]
    
    # Import
    try:
        from idc_index import IDCClient
    except ImportError:
        print("[ERROR] Chua cai idc-index. Chay:")
        print("   pip install --upgrade idc-index")
        sys.exit(1)
    
    print("=" * 60)
    print("  DOWNLOAD DICOM - 10 per modality")
    print("=" * 60)
    print(f"  Output: {DOWNLOAD_DIR}")
    print(f"  Mode: {'DRY-RUN' if dry_run else 'DOWNLOAD'}")
    if custom_limit:
        print(f"  Custom limit: {custom_limit}")
    
    total_series = sum(custom_limit or d for _, _, _, d in PRESET)
    print(f"  Total: {len(PRESET)} collections x ~{custom_limit or 10} series = ~{total_series} series")
    print(f"  Est. size: ~{total_series * 50} MB")
    
    if dry_run:
        print("\n  DRY-RUN mode - chi xem, khong tai")
    else:
        print("\n  Bat dau tai...")
    
    # Init client
    print("\nKhoi tao IDC Client...")
    client = IDCClient()
    
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    
    # Download
    total_files = 0
    start = time.time()
    
    for i, (col_id, desc, modality, default_limit) in enumerate(PRESET, 1):
        limit = custom_limit or default_limit
        print(f"\n[{i}/{len(PRESET)}]", end="")
        count = download_collection(
            client, col_id, desc, modality, limit, DOWNLOAD_DIR, dry_run
        )
        total_files += count
    
    elapsed = time.time() - start
    
    # Summary
    print(f"\n{'='*60}")
    if dry_run:
        print(f"  DRY-RUN HOAN TAT")
        print(f"  De tai that, chay lai bo --dry-run")
    else:
        print(f"  HOAN TAT!")
        print(f"  Tong files: {total_files}")
        print(f"  Thoi gian: {elapsed:.0f}s ({elapsed/60:.1f} phut)")
        print(f"  Thu muc: {DOWNLOAD_DIR}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
