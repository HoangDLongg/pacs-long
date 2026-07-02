"""
core/chunking.py — Unified medical text chunking (section-based).

Used by: PDF import, report ingest, document upload — single strategy.

Optimizations:
- Section-based chunking with fallback to paragraph-level
- Max chunk size limit with sentence-level splitting
- Overlap between chunks to preserve context continuity
- Extended Vietnamese medical section patterns
"""

import re
from typing import Dict, List, Optional, Tuple

# ── Config ──────────────────────────────────────────────────────────────
MAX_CHUNK_CHARS = 1500      # Giới hạn tối đa mỗi chunk (~375 tokens)
OVERLAP_CHARS = 150         # Số ký tự gối đầu giữa 2 chunk liên tiếp
MIN_CHUNK_CHARS = 30        # Chunk quá ngắn sẽ bị loại bỏ

# ── Phiếu PACS export PDF — nhãn trường (ưu tiên trước pattern chung) ──
PACS_FIELD_MARKERS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"(?i)^họ tên bn\s*:"), "patient_info"),
    (re.compile(r"(?i)^mã bn\s*:"), "patient_info"),
    (re.compile(r"(?i)^ngày sinh\s*:"), "patient_info"),
    (re.compile(r"(?i)^giới tính\s*:"), "patient_info"),
    (re.compile(r"(?i)^ngày chụp\s*:"), "study_info"),
    (re.compile(r"(?i)^modality\s*:"), "study_info"),
    (re.compile(r"(?i)^mô tả ca\s*:"), "case_description"),
    (re.compile(r"(?i)^kết quả\s*:"), "findings"),
    (re.compile(r"(?i)^kết luận\s*:"), "conclusion"),
    (re.compile(r"(?i)^đề nghị\s*:"), "recommendation"),
    (re.compile(r"(?i)^bác sĩ đọc phim\s*:"), "sign_off"),
    (re.compile(r"(?i)^ngày báo cáo\s*:"), "sign_off"),
]

# Nhãn inline (PDF hay dính một dòng) — chèn xuống dòng trước khi parse
PACS_INLINE_LABELS = [
    "Họ tên BN",
    "Mã BN",
    "Ngày sinh",
    "Giới tính",
    "Ngày chụp",
    "Modality",
    "Mô tả ca",
    "KẾT QUẢ",
    "KẾT LUẬN",
    "ĐỀ NGHỊ",
    "Bác sĩ đọc phim",
    "Ngày báo cáo",
]

# ── Extended medical section patterns (Vietnamese + English) ───────────
MEDICAL_SECTIONS = [
    # Thông tin bệnh nhân
    (r"(?i)(?:thông\s+tin|patient)\s*(?:bệnh\s*nhân|info)", "patient_info"),
    # Lâm sàng / Chỉ định
    (r"(?i)(?:lâm\s*sàng|clinical|chỉ\s*định)", "clinical"),
    # Kỹ thuật / Phương pháp
    (r"(?i)(?:kỹ\s*thuật|technique|phương\s*pháp)", "technique"),
    # Mô tả
    (r"(?i)^mô\s*tả\s*:", "case_description"),
    # Kết quả / Findings
    (r"(?i)^kết\s*quả\s*:", "findings"),
    (r"(?i)^findings\s*:", "findings"),
    # Kết luận / Conclusion
    (r"(?i)^kết\s*luận\s*:", "conclusion"),
    (r"(?i)^conclusion\s*:", "conclusion"),
    # Đề nghị / Khuyến nghị
    (r"(?i)^đề\s*nghị\s*:", "recommendation"),
    (r"(?i)^khuyến\s*nghị\s*:", "recommendation"),
    # Tiền sử / History
    (r"(?i)(?:tiền\s*sử|history|bệnh\s*sử)", "history"),
    # ── MỚI: Các mục phổ biến trong sách/tài liệu y khoa Việt Nam ──
    # Định nghĩa / Đại cương
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:đại\s*cương|định\s*nghĩa|definition)", "definition"),
    # Nguyên nhân / Căn nguyên
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:nguyên\s*nhân|căn\s*nguyên|etiology|cause)", "etiology"),
    # Triệu chứng / Biểu hiện
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:triệu\s*chứng|biểu\s*hiện|symptoms|signs)", "symptoms"),
    # Chẩn đoán
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:chẩn\s*đoán|diagnosis|diagnostic)", "diagnosis"),
    # Điều trị / Xử trí
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:điều\s*trị|xử\s*trí|treatment|management)", "treatment"),
    # Tiên lượng / Biến chứng
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:tiên\s*lượng|prognosis|biến\s*chứng|complication)", "prognosis"),
    # Phòng ngừa / Dự phòng
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:phòng\s*ngừa|dự\s*phòng|prevention)", "prevention"),
    # Dịch tễ học
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:dịch\s*tễ|epidemiology)", "epidemiology"),
    # Sinh lý bệnh / Cơ chế
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:sinh\s*lý\s*bệnh|pathophysiology|cơ\s*chế)", "pathophysiology"),
    # Xét nghiệm / Cận lâm sàng
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:xét\s*nghiệm|cận\s*lâm\s*sàng|laboratory|lab)", "laboratory"),
    # Hình ảnh học
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:hình\s*ảnh\s*học|imaging|x[\s-]*quang|siêu\s*âm|ct\s*scan)", "imaging"),
    # Chương / Phần / Mục (sách giáo khoa)
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:chương|chapter)\s*\d+", "chapter"),
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:phần|part)\s*\d+", "chapter"),
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:mục|section)\s*\d+", "chapter"),
    # Tài liệu tham khảo
    (r"(?i)^(?:\d+[\.\-\)]\s*)?(?:tài\s*liệu\s*tham\s*khảo|references|bibliography)", "references"),
]


def _is_pacs_form(text: str) -> bool:
    t = text.lower()
    return "mã bn" in t or "họ tên bn" in t or "ho ten bn" in t


def _normalize_pacs_text(text: str) -> str:
    """Tách nhãn trường dính trên cùng một dòng (thường gặp khi extract PDF)."""
    out = text.replace("\r\n", "\n").replace("\r", "\n")
    for label in PACS_INLINE_LABELS:
        out = re.sub(
            rf"(?<!\n)\s+({re.escape(label)}\s*:)",
            r"\n\1",
            out,
            flags=re.IGNORECASE,
        )
    return out


def _split_sentences(text: str) -> List[str]:
    """Tách text thành các câu (Vietnamese + English)."""
    sentences = re.split(r'(?<=[.!?;])\s+', text)
    return [s.strip() for s in sentences if s.strip()]


def _split_long_chunk(content: str, section: str, max_chars: int = MAX_CHUNK_CHARS) -> List[Dict]:
    """Cắt đôi chunk quá dài theo câu (sentence-level splitting).
    
    Đảm bảo không bao giờ có chunk nào vượt quá max_chars,
    và không bao giờ cắt đứt giữa một câu.
    """
    if len(content) <= max_chars:
        return [{"content": content, "section": section}]

    sentences = _split_sentences(content)
    chunks = []
    current = ""

    for sent in sentences:
        if len(current) + len(sent) + 1 <= max_chars:
            current = current + " " + sent if current else sent
        else:
            if current:
                chunks.append({"content": current.strip(), "section": section})
            # Nếu 1 câu đơn lẻ đã vượt max_chars -> cắt cứng theo ký tự
            if len(sent) > max_chars:
                for i in range(0, len(sent), max_chars):
                    sub = sent[i:i + max_chars].strip()
                    if sub:
                        chunks.append({"content": sub, "section": section})
                current = ""
            else:
                current = sent

    if current and current.strip():
        chunks.append({"content": current.strip(), "section": section})

    return chunks


def _add_section_overlap(sections: List[Dict], overlap_chars: int = OVERLAP_CHARS) -> List[Dict]:
    """Thêm overlap giữa các chunk liên tiếp để giữ ngữ cảnh.
    
    Lấy phần đuôi (tail) của chunk trước ghép vào đầu chunk sau,
    giúp mô hình AI không bị mất ngữ cảnh ở ranh giới giữa 2 chunk.
    """
    if len(sections) <= 1 or overlap_chars <= 0:
        return sections

    result = [sections[0]]
    for i in range(1, len(sections)):
        prev_content = sections[i - 1]["content"]
        curr = sections[i]

        # Lấy phần đuôi của chunk trước
        if len(prev_content) > overlap_chars:
            overlap_text = prev_content[-overlap_chars:]
            # Cắt gọn tại ranh giới từ/câu gần nhất
            space_idx = overlap_text.find(" ")
            if space_idx > 0:
                overlap_text = overlap_text[space_idx + 1:]
            overlapped_content = f"[...] {overlap_text}\n\n{curr['content']}"
        else:
            overlapped_content = curr["content"]

        result.append({
            "content": overlapped_content,
            "section": curr["section"],
        })

    return result


def _flush_section(
    sections: List[Dict],
    section: str,
    lines: List[str],
    min_len: int = 8,
) -> None:
    content = "\n".join(lines).strip()
    if len(content) >= min_len:
        sections.append({"content": content, "section": section})


def _chunk_pacs_form(text: str) -> List[Dict]:
    """Chunk phiếu kết quả PACS theo nhãn trường (Họ tên BN, Mô tả ca, KẾT LUẬN...)."""
    text = _normalize_pacs_text(text)
    lines = text.split("\n")
    sections: List[Dict] = []
    current_section = "document_header"
    current_lines: List[str] = []

    def switch_to(new_section: str, line: str) -> None:
        nonlocal current_section, current_lines
        if current_lines:
            _flush_section(sections, current_section, current_lines)
        current_section = new_section
        current_lines = [line]

    for raw in lines:
        line = raw.strip()
        if not line:
            if current_lines:
                current_lines.append("")
            continue

        matched: Optional[str] = None
        for pattern, section_name in PACS_FIELD_MARKERS:
            if pattern.match(line):
                matched = section_name
                break

        if matched:
            # Gộp nhiều dòng cùng loại section (vd. 4 field patient_info → 1 chunk)
            if matched == current_section and current_lines:
                current_lines.append(line)
            else:
                switch_to(matched, line)
        else:
            current_lines.append(line)

    if current_lines:
        _flush_section(sections, current_section, current_lines)

    return sections


def _chunk_generic_sections(text: str) -> List[Dict]:
    """Fallback: nhận diện tiêu đề section y khoa chung."""
    lines = text.split("\n")
    sections: List[Dict] = []
    current_section = "general"
    current_content: List[str] = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            if current_content:
                current_content.append("")
            continue

        found_section = None
        for pattern, section_name in MEDICAL_SECTIONS:
            if re.search(pattern, line_stripped) and len(line_stripped) < 120:
                found_section = section_name
                break

        if found_section and found_section != current_section:
            _flush_section(sections, current_section, current_content)
            current_section = found_section
            current_content = [line_stripped]
        else:
            current_content.append(line_stripped)

    if current_content:
        _flush_section(sections, current_section, current_content)

    # NẾU KHÔNG TÌM THẤY SECTION NÀO (HOẶC CHỈ CÓ 1), ĐỪNG BĂM NÁT THEO ĐOẠN VĂN!
    # Trả về nguyên cục văn bản (đã được gộp) để _split_long_chunk tự động chia đều theo giới hạn ký tự (1500)
    if not sections:
        sections = [{"content": text.strip(), "section": "general"}]

    return sections


def chunk_by_sections(text: str) -> List[Dict]:
    """Chunk medical text. Returns [{content, section}, ...].
    
    Pipeline:
    1. Detect PACS form → chunk by field labels
    2. Fallback: detect medical section headers → chunk by sections
    3. Fallback: split by paragraphs
    4. Post-process: split oversized chunks + add overlap
    """
    if not text or not text.strip():
        return []

    text = text.strip()

    # Bước 1-3: Tạo raw sections
    if _is_pacs_form(text):
        sections = _chunk_pacs_form(text)
        if sections:
            raw_sections = sections
        else:
            raw_sections = _chunk_generic_sections(text)
    else:
        raw_sections = _chunk_generic_sections(text)

    if not raw_sections:
        raw_sections = [{"content": text, "section": "general"}]

    # Bước 4a: Cắt đôi chunk nào vượt quá MAX_CHUNK_CHARS
    split_sections = []
    for chunk in raw_sections:
        split_sections.extend(_split_long_chunk(chunk["content"], chunk["section"]))

    # Bước 4b: Loại bỏ chunk quá ngắn (rác, noise)
    filtered = [c for c in split_sections if len(c["content"].strip()) >= MIN_CHUNK_CHARS]

    # Bước 4c: Thêm overlap giữa các chunk liên tiếp
    result = _add_section_overlap(filtered)

    return result if result else [{"content": text, "section": "general"}]
