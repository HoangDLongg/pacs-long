"""
core/chunking.py — Unified medical text chunking (section-based).

Used by: PDF import, report ingest, document upload — single strategy.
"""

import re
from typing import Dict, List, Optional, Tuple

# Phiếu PACS export PDF — nhãn trường (ưu tiên trước pattern chung)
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

MEDICAL_SECTIONS = [
    (r"(?i)(?:thông\s+tin|patient)\s*(?:bệnh\s*nhân|info)", "patient_info"),
    (r"(?i)(?:lâm\s*sàng|clinical|chỉ\s*định)", "clinical"),
    (r"(?i)(?:kỹ\s*thuật|technique|phương\s*pháp)", "technique"),
    (r"(?i)^mô\s*tả\s*:", "case_description"),
    (r"(?i)^kết\s*quả\s*:", "findings"),
    (r"(?i)^findings\s*:", "findings"),
    (r"(?i)^kết\s*luận\s*:", "conclusion"),
    (r"(?i)^conclusion\s*:", "conclusion"),
    (r"(?i)^đề\s*nghị\s*:", "recommendation"),
    (r"(?i)^khuyến\s*nghị\s*:", "recommendation"),
    (r"(?i)(?:tiền\s*sử|history|bệnh\s*sử)", "history"),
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

    if len(sections) <= 1:
        paragraphs = re.split(r"\n\s*\n", text)
        sections = []
        for p in paragraphs:
            p = p.strip()
            if len(p) > 30:
                sections.append({"content": p, "section": "general"})

    return sections


def chunk_by_sections(text: str) -> List[Dict]:
    """Chunk medical text. Returns [{content, section}, ...]."""
    if not text or not text.strip():
        return []

    text = text.strip()

    if _is_pacs_form(text):
        sections = _chunk_pacs_form(text)
        if sections:
            return sections

    sections = _chunk_generic_sections(text)
    return sections if sections else [{"content": text, "section": "general"}]
