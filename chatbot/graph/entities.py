"""
graph/entities.py — Entity extraction từ user queries.

Extract:
- Disease names (ung thư, viêm phổi, sỏi...)
- Body parts (phổi, gan, não, ngực, bụng...)
- Modality (CT, MRI, X-quang, CR, US...)
- Patient names
- Time references (tháng 5, năm 2024...)
"""

import re
from typing import Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class QueryEntities:
    """Extracted entities from a user query."""
    diseases: List[str] = field(default_factory=list)
    body_parts: List[str] = field(default_factory=list)
    modalities: List[str] = field(default_factory=list)
    patient_names: List[str] = field(default_factory=list)
    month: Optional[int] = None
    year: Optional[int] = None
    limit: Optional[int] = None


# ── Patterns ──────────────────────────────────────────────

DISEASE_MAP = {
    'ung thư': 'Ung thư',
    'u ác': 'Ung thư',
    'carcinoma': 'Ung thư',
    'u phổi': 'U phổi',
    'khối u phổi': 'U phổi',
    'viêm phổi': 'Viêm phổi',
    'thâm nhiễm phổi': 'Viêm phổi',
    'pneumonia': 'Viêm phổi',
    'lao phổi': 'Lao phổi',        # Chỉ match "lao phổi", không match "lao động"
    'tuberculosis': 'Lao phổi',
    'gãy xương': 'Gãy xương',      # Chỉ match "gãy xương", không match "gãy gọn"
    'fracture': 'Gãy xương',
    'thoái hóa': 'Thoái hóa',
    'thoát vị': 'Thoát vị',
    'hernia': 'Thoát vị',
    'sỏi thận': 'Sỏi thận',        # Cụ thể hơn "sỏi"
    'sỏi mật': 'Sỏi mật',
    'sỏi': 'Sỏi',                   # Vẫn giữ nhưng ưu tiên match cụ thể trước
    'calculus': 'Sỏi',
    'viêm gan': 'Viêm gan',
    'hepatitis': 'Viêm gan',
    'xơ gan': 'Xơ gan',
    'cirrhosis': 'Xơ gan',
    'thiếu máu': 'Thiếu máu',
    'anemia': 'Thiếu máu',
    'tiểu đường': 'Tiểu đường',
    'diabetes': 'Tiểu đường',
    'tăng huyết áp': 'Tăng huyết áp',
    'hypertension': 'Tăng huyết áp',
    'đột quỵ': 'Đột quỵ',
    'stroke': 'Đột quỵ',
    'nhồi máu cơ tim': 'Nhồi máu cơ tim',
    'suy tim': 'Suy tim',
    'heart failure': 'Suy tim',
    'viêm đại tràng': 'Viêm đại tràng',
    'colitis': 'Viêm đại tràng',
    'polyp': 'Polyp',
    'viêm khớp': 'Viêm khớp',
    'arthritis': 'Viêm khớp',
    'loãng xương': 'Loãng xương',
    'osteoporosis': 'Loãng xương',
    'bướu cổ': 'Bướu cổ',
    'thyroid': 'Bướu cổ',
}

BODY_PART_MAP = {
    'phổi': 'CHEST',
    'ngực': 'CHEST',
    'chest': 'CHEST',
    'não': 'HEAD',
    'đầu': 'HEAD',
    'brain': 'HEAD',
    'gan': 'ABDOMEN',
    'bụng': 'ABDOMEN',
    'abdomen': 'ABDOMEN',
    'thận': 'ABDOMEN',
    'cột sống': 'SPINE',
    'spine': 'SPINE',
    'lưng': 'SPINE',
    'xương': 'EXTREMITY',
    'tay': 'EXTREMITY',
    'chân': 'EXTREMITY',
    'đầu gối': 'EXTREMITY',
    'vai': 'EXTREMITY',
    'cổ': 'NECK',
    'neck': 'NECK',
    'tim': 'CHEST',
    'heart': 'CHEST',
    'đại tràng': 'ABDOMEN',
    'dạ dày': 'ABDOMEN',
    'ruột': 'ABDOMEN',
    'bàng quang': 'PELVIS',
    'tử cung': 'PELVIS',
    'buồng trứng': 'PELVIS',
}

MODALITY_MAP = {
    'ct': 'CT',
    'chụp ct': 'CT',
    'chụp cắt lớp': 'CT',
    'mri': 'MR',
    'chụp mri': 'MR',
    'chụp cộng hưởng': 'MR',
    'x-quang': 'CR',
    'xquang': 'CR',
    'x quang': 'CR',
    'chụp x-quang': 'CR',
    'cr': 'CR',
    'dr': 'DR',
    'siêu âm': 'US',
    'sieu am': 'US',
    'us': 'US',
    'ultrasound': 'US',
    'nhũ ảnh': 'MG',
    'mammography': 'MG',
}


# ── Extract Functions ─────────────────────────────────────

def extract_diseases(text: str) -> List[str]:
    """Extract disease names từ text."""
    text_lower = text.lower()
    found = []
    # Sort by length descending to match longer patterns first (e.g., "sỏi thận" before "sỏi")
    sorted_map = sorted(DISEASE_MAP.items(), key=lambda x: len(x[0]), reverse=True)
    for pattern, normalized in sorted_map:
        if pattern in text_lower and normalized not in found:
            found.append(normalized)
    return found


def extract_body_parts(text: str) -> List[str]:
    """Extract body parts từ text."""
    text_lower = text.lower()
    found = []
    sorted_map = sorted(BODY_PART_MAP.items(), key=lambda x: len(x[0]), reverse=True)
    for pattern, normalized in sorted_map:
        if pattern in text_lower and normalized not in found:
            found.append(normalized)
    return found


def extract_modalities(text: str) -> List[str]:
    """Extract imaging modalities từ text."""
    text_lower = text.lower()
    found = []
    
    # Sort by length descending to match longer patterns first
    sorted_map = sorted(MODALITY_MAP.items(), key=lambda x: len(x[0]), reverse=True)
    
    for pattern, normalized in sorted_map:
        # Use word boundary for short patterns like 'ct', 'us'
        if len(pattern) <= 3:
            if re.search(r'\b' + re.escape(pattern) + r'\b', text_lower):
                if normalized not in found:
                    found.append(normalized)
        else:
            if pattern in text_lower and normalized not in found:
                found.append(normalized)
    
    return found


def extract_patient_names(text: str) -> List[str]:
    """
    Extract potential patient names từ text.

    Patterns:
    - "bệnh nhân Nguyễn Văn A"
    - "tìm Nguyễn Văn A"
    - "báo cáo của Long"
    - "Nguyễn Văn Tuấn nguy cơ bị gì" (tên tự do ở đầu câu)
    """
    names = []

    skip_words = {'tìm', 'bệnh', 'nhân', 'báo', 'cáo', 'thông', 'tin', 'cho', 'xem',
                  'kiếm', 'có', 'bị', 'ca', 'chụp', 'thống', 'kê', 'gần', 'đây',
                  'viêm', 'ung', 'thư', 'gãy', 'thoái', 'hóa', 'sỏi', 'xơ',
                  'phổi', 'gan', 'xương', 'khớp', 'tim', 'não', 'bụng',
                  'nguy', 'cơ', 'bệnh', 'án', 'kết', 'luận', 'findings',
                  'pacs', 'ct', 'mri', 'xquang', 'siêu', 'âm'}

    # Pattern 1: "bệnh nhân <name>" or "BN <name>"
    patterns = [
        r'bệnh\s*nhân\s+([A-Za-zÀ-ỹ][\w\s]{2,40})',
        r'\bBN\s+([A-Za-zÀ-ỹ][\w\s]{2,40})',
        r'(?:tìm|kiếm|xem)\s+(?:bệnh\s*nhân\s+)?([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]*){1,5})',
        r'(?:của|cho)\s+([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]*){1,5})',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            name = m.strip()
            words = name.split()
            if len(words) >= 2 and not any(w.lower() in skip_words for w in words):
                if name not in names:
                    names.append(name)

    # Pattern 2: Tên tự do — 2-4 từ viết hoa ở đầu câu hoặc trước từ thường
    # "Nguyễn Văn Tuấn nguy cơ bị gì" → "Nguyễn Văn Tuấn"
    # "Trần Thị Hoa bị ung thư" → "Trần Thị Hoa"
    free_pattern = r'^([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]*){1,3})(?=\s+[a-zà-ỹ]+)'
    m = re.match(free_pattern, text.strip())
    if m:
        name = m.group(1).strip()
        words = name.split()
        if len(words) >= 2 and not any(w.lower() in skip_words for w in words):
            if name not in names:
                names.append(name)

    # Pattern 3: Tên ở bất kỳ vị trí nào — 2+ từ viết hoa liên tiếp
    # "báo cáo của Nguyễn Văn Long cho tôi xem"
    cap_pattern = r'(?<!\w)([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]*){1,3})(?=\s+(?:bị|có|cho|tôi|và|hoặc|nguy|kết|báo|tìm|xem|của|\?)|\s*$)'
    for m in re.finditer(cap_pattern, text):
        name = m.group(1).strip()
        words = name.split()
        if len(words) >= 2 and not any(w.lower() in skip_words for w in words):
            if name not in names:
                names.append(name)

    return names


def extract_time(text: str) -> tuple:
    """Extract month and year từ text. Returns (month, year)."""
    month = None
    year = None
    
    # Month: "tháng 5", "thang 12"
    month_match = re.search(r'tháng\s*(\d{1,2})', text.lower())
    if month_match:
        m = int(month_match.group(1))
        if 1 <= m <= 12:
            month = m
    
    # Year: "2024", "năm 2024"
    year_match = re.search(r'(\d{4})', text)
    if year_match:
        y = int(year_match.group(1))
        if 2000 <= y <= 2030:
            year = y
    
    return month, year


def extract_limit(text: str) -> Optional[int]:
    """Extract number limit: "10 ca", "5 bệnh nhân"."""
    match = re.search(r'(\d+)\s*(?:ca|bệnh\s*nhân|kết\s*quả|báo\s*cáo)', text.lower())
    if match:
        return int(match.group(1))
    return None


# ── Main Function ─────────────────────────────────────────

def extract_entities(query: str) -> QueryEntities:
    """
    Extract all entities from a user query.
    
    Args:
        query: User's question text
        
    Returns:
        QueryEntities with all extracted information
    """
    entities = QueryEntities()
    
    entities.diseases = extract_diseases(query)
    entities.body_parts = extract_body_parts(query)
    entities.modalities = extract_modalities(query)
    entities.patient_names = extract_patient_names(query)
    entities.month, entities.year = extract_time(query)
    entities.limit = extract_limit(query)
    
    return entities
