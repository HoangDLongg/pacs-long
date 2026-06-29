from pathlib import Path

docs = Path(__file__).resolve().parent
ch3 = (docs / "DATN_CH3.md").read_text(encoding="utf-8")
full_path = docs / "DATN_FULL_REPORT.md"
text = full_path.read_text(encoding="utf-8")
start3 = text.find("# CHƯƠNG 3 ")
start4 = text.find("# CHƯƠNG 4 ")
ch3_header = "# CHƯƠNG 3 PHÂN TÍCH THIẾT KẾ HỆ THỐNG\n\n"
ch3_body = ch3.split("\n", 1)[1]
full_path.write_text(text[:start3] + ch3_header + ch3_body + "\n\n" + text[start4:], encoding="utf-8")

# Update TOC for Hinh 3.44
text = full_path.read_text(encoding="utf-8")
old = "Hình 3.42 — Cấu trúc Chatbot Service (tùy chọn)\nHình 3.43 — Biểu đồ thực thể quan hệ (ERD)"
new = "Hình 3.42 — Cấu trúc Chatbot Service (tùy chọn)\nHình 3.43 — Biểu đồ thực thể quan hệ (ERD)\nHình 3.44 — Pipeline RAG thiết kế (Chatbot Service)"
if old in text and "Hình 3.44" not in text.split("CHƯƠNG 4")[0]:
    text = text.replace(old, new, 1)
    full_path.write_text(text, encoding="utf-8")
print("synced CH3")
