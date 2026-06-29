"""
scripts/export_pdf_to_md.py — Export PDF text to Markdown

Chạy: python scripts/export_pdf_to_md.py <pdf_path> [output_path]

Ví dụ:
    python scripts/export_pdf_to_md.py sample.pdf
    python scripts/export_pdf_to_md.py sample.pdf output.md
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def export_pdf_to_markdown(pdf_path: str, output_path: str = None):
    from core.pdf_extractor import extract_text_from_pdf, get_pdf_info

    if not os.path.exists(pdf_path):
        print(f"[ERROR] File không tồn tại: {pdf_path}")
        return

    # Tạo output path nếu không có
    if not output_path:
        base = os.path.splitext(pdf_path)[0]
        output_path = f"{base}_extracted.md"

    filename = os.path.basename(pdf_path)
    info = get_pdf_info(pdf_path)

    print(f"Đang extract: {filename} ({info.get('pages', '?')} trang)...")

    # Extract text
    raw_text = extract_text_from_pdf(pdf_path)

    if not raw_text:
        print("[FAIL] Không extract được text")
        return

    # Tạo markdown
    md_lines = []
    md_lines.append(f"# {filename}")
    md_lines.append("")
    md_lines.append(f"> Extracted: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    md_lines.append(f"> Pages: {info.get('pages', '?')} | Size: {info.get('file_size', 0) / 1024:.1f} KB")
    md_lines.append(f"> Characters: {len(raw_text)} | Words: {len(raw_text.split())}")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # Chia thành sections dựa trên pattern
    sections = _split_into_sections(raw_text)

    for section in sections:
        if section["heading"]:
            md_lines.append(f"## {section['heading']}")
            md_lines.append("")
        md_lines.append(section["content"])
        md_lines.append("")

    # Viết file
    md_content = "\n".join(md_lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"[OK] Đã export: {output_path}")
    print(f"     {len(raw_text)} ký tự, {len(md_lines)} dòng markdown")


def _split_into_sections(text: str) -> list:
    """Chia text thành sections dựa trên pattern y khoa."""
    import re

    sections = []
    lines = text.split("\n")

    # Các pattern tiêu đề y khoa
    heading_patterns = [
        r"^(KẾT LUẬN|Ket luan|CONCLUSION)",
        r"^(TÓM TẮT|Tom tat|SUMMARY)",
        r"^(CHẨN ĐOÁN|Chan doan|DIAGNOSIS)",
        r"^(KHÁM BỆNH|Kham benh|EXAMINATION)",
        r"^(TIỀN SỬ|Tien su|HISTORY)",
        r"^(ĐỀ NGHỊ|De nghi|RECOMMENDATION)",
        r"^(MÔ TẢ|Mo ta|DESCRIPTION|FINDINGS)",
        r"^(NHẬN XÉT|Nhan xet|IMPRESSION)",
        r"^(PHÁT HIỆN|Phat hien|FINDINGS)",
        r"^(\d+\.\s+[A-ZÀ-Ỹ])",  # Đánh số: 1. Tiêu đề
        r"^(I\.|II\.|III\.|IV\.|V\.)",  # La Mã
    ]

    current_section = {"heading": None, "content_lines": []}

    for line in lines:
        stripped = line.strip()

        # Kiểm tra có phải heading không
        is_heading = False
        for pattern in heading_patterns:
            if re.match(pattern, stripped, re.IGNORECASE):
                # Lưu section cũ
                if current_section["content_lines"]:
                    current_section["content"] = "\n".join(current_section["content_lines"])
                    sections.append(current_section)

                # Tạo section mới
                current_section = {
                    "heading": stripped,
                    "content_lines": [],
                }
                is_heading = True
                break

        if not is_heading:
            current_section["content_lines"].append(line)

    # Lưu section cuối
    if current_section["content_lines"]:
        current_section["content"] = "\n".join(current_section["content_lines"])
        sections.append(current_section)

    return sections


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/export_pdf_to_md.py <pdf_path> [output.md]")
        print()
        print("Export PDF text to Markdown format để review")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    export_pdf_to_markdown(pdf_path, output_path)
