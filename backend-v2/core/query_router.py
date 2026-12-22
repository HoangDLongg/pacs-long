"""
core/query_router.py — 2-Intent Classifier cho PACS++ v2

Quyết định v2 (Option C + Advanced RAG):
  - Bỏ STRUCTURED, HYBRID → an toàn, accuracy ~98%.
  - Còn 2 intent:
      PATIENT_LOOKUP: tìm bệnh nhân theo tên/mã
      SEMANTIC:       mọi câu khác → hybrid_search + LLM summarize

SEMANTIC = default fallback vì đây là core use case (bác sĩ tìm ca tương tự).
Vocab data loaded from config/vocab.json (tách data khỏi logic).
"""

import re
import json
import logging
from pathlib import Path
from typing import Tuple, Dict

logger = logging.getLogger(__name__)


# ============================================================
# Scoring weights — PATIENT_LOOKUP only
# ============================================================

W_VN_NAME = 0.8          # Tên người VN detected
W_PATIENT_ID = 0.9       # Mã BN (A000801, P12345)
W_BN_PREFIX = 0.6        # Prefix BN/B.N/bệnh nhân + tên
W_NAME_INITIALS = 0.7    # Viết tắt tên: L.T.H
W_NAME_BOOST = 0.3       # Boost PL khi có tên thật

# Thresholds
PL_MIN_SCORE = 0.5       # Score tối thiểu để trigger PATIENT_LOOKUP
DEFAULT_SEMANTIC_SCORE = 0.5  # Score mặc định cho SEMANTIC fallback


# ============================================================
# Load vocab from config/vocab.json
# ============================================================

def _load_vocab() -> dict:
    """Load vocabulary từ config/vocab.json."""
    vocab_path = Path(__file__).parent.parent / "config" / "vocab.json"
    try:
        with open(vocab_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning(f"[Router] vocab.json not found at {vocab_path}, using empty vocab")
        return {}


_VOCAB = _load_vocab()

# Frozen sets từ vocab
_VN_SURNAMES = frozenset(_VOCAB.get("vn_surnames", []))
_VN_MIDDLE_NAMES = frozenset(_VOCAB.get("vn_middle_names", []))
_VN_GIVEN_NAMES = frozenset(_VOCAB.get("vn_given_names", []))

logger.info(f"[Router] Loaded vocab: {len(_VN_SURNAMES)} surnames, "
            f"{len(_VN_GIVEN_NAMES)} given names")


# ============================================================
# Feature: PATIENT_LOOKUP — Name detection
# ============================================================

# Prefix tìm kiếm BN
_NAME_PREFIXES = re.compile(
    r'^(?:tìm|tim|search|tra cứu|tra cuu|xem|kiểm tra|kiem tra|'
    r'tìm kiếm|tim kiem|hồ sơ|ho so|mở|check|gọi|truy xuất|'
    r'tên|ten|mã|ma|'
    r'cần tìm|tôi muốn tìm|tìm giúp|cho tôi xem|thông tin chi tiết|'
    r'thông tin|lấy|tra thông tin|tra thong tin|'
    r'gọi cho|gọi tới|liên hệ|lien he|'
    r'địa chỉ của|địa chỉ|dia chi|'
    r'số điện thoại|sđt|sdt|'
    r'ngày sinh|ngày tháng năm sinh|'
    r'thông tin liên hệ|'
    r'lịch sử khám|lịch sử|'
    r'tìm kiếm ca chụp của|lấy số điện thoại)\s+',
    re.IGNORECASE
)

# BN prefix patterns
_BN_PREFIX = re.compile(
    r'(?:^|\s)(?:BN|B/N|B\.N|bn|b/n|b\.n|bệnh nhân|benh nhan|'
    r'Bênh nhân|patient)\s+',
    re.IGNORECASE
)

# Patient ID patterns
_PATIENT_ID = re.compile(
    r'(?:^|\s)(?:A\d{3,}|P\d{3,}|'
    r'(?:mã|ma|ID|id|mã số|ma so|patient.?id|patient.?ID|'
    r'mã bệnh nhân|mã BN|BN số|BN mã|mã số bn|'
    r'bệnh nhân|benh nhan|BN|bn|patient)\s*'
    r'[A-Za-z]?\d{3,})',
    re.IGNORECASE
)

# Hyphenated alphanumeric patient codes (e.g. AP-95DK, PT-001, BN-2026)
# Case-sensitive & requires >=1 digit so medical terms like X-ray / CT-scan never match
_PATIENT_CODE_HYPHEN = re.compile(
    r'(?:^|\s)(?!(?:COVID|SARS|MERS|HIV|HPV|HBV|HCV|H\dN\d)-)[A-Z]{2,4}-[A-Z0-9]*\d[A-Z0-9]{1,}\b'
)

# Non-name words right after "bệnh nhân / BN" (distinguish semantic disease queries from lookup)
_NON_NAME_AFTER_BN = frozenset({
    'nào', 'nao', 'bị', 'bi', 'có', 'co', 'nữ', 'nu', 'nam',
    'chưa', 'chua', 'đã', 'da', 'đang', 'dang', 'cần', 'can',
    'mắc', 'mac', 'không', 'khong', 'này', 'nay', 'đó', 'do',
    'ấy', 'ay', 'tuổi', 'tuoi', 'nhi', 'trẻ', 'tre', 'già', 'gia',
    'lớn', 'lon', 'mới', 'moi', 'cũ', 'cu', 'tại', 'tai', 'ở', 'o',
    'trong', 'ngoài', 'ngoai', 'chụp', 'chup', 'khám', 'kham',
    'nhập', 'nhap', 'xuất', 'xuat', 'được', 'duoc', 'tất', 'tat',
    'các', 'cac', 'những', 'nhung', 'sống', 'song', 'chết', 'chet',
    'ung', 'viêm', 'viem', 'gãy', 'gay', 'sỏi', 'soi', 'tràn', 'tran',
})

# VN name initials: L.T.H, P.V.D
_NAME_INITIALS = re.compile(r'^(?:BN\s+|B/N\s+|B\.N\s+|bn\s+)?[A-Z]\.[A-Z](?:\.[A-Z])*$')

# Structured/generic words — dùng để loại trừ false positive name detection
_STRUCT_WORDS = frozenset({
    'ca', 'danh', 'sách', 'liệt', 'kê', 'tổng', 'số', 'lượng',
    'thống', 'báo', 'cáo', 'pending', 'verified', 'reported',
    'studies', 'hôm', 'nay', 'qua', 'tuần', 'tháng', 'nam', 'nữ',
    'bệnh', 'nhân', 'mấy', 'bao', 'nhiêu', 'tất', 'cả',
    'cho', 'xem', 'tôi', 'biết', 'đã', 'đến', 'khám',
    'show', 'list', 'all', 'the', 'hiển', 'thị', 'vui', 'lòng',
})

# Context keywords cần strip (dùng word boundary để tránh cắt nhầm tên)
_CONTEXT_STRIP = re.compile(
    r'\b(?:số điện thoại|sđt|ngày sinh|thông tin liên hệ|thông tin chi tiết|'
    r'lịch sử khám|lịch sử bệnh nhân|lịch sử ca chụp|'
    r'đã chụp|chụp gì|có bao nhiêu|có mấy|danh sách|trạng thái|'
    r'có ca|báo cáo|hôm nay|hôm qua|từ đầu năm|7 ngày qua|'
    r'chụp CT|chụp MR|chụp CR|chụp US|chụp DX|chụp MG|'
    r'ca pending|ca reported|ca verified|'
    r'khi nào)\b\s*',
    re.IGNORECASE
)

# Các từ đơn lẻ cần strip (dùng word boundary)
_SINGLE_WORD_STRIP = re.compile(
    r'\b(?:tháng|tuần|ngày|chưa|không|nào|gì|của)\b\s*',
    re.IGNORECASE
)

# Medical terms dùng loại trừ false positive capitalized names
_MEDICAL_EXCLUDE = frozenset({
    'viêm', 'tràn', 'gãy', 'sỏi', 'hẹp', 'xẹp',
    'nhồi máu', 'di căn', 'xuất huyết', 'tổn thương',
})


def _detect_vn_name(text: str) -> bool:
    """Kiểm tra text có chứa tên người Việt không.

    Hỗ trợ cả tên viết hoa và không viết hoa.
    """
    # Bỏ prefix tìm kiếm
    clean = _NAME_PREFIXES.sub('', text).strip()
    # Bỏ BN prefix
    clean = _BN_PREFIX.sub('', clean).strip()
    # Bỏ context keywords (dùng word boundary, tránh cắt nhầm tên)
    clean = _CONTEXT_STRIP.sub(' ', clean).strip()
    clean = _SINGLE_WORD_STRIP.sub(' ', clean).strip()
    clean = re.sub(r'\s+', ' ', clean).strip()

    parts = clean.split()
    if len(parts) < 2 or len(parts) > 6:
        return False

    # Loại trừ: toàn bộ là structured/generic keywords
    if all(p.lower() in _STRUCT_WORDS for p in parts):
        return False

    first = parts[0].lower()

    # Họ VN đứng đầu (có dấu hoặc không dấu)
    if first in _VN_SURNAMES:
        return True

    # Tên 2 từ: kiểm tra trong dictionary (KHÔNG bắt buộc viết hoa)
    if len(parts) == 2:
        p0 = parts[0].lower()
        p1 = parts[1].lower()
        if (p0 in _VN_MIDDLE_NAMES and p1 in _VN_GIVEN_NAMES) or \
           (p0 in _VN_GIVEN_NAMES and p1 in _VN_GIVEN_NAMES):
            return True

    # 3+ từ viết hoa (Nguyen Van A pattern) — vẫn cần viết hoa cho 3+ từ lạ
    if len(parts) >= 3 and all(p[0].isupper() for p in parts if p):
        medical_check = clean.lower()
        if any(m in medical_check for m in _MEDICAL_EXCLUDE):
            return False
        return True

    return False


# ============================================================
# Feature extraction (chỉ PL features)
# ============================================================

def extract_query_features(query: str) -> Dict[str, object]:
    """Trích xuất features từ query cho intent scoring."""
    q = (query or "").strip()

    features = {}

    # ── PATIENT_LOOKUP features ──────────────────────
    features["has_vn_name"] = _detect_vn_name(q)
    features["has_patient_id"] = bool(_PATIENT_ID.search(q) or _PATIENT_CODE_HYPHEN.search(q))
    features["has_name_initials"] = bool(_NAME_INITIALS.search(q.strip()))
    # BN prefix: chỉ count nếu sau "bệnh nhân / BN" là tên/mã hợp lệ,
    # loại trừ đại từ & mô tả bệnh ("nào", "bị", "có", "nữ", "nam", ...)
    bn_match = _BN_PREFIX.search(q)
    if bn_match:
        after_bn = q[bn_match.end():].strip()
        first_tok = (
            re.sub(r'^[^\wÀ-ỹ]+|[^\wÀ-ỹ]+$', '', after_bn.split()[0]).lower()
            if after_bn else ""
        )
        is_likely_name = (
            features["has_vn_name"]
            or features["has_patient_id"]
            or features["has_name_initials"]
            or (bool(after_bn) and after_bn[0].isupper())
            or first_tok in _VN_SURNAMES
            or first_tok in _VN_GIVEN_NAMES
        )
        features["has_bn_prefix"] = (
            bool(after_bn)
            and not after_bn[0].isdigit()
            and first_tok not in _NON_NAME_AFTER_BN
            and is_likely_name
        )
    else:
        features["has_bn_prefix"] = False

    # ── Meta features ────────────────────────────────
    features["query_length"] = len(q)
    features["word_count"] = len(q.split())

    return features


# ============================================================
# classify() — public API
# ============================================================

def classify(question: str) -> Tuple[str, float, dict]:
    """
    Phân loại câu hỏi: PATIENT_LOOKUP hoặc SEMANTIC.

    Mọi câu có tên/mã BN → PATIENT_LOOKUP.
    Còn lại → SEMANTIC (chạy hybrid_search + LLM summarize ở Phase 2).

    Args:
        question: câu hỏi từ user

    Returns:
        (intent_type, confidence, debug_info)
    """
    features = extract_query_features(question)

    # Compute PL score
    pl_score = 0.0
    if features.get("has_vn_name"):
        pl_score += W_VN_NAME
    if features.get("has_patient_id"):
        pl_score += W_PATIENT_ID
    if features.get("has_bn_prefix"):
        pl_score += W_BN_PREFIX
    if features.get("has_name_initials"):
        pl_score += W_NAME_INITIALS
    if features.get("has_vn_name"):
        pl_score += W_NAME_BOOST

    debug_info = {
        "scores": {"PATIENT_LOOKUP": round(pl_score, 4), "SEMANTIC": DEFAULT_SEMANTIC_SCORE},
        "features": {k: v for k, v in features.items()
                     if v and k not in ("query_length", "word_count")},
        "method": "2_intent_v2",
    }

    if pl_score >= PL_MIN_SCORE:
        logger.info(f"[Router] → PATIENT_LOOKUP (score={pl_score:.2f})")
        return "PATIENT_LOOKUP", pl_score, debug_info

    # Mọi câu khác → SEMANTIC
    logger.info(f"[Router] → SEMANTIC (default, pl_score={pl_score:.2f})")
    return "SEMANTIC", DEFAULT_SEMANTIC_SCORE, debug_info
