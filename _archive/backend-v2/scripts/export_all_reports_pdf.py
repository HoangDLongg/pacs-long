"""
export_all_reports_pdf.py — Xuất tất cả báo cáo bệnh nhân ra PDF

Tạo file PDF cho từng bệnh nhân với đầy đủ thông tin:
- Thông tin bệnh nhân
- Kết quả chẩn đoán (findings)
- Kết luận (conclusion)
- Đề xuất (recommendation)

Chạy: python scripts/export_all_reports_pdf.py [output_dir]

Ví dụ:
    python scripts/export_all_reports_pdf.py
    python scripts/export_all_reports_pdf.py ./pdf_output
"""

import sys
import os
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

# Check if reportlab is available
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm, cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, HRFlowable
    )
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False
    print("WARNING: reportlab not installed. Install with: pip install reportlab")


def register_fonts():
    """Register Vietnamese fonts for PDF generation."""
    # Try to find and register Vietnamese fonts
    font_paths = [
        # Windows fonts
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/times.ttf",
        "C:/Windows/Fonts/verdana.ttf",
        # Common Linux/Mac fonts
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont('VietnameseFont', font_path))
                return 'VietnameseFont'
            except Exception:
                continue
    
    # Fallback to default
    return 'Helvetica'


def create_styles():
    """Create PDF styles for medical reports."""
    styles = getSampleStyleSheet()
    
    # Title style
    styles.add(ParagraphStyle(
        name='ReportTitle',
        parent=styles['Title'],
        fontSize=16,
        spaceAfter=12,
        alignment=1,  # Center
    ))
    
    # Section header
    styles.add(ParagraphStyle(
        name='SectionHeader',
        parent=styles['Heading2'],
        fontSize=12,
        spaceBefore=12,
        spaceAfter=6,
        textColor=colors.HexColor('#1a5276'),
    ))
    
    # Normal text
    styles.add(ParagraphStyle(
        name='NormalText',
        parent=styles['Normal'],
        fontSize=10,
        spaceBefore=3,
        spaceAfter=3,
        leading=14,
    ))
    
    # Small text
    styles.add(ParagraphStyle(
        name='SmallText',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.grey,
    ))
    
    return styles


def create_patient_pdf(patient_data, reports, output_dir, font_name):
    """Create PDF for a single patient with all their reports."""
    if not HAS_REPORTLAB:
        return None
    
    styles = create_styles()
    
    # Sanitize filename
    safe_name = "".join(c for c in patient_data['full_name'] if c.isalnum() or c in ' _-')
    safe_name = safe_name.replace(' ', '_')
    patient_code = patient_data.get('patient_code', 'unknown')
    
    filename = f"{patient_code}_{safe_name}.pdf"
    filepath = os.path.join(output_dir, filename)
    
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm,
    )
    
    story = []
    
    # ── Header ──────────────────────────────────────────
    story.append(Paragraph("BÁO CÁO Y KHOA", styles['ReportTitle']))
    story.append(Paragraph("HỆ THỐNG PACS", styles['SmallText']))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1a5276')))
    story.append(Spacer(1, 12))
    
    # ── Patient Information ─────────────────────────────
    story.append(Paragraph("THÔNG TIN BỆNH NHÂN", styles['SectionHeader']))
    
    patient_info = [
        ['Họ và tên:', patient_data['full_name']],
        ['Mã bệnh nhân:', patient_data.get('patient_code', '—')],
        ['Giới tính:', 'Nam' if patient_data.get('gender') == 'M' else 'Nữ'],
        ['Ngày sinh:', str(patient_data.get('birth_date', '—'))],
        ['Số báo cáo:', str(len(reports))],
    ]
    
    table = Table(patient_info, colWidths=[4*cm, 12*cm])
    table.setStyle(TableStyle([
        ('FONT', (0, 0), (0, -1), font_name, 10),
        ('FONT', (1, 0), (1, -1), font_name, 10),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#1a5276')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.append(Spacer(1, 12))
    
    # ── Reports ─────────────────────────────────────────
    for i, report in enumerate(reports, 1):
        story.append(Paragraph(f"BÁO CÁO #{i}", styles['SectionHeader']))
        
        # Study info
        study_info = [
            ['Ngày chụp:', str(report.get('study_date', '—'))],
            ['Modality:', report.get('modality', '—')],
            ['Bộ phận:', report.get('body_part', '—')],
            ['Mô tả:', report.get('study_desc', '—')],
        ]
        
        study_table = Table(study_info, colWidths=[4*cm, 12*cm])
        study_table.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), font_name, 9),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(study_table)
        story.append(Spacer(1, 8))
        
        # Findings
        if report.get('findings'):
            story.append(Paragraph("Mô tả (Findings):", styles['SmallText']))
            story.append(Paragraph(report['findings'], styles['NormalText']))
            story.append(Spacer(1, 6))
        
        # Conclusion
        if report.get('conclusion'):
            story.append(Paragraph("Kết luận (Conclusion):", styles['SmallText']))
            # Highlight conclusion
            conclusion_style = ParagraphStyle(
                'ConclusionHighlight',
                parent=styles['NormalText'],
                backColor=colors.HexColor('#eaf2f8'),
                borderPadding=6,
                borderWidth=1,
                borderColor=colors.HexColor('#aed6f1'),
            )
            story.append(Paragraph(report['conclusion'], conclusion_style))
            story.append(Spacer(1, 6))
        
        # Recommendation
        if report.get('recommendation'):
            story.append(Paragraph("Đề xuất (Recommendation):", styles['SmallText']))
            story.append(Paragraph(report['recommendation'], styles['NormalText']))
        
        # Separator between reports
        if i < len(reports):
            story.append(Spacer(1, 12))
            story.append(HRFlowable(width="80%", thickness=0.5, color=colors.lightgrey))
            story.append(Spacer(1, 12))
    
    # ── Footer ──────────────────────────────────────────
    story.append(Spacer(1, 24))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1a5276')))
    story.append(Paragraph(
        f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Hệ thống PACS",
        styles['SmallText']
    ))
    
    # Build PDF
    doc.build(story)
    return filepath


def export_all_reports_pdf(output_dir: str = "./pdf_output"):
    """Export all patient reports to PDF files."""
    if not HAS_REPORTLAB:
        print("ERROR: reportlab is required. Install with: pip install reportlab")
        return
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Register fonts
    font_name = register_fonts()
    print(f"Using font: {font_name}")
    
    # Connect to database
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Get all patients with reports
    cursor.execute("""
        SELECT DISTINCT 
            p.id as patient_id,
            p.full_name,
            p.patient_id as patient_code,
            p.birth_date,
            p.gender
        FROM patients p
        JOIN studies s ON p.id = s.patient_id
        JOIN diagnostic_reports dr ON s.id = dr.study_id
        ORDER BY p.full_name
    """)
    patients = cursor.fetchall()
    
    print(f"Found {len(patients)} patients with reports")
    
    total_reports = 0
    exported_files = []
    
    for patient in patients:
        # Get all reports for this patient
        cursor.execute("""
            SELECT 
                dr.id AS report_id,
                dr.findings,
                dr.conclusion,
                dr.recommendation,
                dr.report_date,
                dr.created_at,
                s.study_date,
                s.modality,
                s.body_part,
                s.description AS study_desc
            FROM diagnostic_reports dr
            JOIN studies s ON dr.study_id = s.id
            WHERE s.patient_id = %s
            ORDER BY s.study_date DESC
        """, (patient['patient_id'],))
        
        reports = cursor.fetchall()
        
        if reports:
            filepath = create_patient_pdf(patient, reports, output_dir, font_name)
            if filepath:
                exported_files.append(filepath)
                total_reports += len(reports)
                print(f"[OK] {patient['full_name']}: {len(reports)} reports -> {os.path.basename(filepath)}")
    
    release_connection(conn)
    
    # Create index file
    index_path = os.path.join(output_dir, "INDEX.md")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write("# PACS Patient Reports - PDF Export\n\n")
        f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
        f.write(f"**Total Patients:** {len(patients)}\n\n")
        f.write(f"**Total Reports:** {total_reports}\n\n")
        f.write("## Files\n\n")
        f.write("| Patient | Code | Reports | File |\n")
        f.write("|---------|------|---------|------|\n")
        
        for filepath in exported_files:
            filename = os.path.basename(filepath)
            # Extract patient info from filename
            parts = filename.replace('.pdf', '').split('_', 1)
            code = parts[0] if len(parts) > 0 else '—'
            name = parts[1].replace('_', ' ') if len(parts) > 1 else '—'
            f.write(f"| {name} | {code} | — | [{filename}](./{filename}) |\n")
    
    print(f"\n{'='*50}")
    print(f"Export completed!")
    print(f"Patients: {len(patients)}")
    print(f"Reports: {total_reports}")
    print(f"Output: {output_dir}")
    print(f"Index: {index_path}")
    print(f"{'='*50}")


if __name__ == "__main__":
    output_dir = sys.argv[1] if len(sys.argv) > 1 else "./pdf_output"
    export_all_reports_pdf(output_dir)
