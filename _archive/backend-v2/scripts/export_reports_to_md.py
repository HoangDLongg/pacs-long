"""
scripts/export_reports_to_md.py — Export báo cáo từ DB ra Markdown

Dùng để review toàn bộ báo cáo đã lưu trong hệ thống PACS.

Chạy: python scripts/export_reports_to_md.py [output_dir]

Ví dụ:
    python scripts/export_reports_to_md.py
    python scripts/export_reports_to_md.py ./review_output
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor


def export_reports(output_dir: str = "./review_output"):
    os.makedirs(output_dir, exist_ok=True)

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    # Lấy tất cả báo cáo
    cursor.execute("""
        SELECT r.id AS report_id,
               r.findings, r.conclusion, r.recommendation,
               r.report_date, r.created_at,
               s.study_date, s.modality, s.body_part, s.description AS study_desc,
               p.full_name, p.patient_id AS patient_code, p.birth_date, p.gender
        FROM diagnostic_reports r
        JOIN studies s ON r.study_id = s.id
        JOIN patients p ON s.patient_id = p.id
        ORDER BY s.study_date DESC
    """)
    reports = cursor.fetchall()
    release_connection(conn)

    print(f"Tổng cộng: {len(reports)} báo cáo")

    # 1. Export tất cả vào 1 file
    all_path = os.path.join(output_dir, "all_reports.md")
    with open(all_path, "w", encoding="utf-8") as f:
        f.write(f"# Báo cáo PACS — Toàn bộ ({len(reports)} reports)\n\n")
        f.write(f"> Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
        f.write("---\n\n")

        for i, r in enumerate(reports, 1):
            f.write(f"## {i}. {r['full_name']} — {r['modality']} ({r['study_date']})\n\n")
            f.write(f"- **Mã BN:** {r['patient_code']}\n")
            f.write(f"- **Giới tính:** {'Nam' if r['gender'] == 'M' else 'Nữ'}\n")
            f.write(f"- **Bộ phận:** {r['body_part'] or '—'}\n")
            f.write(f"- **Mô tả:** {r['study_desc'] or '—'}\n")
            f.write(f"- **Report ID:** #{r['report_id']}\n\n")

            if r['findings']:
                f.write(f"### Mô tả\n{r['findings']}\n\n")
            if r['conclusion']:
                f.write(f"### Kết luận\n{r['conclusion']}\n\n")
            if r['recommendation']:
                f.write(f"### Đề nghị\n{r['recommendation']}\n\n")

            f.write("---\n\n")

    print(f"[OK] {all_path} ({len(reports)} reports)")

    # 2. Export theo modality
    by_modality = {}
    for r in reports:
        mod = r['modality'] or 'OTHER'
        by_modality.setdefault(mod, []).append(r)

    for mod, mod_reports in by_modality.items():
        mod_path = os.path.join(output_dir, f"{mod.lower()}_reports.md")
        with open(mod_path, "w", encoding="utf-8") as f:
            f.write(f"# Báo cáo {mod} ({len(mod_reports)} reports)\n\n")
            f.write(f"> Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
            f.write("---\n\n")

            for r in mod_reports:
                f.write(f"### {r['full_name']} — {r['study_date']}\n\n")
                f.write(f"Mã BN: {r['patient_code']} | Report #{r['report_id']}\n\n")
                if r['conclusion']:
                    f.write(f"> {r['conclusion'][:200]}\n\n")
                f.write("---\n\n")

        print(f"[OK] {mod_path} ({len(mod_reports)} reports)")

    # 3. Index file
    index_path = os.path.join(output_dir, "README.md")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write("# PACS Reports Review\n\n")
        f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
        f.write(f"Tổng: **{len(reports)}** báo cáo\n\n")
        f.write("## Files\n\n")
        f.write(f"- [`all_reports.md`](all_reports.md) — Toàn bộ\n")
        for mod in sorted(by_modality.keys()):
            f.write(f"- [`{mod.lower()}_reports.md`]({mod.lower()}_reports.md) — {mod} ({len(by_modality[mod])})\n")
        f.write("\n## Thống kê\n\n")
        f.write("| Modality | Số báo cáo |\n|---|---|\n")
        for mod in sorted(by_modality.keys()):
            f.write(f"| {mod} | {len(by_modality[mod])} |\n")

    print(f"[OK] {index_path}")


if __name__ == "__main__":
    output_dir = sys.argv[1] if len(sys.argv) > 1 else "./review_output"
    export_reports(output_dir)
