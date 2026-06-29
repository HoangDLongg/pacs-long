"""
export_all_via_api.py — Xuất tất cả báo cáo PDF thông qua API có sẵn

Sử dụng API /api/report/{study_id}/pdf đã hoạt động tốt.
Chỉ cần chạy script này để export hàng loạt.

Chạy: python scripts/export_all_via_api.py [output_dir]

Yêu cầu: Backend đang chạy trên localhost:8000
"""

import sys
import os
import requests
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

# API config
API_BASE = "http://localhost:8000"
TOKEN = None  # Sẽ tự động lấy token


def get_auth_token():
    """Lấy token từ database (admin user)."""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # Lấy admin user để có token
    cur.execute("""
        SELECT id, username FROM users 
        WHERE role = 'admin' 
        LIMIT 1
    """)
    admin = cur.fetchone()
    release_connection(conn)
    
    if not admin:
        print("ERROR: No admin user found")
        return None
    
    # Tạo token đơn giản (hoặc dùng API login)
    # Ở đây giả sử backend có endpoint login
    try:
        resp = requests.post(f"{API_BASE}/api/auth/login", json={
            "username": admin["username"],
            "password": "admin123"  # Default password
        })
        if resp.status_code == 200:
            return resp.json().get("access_token")
    except:
        pass
    
    # Fallback: dùng token từ env hoặc hardcode cho dev
    return os.getenv("PACS_TOKEN", "dev-token")


def export_all_reports(output_dir: str = "./pdf_export"):
    """Export tất cả báo cáo PDF qua API."""
    os.makedirs(output_dir, exist_ok=True)
    
    # Lấy token
    token = get_auth_token()
    if not token:
        print("ERROR: Cannot get auth token")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Lấy danh sách study có report
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    cur.execute("""
        SELECT DISTINCT 
            s.id as study_id,
            p.full_name as patient_name,
            p.patient_id as patient_code,
            s.study_date,
            s.modality
        FROM studies s
        JOIN patients p ON s.patient_id = p.id
        JOIN diagnostic_reports dr ON s.id = dr.study_id
        ORDER BY s.study_date DESC
    """)
    studies = cur.fetchall()
    release_connection(conn)
    
    print(f"Found {len(studies)} studies with reports")
    print(f"Output: {output_dir}\n")
    
    success = 0
    failed = 0
    
    for study in studies:
        study_id = study["study_id"]
        patient_name = study["patient_name"] or "unknown"
        patient_code = study["patient_code"] or "BN"
        
        # Tạo tên file an toàn
        safe_name = "".join(c for c in patient_name if c.isalnum() or c in ' _-').replace(' ', '_')
        filename = f"{patient_code}_{safe_name}_{study_id}.pdf"
        filepath = os.path.join(output_dir, filename)
        
        try:
            print(f"Exporting: {patient_name} (Study #{study_id})...", end=" ")
            
            # Gọi API xuất PDF
            resp = requests.get(
                f"{API_BASE}/api/report/{study_id}/pdf",
                headers=headers,
                timeout=30
            )
            
            if resp.status_code == 200:
                # Lưu file PDF
                with open(filepath, "wb") as f:
                    f.write(resp.content)
                print(f"[OK] ({len(resp.content):,} bytes)")
                success += 1
            else:
                print(f"[FAIL] Status {resp.status_code}: {resp.text[:100]}")
                failed += 1
                
        except Exception as e:
            print(f"[ERROR] {e}")
            failed += 1
    
    print(f"\n{'='*50}")
    print(f"Export completed!")
    print(f"Success: {success}")
    print(f"Failed: {failed}")
    print(f"Output: {output_dir}")
    print(f"{'='*50}")


if __name__ == "__main__":
    output_dir = sys.argv[1] if len(sys.argv) > 1 else "./pdf_export"
    export_all_reports(output_dir)
