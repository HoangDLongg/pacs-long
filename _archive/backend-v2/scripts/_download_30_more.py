"""Tai them 20 patients nua — Brain MR, Prostate MR, Breast, Kidney..."""
import os
import time

DOWNLOAD_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\idc_new"
TARGET = 20

SOURCES = [
    # Brain MR (upenn_gbm co 630 patients!)
    ("upenn_gbm",                  "MR", 8,  "Brain GBM MR"),
    ("vestibular_schwannoma_seg",  "MR", 4,  "Brain Schwannoma MR"),
    # Breast MR
    ("duke_breast_cancer_mri",     "MR", 4,  "Breast Cancer MR"),
    # Kidney CT
    ("tcga_kirc",                  "CT", 4,  "Kidney Cancer CT"),
]

# All patients da tai truoc
EXISTING = {
    "A002279","A020215","A027284","A033798","A042082",
    "A000801","A002052","A002304","A000936",
    "A044456","A049028","A050036","A053370","A054735",
    "LIDC-IDRI-0067","LIDC-IDRI-0068","LIDC-IDRI-0069",
    "LIDC-IDRI-0070","LIDC-IDRI-0071",
    "LUNG1-007","LUNG1-008","LUNG1-009","LUNG1-018","LUNG1-037",
    "PANCREAS_0004","PANCREAS_0005","PANCREAS_0006",
    "PANCREAS_0009","PANCREAS_0010",
}


def main():
    from idc_index import IDCClient
    print("=" * 60)
    print(f"  Tai them {TARGET} patients (Brain, Breast, Kidney)")
    print("=" * 60)

    client = IDCClient()
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    seen = set(EXISTING)
    downloaded = 0
    start = time.time()

    for col_id, modality, limit, desc in SOURCES:
        if downloaded >= TARGET:
            break

        remaining = TARGET - downloaded
        query_limit = min(limit, remaining) + 10

        print(f"\n[{downloaded}/{TARGET}] {desc} ({col_id}, {modality})")

        try:
            query = f"""
                SELECT PatientID,
                       FIRST(SeriesInstanceUID) as SeriesInstanceUID,
                       FIRST(BodyPartExamined) as BodyPartExamined
                FROM index
                WHERE collection_id = '{col_id}'
                  AND Modality = '{modality}'
                GROUP BY PatientID
                LIMIT {query_limit}
            """
            result = client.sql_query(query)

            if result is None or len(result) == 0:
                print(f"  Khong co data, skip")
                continue

            new_rows = []
            for _, row in result.iterrows():
                pid = row['PatientID']
                if pid not in seen and len(new_rows) < min(limit, remaining):
                    seen.add(pid)
                    new_rows.append(row)

            if not new_rows:
                print(f"  Khong co patient moi, skip")
                continue

            print(f"  {len(new_rows)} patients moi:")
            for row in new_rows[:5]:
                print(f"    {row['PatientID']}, Body={row.get('BodyPartExamined','?')}")
            if len(new_rows) > 5:
                print(f"    ... +{len(new_rows)-5} nua")

            series_uids = [row['SeriesInstanceUID'] for row in new_rows]
            col_dir = os.path.join(DOWNLOAD_DIR, col_id)
            os.makedirs(col_dir, exist_ok=True)

            print(f"  Dang tai {len(series_uids)} series...")
            t = time.time()
            client.download_from_selection(
                seriesInstanceUID=series_uids,
                downloadDir=col_dir
            )
            downloaded += len(new_rows)
            print(f"  OK! +{len(new_rows)} patients, {time.time()-t:.0f}s")

        except Exception as e:
            print(f"  Loi: {e}")
            continue

    import subprocess
    r1 = subprocess.run(["powershell","-Command",
        f'(Get-ChildItem -Path "{DOWNLOAD_DIR}" -Recurse -Filter "*.dcm" -ErrorAction SilentlyContinue | Measure-Object).Count'],
        capture_output=True, text=True)
    r2 = subprocess.run(["powershell","-Command",
        f'[math]::Round((Get-ChildItem -Path "{DOWNLOAD_DIR}" -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB, 0)'],
        capture_output=True, text=True)

    print(f"\n{'='*60}")
    print(f"  HOAN TAT!")
    print(f"  Them       : +{downloaded} patients")
    print(f"  Tong files : {r1.stdout.strip()}")
    print(f"  Tong size  : {r2.stdout.strip()} MB")
    print(f"  Time       : {time.time()-start:.0f}s")
    print(f"  Dir        : {DOWNLOAD_DIR}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
