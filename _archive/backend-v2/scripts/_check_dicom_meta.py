"""Quick check DICOM metadata for 3 dataset directories."""
import pydicom, os

dirs = [
    ("xray_chest_200", r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\xray_chest_200"),
    ("ct_brain_200", r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\ct_brain_200"),
    ("ct_abdomen_200", r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\ct_abdomen_200"),
]

FIELDS = ["PatientID", "PatientName", "StudyInstanceUID", "Modality",
           "StudyDate", "BodyPartExamined", "StudyDescription", "PatientSex"]

for name, path in dirs:
    print(f"\n{'='*60}")
    print(f"  {name}")
    print(f"{'='*60}")
    
    files = sorted([f for f in os.listdir(path) if f.endswith(".dcm")])
    
    # Check 3 samples
    empty_stats = {f: 0 for f in FIELDS}
    total = 0
    
    for fn in files:
        fp = os.path.join(path, fn)
        ds = pydicom.dcmread(fp, force=True)
        total += 1
        for field in FIELDS:
            val = getattr(ds, field, None)
            if val is None or str(val).strip() == "":
                empty_stats[field] += 1
    
    print(f"  Total files: {total}")
    print(f"  {'Field':<25} {'Empty':>6} {'Filled':>6} {'%':>6}")
    print(f"  {'-'*45}")
    for field in FIELDS:
        empty = empty_stats[field]
        filled = total - empty
        pct = filled / total * 100 if total > 0 else 0
        status = "OK" if pct > 90 else ("WARN" if pct > 50 else "BAD")
        print(f"  {field:<25} {empty:>6} {filled:>6} {pct:>5.0f}% {status}")
    
    # Print 2 sample files
    print(f"\n  Sample files:")
    for fn in files[:2]:
        fp = os.path.join(path, fn)
        ds = pydicom.dcmread(fp, force=True)
        print(f"    {fn}:")
        for field in FIELDS:
            val = getattr(ds, field, "MISSING")
            print(f"      {field}: {str(val)[:60]}")
