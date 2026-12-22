"""
graph/query_processor.py — Xử lý query tiếng Việt chuẩn hóa.

Quy tắc:
1. Normalize text (lowercase, diacritics)
2. Extract intent (tìm, thống kê, so sánh...)
3. Extract entities (bệnh, bộ phận, modality, tên BN, thời gian)
4. Route to appropriate handler
"""

import re
import unicodedata
from typing import Dict, List, Optional
from dataclasses import dataclass, field


def _strip_accents(s: str) -> str:
    if not s:
        return ""
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


@dataclass
class ProcessedQuery:
    """Kết quả xử lý query."""
    original: str
    normalized: str
    intent: str = 'search'           # search, statistics, compare, timeline, unread
    patient_names: List[str] = field(default_factory=list)
    diseases: List[str] = field(default_factory=list)
    body_parts: List[str] = field(default_factory=list)
    modalities: List[str] = field(default_factory=list)
    month: Optional[int] = None
    year: Optional[int] = None
    limit: Optional[int] = None
    is_abnormal: bool = False
    raw_keywords: List[str] = field(default_factory=list)


# ── Intent Patterns ─────────────────────────────────────

INTENT_RULES = [
    # (pattern, intent) — thứ tự quan trọng, match trước ưu tiên

    # statistics: thống kê, đếm, tỷ lệ, phần trăm, biểu đồ
    (r'(?:thống\s*kê|thong\s*ke|bao\s*nh[iư][eê]?u|số\s*lượng|so\s*luong|tổng\s*số|tong\s*so|đếm|count|có\s*bao\s*nhieu|tỷ\s*lệ|phần\s*trăm|biểu\s*đồ|chart|stat|ratio|percent)', 'statistics'),

    # unread: chưa đọc, chưa xem, pending, chờ xử lý
    (r'(?:chưa\s*(?:đọc|xem|có\s*(?:báo\s*cáo|kết\s*luận|kết\s*quả)|được\s*đọc|xử\s*lý|duyệt)|chua\s*(?:doc|xem|co\s*bao\s*cao)|pending|unread|chờ\s*(?:xử\s*lý|duyệt|đọc)|new\s*report)', 'unread'),

    # compare: so sánh, đối chiếu, khác biệt, trước/sau
    (r'(?:so\s*sánh|compare|đối\s*chiếu|khác\s*nhau|khác\s*biệt|trước\s*(?:và|&)\s*sau|before\s*(?:and|&)\s*after|đổi\s*chiếu|phân\s*biệt|như\s*thế\s*nào|thay\s*đổi\s*như\s*thế)', 'compare'),

    # timeline: lịch sử, tiến trình, theo thời gian, quá trình
    (r'(?:timeline|lịch\s*sử|tiến\s*trình|theo\s*thời\s*gian|lần\s*khám|quá\s*trình|diễn\s*biến|tiến\s*triển|qua\s*các\s*lần|lịch\s*sử\s*khám|theo\s*chu\s*kỳ|follow\s*up|điều\s*trị\s*theo)', 'timeline'),

    # similar: tương tự, giống, na ná, cùng loại
    (r'(?:tương\s*tự|similar|giống\s*như|na\s*ná|cùng\s*loại|cùng\s*kiểu|gần\s*giống|tương\s*đồng|có\s*ca\s*nào\s*giống|find\s*similar)', 'similar'),

    # recent: gần đây, mới nhất, ca mới
    (r'(?:gần\s*đây|gan\s*day|mới\s*nhất|moi\s*nhat|gần\s*nhất|gan\s*nhat|recent|gần\s*đây\s*nhất|ca\s*mới|ca\s*moi|báo\s*cáo\s*mới|kết\s*quả\s*mới|latest|last\s*(?:week|month|day)|hôm\s*nay|hom\s*nay|tuần\s*này|tháng\s*này|vừa\s*rồi)', 'recent'),

    # explain: giải thích, ý nghĩa, đọc kết quả
    (r'(?:giải\s*thích|cho\s*tôi\s*biết|có\s*nghĩa\s*là|kết\s*luận.*có\s*ý\s*nghĩa|đọc\s*kết\s*quả|có\s*ý\s*nghĩa\s*gì|nghĩa\s*là\s*gì|what\s*does.*mean|điều\s*này\s*có\s*nghĩa|khám\s*thấy\s*là\s*gì|là\s*gì|có\s*nghiêm\s*trọng|có\s*nguy\s*hiểm|có\s*đáng\s*lo)', 'explain'),

    # search: bất thường, abnormal, tìm kiếm, có ca nào, bị gì
    (r'(?:bất\s*thường|abnormal|dị\s*tật|không\s*bình\s*thường|tìm\s*(?:kiếm|ca)|có\s*ca\s*nào|liệt\s*kê|danh\s*sách|cho\s*tôi\s*xem|hiển\s*thị|search|find|query|list|show\s*me|tất\s*cả|all\s*(?:patient|study|report)|bệnh\s*nhân\s*nào|ca\s*nào|bị\s*gì|mắc\s*gì|bệnh\s*gì)', 'search'),
]


# ── Disease Dictionary (longest match first) ────────────

DISEASE_DICT = [
    # (pattern, normalized_name)
    ('ung thư', 'Ung thư'),
    ('u ác', 'Ung thư'),
    ('carcinoma', 'Ung thư'),
    ('adenocarcinoma', 'Ung thư'),
    ('u phổi', 'U phổi'),
    ('khối u phổi', 'U phổi'),
    ('viêm phổi', 'Viêm phổi'),
    ('thâm nhiễm phổi', 'Viêm phổi'),
    ('pneumonia', 'Viêm phổi'),
    ('lao phổi', 'Lao phổi'),
    ('tuberculosis', 'Lao phổi'),
    ('gãy xương', 'Gãy xương'),
    ('fracture', 'Gãy xương'),
    ('thoái hóa', 'Thoái hóa'),
    ('degeneration', 'Thoái hóa'),
    ('thoát vị', 'Thoát vị'),
    ('hernia', 'Thoát vị'),
    ('viêm gan', 'Viêm gan'),
    ('hepatitis', 'Viêm gan'),
    ('xơ gan', 'Xơ gan'),
    ('cirrhosis', 'Xơ gan'),
    ('sỏi thận', 'Sỏi thận'),
    ('sỏi mật', 'Sỏi mật'),
    ('sỏi', 'Sỏi'),
    ('calculus', 'Sỏi'),
    ('thiếu máu', 'Thiếu máu'),
    ('anemia', 'Thiếu máu'),
    ('tiểu đường', 'Tiểu đường'),
    ('diabetes', 'Tiểu đường'),
    ('tăng huyết áp', 'Tăng huyết áp'),
    ('hypertension', 'Tăng huyết áp'),
    ('đột quỵ', 'Đột quỵ'),
    ('stroke', 'Đột quỵ'),
    ('nhồi máu cơ tim', 'Nhồi máu cơ tim'),
    ('suy tim', 'Suy tim'),
    ('heart failure', 'Suy tim'),
    ('viêm đại tràng', 'Viêm đại tràng'),
    ('colitis', 'Viêm đại tràng'),
    ('polyp', 'Polyp'),
    ('viêm khớp', 'Viêm khớp'),
    ('arthritis', 'Viêm khớp'),
    ('loãng xương', 'Loãng xương'),
    ('osteoporosis', 'Loãng xương'),
    ('bướu cổ', 'Bướu cổ'),
    ('thyroid', 'Bướu cổ'),
]


# ── Body Part Dictionary ────────────────────────────────

BODY_PART_DICT = [
    ('ngực', 'CHEST'),
    ('chest', 'CHEST'),
    ('phổi', 'CHEST'),
    ('não', 'HEAD'),
    ('sọ não', 'HEAD'),
    ('vùng đầu', 'HEAD'),
    ('chụp đầu', 'HEAD'),
    ('đầu', 'HEAD'),
    ('brain', 'HEAD'),
    ('nhu mô gan', 'ABDOMEN'),
    ('u gan', 'ABDOMEN'),
    ('gan', 'ABDOMEN'),
    ('bụng', 'ABDOMEN'),
    ('abdomen', 'ABDOMEN'),
    ('thận', 'ABDOMEN'),
    ('cột sống', 'SPINE'),
    ('spine', 'SPINE'),
    ('lưng', 'SPINE'),
    ('xương', 'EXTREMITY'),
    ('tay', 'EXTREMITY'),
    ('chân', 'EXTREMITY'),
    ('đầu gối', 'EXTREMITY'),
    ('vai', 'EXTREMITY'),
    ('vùng cổ', 'NECK'),
    ('chụp cổ', 'NECK'),
    ('cổ', 'NECK'),
    ('neck', 'NECK'),
    ('bệnh tim', 'CHEST'),
    ('chụp tim', 'CHEST'),
    ('tim', 'CHEST'),
    ('heart', 'CHEST'),
    ('đại tràng', 'ABDOMEN'),
    ('dạ dày', 'ABDOMEN'),
    ('bàng quang', 'PELVIS'),
    ('tử cung', 'PELVIS'),
]

# Single-word unaccented Vietnamese homographs that collide with common words
# (dau: đau/đâu/đầu, co: có/cơ/cổ, tim: tìm/tim, gan: gần/gan, tay/chan)
_AMBIGUOUS_UNACCENTED_BODY_PARTS = {'dau', 'co', 'tim', 'gan', 'tay', 'chan'}


# ── Modality Dictionary ─────────────────────────────────

MODALITY_DICT = [
    ('chụp cắt lớp', 'CT'),
    ('chụp ct', 'CT'),
    ('ct', 'CT'),
    ('chụp cộng hưởng', 'MR'),
    ('chụp mri', 'MR'),
    ('mri', 'MR'),
    ('chụp x-quang', 'CR'),
    ('x-quang', 'CR'),
    ('xquang', 'CR'),
    ('x quang', 'CR'),
    ('cr', 'CR'),
    ('dr', 'DR'),
    ('siêu âm', 'US'),
    ('sieu am', 'US'),
    ('us', 'US'),
    ('ultrasound', 'US'),
    ('nhũ ảnh', 'MG'),
    ('mammography', 'MG'),
]


# ── Stop Words (không phải entity) ──────────────────────

STOP_WORDS = {
    'tìm', 'kiếm', 'xem', 'cho', 'tôi', 'bạn', 'của', 'và', 'hoặc',
    'có', 'bị', 'là', 'gì', 'như', 'thế', 'nào', 'không', 'đã',
    'đang', 'sẽ', 'thì', 'mà', 'với', 'từ', 'trong', 'ngoài',
    'bệnh', 'nhân', 'báo', 'cáo', 'thông', 'tin', 'kết', 'luận',
    'findings', 'ca', 'chụp', 'thống', 'kê', 'gần', 'đây', 'mới',
    'nhất', 'nào', 'bao', 'nhiêu', 'số', 'lượng', 'tổng',
    'pacs', 'hệ', 'thống', 'database', 'dữ', 'liệu',
}


# ── Main Processing Function ────────────────────────────

def process_query(query: str) -> ProcessedQuery:
    """
    Xử lý query tiếng Việt thành structured data.
    
    Args:
        query: Câu hỏi của người dùng
        
    Returns:
        ProcessedQuery với intent, entities, filters
    """
    pq = ProcessedQuery(original=query, normalized=query.lower().strip())
    text = pq.normalized
    
    # 1. Extract intent
    pq.intent = _extract_intent(text)
    
    # 2. Extract diseases (longest match first)
    pq.diseases = _extract_from_dict(text, DISEASE_DICT)
    
    # 3. Extract body parts
    pq.body_parts = _extract_from_dict(
        text, BODY_PART_DICT, ambiguous_unaccented=_AMBIGUOUS_UNACCENTED_BODY_PARTS
    )
    
    # 4. Extract modalities
    pq.modalities = _extract_modality(text)
    
    # 5. Extract patient names
    pq.patient_names = _extract_patient_names(query)  # Use original case
    
    # 6. Extract time references
    pq.month, pq.year = _extract_time(text)
    
    # 7. Extract limit
    pq.limit = _extract_limit(text)
    
    # 8. Check for abnormal
    pq.is_abnormal = any(w in text for w in ['bất thường', 'abnormal', 'dị tật'])
    
    # 9. Extract raw keywords (for BM25 fallback)
    pq.raw_keywords = _extract_keywords(text)
    
    return pq


# ── Internal Functions ───────────────────────────────────

def _extract_intent(text: str) -> str:
    """Determine query intent."""
    for pattern, intent in INTENT_RULES:
        if re.search(pattern, text):
            return intent
    return 'search'


def _extract_from_dict(
    text: str,
    dictionary: list,
    ambiguous_unaccented: Optional[set] = None,
) -> List[str]:
    """Extract entities from dictionary, longest match first (supports unaccented Vietnamese queries)."""
    found = []
    text_no_acc = _strip_accents(text)
    is_unaccented = (text == text_no_acc)
    sorted_dict = sorted(dictionary, key=lambda x: len(x[0]), reverse=True)

    for pattern, normalized in sorted_dict:
        if normalized in found:
            continue
        if pattern in text:
            # Guard short ASCII words like 'tim'/'gan' from matching 'tìm'/'gần' only when unaccented
            if is_unaccented and ambiguous_unaccented and pattern in ambiguous_unaccented:
                continue
            found.append(normalized)
        elif is_unaccented:
            pat_no_acc = _strip_accents(pattern)
            if ambiguous_unaccented and pat_no_acc in ambiguous_unaccented:
                continue
            if len(pat_no_acc) > 4 and pat_no_acc in text_no_acc:
                found.append(normalized)
            elif len(pat_no_acc) <= 4 and re.search(r'\b' + re.escape(pat_no_acc) + r'\b', text_no_acc):
                found.append(normalized)

    return found


def _extract_modality(text: str) -> List[str]:
    """Extract imaging modalities."""
    found = []
    sorted_dict = sorted(MODALITY_DICT, key=lambda x: len(x[0]), reverse=True)
    
    for pattern, normalized in sorted_dict:
        if len(pattern) <= 3:
            # Short patterns need word boundary
            if re.search(r'\b' + re.escape(pattern) + r'\b', text):
                if normalized not in found:
                    found.append(normalized)
        else:
            if pattern in text and normalized not in found:
                found.append(normalized)
    
    return found


def _extract_patient_names(text: str) -> List[str]:
    """Extract Vietnamese patient names."""
    names = []
    
    # Pattern 1: "bệnh nhân <name>" or "BN <name>"
    patterns = [
        r'bệnh\s*nhân\s+([A-Za-zÀ-ỹ][\w\s]{2,40})',
        r'\bBN\s+([A-Za-zÀ-ỹ][\w\s]{2,40})',
        r'(?:tìm|kiếm|xem)\s+(?:bệnh\s*nhân\s+)?([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]*){1,5})',
        r'(?:của|cho)\s+([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]*){1,5})',
    ]
    
    skip_words = STOP_WORDS | {
        'viêm', 'ung', 'thư', 'gãy', 'thoái', 'hóa', 'sỏi', 'xơ',
        'phổi', 'gan', 'xương', 'khớp', 'tim', 'não', 'bụng',
        'nguy', 'cơ', 'án', 'findings',
    }
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            name = m.strip()
            words = name.split()
            if len(words) >= 2 and not any(w.lower() in skip_words for w in words):
                if name not in names:
                    names.append(name)
    
    # Pattern 2: Free-standing Vietnamese names (2-4 capitalized words)
    free_pattern = r'^([A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]*){1,3})(?=\s+[a-zà-ỹ]+)'
    m = re.match(free_pattern, text.strip())
    if m:
        name = m.group(1).strip()
        words = name.split()
        if len(words) >= 2 and not any(w.lower() in skip_words for w in words):
            if name not in names:
                names.append(name)
    
    return names


def _extract_time(text: str) -> tuple:
    """Extract month and year."""
    month = None
    year = None
    
    month_match = re.search(r'tháng\s*(\d{1,2})', text)
    if month_match:
        m = int(month_match.group(1))
        if 1 <= m <= 12:
            month = m
    
    year_match = re.search(r'(\d{4})', text)
    if year_match:
        y = int(year_match.group(1))
        if 2000 <= y <= 2030:
            year = y
    
    return month, year


def _extract_limit(text: str) -> Optional[int]:
    """Extract number limit."""
    match = re.search(r'(\d+)\s*(?:ca|bệnh\s*nhân|kết\s*quả|báo\s*cáo)', text)
    if match:
        return int(match.group(1))
    return None


def _extract_keywords(text: str) -> List[str]:
    """Extract meaningful keywords for BM25 search."""
    words = re.findall(r'[A-Za-zÀ-ỹ]{3,}', text)
    keywords = [w for w in words if w.lower() not in STOP_WORDS]
    return keywords[:10]


# ── Convenience Functions ────────────────────────────────

def has_entities(pq: ProcessedQuery) -> bool:
    """Check if query has any entities."""
    return bool(pq.diseases or pq.patient_names or pq.body_parts)


def get_search_query(pq: ProcessedQuery) -> str:
    """Get optimized search query for BM25/vector search."""
    parts = []
    if pq.patient_names:
        parts.extend(pq.patient_names)
    if pq.diseases:
        parts.extend(pq.diseases)
    if pq.body_parts:
        parts.extend(pq.body_parts)
    if pq.modalities:
        parts.extend(pq.modalities)
    
    return ' '.join(parts) if parts else pq.original
