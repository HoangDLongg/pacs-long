"""
scripts/test_pdf_extract.py — Test PDF text extraction

Chạy: python scripts/test_pdf_extract.py <đường_dẫn_pdf>

Ví dụ:
    python scripts/test_pdf_extract.py sample.pdf
    python scripts/test_pdf_extract.py E:\docs\report.pdf
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def test_pdf(path: str):
    from core.pdf_extractor import extract_text_from_pdf, get_pdf_info

    if not os.path.exists(path):
        print(f"[ERROR] File không tồn tại: {path}")
        return

    # 1. PDF info
    print("=" * 60)
    print(f"FILE: {os.path.basename(path)}")
    print("=" * 60)

    info = get_pdf_info(path)
    print(f"  Pages:     {info.get('pages', '?')}")
    print(f"  File size: {info.get('file_size', 0) / 1024:.1f} KB")
    print(f"  Has text:  {info.get('has_text', '?')}")
    print()

    # 2. Extract text
    print("EXTRACTING TEXT...")
    text = extract_text_from_pdf(path)

    if not text:
        print("  [FAIL] Không extract được text")
        print("  -> Có thể cần cài Tesseract OCR cho PDF scan")
        return

    # 3. Stats
    lines = text.split("\n")
    words = text.split()
    print(f"  Characters:  {len(text)}")
    print(f"  Words:       {len(words)}")
    print(f"  Lines:       {len(lines)}")
    print()

    # 4. Preview (200 ký tự đầu)
    print("PREVIEW (200 chars):")
    print("-" * 60)
    print(text[:200])
    print("-" * 60)
    print()

    # 5. Kiểm tra chất lượng
    issues = []

    # Quá ngắn
    if len(text) < 100:
        issues.append("Text quá ngắn (< 100 chars) — có thể OCR sai hoặc PDF rỗng")

    # Quá nhiều ký tự lạ (OCR lỗi)
    weird_chars = sum(1 for c in text if ord(c) > 127 and not ('\u00c0' <= c <= '\u024f'))
    if weird_chars > len(text) * 0.1:
        issues.append(f"Có {weird_chars} ký tự lạ — có thể OCR lỗi")

    # Không có khoảng trắng (OCR dính chữ)
    if len(words) < len(text) / 50:
        issues.append("Quá ít khoảng trắng — OCR có thể dính chữ")

    # Không có ký tự tiếng Việt
    viet_chars = sum(1 for c in text if '\u00c0' <= c <= '\u024f')
    if viet_chars == 0 and len(text) > 200:
        issues.append("Không có ký tự tiếng Việt — có thể cần OCR tiếng Việt")

    if issues:
        print("ISSUES:")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
    else:
        print("STATUS: OK — Text extract chất lượng tốt")

    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_pdf_extract.py <pdf_path>")
        print()
        print("Test PDF text extraction và kiểm tra chất lượng")
        sys.exit(1)

    test_pdf(sys.argv[1])
