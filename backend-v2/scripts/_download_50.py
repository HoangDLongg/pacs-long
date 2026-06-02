"""Tai 50 DICOM files tu 50 benh nhan KHAC NHAU (IDC S3)"""
import os
import sys
import time

DOWNLOAD_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\idc_new"
TARGET = 50

# Chon collections co nhieu patients, uu tien CR/DX (1 file/series = 1 file/patient)
# Moi query lay 1 series/patient => moi patient chi 1 file
SOURCES = [
    # X-ray collections (1 file = 1 patient, nhe)
    ("nlst",              "CR", 15, "Lung Screening X-ray"),
    ("covid_19_ny_sbu",   "CR", 10, "COVID X-ray"),
    ("midrc_ricord_1a",   "CR", 10, "COVID RICORD X-ray"),
    # CT (moi patient 1 series, ~50-200 files nhung chi lay 1 instance)
    ("lidc_idri",         "CT", 5,  "Lung CT"),
    ("nsclc_radiomics",   "CT", 5,  "NSCLC CT"),
    ("tcga_gbm",          "MR", 5,  "Brain GBM MR"),
]


def main():
    from idc_index import IDCClient

    print("=" * 60)
    print(f"  Tai ~{TARGET} DICOM, moi file = 1 benh nhan khac nhau")
    print("=" * 60)

    print("\nKhoi tao IDC Client...")
    client = IDCClient()
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    all_patients_seen = set()
    total_downloaded = 0
    start = time.time()

    for col_id, modality, limit, desc in SOURCES:
        if total_downloaded >= TARGET:
            break

        remaining = TARGET - total_downloaded
        actual_limit = min(limit, remaining)

        print(f"\n[{total_downloaded}/{TARGET}] {desc} ({col_id}, {modality}, max {actual_limit} patients)")

        try:
            # KEY: GROUP BY PatientID => 1 series per patient
            query = f"""
                SELECT PatientID,
                       FIRST(SeriesInstanceUID) as SeriesInstanceUID,
                       FIRST(Modality) as Modality,
                       FIRST(BodyPartExamined) as BodyPartExamined,
                       FIRST(StudyDate) as StudyDate,
                       FIRST(StudyDescription) as StudyDescription
                FROM index
                WHERE collection_id = '{col_id}'
                  AND Modality = '{modality}'
                GROUP BY PatientID
                LIMIT {actual_limit}
            """
            result = client.sql_query(query)

            if result is None or len(result) == 0:
                print(f"  Khong co data, skip")
                continue

            # Filter patients da thay
            new_rows = []
            for _, row in result.iterrows():
                pid = row['PatientID']
                if pid not in all_patients_seen:
                    all_patients_seen.add(pid)
                    new_rows.append(row)

            if not new_rows:
                print(f"  Tat ca patients da co, skip")
                continue

            print(f"  {len(new_rows)} patients moi:")
            for row in new_rows[:5]:
                pid = row.get('PatientID', '?')
                body = str(row.get('BodyPartExamined', '?'))
                date = str(row.get('StudyDate', '?'))
                print(f"    Patient={pid}, Body={body}, Date={date}")
            if len(new_rows) > 5:
                print(f"    ... va {len(new_rows) - 5} patients nua")

            # Download
            series_uids = [row['SeriesInstanceUID'] for row in new_rows]
            col_dir = os.path.join(DOWNLOAD_DIR, col_id)
            os.makedirs(col_dir, exist_ok=True)

            print(f"  Dang tai {len(series_uids)} series...")
            t = time.time()
            client.download_from_selection(
                seriesInstanceUID=series_uids,
                downloadDir=col_dir
            )
            dt = time.time() - t

            total_downloaded += len(new_rows)
            print(f"  OK! +{len(new_rows)} patients, {dt:.0f}s")

        except Exception as e:
            print(f"  Loi: {e}")
            import traceback
            traceback.print_exc()
            continue

    elapsed = time.time() - start

    # Count files
    import subprocess
    result = subprocess.run(
        ["powershell", "-Command",
         f'(Get-ChildItem -Path "{DOWNLOAD_DIR}" -Recurse -Filter "*.dcm" -ErrorAction SilentlyContinue | Measure-Object).Count'],
        capture_output=True, text=True
    )
    file_count = result.stdout.strip()

    # Size
    result2 = subprocess.run(
        ["powershell", "-Command",
         f'[math]::Round((Get-ChildItem -Path "{DOWNLOAD_DIR}" -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB, 0)'],
        capture_output=True, text=True
    )
    size_mb = result2.stdout.strip()

    print(f"\n{'='*60}")
    print(f"  HOAN TAT!")
    print(f"  Patients : {total_downloaded}")
    print(f"  Files    : {file_count}")
    print(f"  Size     : {size_mb} MB")
    print(f"  Time     : {elapsed:.0f}s")
    print(f"  Dir      : {DOWNLOAD_DIR}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
