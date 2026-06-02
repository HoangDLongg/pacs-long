"""Kiem tra 1068 file loi khi upload — xem extension va ly do"""
import os
import pydicom

DICOM_ROOT = r"e:\HoangDucLong_javisai\pacs_rag_system\dataset\dicom"

skip_ext = {".json", ".txt", ".csv", ".xml", ".md"}
error_reasons = {}
error_ext = {}
total = 0
ok = 0
err = 0

for root, dirs, files in os.walk(DICOM_ROOT):
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if ext in skip_ext:
            continue
        total += 1
        fpath = os.path.join(root, f)
        try:
            ds = pydicom.dcmread(fpath, stop_before_pixels=True, force=True)
            pid = str(getattr(ds, "PatientID", ""))
            suid = str(getattr(ds, "StudyInstanceUID", ""))
            if not pid or not suid:
                err += 1
                reason = f"missing pid={bool(pid)} suid={bool(suid)}"
                error_reasons[reason] = error_reasons.get(reason, 0) + 1
                error_ext[ext] = error_ext.get(ext, 0) + 1
            else:
                ok += 1
        except Exception as e:
            err += 1
            reason = str(type(e).__name__)
            error_reasons[reason] = error_reasons.get(reason, 0) + 1
            error_ext[ext] = error_ext.get(ext, 0) + 1

print(f"Total: {total}, OK: {ok}, Errors: {err}")
print(f"\nError reasons:")
for r, c in sorted(error_reasons.items(), key=lambda x: -x[1]):
    print(f"  {c:5} {r}")
print(f"\nError extensions:")
for e, c in sorted(error_ext.items(), key=lambda x: -x[1]):
    print(f"  {c:5} {e}")
