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
import random
from typing import Dict, List, Optional
from dataclasses import dataclass, field

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None

log = logging.getLogger(__name__)

GEMINI_API_KEYS = [k.strip() for k in os.getenv("GEMINI_API_KEY", "").split(",") if k.strip()]
GEMINI_NLP_MODEL = os.getenv("GEMINI_NLP_MODEL", "gemini-2.5-flash")
USE_LLM_NLP = os.getenv("USE_LLM_NLP", "true").lower() == "true" and len(GEMINI_API_KEYS) > 0 and genai

def get_random_gemini_key():
    return random.choice(GEMINI_API_KEYS) if GEMINI_API_KEYS else ""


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
    (r'(?:thống\s*kê|thong\s*ke|bao\s*nh[iư][eê]?u|so\s*luong|số\s*lượng|tổng\s*số|tong\s*so|đếm|dem|count|có\s*bao\s*nhieu|co\s*bao\s*nhiu|may\s*ca|mấy\s*ca|tỷ\s*lệ|ty\s*le|phần\s*trăm|phan\s*tram|biểu\s*đồ|bieu\s*do|chart|stat|ratio|percent)', 'statistics'),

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

    # clinical: hỏi kiến thức lâm sàng chung (không tra PACS)
    (r'(?:bác\s*sĩ|bac\s*si).{0,80}(?:chỉ\s*định|chi\s*dinh|khuyên|khuyen|nên\s*làm|nen\s*lam|thường\s*làm|thuong\s*lam)|'
     r'(?:chỉ\s*định|chi\s*dinh).{0,50}(?:xét\s*nghiệm|xet\s*nghiem)|'
     r'(?:xét\s*nghiệm|xet\s*nghiem).{0,40}(?:gì|gi|nào|nao)|'
     r'(?:triệu\s*chứng|trieu\s*chung).{0,80}(?:chẩn\s*đoán|chan\s*doan)|'
     r'(?:cần\s*làm|cần\s*lam|nên\s*làm|nen\s*lam).{0,40}(?:gì|gi)', 'clinical'),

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
    ('bệnh lao', 'Lao phổi'),
    ('lao phổi', 'Lao phổi'),
    ('tuberculosis', 'Lao phổi'),
    ('lao', 'Lao phổi'),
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
    ('phoi', 'CHEST'),
    ('nguc', 'CHEST'),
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

FOLLOW_UP_PATTERN = re.compile(
    r'(?:liên\s*quan|lien\s*quan|như\s*(?:vậy|thế)|nhu\s*(?:vay|the)|'
    r'thế\s*(?:thì|còn)|the\s*(?:thi|con)|còn\s*(?:gì|thì|nữa)|con\s*(?:gi|thi|nua)|'
    r'những\s*(?:ca|bệnh\s*nhân|người)\s*(?:đó|ấy|này)|'
    r'nhung\s*(?:ca|benh\s*nhan|nguoi)\s*(?:do|ay|nay)|'
    r'trong\s*(?:số|danh\s*sách)\s*đó|vậy\s*thì|vay\s*thi|còn\s*không|con\s*khong|tiếp\s*theo)',
    re.IGNORECASE,
)


def _extract_entities_from_text(text: str) -> tuple:
    """Trích entity từ text (có hoặc không dấu)."""
    from graph.queries import _remove_diacritics
    lower = text.lower()
    folded = _remove_diacritics(lower)

    diseases = list(_extract_from_dict(lower, DISEASE_DICT))
    for pattern, normalized in sorted(DISEASE_DICT, key=lambda x: len(x[0]), reverse=True):
        if _remove_diacritics(pattern) in folded and normalized not in diseases:
            diseases.append(normalized)

    body_parts = list(_extract_from_dict(lower, BODY_PART_DICT))
    for pattern, normalized in sorted(BODY_PART_DICT, key=lambda x: len(x[0]), reverse=True):
        if _remove_diacritics(pattern) in folded and normalized not in body_parts:
            body_parts.append(normalized)

    patients = _extract_patient_names(text)
    return diseases, body_parts, patients


_PATIENT_NAME_REJECT = {
    'ngày', 'ngay', 'tháng', 'thang', 'năm', 'nhé', 'nhe', 'ạ', 'a',
    'giúp', 'giup', 'thấy', 'thay', 'nghĩ', 'nghi', 'đến', 'den', 'từng', 'tung',
    'trường', 'truong', 'hợp', 'hop', 'kỹ', 'ky', 'hơn', 'hon', 'nhiều', 'nhieu',
    'tổn', 'ton', 'thương', 'thuong',     'theo', 'dõi', 'doi', 'trong', 'các', 'cac',
    'ca', 'bệnh', 'benh', 'nhân', 'nhan', 'mình', 'minh', 'bạn', 'ban', 'cậu', 'cau',
    'hệ', 'he', 'thống', 'thong', 'thì', 'thi', 'là', 'la', 'có', 'co', 'và', 'va',
    'hay', 'hoặc', 'hoac', 'với', 'voi', 'này', 'nay', 'ấy', 'ay',
    'lien', 'liên', 'quan', 'liên quan',
    'chieu', 'chiều', 'tren', 'trên', 'sang', 'sáng', 'toi', 'tối', 'trua', 'trưa',
    'dem', 'đêm', 'tuan', 'tuần', 'ngay', 'ngày', 'nhe', 'nhẹ', 'keo', 'kéo', 'dai', 'dài',
    'khan', 'ho', 'sot', 'sốt', 've', 'về',
}

_FALSE_NAME_PHRASES = {
    'chieu tren', 'chiều trên', 've chieu', 'về chiều', 've day', 'về đây',
    've do', 'về đó', 'trong ngay', 'trong ngày',
}


def _clean_patient_name(name: str) -> str:
    words = name.split()
    while words and words[-1].lower() in _PATIENT_NAME_REJECT:
        words.pop()
    while words and words[0].lower() in _PATIENT_NAME_REJECT:
        words.pop(0)
    return ' '.join(words)


_VN_NAME_PARTICLES = {
    'thi', 'van', 'duc', 'minh', 'ngoc', 'quoc', 'thanh', 'huynh', 'nguyen',
    'tran', 'le', 'pham', 'hoang', 'bui', 'dang', 'vo', 'ly', 'do', 'ngo',
}


def _is_plausible_patient_name(name: str) -> bool:
    from graph.queries import _remove_diacritics
    name = _clean_patient_name(name)
    if _remove_diacritics(name.lower()) in _FALSE_NAME_PHRASES:
        return False
    words = name.split()
    if not (2 <= len(words) <= 4):
        return False
    if any(
        w.lower() in _PATIENT_NAME_REJECT and w.lower() not in _VN_NAME_PARTICLES
        for w in words
    ):
        return False
    if not all(re.match(r'^[A-Za-zÀ-ỹ]+$', w) for w in words):
        return False
    return True


def _user_only_history(history: str) -> str:
    parts = []
    for line in history.split('\n'):
        line = line.strip()
        if line.upper().startswith('USER:'):
            parts.append(line[5:].strip())
    return ' '.join(parts) if parts else history


def _inherit_entities_from_history(pq: ProcessedQuery, history: str) -> None:
    """Câu follow-up thiếu entity → kế thừa bệnh/bộ phận từ USER history (không kế thừa tên BN)."""
    if not history or pq.patient_names:
        return

    is_follow_up = bool(FOLLOW_UP_PATTERN.search(pq.normalized))
    is_short = len(pq.normalized.split()) <= 8 and not pq.diseases
    if not is_follow_up and not is_short:
        return

    user_text = _user_only_history(history)
    hist_diseases, hist_body, _ = _extract_entities_from_text(user_text)

    for d in hist_diseases:
        if d not in pq.diseases:
            pq.diseases.append(d)
    for b in hist_body:
        if b not in pq.body_parts:
            pq.body_parts.append(b)

    if pq.diseases or pq.body_parts:
        log.info(f"[NLP] Inherited from history: D={pq.diseases}, B={pq.body_parts}")


def process_query(query: str, history: str = "") -> ProcessedQuery:
    """
    Pipeline xử lý NLP chính:
    1. Thử dùng LLM (Gemini)
    2. Nếu LLM lỗi/tắt -> dùng Regex (Rule-based)
    """
    if USE_LLM_NLP:
        pq = _process_query_llm(query, history)
        if pq:
            if history and not (pq.diseases or pq.patient_names):
                _inherit_entities_from_history(pq, history)
            return pq

    log.info("NLP: Using Regex fallback")
    return _process_query_regex(query, history)


def _process_query_regex(query: str, history: str = "") -> ProcessedQuery:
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

    # 10. Follow-up: kế thừa entity từ history
    _inherit_entities_from_history(pq, history)

    pq.patient_names = [n for n in pq.patient_names if _is_plausible_patient_name(n)]
    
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

    last_error = None
    for attempt in range(min(3, len(GEMINI_API_KEYS) if GEMINI_API_KEYS else 3)):
        try:
            client = genai.Client(api_key=get_random_gemini_key())
            response = client.models.generate_content(
                model=GEMINI_NLP_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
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

            log.info(f"NLP: Gemini ({GEMINI_NLP_MODEL}) | Intent: {pq.intent} | Attempt: {attempt+1}")
            for p in _extract_patient_names(query):
                if p not in pq.patient_names:
                    pq.patient_names.append(p)
            if history and not (pq.diseases or pq.patient_names):
                _inherit_entities_from_history(pq, history)
            pq.patient_names = [n for n in pq.patient_names if _is_plausible_patient_name(n)]
            return pq

        except Exception as e:
            last_error = e
            log.warning(f"NLP: Gemini attempt {attempt+1} failed ({e})")
            continue
            
    log.warning(f"NLP: Gemini failed after retries ({last_error}), falling back to Regex")
    return None





# ── Internal Functions ───────────────────────────────────

def _extract_intent(text: str) -> str:
    """Determine query intent (hỗ trợ cả không dấu)."""
    from graph.queries import _remove_diacritics
    folded = _remove_diacritics(text)
    for pattern, intent in INTENT_RULES:
        if re.search(pattern, text):
            return intent
        fp = _remove_diacritics(pattern)
        if fp != pattern and re.search(fp, folded):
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
    """Extract Vietnamese patient names (hỗ trợ 1 hoặc nhiều BN trong câu)."""
    names = []
    name_cap = r'[A-Za-zÀ-ỹ]+(?:\s+[A-Za-zÀ-ỹ]+){1,4}'
    name_title = r'[A-ZÀ-Ỹ][a-zà-ỹ]+(?:\s+[A-ZÀ-Ỹ][a-zà-ỹ]+){1,3}'

    def _add(name: str) -> None:
        cleaned = _clean_patient_name(name.strip())
        if _is_plausible_patient_name(cleaned) and cleaned not in names:
            names.append(cleaned)

    # "X bi benh gi" — Title Case hoặc không dấu / chữ thường
    for m in re.finditer(
        rf'^(.+?)\s+(?:bị|bi|mắc|mac)\s+(?:bệnh|benh)?\s*(?:gì|gi)\s*\??$',
        text.strip(), re.IGNORECASE,
    ):
        _add(m.group(1))

    # "Ha Bich Uyen Nha bi benh gi" — Title Case (backup)
    for m in re.finditer(
        rf'^({name_title})\s+(?:bị|bi|mắc|mac)\s+(?:bệnh|benh)?\s*(?:gì|gi)\??',
        text.strip(), re.IGNORECASE,
    ):
        _add(m.group(1))

    # So sánh 2 BN: "so sanh Nguyen Van Tuan va Trinh Van Khoa"
    for m in re.finditer(
        rf'(?:so\s*sánh|so\s*sanh)\s+({name_title})\s+(?:và|va|and)\s+({name_title})',
        text, re.IGNORECASE,
    ):
        _add(m.group(1))
        _add(m.group(2))

    # Hai tên nối bằng và/va: "Nguyen Van Tuan va Ly Thi Phuong"
    for m in re.finditer(
        rf'({name_title})\s+(?:và|va)\s+({name_title})',
        text,
    ):
        _add(m.group(1))
        _add(m.group(2))

    patterns = [
        r'bệnh\s*nhân\s+([A-Za-zÀ-ỹ][\w\s]{2,40})',
        r'\bbn\s+([A-Za-zÀ-ỹ][\w\s]{2,40})',
        r'(?:tìm|kiếm|xem|tim|kiem)\s+(?:bệnh\s*nhân\s+|benh\s*nhan\s+)?(' + name_cap + r')',
        r'(?:báo\s*cáo|bao\s*cao|kết\s*luận|ket\s*luan|hồ\s*sơ|ho\s*so)\s*(?:của|cua|cho)\s+(' + name_cap + r')',
        r'(?:của|cua|cho|về|ve)\s+(' + name_cap + r')',
        r'(?:của|về|cua|ve)\s+([A-ZÀ-Ỹa-zà-ỹ\s]{6,40}?)(?=\s+là|\s+có|\s+bị|\?|$)',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            _add(m)

    # Cả câu chỉ là tên BN viết hoa: "Do My Truc Van"
    bare = text.strip()
    bare_words = bare.split()
    if 2 <= len(bare_words) <= 5:
        if all(re.match(r'^[A-ZÀ-Ỹ][a-zà-ỹ]*$', w) for w in bare_words):
            _add(bare)

    return names


def _extract_time(text: str) -> tuple:
    """Extract month and year (có hoặc không dấu)."""
    from graph.queries import _remove_diacritics
    folded = _remove_diacritics(text.lower())

    month = None
    year = None

    month_match = re.search(r'thang\s*(\d{1,2})\b', folded)
    if month_match:
        m = int(month_match.group(1))
        if 1 <= m <= 12:
            month = m

    year_match = re.search(r'(?:nam|năm)\s*(\d{4})', folded)
    if not year_match:
        year_match = re.search(r'\b(\d{4})\b', folded)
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
    if pq.intent == 'clinical':
        return False
    valid_patients = [n for n in pq.patient_names if _is_plausible_patient_name(n)]
    return bool(pq.diseases or valid_patients or pq.body_parts)


def is_clinical_knowledge_query(query: str, pq: ProcessedQuery) -> bool:
    """Câu hỏi kiến thức lâm sàng — không tra cứu ca PACS."""
    if pq.intent == 'clinical':
        return True
    from graph.queries import _remove_diacritics
    folded = _remove_diacritics(query.lower())
    if re.search(
        r'(?:bac\s*si|bác\s*sĩ).{0,80}(?:chi\s*dinh|chỉ\s*định|khuyen|khuyên|thuong\s*lam|thường\s*làm)|'
        r'(?:chi\s*dinh|chỉ\s*định).{0,50}(?:xet\s*nghiem|xét\s*nghiệm)|'
        r'(?:xet\s*nghiem|xét\s*nghiệm).{0,40}(?:gi|gì|nao|nào)\s*(?:de|để)?\s*(?:chan\s*doan|chẩn\s*đoán)?',
        folded,
    ):
        valid_patients = [n for n in pq.patient_names if _is_plausible_patient_name(n)]
        return not valid_patients
    return False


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
