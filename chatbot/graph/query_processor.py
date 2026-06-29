"""
graph/query_processor.py — Xử lý query tiếng Việt chuẩn hóa.

Quy tắc:
1. Normalize text (lowercase, diacritics)
2. Extract intent (tìm, thống kê, so sánh...)
3. Extract entities (bệnh, bộ phận, modality, tên BN, thời gian)
4. Route to appropriate handler
"""

import re
import os
import json
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass, field

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None

log = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_NLP_MODEL = os.getenv("GEMINI_NLP_MODEL", "gemini-2.5-flash")
USE_LLM_NLP = os.getenv("USE_LLM_NLP", "true").lower() == "true" and GEMINI_API_KEY and genai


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
    (r'(?:thống\s*kê|bao\s*nh[iư][eê]?u|số\s*lượng|tổng\s*số|đếm|count|có\s*bao\s*nhieu|tỷ\s*lệ|phần\s*trăm|biểu\s*đồ|chart|stat|ratio|percent)', 'statistics'),

    # unread: chưa đọc, chưa xem, pending, chờ xử lý
    (r'(?:chưa\s*(?:đọc|xem|có\s*(?:báo\s*cáo|kết\s*luận|kết\s*quả)|được\s*đọc|xử\s*lý|duyệt)|pending|unread|chờ\s*(?:xử\s*lý|duyệt|đọc)|new\s*report)', 'unread'),

    # compare: so sánh, đối chiếu, khác biệt, trước/sau
    (r'(?:so\s*sánh|compare|đối\s*chiếu|khác\s*nhau|khác\s*biệt|trước\s*(?:và|&)\s*sau|before\s*(?:and|&)\s*after|đổi\s*chiếu|phân\s*biệt|như\s*thế\s*nào|thay\s*đổi\s*như\s*thế)', 'compare'),

    # timeline: lịch sử, tiến trình, theo thời gian, quá trình
    (r'(?:timeline|lịch\s*sử|tiến\s*trình|theo\s*thời\s*gian|lần\s*khám|quá\s*trình|diễn\s*biến|tiến\s*triển|qua\s*các\s*lần|lịch\s*sử\s*khám|theo\s*chu\s*kỳ|follow\s*up|điều\s*trị\s*theo)', 'timeline'),

    # similar: tương tự, giống, na ná, cùng loại
    (r'(?:tương\s*tự|similar|giống\s*như|na\s*ná|cùng\s*loại|cùng\s*kiểu|gần\s*giống|tương\s*đồng|có\s*ca\s*nào\s*giống|find\s*similar)', 'similar'),

    # recent: gần đây, mới nhất, ca mới
    (r'(?:gần\s*đây|mới\s*nhất|gần\s*nhất|recent|gần\s*đây\s*nhất|ca\s*mới|báo\s*cáo\s*mới|kết\s*quả\s*mới|latest|last\s*(?:week|month|day)|hôm\s*nay|tuần\s*này|tháng\s*này|vừa\s*rồi)', 'recent'),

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
    ('đầu', 'HEAD'),
    ('brain', 'HEAD'),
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
    ('cổ', 'NECK'),
    ('neck', 'NECK'),
    ('tim', 'CHEST'),
    ('heart', 'CHEST'),
    ('đại tràng', 'ABDOMEN'),
    ('dạ dày', 'ABDOMEN'),
    ('bàng quang', 'PELVIS'),
    ('tử cung', 'PELVIS'),
]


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

def process_query(query: str, history: str = "") -> ProcessedQuery:
    """
    Pipeline xử lý NLP chính:
    1. Thử dùng LLM (Gemini)
    2. Nếu LLM lỗi/tắt -> dùng Regex (Rule-based)
    """
    if USE_LLM_NLP:
        pq = _process_query_llm(query, history)
        if pq: return pq
        
    log.info("NLP: Using Regex fallback")
    return _process_query_regex(query)


def _process_query_regex(query: str) -> ProcessedQuery:
    """
    Xử lý bằng Regex truyền thống.
    """
    pq = ProcessedQuery(original=query, normalized=query.lower().strip())
    text = pq.normalized
    
    # 1. Extract intent
    pq.intent = _extract_intent(text)
    
    # 2. Extract diseases (longest match first)
    pq.diseases = _extract_from_dict(text, DISEASE_DICT)
    
    # 3. Extract body parts
    pq.body_parts = _extract_from_dict(text, BODY_PART_DICT)
    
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


def _process_query_llm(query: str, history: str = "") -> Optional[ProcessedQuery]:
    """
    Dùng Gemini LLM để phân loại Intent và bóc tách Entity.
    Trả về None nếu thất bại.
    """
    if not USE_LLM_NLP:
        return None

    history_prompt = f"\nLịch sử trò chuyện gần đây (dùng để tham chiếu bệnh nhân/bệnh lý/thời gian nếu câu hỏi hiện tại bị thiếu):\n{history}\n" if history else ""

    prompt = f"""Bạn là hệ thống NLP cho phần mềm y tế PACS. Phân tích câu hỏi của bác sĩ và trả về JSON.
{history_prompt}
Câu hỏi hiện tại: "{query}"

Trả về JSON (KHÔNG markdown, KHÔNG giải thích):
{{
  "intent": "<một trong: search, statistics, compare, timeline, unread, similar, recent, explain>",
  "patient_names": ["<tên bệnh nhân nếu có>"],
  "diseases": ["<tên bệnh chuẩn hóa tiếng Việt nếu có>"],
  "body_parts": ["<CHEST|HEAD|ABDOMEN|SPINE|EXTREMITY|NECK|PELVIS nếu có>"],
  "modalities": ["<CT|MR|CR|DR|US|MG nếu có>"],
  "month": null,
  "year": null,
  "limit": null,
  "is_abnormal": false
}}

Quy tắc:
- intent "statistics": khi hỏi đếm, thống kê, bao nhiêu, tỷ lệ
- intent "unread": khi hỏi ca chưa đọc, chưa có báo cáo, pending
- intent "compare": khi so sánh 2+ bệnh nhân
- intent "timeline": khi hỏi lịch sử khám, diễn biến, tiến trình
- intent "similar": khi tìm ca tương tự, giống
- intent "recent": khi hỏi ca gần đây, mới nhất
- intent "explain": khi hỏi giải thích kết luận, ý nghĩa
- intent "search": mặc định cho các câu hỏi tìm kiếm khác
- diseases: chuẩn hóa về tên tiếng Việt (vd: "K phổi" -> "Ung thư phổi", "pneumonia" -> "Viêm phổi")
- patient_names: trích xuất tên người Việt (họ + tên)
- month/year: trích xuất nếu có nhắc đến thời gian"""

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_NLP_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=512,
                temperature=0.0,
                response_mime_type="application/json",
            )
        )
        raw = response.text.strip()
        # Xử lý nếu LLM trả về trong markdown block
        if '```' in raw:
            match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw)
            if match:
                raw = match.group(1)
            else:
                raw = re.sub(r'```(?:json)?\s*', '', raw).strip()
        
        # Lọc bỏ text thừa trước/sau JSON object
        json_match = re.search(r'\{[\s\S]*\}', raw)
        if json_match:
            raw = json_match.group(0)
        
        # Fix trailing comma trước } hoặc ]
        raw = re.sub(r',\s*([}\]])', r'\1', raw)
        
        data = json.loads(raw)

        pq = ProcessedQuery(original=query, normalized=query.lower().strip())
        pq.intent = data.get('intent', 'search')
        pq.patient_names = data.get('patient_names', [])
        pq.diseases = data.get('diseases', [])
        pq.body_parts = data.get('body_parts', [])
        pq.modalities = data.get('modalities', [])
        pq.month = data.get('month')
        pq.year = data.get('year')
        pq.limit = data.get('limit')
        pq.is_abnormal = data.get('is_abnormal', False)
        pq.raw_keywords = _extract_keywords(pq.normalized)

        log.info(f"NLP: Gemini ({GEMINI_NLP_MODEL}) | Intent: {pq.intent}")
        return pq

    except Exception as e:
        log.warning(f"NLP: Gemini failed ({e}), falling back to Regex")
        return None


def process_query(query: str) -> ProcessedQuery:
    """
    Xử lý query tiếng Việt: thử LLM trước, fallback về Regex.
    """
    # Thử LLM trước
    result = _process_query_llm(query)
    if result is not None:
        return result

    # Fallback về Regex
    log.info("NLP: Using Regex fallback")
    return _process_query_regex(query)


# ── Internal Functions ───────────────────────────────────

def _extract_intent(text: str) -> str:
    """Determine query intent."""
    for pattern, intent in INTENT_RULES:
        if re.search(pattern, text):
            return intent
    return 'search'


def _extract_from_dict(text: str, dictionary: list) -> List[str]:
    """Extract entities from dictionary, longest match first."""
    found = []
    # Sort by length descending
    sorted_dict = sorted(dictionary, key=lambda x: len(x[0]), reverse=True)
    
    for pattern, normalized in sorted_dict:
        if pattern in text and normalized not in found:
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
