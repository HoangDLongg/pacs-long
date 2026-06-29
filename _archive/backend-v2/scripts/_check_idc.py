"""Check thong tin DICOM da tai tu IDC (fix Windows long path)"""
import os
import pydicom
import subprocess

base = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\idc_download"

# Dung PowerShell de tim files (ho tro long path)
result = subprocess.run(
    ["powershell", "-Command",
     f'Get-ChildItem -Path "{base}" -Recurse -Filter "*.dcm" -ErrorAction SilentlyContinue | ForEach-Object {{ $_.FullName }}'],
    capture_output=True, text=True
)

dcm_files = [f.strip() for f in result.stdout.strip().split('\n') if f.strip()]
print(f"Tim thay: {len(dcm_files)} files .dcm\n")

if not dcm_files:
    print("Khong tim thay file nao!")
    exit()

# Scan metadata
seen = {}  # key = StudyInstanceUID
errors = 0

for fp in dcm_files:
    try:
        # Long path prefix cho Windows
        long_fp = "\\\\?\\" + fp if not fp.startswith("\\\\?\\") else fp
        ds = pydicom.dcmread(long_fp, force=True, stop_before_pixels=True)

        pid = str(getattr(ds, 'PatientID', '?'))
        name = str(getattr(ds, 'PatientName', '?'))
        mod = str(getattr(ds, 'Modality', '?'))
        body = str(getattr(ds, 'BodyPartExamined', '?'))
        sex = str(getattr(ds, 'PatientSex', '?'))
        date = str(getattr(ds, 'StudyDate', '?'))
        desc = str(getattr(ds, 'StudyDescription', '?'))[:50]
        uid = str(getattr(ds, 'StudyInstanceUID', '?'))
        inst = str(getattr(ds, 'InstitutionName', '?'))[:30]

        # Collection from path
        rel = fp.replace(base, '').strip(os.sep)
        col = rel.split(os.sep)[0]

        if uid not in seen:
            seen[uid] = {
                'pid': pid, 'name': name, 'mod': mod, 'body': body,
                'sex': sex, 'date': date, 'desc': desc, 'count': 0,
                'col': col, 'inst': inst
            }
        seen[uid]['count'] += 1

    except Exception as e:
        errors += 1
        if errors <= 3:
            print(f"  Error: {e}")

# Print table
print(f"{'#':>3} {'Collection':<18} {'PatientID':<12} {'Mod':<4} {'Body':<12} {'Sex':<4} {'Date':<10} {'Files':>5}  Description")
print("-" * 100)

for i, (uid, s) in enumerate(sorted(seen.items(), key=lambda x: (x[1]['col'], x[1]['pid'])), 1):
    print(f"{i:>3} {s['col']:<18} {s['pid']:<12} {s['mod']:<4} {s['body']:<12} {s['sex']:<4} {s['date']:<10} {s['count']:>5}  {s['desc']}")

total_files = sum(s['count'] for s in seen.values())
total_patients = len(set(s['pid'] for s in seen.values()))
modalities = set(s['mod'] for s in seen.values())

print(f"\n{'='*60}")
print(f"  Tong: {len(seen)} studies, {total_files} files")
print(f"  Patients: {total_patients}")
print(f"  Modalities: {', '.join(sorted(modalities))}")
if errors:
    print(f"  Errors: {errors}")
print(f"{'='*60}")

print(f"\nNguon: NCI Imaging Data Commons (IDC)")
print(f"  URL: https://imaging.datacommons.cancer.gov/")
print(f"  S3 bucket: s3://idc-open-data/ (public, mien phi)")
print(f"  License: CC BY 4.0")
