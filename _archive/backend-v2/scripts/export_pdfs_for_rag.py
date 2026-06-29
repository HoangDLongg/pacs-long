"""
export_pdfs_for_rag.py — Xuất tất cả báo cáo ra PDF cho RAG

Export đơn giản: 1 file PDF = 1 bệnh nhân, vào 1 thư mục.
RAG sẽ tự động nhận và xử lý.

Chạy: python scripts/export_pdfs_for_rag.py
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

# Import reportlab
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def register_font():
    """Register Vietnamese font."""
    font_paths = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/times.ttf",
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont('VN', path))
                return 'VN'
            except:
                pass
    return 'Helvetica'


def make_pdf(patient, reports, output_dir, font):
    """Create PDF for one patient."""
    safe_name = "".join(c for c in patient['full_name'] if c.isalnum() or c in ' _-').replace(' ', '_')
    code = patient.get('patient_code', 'BN')
    filename = f"{code}_{safe_name}.pdf"
    filepath = os.path.join(output_dir, filename)
    
    doc = SimpleDocTemplate(filepath, pagesize=A4, 
                           leftMargin=2*cm, rightMargin=2*cm,
                           topMargin=2*cm, bottomMargin=2*cm)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title2', parent=styles['Title'], fontSize=14, spaceAfter=12)
    heading_style = ParagraphStyle('Heading', parent=styles['Heading2'], fontSize=11, 
                                   spaceBefore=10, spaceAfter=6, textColor='#1a5276')
    normal_style = ParagraphStyle('Normal2', parent=styles['Normal'], fontSize=10, leading=14)
    small_style = ParagraphStyle('Small', parent=styles['Normal'], fontSize=8, textColor='grey')
    
    story = []
    
    # Title
    story.append(Paragraph(f"BÁO CÁO Y KHOA - {patient['full_name']}", title_style))
    story.append(Paragraph(f"Mã BN: {code} | Giới tính: {'Nam' if patient.get('gender') == 'M' else 'Nữ'} | Ngày sinh: {patient.get('birth_date', '—')}", small_style))
    story.append(HRFlowable(width="100%", thickness=1, color='#1a5276'))
    story.append(Spacer(1, 12))
    
    # Reports
    for i, r in enumerate(reports, 1):
        story.append(Paragraph(f"BÁO CÁO #{i} - {r.get('modality', '—')} - {r.get('study_date', '—')}", heading_style))
        
        if r.get('body_part'):
            story.append(Paragraph(f"<b>Bộ phận:</b> {r['body_part']}", normal_style))
        if r.get('study_desc'):
            story.append(Paragraph(f"<b>Mô tả:</b> {r['study_desc']}", normal_style))
        
        story.append(Spacer(1, 6))
        
        if r.get('findings'):
            story.append(Paragraph("<b>Mô tả (Findings):</b>", small_style))
            story.append(Paragraph(r['findings'], normal_style))
            story.append(Spacer(1, 6))
        
        if r.get('conclusion'):
            story.append(Paragraph("<b>Kết luận (Conclusion):</b>", small_style))
            # Highlight conclusion
            story.append(Paragraph(f"<font color='#c0392b'><b>{r['conclusion']}</b></font>", normal_style))
            story.append(Spacer(1, 6))
        
        if r.get('recommendation'):
            story.append(Paragraph("<b>Đề xuất:</b>", small_style))
            story.append(Paragraph(r['recommendation'], normal_style))
        
        if i < len(reports):
            story.append(Spacer(1, 12))
            story.append(HRFlowable(width="80%", thickness=0.5, color='lightgrey'))
    
    # Footer
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=1, color='#1a5276'))
    story.append(Paragraph(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')} | PACS System", small_style))
    
    doc.build(story)
    return filepath


def main():
    output_dir = "./pdf_reports"
    os.makedirs(output_dir, exist_ok=True)
    
    font = register_font()
    print(f"Font: {font}")
    print(f"Output: {output_dir}\n")
    
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # Get patients with reports
    cur.execute("""
        SELECT DISTINCT p.id, p.full_name, p.patient_id as patient_code, p.birth_date, p.gender
        FROM patients p
        JOIN studies s ON p.id = s.patient_id
        JOIN diagnostic_reports dr ON s.id = dr.study_id
        ORDER BY p.full_name
    """)
    patients = cur.fetchall()
    print(f"Patients with reports: {len(patients)}\n")
    
    total = 0
    for p in patients:
        cur.execute("""
            SELECT dr.findings, dr.conclusion, dr.recommendation,
                   s.study_date, s.modality, s.body_part, s.description as study_desc
            FROM diagnostic_reports dr
            JOIN studies s ON dr.study_id = s.id
            WHERE s.patient_id = %s
            ORDER BY s.study_date DESC
        """, (p['id'],))
        reports = cur.fetchall()
        
        if reports:
            filepath = make_pdf(p, reports, output_dir, font)
            total += 1
            print(f"[OK] {p['full_name']}: {len(reports)} reports -> {os.path.basename(filepath)}")
    
    release_connection(conn)
    
    print(f"\n{'='*40}")
    print(f"Done! Exported {total} PDFs to {output_dir}")
    print(f"{'='*40}")
    print(f"\nNext: Point RAG to this folder to ingest")


if __name__ == "__main__":
    main()
