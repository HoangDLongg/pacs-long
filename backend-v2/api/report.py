# api/report.py
import os
import sys
from io import BytesIO
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from psycopg2.extras import RealDictCursor

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from database.connection import get_connection, release_connection
from models.user import User

router = APIRouter(prefix="/api/report", tags=["Report"])


# ====================== Schemas ======================
class ReportRequest(BaseModel):
    study_id: int
    findings: str
    conclusion: str
    recommendation: Optional[str] = None


# ====================== GET /api/report/{study_id} ======================
@router.get("/{study_id}")
def get_report(
    study_id: int,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/report/{study_id} — Xem báo cáo (All roles, patient chỉ của mình)
    Spec UC10: xem báo cáo readonly cho Tech + Patient
    """
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Patient isolation: verify ca chụp thuộc patient này
        if current_user.role == "patient":
            cursor.execute("""
                SELECT s.patient_id FROM studies s WHERE s.id = %s
            """, (study_id,))
            study_row = cursor.fetchone()
            if not study_row or study_row["patient_id"] != current_user.linked_patient_id:
                raise HTTPException(status_code=403, detail="Không có quyền xem báo cáo này")

        cursor.execute("""
            SELECT r.*,
                   u.full_name  AS doctor_name,
                   s.modality, s.study_date, s.description AS study_description,
                   p.full_name  AS patient_name, p.patient_id AS patient_code
            FROM diagnostic_reports r
            JOIN users    u ON r.doctor_id = u.id
            JOIN studies  s ON r.study_id  = s.id
            JOIN patients p ON s.patient_id = p.id
            WHERE r.study_id = %s
        """, (study_id,))
        report = cursor.fetchone()

        # Get AI analysis results (always, even if no report yet)
        ai_analysis = None
        try:
            cursor.execute("""
                SELECT findings, predictions, confidence, model_version, analyzed_at
                FROM ai_analysis 
                WHERE study_id = %s
                ORDER BY analyzed_at DESC LIMIT 1
            """, (study_id,))
            ai_result = cursor.fetchone()
            if ai_result:
                ai_analysis = {
                    "findings": ai_result["findings"],
                    "predictions": ai_result["predictions"],
                    "confidence": ai_result["confidence"],
                    "model_version": ai_result["model_version"],
                    "analyzed_at": str(ai_result["analyzed_at"]) if ai_result["analyzed_at"] else None
                }
        except Exception:
            pass

        if not report:
            return {"report": None, "ai_analysis": ai_analysis, "message": "Chưa có báo cáo"}

        # Loại bỏ embedding khỏi response (vector 1024d — không cần gửi FE)
        row = dict(report)
        row.pop("embedding", None)
        row["ai_analysis"] = ai_analysis
        
        return {"report": row}
    finally:
        cursor.close()
        release_connection(conn)


# ====================== POST /api/report ======================
@router.post("")
def create_report(
    body: ReportRequest,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """POST /api/report — Tạo báo cáo (Doctor/Admin only)
    Spec UC08: tạo report + update status PENDING → REPORTED
    Spec UC18: auto-embed với e5-large (1024d) khi lưu
    """
    if current_user.role not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="Chỉ bác sĩ/admin được viết báo cáo")

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            INSERT INTO diagnostic_reports (study_id, doctor_id, findings, conclusion, recommendation)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """, (
            body.study_id,
            current_user.id,          # ← FIX: User object
            body.findings,
            body.conclusion,
            body.recommendation
        ))
        report_id = cursor.fetchone()["id"]

        # Spec US5 acceptance: status PENDING → REPORTED sau khi lưu
        cursor.execute(
            "UPDATE studies SET status = 'REPORTED' WHERE id = %s",
            (body.study_id,)
        )

        # UC18: Auto-embed với e5-large
        try:
            from core.embeddings import EmbeddingModel
            text = EmbeddingModel.make_report_text(body.findings, body.conclusion)
            if text:
                vector = EmbeddingModel.encode(text)
                if vector:
                    cursor.execute(
                        "UPDATE diagnostic_reports SET embedding = %s::vector WHERE id = %s",
                        (str(vector), report_id)
                    )
        except Exception as embed_err:
            import logging
            logging.getLogger(__name__).warning(f"Auto-embed failed for report {report_id}: {embed_err}")

        # Auto-chunk report cho document RAG search
        try:
            from core.document_ingestion import ingest_report_text
            full_text = f"{body.findings}\n\n{body.conclusion}"
            if body.recommendation:
                full_text += f"\n\n{body.recommendation}"
            ingest_report_text(
                report_id=report_id,
                study_id=body.study_id,
                text=full_text,
                doctor_id=current_user.id,
            )
        except Exception as chunk_err:
            import logging
            logging.getLogger(__name__).warning(f"Auto-chunk failed for report {report_id}: {chunk_err}")

        conn.commit()
        return {"id": report_id, "message": "Tạo báo cáo thành công"}

    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        release_connection(conn)


# ====================== PUT /api/report/{report_id} ======================
@router.put("/{report_id}")
def update_report(
    report_id: int,
    body: ReportRequest,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """PUT /api/report/{id} — Cập nhật báo cáo (Doctor/Admin only)
    Spec UC09: update report + tính lại embedding với e5-large
    """
    if current_user.role not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="Chỉ bác sĩ/admin được sửa báo cáo")

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            UPDATE diagnostic_reports
            SET findings = %s, conclusion = %s, recommendation = %s, updated_at = NOW()
            WHERE id = %s
            RETURNING id
        """, (body.findings, body.conclusion, body.recommendation, report_id))

        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Báo cáo không tồn tại")

        # UC18: Re-embed với e5-large khi update
        try:
            from core.embeddings import EmbeddingModel
            text = EmbeddingModel.make_report_text(body.findings, body.conclusion)
            if text:
                vector = EmbeddingModel.encode(text)
                if vector:
                    cursor.execute(
                        "UPDATE diagnostic_reports SET embedding = %s::vector WHERE id = %s",
                        (str(vector), report_id)
                    )
        except Exception as embed_err:
            import logging
            logging.getLogger(__name__).warning(f"Re-embed failed for report {report_id}: {embed_err}")

        # Re-ingest document chunks khi update report
        try:
            from core.document_ingestion import ingest_report_text
            # Xóa chunks cũ
            cursor.execute("""
                DELETE FROM rag_document_chunks 
                WHERE document_id IN (
                    SELECT id FROM rag_documents WHERE filename LIKE %s
                )
            """, (f"report_{report_id}_%",))
            cursor.execute("DELETE FROM rag_documents WHERE filename LIKE %s", (f"report_{report_id}_%",))
            
            # Ingest lại
            full_text = f"{body.findings}\n\n{body.conclusion}"
            if body.recommendation:
                full_text += f"\n\n{body.recommendation}"
            ingest_report_text(
                report_id=report_id,
                study_id=body.study_id,
                text=full_text,
                doctor_id=current_user.id,
            )
        except Exception as chunk_err:
            import logging
            logging.getLogger(__name__).warning(f"Re-chunk failed for report {report_id}: {chunk_err}")

        conn.commit()
        return {"message": "Cập nhật báo cáo thành công"}

    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        release_connection(conn)


# ====================== GET /api/report/{study_id}/pdf ======================
@router.get("/{study_id}/pdf")
def export_pdf(
    study_id: int,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """GET /api/report/{study_id}/pdf — Xuất PDF báo cáo
    Spec UC11 + FR-010: PDF có header bệnh viện + thông tin đầy đủ
    """
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Patient isolation
        if current_user.role == "patient":
            cursor.execute("SELECT patient_id FROM studies WHERE id = %s", (study_id,))
            s = cursor.fetchone()
            if not s or s["patient_id"] != current_user.linked_patient_id:
                raise HTTPException(status_code=403, detail="Không có quyền xuất PDF này")

        cursor.execute("""
            SELECT r.findings, r.conclusion, r.recommendation, r.report_date,
                   u.full_name  AS doctor_name,
                   s.study_date, s.modality, s.description AS study_description,
                   p.full_name  AS patient_name, p.patient_id AS patient_code,
                   p.birth_date, p.gender
            FROM diagnostic_reports r
            JOIN users    u ON r.doctor_id  = u.id
            JOIN studies  s ON r.study_id   = s.id
            JOIN patients p ON s.patient_id = p.id
            WHERE r.study_id = %s
        """, (study_id,))
        data = cursor.fetchone()

        if not data:
            raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo để xuất PDF")

        data = dict(data)
        
        # Get AI analysis results
        cursor.execute("""
            SELECT findings, predictions, confidence, model_version, analyzed_at
            FROM ai_analysis 
            WHERE study_id = %s
            ORDER BY analyzed_at DESC LIMIT 1
        """, (study_id,))
        ai_result = cursor.fetchone()
        if ai_result:
            data["ai_analysis"] = dict(ai_result)
        else:
            data["ai_analysis"] = None
    finally:
        cursor.close()
        release_connection(conn)

    # Build PDF với ReportLab (spec FR-010: header bệnh viện)
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

        # Đăng ký font Unicode cho tiếng Việt
        from core.pdf_fonts import register_reportlab_fonts
        font_info = register_reportlab_fonts()
        font_regular = font_info[0] if font_info else "Helvetica"
        font_bold = font_info[1] if font_info else "Helvetica-Bold"

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                                rightMargin=2*cm, leftMargin=2*cm,
                                topMargin=2*cm, bottomMargin=2*cm)

        styles = getSampleStyleSheet()

        # Tùy chỉnh styles để dùng font Unicode
        styles["Title"].fontName = font_bold
        styles["Normal"].fontName = font_regular
        styles["Heading1"].fontName = font_bold
        styles["Heading2"].fontName = font_bold

        story = []

        # Header bệnh viện (spec FR-010)
        story.append(Paragraph("<b>BỆNH VIỆN PACS++</b>", styles["Title"]))
        story.append(Paragraph("Khoa Chẩn đoán hình ảnh", styles["Normal"]))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.gray))
        story.append(Spacer(1, 0.3*cm))

        # Tiêu đề báo cáo
        story.append(Paragraph("<b>PHIẾU KẾT QUẢ CHẨN ĐOÁN HÌNH ẢNH</b>", styles["Heading1"]))
        story.append(Spacer(1, 0.3*cm))

        # Thông tin bệnh nhân
        patient_info = [
            ["Họ tên BN:", data.get("patient_name", "")],
            ["Mã BN:",     data.get("patient_code", "")],
            ["Ngày sinh:", str(data.get("birth_date", ""))],
            ["Giới tính:", "Nam" if data.get("gender") == "M" else "Nữ" if data.get("gender") == "F" else ""],
            ["Ngày chụp:", str(data.get("study_date", ""))],
            ["Modality:",  data.get("modality", "")],
            ["Mô tả ca:",  data.get("study_description", "")],
        ]
        t = Table(patient_info, colWidths=[4*cm, 13*cm])
        t.setStyle(TableStyle([
            ("FONTNAME",  (0, 0), (-1, -1), font_regular),
            ("FONTNAME",  (0, 0), (0, -1), font_bold),
            ("FONTSIZE",  (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.5*cm))

        # Nội dung báo cáo
        story.append(Paragraph("<b>KẾT QUẢ:</b>", styles["Heading2"]))
        story.append(Paragraph(data.get("findings", ""), styles["Normal"]))
        story.append(Spacer(1, 0.3*cm))

        story.append(Paragraph("<b>KẾT LUẬN:</b>", styles["Heading2"]))
        story.append(Paragraph(data.get("conclusion", ""), styles["Normal"]))
        story.append(Spacer(1, 0.3*cm))

        if data.get("recommendation"):
            story.append(Paragraph("<b>ĐỀ NGHỊ:</b>", styles["Heading2"]))
            story.append(Paragraph(data["recommendation"], styles["Normal"]))
            story.append(Spacer(1, 0.3*cm))

        # AI Analysis section
        ai = data.get("ai_analysis")
        if ai:
            story.append(Spacer(1, 0.3*cm))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.blue))
            story.append(Paragraph("<b>ĐÁNH GIÁ AI (Tham khảo):</b>", styles["Heading2"]))
            
            if ai.get("predictions"):
                story.append(Paragraph(f"<b>Chẩn đoán:</b> {ai['predictions']}", styles["Normal"]))
            if ai.get("confidence"):
                conf_pct = f"{float(ai['confidence']) * 100:.1f}%" if ai['confidence'] else "N/A"
                story.append(Paragraph(f"<b>Độ tin cậy:</b> {conf_pct}", styles["Normal"]))
            if ai.get("findings"):
                story.append(Paragraph(f"<b>Nhận xét:</b> {ai['findings']}", styles["Normal"]))
            if ai.get("model_version"):
                story.append(Paragraph(f"<i>Model: {ai['model_version']}</i>", styles["Normal"]))
            story.append(Spacer(1, 0.2*cm))
            story.append(Paragraph("<i>Lưu ý: Kết quả AI chỉ mang tính tham khảo, cần bác sĩ xác nhận.</i>", styles["Normal"]))

        # Chữ ký bác sĩ
        story.append(Spacer(1, 1*cm))
        story.append(Paragraph(
            f"Bác sĩ đọc phim: <b>{data.get('doctor_name', '')}</b>",
            styles["Normal"]
        ))
        story.append(Paragraph(
            f"Ngày báo cáo: {str(data.get('report_date', ''))[:10]}",
            styles["Normal"]
        ))

        doc.build(story)
        buffer.seek(0)

        filename = f"report_study_{study_id}.pdf"
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except ImportError:
        raise HTTPException(status_code=500, detail="ReportLab chưa được cài. Chạy: pip install reportlab")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi xuất PDF: {e}")
