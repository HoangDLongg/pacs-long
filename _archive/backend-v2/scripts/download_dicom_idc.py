"""
download_dicom_idc.py — Tải MỘT SỐ NHỎ DICOM từ IDC S3

IDC collections rất lớn (hàng chục → hàng trăm GB).
Script này chỉ tải 1 số series nhỏ đủ dùng cho PACS++ demo.

Cài đặt:
  pip install --upgrade idc-index

Sử dụng:
  # Xem danh sách collections
  python scripts/download_dicom_idc.py --list

  # DRY-RUN: Xem trước sẽ tải bao nhiêu (KHÔNG tải)
  python scripts/download_dicom_idc.py --collection lidc_idri --limit 5 --dry-run

  # Tải 5 series từ 1 collection (khoảng 200-500 MB)
  python scripts/download_dicom_idc.py --collection lidc_idri --limit 5

  # Tải preset nhẹ: 3 loại × 5 series = 15 series (~1-2 GB)
  python scripts/download_dicom_idc.py --preset light --dry-run
  python scripts/download_dicom_idc.py --preset light
"""

import os
import sys
import argparse
import time

# ============================================================
# CONFIG
# ============================================================
DATASET_BASE = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset"
DOWNLOAD_DIR = os.path.join(DATASET_BASE, "idc_download")

# ============================================================
# PRESETS — SỐ LƯỢNG NHỎ, đủ cho demo
# Mỗi series CT ~ 50-200 slices ~ 30-100 MB
# ============================================================
PRESETS = {
    # ~15 series, khoảng 1-2 GB
    "light": [
        ("lidc_idri",         "Lung CT",             "CT", 5),
        ("tcga_gbm",          "Brain MR",            "MR", 5),
        ("ct_colonography",   "Abdomen CT",          "CT", 5),
    ],
    # ~30 series, khoảng 2-4 GB
    "medium": [
        ("lidc_idri",         "Lung CT",             "CT", 8),
        ("nsclc_radiomics",   "Lung Cancer CT",      "CT", 5),
        ("tcga_gbm",          "Brain Glioblastoma",  "MR", 7),
        ("tcga_lgg",          "Brain Low-Grade",     "MR", 5),
        ("ct_colonography",   "Abdomen CT",          "CT", 5),
    ],
    # Chỉ chest X-ray (nhẹ, mỗi ảnh ~15 MB)
    "xray": [
        ("covid_19_ny_sbu",   "COVID-19 X-ray/CT",   "CR", 10),
    ],
}


def list_collections(client):
    """Hiển thị danh sách collections trên IDC"""
    print("=" * 70)
    print("  IDC — Danh sách Collections có sẵn")
    print("=" * 70)

    collections = client.get_collections()
    print(f"\n  Tổng: {len(collections)} collections\n")

    for i, c in enumerate(sorted(collections), 1):
        print(f"  {i:>4}. {c}")

    print(f"\n  💡 Dùng --collection <ID> --limit 5 --dry-run để xem trước")


def estimate_and_download(client, collection_id, download_dir,
                          modality=None, limit=5, dry_run=False):
    """Tải 1 số ít series từ collection, có estimate trước"""
    print(f"\n  {'🔍' if dry_run else '📥'} Collection: {collection_id}")

    col_dir = os.path.join(download_dir, collection_id)

    try:
        # Build query — chỉ lấy limit series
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
            print(f"    ⚠️  Không tìm thấy data")
            return 0

        series_count = len(result)
        series_uids = result['SeriesInstanceUID'].tolist()

        # Hiển thị info
        print(f"    Series: {series_count}")
        for _, row in result.iterrows():
            mod = row.get('Modality', '?')
            body = row.get('BodyPartExamined', '?')
            pid = row.get('PatientID', '?')
            desc = str(row.get('SeriesDescription', ''))[:40]
            print(f"      Patient={pid}, {mod}, {body}, {desc}")

        # Ước tính dung lượng
        if modality in ('CR', 'DX', 'MG'):
            est_mb = series_count * 15  # ~15 MB mỗi X-ray series
        elif modality == 'MR':
            est_mb = series_count * 50  # ~50 MB mỗi MR series
        else:
            est_mb = series_count * 80  # ~80 MB mỗi CT series

        print(f"    📊 Ước tính: ~{est_mb} MB ({est_mb/1024:.1f} GB)")

        if dry_run:
            print(f"    ⏸️  DRY-RUN — không tải. Bỏ --dry-run để tải thật.")
            return 0

        # Tải thật
        os.makedirs(col_dir, exist_ok=True)
        print(f"    ⏬ Đang tải {series_count} series → {col_dir}")

        start = time.time()
        client.download_from_selection(
            seriesInstanceUID=series_uids,
            downloadDir=col_dir
        )
        elapsed = time.time() - start

        # Đếm files
        dcm_count = 0
        total_bytes = 0
        for root, dirs, files in os.walk(col_dir):
            for f in files:
                if f.endswith('.dcm'):
                    dcm_count += 1
                    total_bytes += os.path.getsize(os.path.join(root, f))

        size_mb = total_bytes / (1024 * 1024)
        print(f"    ✅ Xong! {dcm_count} files, {size_mb:.0f} MB, {elapsed:.0f}s")
        return dcm_count

    except Exception as e:
        print(f"    ❌ Lỗi: {e}")
        import traceback
        traceback.print_exc()
        return 0


def download_preset(client, preset_name, download_dir, global_limit=None, dry_run=False):
    """Tải theo preset"""
    if preset_name not in PRESETS:
        print(f"  ❌ Preset '{preset_name}' không tồn tại.")
        print(f"  Có: {list(PRESETS.keys())}")
        return

    preset = PRESETS[preset_name]
    total_series = sum(gl or d for _, _, _, d in preset
                       for gl in [global_limit])
    if global_limit:
        total_series = len(preset) * global_limit
    else:
        total_series = sum(d for _, _, _, d in preset)

    print(f"\n{'='*60}")
    print(f"  IDC Download — Preset: {preset_name}")
    print(f"  {len(preset)} collections, ~{total_series} series")
    if dry_run:
        print(f"  ⏸️  MODE: DRY-RUN (chỉ xem, không tải)")
    print(f"{'='*60}")

    total_files = 0
    start = time.time()

    for i, (col_id, desc, modality, default_limit) in enumerate(preset, 1):
        limit = global_limit or default_limit
        print(f"\n  [{i}/{len(preset)}] {desc}")
        count = estimate_and_download(
            client, col_id, download_dir, modality, limit, dry_run
        )
        total_files += count

    elapsed = time.time() - start

    if not dry_run:
        print(f"\n{'='*60}")
        print(f"  🎉 HOÀN TẤT!")
        print(f"  Tổng files: {total_files}")
        print(f"  Thời gian: {elapsed:.0f}s")
        print(f"  Thư mục: {download_dir}")
        print(f"{'='*60}")
    else:
        print(f"\n  ➡️  Để tải thật, chạy lại bỏ --dry-run")


def main():
    parser = argparse.ArgumentParser(
        description="Tải DICOM từ IDC S3 — CHỈ SỐ LƯỢNG NHỎ cho PACS++ demo"
    )
    parser.add_argument("--list", action="store_true",
                        help="Hiển thị danh sách collections")
    parser.add_argument("--collection", type=str,
                        help="Collection ID (vd: lidc_idri)")
    parser.add_argument("--preset", type=str, choices=list(PRESETS.keys()),
                        help="Preset: light (~1-2GB) / medium (~3-4GB) / xray (~150MB)")
    parser.add_argument("--modality", type=str,
                        help="Lọc modality: CT, MR, CR, DX...")
    parser.add_argument("--limit", type=int, default=None,
                        help="Số series tối đa (default: 5 cho --collection, theo preset)")
    parser.add_argument("--output", type=str, default=DOWNLOAD_DIR,
                        help=f"Thư mục lưu (default: {DOWNLOAD_DIR})")
    parser.add_argument("--dry-run", action="store_true",
                        help="Chỉ xem trước, KHÔNG tải")

    args = parser.parse_args()

    # Import
    try:
        from idc_index import IDCClient
    except ImportError:
        print("❌ Chưa cài idc-index. Chạy:")
        print("   pip install --upgrade idc-index")
        sys.exit(1)

    print("⏳ Khởi tạo IDC Client...")
    client = IDCClient()

    os.makedirs(args.output, exist_ok=True)

    if args.list:
        list_collections(client)
    elif args.preset:
        download_preset(client, args.preset, args.output, args.limit, args.dry_run)
    elif args.collection:
        limit = args.limit or 5
        estimate_and_download(
            client, args.collection, args.output,
            args.modality, limit, args.dry_run
        )
    else:
        parser.print_help()
        print(f"""
  💡 Ví dụ nhanh:

  # Xem trước preset nhẹ (~1-2 GB)
  python scripts/download_dicom_idc.py --preset light --dry-run

  # Tải preset nhẹ
  python scripts/download_dicom_idc.py --preset light

  # Chỉ tải 3 series lung CT (~200 MB)
  python scripts/download_dicom_idc.py --collection lidc_idri --limit 3

  # Tải X-ray nhẹ (~150 MB)
  python scripts/download_dicom_idc.py --preset xray
        """)


if __name__ == "__main__":
    main()
