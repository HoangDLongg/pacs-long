# api/worklist.py
import os
import sys
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from psycopg2.extras import RealDictCursor

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from database.connection import get_connection, release_connection
from models.user import User

router = APIRouter(prefix="/api/worklist", tags=["Worklist"])

# ====================== Helper ======================
def _require_worklist_roles(current_user: User):
    """Chỉ admin, doctor, technician mới được xem Worklist"""
    if current_user.role not in ("admin", "doctor", "technician"):
        raise HTTPException(status_code=403, detail="Không có quyền truy cập Worklist")


# ====================== GET /api/worklist ======================
@router.get("")
def get_worklist(
    date: Optional[str] = Query(None),
    modality: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    patient_search: Optional[str] = Query(None, description="Tìm BN theo tên/mã"),
    page: int = Query(1, ge=1, description="Trang"),
    page_size: int = Query(200, ge=1, le=500, description="Số ca/trang"),
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/worklist — Danh sách ca chụp + filter + pagination + search BN

    Task 3.6: pagination + patient name search.
    """
    _require_worklist_roles(current_user)

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        base_where = "WHERE 1=1"
        params = []

        if date:
            base_where += " AND s.study_date = %s"
            params.append(date)
        if modality:
            base_where += " AND s.modality = %s"
            params.append(modality)
        if status == "PENDING":
            # Chua co bao cao (nguon that: diagnostic_reports)
            base_where += """
                AND NOT EXISTS (
                    SELECT 1 FROM diagnostic_reports dr WHERE dr.study_id = s.id
                )
            """
        elif status == "REPORTED":
            base_where += """
                AND EXISTS (
                    SELECT 1 FROM diagnostic_reports dr WHERE dr.study_id = s.id
                )
                AND s.status = 'REPORTED'
            """
        elif status == "VERIFIED":
            base_where += """
                AND EXISTS (
                    SELECT 1 FROM diagnostic_reports dr WHERE dr.study_id = s.id
                )
                AND s.status = 'VERIFIED'
            """
        if patient_search:
            base_where += " AND (p.full_name ILIKE %s OR p.patient_id ILIKE %s)"
            params.extend([f"%{patient_search}%", f"%{patient_search}%"])

        # Count total (for pagination)
        count_sql = f"""
            SELECT COUNT(*) AS total
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            {base_where}
        """
        cursor.execute(count_sql, params)
        total = cursor.fetchone()["total"]

        # Paginated query
        offset = (page - 1) * page_size
        data_sql = f"""
            SELECT s.*,
                   p.full_name  AS patient_name,
                   p.patient_id AS patient_code,
                   p.gender,
                   u.full_name  AS technician_name
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN users u ON s.technician_id = u.id
            {base_where}
            ORDER BY s.study_date DESC, s.created_at DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(data_sql, params + [page_size, offset])
        studies = cursor.fetchall()

        return {
            "studies": [dict(r) for r in studies],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/worklist/stats/dashboard ======================
# PHẢI đứng trước /{study_id} để FastAPI không nhầm "stats" là study_id
@router.get("/stats/dashboard")
def get_dashboard_stats(
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/worklist/stats/dashboard — 4 con số thống kê (Admin/Doctor/Tech)"""
    _require_worklist_roles(current_user)

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT
                COUNT(*)                                         AS total,
                COUNT(*) FILTER (WHERE status = 'PENDING')      AS pending,
                COUNT(*) FILTER (WHERE status = 'REPORTED')     AS reported,
                COUNT(*) FILTER (WHERE status = 'VERIFIED')     AS verified
            FROM studies
        """)
        stats = cursor.fetchone()
        return dict(stats)
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/worklist/my-studies ======================
# PHẢI đứng trước /{study_id}
@router.get("/my-studies")
def get_my_studies(
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/worklist/my-studies — Ca chụp của bệnh nhân đang login (Patient only)
    Spec US8: patient chỉ thấy ca của chính mình (FR-009)
    """
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Chỉ bệnh nhân mới truy cập được trang này")

    if not current_user.linked_patient_id:
        return {"studies": [], "total": 0, "message": "Tài khoản chưa được liên kết với bệnh nhân"}

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT s.*,
                   p.full_name  AS patient_name,
                   p.patient_id AS patient_code,
                   p.gender,
                   p.birth_date
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            WHERE s.patient_id = %s
            ORDER BY s.study_date DESC, s.created_at DESC
        """, (current_user.linked_patient_id,))
        studies = cursor.fetchall()
        return {"studies": [dict(r) for r in studies], "total": len(studies)}
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/worklist/{study_id} ======================
@router.get("/{study_id}")
def get_study_detail(
    study_id: int,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/worklist/{id} — Chi tiết 1 ca chụp"""
    # Patient chỉ xem được ca của mình (FR-009)
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT s.*,
                   p.full_name  AS patient_name,
                   p.patient_id AS patient_code,
                   p.gender, p.birth_date, p.phone,
                   u.full_name  AS technician_name
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN users u ON s.technician_id = u.id
            WHERE s.id = %s
        """, (study_id,))
        study = cursor.fetchone()

        if not study:
            raise HTTPException(status_code=404, detail="Study not found")

        # Patient isolation check (spec FR-009, SC-007)
        if current_user.role == "patient":
            if study["patient_id"] != current_user.linked_patient_id:
                raise HTTPException(status_code=403, detail="Không có quyền xem ca này")

        return dict(study)
    finally:
        cursor.close()
        release_connection(conn)


# ====================== DELETE /api/worklist/{study_id} ======================
@router.delete("/{study_id}")
def delete_study(
    study_id: int,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """DELETE /api/worklist/{study_id} — Xóa ca chụp + báo cáo + AI + embeddings liên quan

    Chỉ admin/technician được xóa.
    Cascade: diagnostic_reports, ai_analysis, chatbot_embeddings, orthanc
    """
    if current_user.role not in ("admin", "technician"):
        raise HTTPException(status_code=403, detail="Chỉ admin/technician được xóa ca chụp")
    if current_user.username in ("bacsi.demo", "ktv.demo", "AP-95DK"):
        raise HTTPException(status_code=403, detail="Tài khoản demo không được phép xóa dữ liệu mẫu")

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # 1. Lấy thông tin study
        cursor.execute("""
            SELECT s.id, s.study_uid, s.orthanc_id, s.patient_id,
                   p.patient_id AS patient_code, p.full_name
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            WHERE s.id = %s
        """, (study_id,))
        study = cursor.fetchone()

        if not study:
            raise HTTPException(status_code=404, detail="Study not found")

        patient_code = study["patient_code"]

        # 2. Xóa embeddings liên quan đến patient (PDF report chunks)
        cursor.execute("""
            DELETE FROM chatbot_embeddings
            WHERE metadata->>'patient_id' = %s
        """, (patient_code,))
        embeddings_deleted = cursor.rowcount

        # 3. Xóa AI analysis
        cursor.execute("DELETE FROM ai_analysis WHERE study_id = %s", (study_id,))
        ai_deleted = cursor.rowcount

        # 4. Xóa diagnostic reports
        cursor.execute("DELETE FROM diagnostic_reports WHERE study_id = %s", (study_id,))
        reports_deleted = cursor.rowcount

        # 5. Xóa study
        cursor.execute("DELETE FROM studies WHERE id = %s", (study_id,))
        study_deleted = cursor.rowcount

        # 6. Xóa Orthanc (nếu có)
        orthanc_deleted = False
        if study.get("orthanc_id"):
            try:
                from core.orthanc_client import OrthancClient
                OrthancClient.delete_study(study["orthanc_id"])
                orthanc_deleted = True
            except Exception:
                pass  # Orthanc có thể không chạy

        # 7. Kiểm tra patient còn study nào không, nếu không thì xóa patient
        cursor.execute("SELECT COUNT(*) AS cnt FROM studies WHERE patient_id = %s", (study["patient_id"],))
        remaining = cursor.fetchone()["cnt"]
        patient_deleted = False
        user_deleted = False
        if remaining == 0:
            # Tìm user account liên kết
            cursor.execute("SELECT id FROM users WHERE linked_patient_id = %s", (study["patient_id"],))
            linked_user = cursor.fetchone()
            if linked_user:
                uid = linked_user["id"]
                # Xóa rag_turns → rag_sessions → rag_pipeline_logs → refresh_tokens trước
                cursor.execute("""
                    DELETE FROM rag_turns WHERE session_id IN (
                        SELECT id FROM rag_sessions WHERE user_id = %s
                    )
                """, (uid,))
                cursor.execute("DELETE FROM rag_sessions WHERE user_id = %s", (uid,))
                cursor.execute("DELETE FROM rag_pipeline_logs WHERE user_id = %s", (uid,))
                cursor.execute("DELETE FROM refresh_tokens WHERE user_id = %s", (uid,))
                # Giờ mới xóa user được
                cursor.execute("DELETE FROM users WHERE id = %s", (uid,))
                user_deleted = True
            # Xóa patient
            cursor.execute("DELETE FROM patients WHERE id = %s", (study["patient_id"],))
            patient_deleted = True

        conn.commit()

        return {
            "status": "success",
            "message": f"Đã xóa ca chụp {study_id} ({study['full_name']})",
            "details": {
                "study_deleted": study_deleted,
                "reports_deleted": reports_deleted,
                "ai_deleted": ai_deleted,
                "embeddings_deleted": embeddings_deleted,
                "orthanc_deleted": orthanc_deleted,
                "user_deleted": user_deleted,
                "patient_deleted": patient_deleted,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi xóa: {str(e)}")
    finally:
        cursor.close()
        release_connection(conn)
