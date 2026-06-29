"""
BUOC 3: Upload 50 DICOM da patch qua API /api/dicom/upload
(cung endpoint ma frontend goi)
"""
import os
import sys
import time
import requests

PATCHED_DIR = r"E:\HoangDucLong_javisai\pacs_rag_system\dataset\idc_patched"
API = "http://localhost:8000/api/dicom/upload"

# Login lay token (admin)
LOGIN_URL = "http://localhost:8000/api/auth/login"

def main():
    # 1. Login
    print("="*60)
    print("  BUOC 3: Upload 50 DICOM qua API (nhu frontend)")
    print("="*60)

    print("\n[1] Login admin...")
    r = requests.post(LOGIN_URL, json={"username": "admin", "password": "admin123"})
    if r.status_code != 200:
        print(f"  Login FAIL: {r.status_code} {r.text}")
        return
    token = r.json().get("access_token")
    print(f"  OK! Token: {token[:30]}...")

    headers = {"Authorization": f"Bearer {token}"}

    # 2. Upload tung file
    files = sorted([f for f in os.listdir(PATCHED_DIR) if f.endswith('.dcm')])
    print(f"\n[2] Upload {len(files)} files...\n")

    ok = 0
    fail = 0
    start = time.time()

    for i, fname in enumerate(files, 1):
        fpath = os.path.join(PATCHED_DIR, fname)
        try:
            with open(fpath, 'rb') as f:
                resp = requests.post(
                    API,
                    headers=headers,
                    files={"file": (fname, f, "application/dicom")}
                )

            if resp.status_code == 200:
                data = resp.json()
                msg = data.get('message', 'OK')
                pid = data.get('patient_id', '?')
                print(f"  [{i:>2}] OK  {fname} -> {msg} (PID={pid})")
                ok += 1
            else:
                print(f"  [{i:>2}] FAIL {fname} -> {resp.status_code}: {resp.text[:80]}")
                fail += 1
        except Exception as e:
            print(f"  [{i:>2}] ERR  {fname} -> {e}")
            fail += 1

    elapsed = time.time() - start

    print(f"\n{'='*60}")
    print(f"  HOAN TAT!")
    print(f"  OK   : {ok}")
    print(f"  FAIL : {fail}")
    print(f"  Time : {elapsed:.0f}s")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
