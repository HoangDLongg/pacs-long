#!/usr/bin/env python3
"""Patch DATN_FULL_REPORT.md — chương 3, 4, 5."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
REPORT = ROOT / "docs" / "DATN_FULL_REPORT.md"
ECB = ROOT / "docs" / "_ecb_section_tmp.md"

text = REPORT.read_text(encoding="utf-8")
ecb = ECB.read_text(encoding="utf-8")

# --- 1. DANH MUC HINH ANH ---
old_figs = """Hình 3.29 — Cấu trúc package Backend
Hình 3.30 — Cấu trúc Chatbot Service
Hình 3.31 — Biểu đồ thực thể quan hệ (ERD)"""

new_figs = """Hình 3.29 — Biểu đồ lớp thiết kế ECB: Upload DICOM (UC01)
Hình 3.30 — Biểu đồ lớp thiết kế ECB: Xóa Study (UC02)
Hình 3.31 — Biểu đồ lớp thiết kế ECB: Import PDF (UC03)
Hình 3.32 — Biểu đồ lớp thiết kế ECB: Quản trị hệ thống (UC05)
Hình 3.33 — Biểu đồ lớp thiết kế ECB: Xem Worklist (UC06)
Hình 3.34 — Biểu đồ lớp thiết kế ECB: Xem Viewer (UC07)
Hình 3.35 — Biểu đồ lớp thiết kế ECB: Xem báo cáo (UC08)
Hình 3.36 — Biểu đồ lớp thiết kế ECB: Tạo/Sửa báo cáo (UC09)
Hình 3.37 — Biểu đồ lớp thiết kế ECB: Xuất PDF (UC10)
Hình 3.38 — Biểu đồ lớp thiết kế ECB: Chat RAG (UC11)
Hình 3.39 — Biểu đồ lớp thiết kế ECB: Phân tích AI (UC12)
Hình 3.40 — Biểu đồ lớp thiết kế ECB: Tìm kiếm (UC13)
Hình 3.41 — Cấu trúc package Backend
Hình 3.42 — Cấu trúc Chatbot Service (tùy chọn)
Hình 3.43 — Biểu đồ thực thể quan hệ (ERD)"""

if old_figs not in text:
    raise SystemExit("DANH MUC block not found")
text = text.replace(old_figs, new_figs)

# --- 2. Chèn bảng copy-paste đầu Chương 3 ---
ch3_marker = "# CHƯƠNG 3 PHÂN TÍCH THIẾT KẾ HỆ THỐNG\n\n## 3.1 Khảo sát hiện trạng"
copy_guide = """# CHƯƠNG 3 PHÂN TÍCH THIẾT KẾ HỆ THỐNG

> **Hướng dẫn copy vào Word:** Bảng dưới liệt kê đường dẫn file hình/sơ đồ. Mở file → export PNG (StarUML/diagrams.net) → chèn vào Word. Nội dung mô tả lớp ECB (§3.7) đã có sẵn bảng attribute/method — copy trực tiếp.

### Bảng 3.0 — Ánh xạ nhanh Hình ↔ File nguồn

| Hình | Loại | UC | File nguồn |
|------|------|-----|------------|
| 3.1 | Use Case tổng quan | — | vẽ tay / StarUML |
| 3.2–3.4 | Phân rã UC | Admin/Bác sĩ/BN | `docs/diagrams/Hinh_3.{2,3,4}_Phan_ra_*_final.png` |
| 3.2–3.14 | Activity | UC01–UC13 | `docs/diagrams/Hinh_3.*_*_*.drawio` (activity) |
| 3.15 | Lớp phân tích | — | vẽ tay |
| 3.16–3.28 | Tuần tự (ECB lifeline) | UC01–UC13 | `docs/diagrams/Hinh_3.*_*_seq.drawio` |
| 3.29–3.40 | Lớp thiết kế ECB | UC01–UC13 | `docs/diagrams/staruml/Hinh_3.*_UC*_*.mdj` |
| 3.41 | Package Backend | — | §3.9.1 (text) |
| 3.42 | Chatbot Service | — | §3.9.2 (text) |
| 3.43 | ERD | — | §3.9.3 (text) |

**Regenerate sơ đồ:** xem `docs/diagrams/README.md`.

## 3.1 Khảo sát hiện trạng"""

if ch3_marker not in text:
    raise SystemExit("Ch3 marker not found")
text = text.replace(ch3_marker, copy_guide)

# --- 3. Thay §3.7 ---
start = text.index("## 3.7 Biểu đồ lớp thiết kế (Design Class Diagram)")
end = text.index("## 3.8 Thiết kế cơ sở dữ liệu")
package_section = text[start:end]

# Extract old package/chatbot blocks from old 3.7
pkg_start = package_section.index("### 3.7.1 Backend Package Structure")
chatbot_block = package_section[pkg_start:]

# Rename to 3.9
new_39 = chatbot_block.replace("### 3.7.1 Backend Package Structure", "### 3.9.1 Cấu trúc package Backend")
new_39 = new_39.replace("**Hình 3.29 — Cấu trúc package Backend**", "**Hình 3.41 — Cấu trúc package Backend**")
new_39 = new_39.replace("### 3.7.2 Chatbot Service Structure", "### 3.9.2 Cấu trúc Chatbot Service")
new_39 = new_39.replace("**Hình 3.30 — Cấu trúc Chatbot Service**", "**Hình 3.42 — Cấu trúc Chatbot Service (tùy chọn)**")

text = text[:start] + ecb + "\n## 3.9 Kiến trúc package và dịch vụ\n\n" + new_39 + text[end:]

# --- 4. Renumber 3.8 ERD -> 3.43 ---
text = text.replace("## 3.8 Thiết kế cơ sở dữ liệu", "## 3.8 Thiết kế cơ sở dữ liệu\n\n> ERD chi tiết: **Hình 3.43** (mục 3.8.1).")
text = text.replace("**Hình 3.31 — Biểu đồ thực thể quan hệ (ERD)**", "**Hình 3.43 — Biểu đồ thực thể quan hệ (ERD)**")

# --- 5. Fix UC03 ---
text = text.replace(
    "| Main Flow        | 1. Mở Admin → tab Import PDF 2. Chọn file 3. `POST /upload/pdf` tới Chatbot Service (port 8001) 4. `extract_pdf()` (PyMuPDF) 5. `chunk_by_sections()` 6. `store_pdf()` → `chatbot_embeddings` 7. Trả số chunk đã lưu |",
    "| Main Flow        | 1. Mở Chat → upload PDF (hoặc Admin) 2. `POST /api/chat/sessions/{sid}/upload` 3. `ingest_document()` (`core/document_ingestion.py`) 4. `_extract_text()` → `_chunk_text()` → `_generate_embeddings()` 5. Lưu `rag_documents` + `rag_document_chunks` 6. Trả `document_id`, `total_chunks` |",
)

# --- 6. Fix UC11 ---
text = text.replace(
    "| Main Flow        | 1. `POST /api/chat/sessions` 2. Nhập câu hỏi 3. `POST /api/chat/sessions/{sid}/messages` (SSE) 4. Intent detection (8 intents) 5. Hybrid search / Graph / SQL 6. LLM (Groq→Gemini→Ollama) 7. Answer validation 8. Lưu `chatbot_messages` |",
    "| Main Flow        | 1. `POST /api/chat/sessions` 2. Nhập câu hỏi 3. `POST /api/chat/sessions/{sid}/messages` (SSE) 4. `ChatOrchestrator.process_message()`: rewrite → `IntentClassifier` (6 intents) → handler 5. `Ent_RAGEngine.hybrid_search()` / handler SQL / PDF 6. Trả lời pre-built, stream SSE chunk 7. `_save_turn()` → `rag_turns` |",
)
text = text.replace(
    "| Alternative Flow | 4a. Intent không rõ → search 6a. LLM fail → template |",
    "| Alternative Flow | 4a. Intent GENERAL → template 5a. Không có context → từ chối an toàn |",
)

# --- 7. Ch4 header ---
text = text.replace(
    "## 4.3 Xây dựng Chatbot Service",
    "## 4.3 Xây dựng Chat RAG (backend-v2 + chatbot-service tùy chọn)",
)
intro_43 = (
    "Chat RAG **chính** triển khai trong backend-v2: `api/chat.py` (REST + SSE), "
    "`core/chat_orchestrator.py` (rewrite → classify 6 intents → handler → save turn), "
    "`core/handlers/*`, `core/rag_engine.py`. Module chatbot-service (port 8001) là pipeline "
    "Graph RAG bổ sung, chạy độc lập khi cần."
)
marker_43 = "## 4.3 Xây dựng Chat RAG (backend-v2 + chatbot-service tùy chọn)\n\n"
if marker_43 in text and intro_43 not in text:
    text = text.replace(marker_43, marker_43 + intro_43 + "\n\n", 1)

# --- 8. Ch5 intent ---
text = text.replace(
    "- 8 intent types + answer validation",
    "- 6 intent types (`IntentClassifier`) + handler routing + SSE streaming",
)
text = text.replace(
    "| Intent types         | 6 (backend) + 8 (chatbot) |",
    "| Intent types         | 6 (backend-v2 ChatOrchestrator) |",
)

# --- 9. Mục lục ---
text = text.replace(
    "  3.7 Biểu đồ lớp thiết kế (ECB) ....................... 92\n  3.8 Thiết kế cơ sở dữ liệu ........................... 108",
    "  3.7 Biểu đồ lớp thiết kế ECB (Hình 3.29–3.40) ....... 92\n  3.8 Thiết kế cơ sở dữ liệu (ERD — Hình 3.43) ........ 108\n  3.9 Kiến trúc package (Hình 3.41–3.42) .............. 115",
)

REPORT.write_text(text, encoding="utf-8")
print(f"Patched: {REPORT}")

# Sync CH3/CH4/CH5 split files from markers
def extract_ch(content: str, start_h: str, end_h: str | None) -> str:
    s = content.index(start_h)
    e = content.index(end_h, s) if end_h else len(content)
    return content[s:e].rstrip() + "\n"

ch3 = extract_ch(text, "# CHƯƠNG 3 PHÂN TÍCH", "# CHƯƠNG 4 XÂY DỰNG")
ch4 = extract_ch(text, "# CHƯƠNG 4 XÂY DỰNG", "# CHƯƠNG 5 KẾT LUẬN")
ch5 = extract_ch(text, "# CHƯƠNG 5 KẾT LUẬN", "# TÀI LIỆU THAM KHẢO")

(ROOT / "docs" / "DATN_CH3.md").write_text(ch3.replace("# CHƯƠNG 3 PHÂN TÍCH THIẾT KẾ HỆ THỐNG", "# CHƯƠNG 3: PHÂN TÍCH THIẾT KẾ HỆ THỐNG"), encoding="utf-8")
(ROOT / "docs" / "DATN_CH4.md").write_text(ch4.replace("# CHƯƠNG 4 XÂY DỰNG CHƯƠNG TRÌNH", "# CHƯƠNG 4: XÂY DỰNG CHƯƠNG TRÌNH"), encoding="utf-8")
(ROOT / "docs" / "DATN_CH5.md").write_text(ch5, encoding="utf-8")
print("Synced: DATN_CH3.md, DATN_CH4.md, DATN_CH5.md")
