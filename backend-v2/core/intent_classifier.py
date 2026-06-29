"""
core/intent_classifier.py — Intent Classifier (class-based) cho PACS++ v2

Tách từ api/chat.py để:
  - Dễ test unit
  - Dễ maintain/extend
  - Reuse được ở các endpoint khác

Pipeline:
  1. LIST_STUDIES (keyword priority)
  2. STATISTICAL (keyword + pattern)
  3. GENERAL (non-medical patterns)
  4. query_router.classify() → PATIENT_LOOKUP vs SEMANTIC
  5. Medical condition guard → override PL → SEMANTIC
  6. Fallback GENERAL
"""

import re
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict

logger = logging.getLogger(__name__)


# ── Intent Constants ─────────────────────────────────────────────────────

INTENT_PATIENT_LOOKUP = "PATIENT_LOOKUP"
INTENT_STATISTICAL = "STATISTICAL"
INTENT_SEMANTIC = "SEMANTIC"
INTENT_LIST_STUDIES = "LIST_STUDIES"
INTENT_PDF_QUERY = "PDF_QUERY"
INTENT_GENERAL = "GENERAL"

ALL_INTENTS = [
    INTENT_PATIENT_LOOKUP, INTENT_STATISTICAL, INTENT_SEMANTIC,
    INTENT_LIST_STUDIES, INTENT_PDF_QUERY, INTENT_GENERAL,
]


@dataclass
class IntentResult:
    """Kết quả phân loại intent."""
    intent: str
    confidence: float = 1.0
    debug: Dict = field(default_factory=dict)

    @property
    def is_patient_lookup(self) -> bool:
        return self.intent == INTENT_PATIENT_LOOKUP

    @property
    def is_semantic(self) -> bool:
        return self.intent == INTENT_SEMANTIC

    @property
    def is_statistical(self) -> bool:
        return self.intent == INTENT_STATISTICAL


# ── IntentClassifier ─────────────────────────────────────────────────────

class IntentClassifier:
    """Phân loại ý định câu hỏi — Hybrid approach.

    Ưu tiên:
      1. LIST_STUDIES (keyword)
      2. STATISTICAL (keyword + pattern)
      3. GENERAL (non-medical patterns)
      4. query_router (PATIENT_LOOKUP vs SEMANTIC)
      5. Medical condition guard
      6. Fallback GENERAL
    """

    # ── Keyword lists ──────────────────────────────────────────────────

    _LIST_KEYWORDS = [
        'cho xem', 'cho toi xem', 'cho tôi xem', 'hiện cho tôi', 'hien cho toi',
        'liệt kê', 'liet ke', 'danh sách', 'danh sach', 'show me', 'list all',
        'xem danh sách', 'xem danh sach', 'xem cac ca', 'xem các ca',
        'xem ca chup', 'xem ca chụp', 'xem studies',
    ]

    _LIST_PATTERN = re.compile(
        r'(xem|cho\s+(toi\s+)?xem|liet\s+ke|danh\s+sach)\s+\d+\s+ca', re.IGNORECASE
    )

    _STAT_KEYWORDS = [
        'bao nhiêu', 'bao nhieu', 'so luong', 'số lượng', 'thống kê', 'thong ke',
        'đếm', 'dem', 'count', 'total', 'tổng', 'tong',
        'tỷ lệ', 'ty le', 'phần trăm', 'phan tram', 'percent',
        'nhiều nhất', 'nhieu nhat', 'ít nhất', 'it nhat',
        'cao nhất', 'thấp nhất', 'top ',
    ]

    _STAT_PATTERNS = [
        re.compile(r'\b(thang|tháng)\s+\d+', re.IGNORECASE),
        re.compile(r'\bn[ăa]m\s+(20\d{2})', re.IGNORECASE),
        re.compile(r'\b(trong|cua|của)\s+(thang|tháng|n[ăa]m|quý|quy)', re.IGNORECASE),
        re.compile(r'(nào|nao)\s+c[oó]\s+(nhiều|nhieu|ít|it)\b', re.IGNORECASE),
        re.compile(r'(nhiều|nhieu|ít|it)\\s+(nhat|nhất)\b', re.IGNORECASE),
    ]

    _GENERAL_PATTERNS = [
        re.compile(r'^(xin\s+ch[àa]o|ch[àa]o|chao|hello|hi)\b', re.IGNORECASE),
        re.compile(r'^(b[ạa]n\s+l[àa]\s+ai|ban la ai)', re.IGNORECASE),
        re.compile(r'^(gi[úu]p\s+t[ôo]i|giup toi)', re.IGNORECASE),
        re.compile(r'^(c[ảa]m\s+[ơo]n|cam on)', re.IGNORECASE),
        re.compile(
            r'^(h[ệe]\s+th[ốo]ng|he thong)\s+\w+\s+(ho[ạa]t\s+[đd]ộng|hoat dong)',
            re.IGNORECASE
        ),
        re.compile(r'^\d+$'),
        re.compile(r'^(pacs|PACS)\s+(l[àa]|la)\s+\S+\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^(pacs|PACS)\s+(l[àa]|la)\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^(b[ạa]n\s+)?(l[àa]|la)\s+\S+\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^(b[ạa]n\s+)?(l[àa]|la)\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^(xin\s+ch[àa]o|ch[àa]o)\s+(b[ạa]n|ban)', re.IGNORECASE),
        re.compile(r'^(h[ệe]\s+th[ốo]ng|he thong)\s+(l[àa]|la)\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^\S+\s+(l[àa]|la)\s+(g[ìi]|gi)\b', re.IGNORECASE),
    ]

    _MEDICAL_CONDITION_KEYWORDS = [
        'bị', 'bi ', 'viêm', 'vien', 'xơ', 'xo ', 'gãy', 'gay ',
        'sỏi', 'soi ', 'hẹp', 'hep ', 'xẹp', 'xep ',
        'tràn', 'tran ', 'xuất', 'xuat ', 'nhồi', 'nhoi ',
        'đông đặc', 'dong dac', 'di căn', 'di can',
        'khối u', 'khoi u', 'nốt', 'not ',
        'thoát vị', 'thoat vi', 'giãn', 'gian ',
        'ung thư', 'ung thu', 'tiểu đường', 'tieu duong',
        'kết luận', 'ket luan', 'chẩn đoán', 'chan doan',
    ]

    _FALLBACK_PATIENT_KEYWORDS = ['bệnh nhân', 'benh nhan', 'bn ', 'patient ']

    _FALLBACK_SEMANTIC_KEYWORDS = [
        'tìm', 'tim', 'search', 'bệnh', 'benh', 'chẩn đoán', 'chan doan',
        'phổi', 'phoi', 'lung', 'gan', 'liver', 'não', 'nao', 'brain',
        'ct', 'mri', 'x-quang', 'siêu âm', 'sieu am', 'chụp', 'chup',
        'báo cáo', 'bao cao', 'report', 'kết luận', 'ket luan',
        'viêm', 'xuất huyết', 'gãy', 'sỏi', 'tràn dịch',
    ]

    # ── Public API ─────────────────────────────────────────────────────

    def classify(self, message: str, has_pdf: bool = False) -> IntentResult:
        """Phân loại intent.

        Args:
            message: câu hỏi từ user
            has_pdf: True nếu có PDF text đính kèm

        Returns:
            IntentResult với intent, confidence, debug info
        """
        # PDF_QUERY ưu tiên nếu có PDF
        if has_pdf and len(message) > 10:
            return IntentResult(INTENT_PDF_QUERY, confidence=0.95,
                                debug={"reason": "has_pdf_text"})

        msg_lower = message.lower().strip()

        # 1. LIST_STUDIES
        intent = self._check_list_studies(msg_lower)
        if intent:
            return intent

        # 2. STATISTICAL
        intent = self._check_statistical(msg_lower)
        if intent:
            return intent

        # 3. GENERAL (non-medical)
        intent = self._check_general(msg_lower)
        if intent:
            return intent

        # 4. query_router (PATIENT_LOOKUP vs SEMANTIC)
        intent = self._check_query_router(message, msg_lower)
        if intent:
            return intent

        # 5. Fallback
        return IntentResult(INTENT_GENERAL, confidence=0.3,
                            debug={"reason": "fallback"})

    # ── Internal checks ────────────────────────────────────────────────

    def _check_list_studies(self, msg_lower: str) -> Optional[IntentResult]:
        for kw in self._LIST_KEYWORDS:
            if kw in msg_lower:
                return IntentResult(INTENT_LIST_STUDIES, confidence=0.95,
                                    debug={"matched_keyword": kw})
        if self._LIST_PATTERN.search(msg_lower):
            return IntentResult(INTENT_LIST_STUDIES, confidence=0.9,
                                debug={"matched_pattern": "list_count"})
        return None

    def _check_statistical(self, msg_lower: str) -> Optional[IntentResult]:
        for kw in self._STAT_KEYWORDS:
            if kw in msg_lower:
                return IntentResult(INTENT_STATISTICAL, confidence=0.9,
                                    debug={"matched_keyword": kw})
        for pat in self._STAT_PATTERNS:
            if pat.search(msg_lower):
                return IntentResult(INTENT_STATISTICAL, confidence=0.85,
                                    debug={"matched_pattern": pat.pattern})
        return None

    def _check_general(self, msg_lower: str) -> Optional[IntentResult]:
        for pat in self._GENERAL_PATTERNS:
            if pat.search(msg_lower):
                return IntentResult(INTENT_GENERAL, confidence=0.9,
                                    debug={"matched_pattern": pat.pattern})
        return None

    def _check_query_router(self, message: str, msg_lower: str) -> Optional[IntentResult]:
        try:
            from core.query_router import classify as qr_classify
            qr_intent, qr_confidence, qr_debug = qr_classify(message)

            if qr_intent == "PATIENT_LOOKUP" and qr_confidence >= 0.5:
                # Medical condition guard
                has_medical = any(kw in msg_lower
                                  for kw in self._MEDICAL_CONDITION_KEYWORDS)
                if has_medical:
                    return IntentResult(INTENT_SEMANTIC, confidence=0.85,
                                        debug={"override": "medical_condition",
                                               "qr_score": qr_confidence})
                return IntentResult(INTENT_PATIENT_LOOKUP, confidence=qr_confidence,
                                    debug={"qr_score": qr_confidence,
                                           "features": qr_debug.get("features", {})})

            # SEMANTIC
            return IntentResult(INTENT_SEMANTIC, confidence=qr_confidence,
                                debug={"qr_score": qr_confidence})

        except Exception as e:
            logger.warning("[IntentClassifier] query_router failed: %s", e)
            return self._fallback_classify(msg_lower)

    def _fallback_classify(self, msg_lower: str) -> Optional[IntentResult]:
        """Fallback khi query_router lỗi."""
        for kw in self._FALLBACK_PATIENT_KEYWORDS:
            if kw in msg_lower:
                return IntentResult(INTENT_PATIENT_LOOKUP, confidence=0.6,
                                    debug={"fallback": True})
        for kw in self._FALLBACK_SEMANTIC_KEYWORDS:
            if kw in msg_lower:
                return IntentResult(INTENT_SEMANTIC, confidence=0.5,
                                    debug={"fallback": True})
        return None


# ── Singleton ────────────────────────────────────────────────────────────

_classifier: Optional[IntentClassifier] = None


def get_classifier() -> IntentClassifier:
    global _classifier
    if _classifier is None:
        _classifier = IntentClassifier()
    return _classifier


def classify_intent(message: str, has_pdf: bool = False) -> str:
    """Backward-compatible wrapper — trả về intent string."""
    return get_classifier().classify(message, has_pdf=has_pdf).intent
