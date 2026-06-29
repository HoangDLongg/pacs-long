"""
export_all_reports_html.py — Xuất tất cả báo cáo bệnh nhân ra HTML

Tạo file HTML cho từng bệnh nhân (có thể in ra PDF từ trình duyệt).
Không cần cài thêm thư viện.

Chạy: python scripts/export_all_reports_html.py [output_dir]

Ví dụ:
    python scripts/export_all_reports_html.py
    python scripts/export_all_reports_html.py ./html_output
"""

import sys
import os
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Báo cáo y khoa - {patient_name}</title>
    <style>
        @media print {{
            body {{ margin: 0; padding: 20px; }}
            .no-print {{ display: none; }}
            .page-break {{ page-break-before: always; }}
        }}
        
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 210mm;
            margin: 0 auto;
            padding: 20px;
            background: #fff;
        }}
        
        .header {{
            text-align: center;
            border-bottom: 3px solid #1a5276;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        
        .header h1 {{
            color: #1a5276;
            font-size: 24px;
            margin-bottom: 5px;
        }}
        
        .header .subtitle {{
            color: #666;
            font-size: 12px;
        }}
        
        .patient-info {{
            background: #f8f9fa;
            border-left: 4px solid #1a5276;
            padding: 15px 20px;
            margin-bottom: 30px;
            border-radius: 0 4px 4px 0;
        }}
        
        .patient-info h2 {{
            color: #1a5276;
            font-size: 18px;
            margin-bottom: 10px;
        }}
        
        .info-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
        }}
        
        .info-item {{
            display: flex;
        }}
        
        .info-label {{
            font-weight: 600;
            color: #555;
            min-width: 120px;
        }}
        
        .info-value {{
            color: #333;
        }}
        
        .report {{
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 25px;
            background: #fff;
        }}
        
        .report-header {{
            background: #eaf2f8;
            margin: -20px -20px 15px -20px;
            padding: 12px 20px;
            border-radius: 8px 8px 0 0;
            border-bottom: 2px solid #aed6f1;
        }}
        
        .report-header h3 {{
            color: #1a5276;
            font-size: 16px;
        }}
        
        .study-meta {{
            display: flex;
            gap: 20px;
            font-size: 12px;
            color: #666;
            margin-top: 5px;
        }}
        
        .study-meta span {{
            background: #fff;
            padding: 2px 8px;
            border-radius: 3px;
            border: 1px solid #ddd;
        }}
        
        .section {{
            margin-bottom: 15px;
        }}
        
        .section-title {{
            font-weight: 600;
            color: #1a5276;
            font-size: 13px;
            text-transform: uppercase;
            margin-bottom: 8px;
            padding-bottom: 4px;
            border-bottom: 1px solid #eee;
        }}
        
        .section-content {{
            color: #444;
            font-size: 14px;
            white-space: pre-wrap;
        }}
        
        .conclusion {{
            background: #fef9e7;
            border-left: 4px solid #f39c12;
            padding: 12px 15px;
            border-radius: 0 4px 4px 0;
        }}
        
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 2px solid #1a5276;
            text-align: center;
            font-size: 11px;
            color: #888;
        }}
        
        .print-btn {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: #1a5276;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        }}
        
        .print-btn:hover {{
            background: #154360;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>BÁO CÁO Y KHOA</h1>
        <div class="subtitle">HỆ THỐNG PACS - Picture Archiving and Communication System</div>
    </div>
    
    <div class="patient-info">
        <h2>THÔNG TIN BỆNH NHÂN</h2>
        <div class="info-grid">
            <div class="info-item">
                <span class="info-label">Họ và tên:</span>
                <span class="info-value">{patient_name}</span>
            </div>
            <div class="info-item">
                <span class="info-label">Mã bệnh nhân:</span>
                <span class="info-value">{patient_code}</span>
            </div>
            <div class="info-item">
                <span class="info-label">Giới tính:</span>
                <span class="info-value">{gender}</span>
            </div>
            <div class="info-item">
                <span class="info-label">Ngày sinh:</span>
                <span class="info-value">{birth_date}</span>
            </div>
            <div class="info-item">
                <span class="info-label">Số báo cáo:</span>
                <span class="info-value">{report_count}</span>
            </div>
        </div>
    </div>
    
    {reports_html}
    
    <div class="footer">
        <p>Exported: {export_date} | Hệ thống PACS</p>
        <p>© {year} - Phòng khám PACS</p>
    </div>
    
    <button class="print-btn no-print" onclick="window.print()">🖨️ In PDF</button>
</body>
</html>"""

REPORT_TEMPLATE = """
    <div class="report {page_break}">
        <div class="report-header">
            <h3>BÁO CÁO #{report_num}</h3>
            <div class="study-meta">
                <span>📅 {study_date}</span>
                <span>🏥 {modality}</span>
                <span>🫁 {body_part}</span>
            </div>
        </div>
        
        {study_desc_section}
        
        {findings_section}
        
        {conclusion_section}
        
        {recommendation_section}
    </div>
"""


def escape_html(text):
    """Escape HTML special characters."""
    if not text:
        return ""
    return (text
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
        .replace("\n", "<br>"))


def create_patient_html(patient_data, reports, output_dir):
    """Create HTML file for a single patient."""
    # Sanitize filename
    safe_name = "".join(c for c in patient_data['full_name'] if c.isalnum() or c in ' _-')
    safe_name = safe_name.replace(' ', '_')
    patient_code = patient_data.get('patient_code', 'unknown')
    
    filename = f"{patient_code}_{safe_name}.html"
    filepath = os.path.join(output_dir, filename)
    
    # Build reports HTML
    reports_html = ""
    for i, report in enumerate(reports, 1):
        # Study description
        study_desc = report.get('study_desc', '')
        study_desc_section = f"""
        <div class="section">
            <div class="section-title">Mô tả ca chụp</div>
            <div class="section-content">{escape_html(study_desc) if study_desc else '—'}</div>
        </div>""" if study_desc else ""
        
        # Findings
        findings = report.get('findings', '')
        findings_section = f"""
        <div class="section">
            <div class="section-title">Mô tả (Findings)</div>
            <div class="section-content">{escape_html(findings)}</div>
        </div>""" if findings else ""
        
        # Conclusion (highlighted)
        conclusion = report.get('conclusion', '')
        conclusion_section = f"""
        <div class="section">
            <div class="section-title">Kết luận (Conclusion)</div>
            <div class="section-content conclusion">{escape_html(conclusion)}</div>
        </div>""" if conclusion else ""
        
        # Recommendation
        recommendation = report.get('recommendation', '')
        recommendation_section = f"""
        <div class="section">
            <div class="section-title">Đề xuất (Recommendation)</div>
            <div class="section-content">{escape_html(recommendation)}</div>
        </div>""" if recommendation else ""
        
        # Page break after every 2 reports
        page_break = "page-break" if i > 1 and i % 2 == 1 else ""
        
        reports_html += REPORT_TEMPLATE.format(
            page_break=page_break,
            report_num=i,
            study_date=str(report.get('study_date', '—')),
            modality=report.get('modality', '—'),
            body_part=report.get('body_part', '—'),
            study_desc_section=study_desc_section,
            findings_section=findings_section,
            conclusion_section=conclusion_section,
            recommendation_section=recommendation_section,
        )
    
    # Build full HTML
    html = HTML_TEMPLATE.format(
        patient_name=escape_html(patient_data['full_name']),
        patient_code=escape_html(patient_data.get('patient_code', '—')),
        gender='Nam' if patient_data.get('gender') == 'M' else 'Nữ',
        birth_date=str(patient_data.get('birth_date', '—')),
        report_count=len(reports),
        reports_html=reports_html,
        export_date=datetime.now().strftime('%Y-%m-%d %H:%M'),
        year=datetime.now().year,
    )
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)
    
    return filepath


def export_all_reports_html(output_dir: str = "./html_output"):
    """Export all patient reports to HTML files."""
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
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
            filepath = create_patient_html(patient, reports, output_dir)
            if filepath:
                exported_files.append(filepath)
                total_reports += len(reports)
                print(f"[OK] {patient['full_name']}: {len(reports)} reports -> {os.path.basename(filepath)}")
    
    release_connection(conn)
    
    # Create index file
    index_path = os.path.join(output_dir, "INDEX.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>PACS Patient Reports Index</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }
        h1 { color: #1a5276; border-bottom: 3px solid #1a5276; padding-bottom: 10px; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #1a5276; color: white; }
        tr:hover { background: #f5f5f5; }
        a { color: #1a5276; text-decoration: none; }
        a:hover { text-decoration: underline; }
        .stats { background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 20px 0; }
    </style>
</head>
<body>
    <h1>PACS Patient Reports</h1>
    <div class="stats">
        <strong>Exported:</strong> """ + datetime.now().strftime('%Y-%m-%d %H:%M') + """<br>
        <strong>Total Patients:</strong> """ + str(len(patients)) + """<br>
        <strong>Total Reports:</strong> """ + str(total_reports) + """
    </div>
    
    <table>
        <thead>
            <tr>
                <th>#</th>
                <th>Patient Name</th>
                <th>Code</th>
                <th>Reports</th>
                <th>File</th>
            </tr>
        </thead>
        <tbody>
""")
        
        for i, filepath in enumerate(exported_files, 1):
            filename = os.path.basename(filepath)
            parts = filename.replace('.html', '').split('_', 1)
            code = parts[0] if len(parts) > 0 else '—'
            name = parts[1].replace('_', ' ') if len(parts) > 1 else '—'
            f.write(f"""
            <tr>
                <td>{i}</td>
                <td>{name}</td>
                <td>{code}</td>
                <td>—</td>
                <td><a href="./{filename}">{filename}</a></td>
            </tr>""")
        
        f.write("""
        </tbody>
    </table>
    
    <p style="margin-top: 30px; color: #888; font-size: 12px;">
        Click on a file to view the report. Use browser's Print function (Ctrl+P) to save as PDF.
    </p>
</body>
</html>""")
    
    print(f"\n{'='*50}")
    print(f"Export completed!")
    print(f"Patients: {len(patients)}")
    print(f"Reports: {total_reports}")
    print(f"Output: {output_dir}")
    print(f"Index: {index_path}")
    print(f"\nTo convert to PDF:")
    print(f"1. Open HTML files in browser")
    print(f"2. Press Ctrl+P")
    print(f"3. Select 'Save as PDF'")
    print(f"{'='*50}")


if __name__ == "__main__":
    output_dir = sys.argv[1] if len(sys.argv) > 1 else "./html_output"
    export_all_reports_html(output_dir)
