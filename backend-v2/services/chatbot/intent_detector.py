"""
services/chatbot/intent_detector.py — Medical Intent Detector cho PACS Chatbot

Adapted from RAGCHATBOTV2 intent system → Medical domain.

5 Intent Groups:
- PATIENT_LOOKUP: Tìm bệnh nhân theo tên/mã
- SEMANTIC: Tìm kiếm báo cáo, triệu chứng, bệnh
- STATISTICAL: Thống kê, đếm, số lượng
- LIST_STUDIES: Liệt kê ca chụp
- GENERAL: Câu hỏi chung, chào hỏi

Pipeline:
  1. Rule-based (regex + keyword) — fast
  2. LLM fallback (Ollama) — accurate
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, Optional

log = logging.getLogger(__name__)

# Intent constants
INTENT_PATIENT_LOOKUP = "PATIENT_LOOKUP"
INTENT_STATISTICAL = "STATISTICAL"
INTENT_SEMANTIC = "SEMANTIC"
INTENT_LIST_STUDIES = "LIST_STUDIES"
INTENT_GENERAL = "GENERAL"


@dataclass
class IntentResult:
    """Kết quả phân loại intent."""
    intent: str
    confidence: float = 1.0
    debug: Dict = field(default_factory=dict)


class MedicalIntentDetector:
    """Phân loại ý định câu hỏi y khoa — Hybrid approach.

    Ưu tiên:
      1. LIST_STUDIES (keyword)
      2. STATISTICAL (keyword + pattern)
      3. GENERAL (non-medical patterns)
      4. Rule-based PATIENT_LOOKUP
      5. Fallback SEMANTIC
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
        re.compile(r'(nhiều|nhieu|ít|it)\s+(nhat|nhất)\b', re.IGNORECASE),
    ]

    _GENERAL_PATTERNS = [
        re.compile(r'^(xin\s+ch[àa]o|ch[àa]o|chao|hello|hi)\b', re.IGNORECASE),
        re.compile(r'^(b[ạa]n\s+l[àa]\s+ai|ban la ai)', re.IGNORECASE),
        re.compile(r'^(gi[úu]p\s+t[ôo]i|giup toi)', re.IGNORECASE),
        re.compile(r'^(c[ảa]m\s+[ơo]n|cam on)', re.IGNORECASE),
        re.compile(r'^\d+$'),
        re.compile(r'^(pacs|PACS)\s+(l[àa]|la)\s+\S+\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^(pacs|PACS)\s+(l[àa]|la)\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^(b[ạa]n\s+)?(l[àa]|la)\s+\S+\s+g[ìi]', re.IGNORECASE),
        re.compile(r'^(xin\s+ch[àa]o|ch[àa]o)\s+(b[ạa]n|ban)', re.IGNORECASE),
        re.compile(r'^\S+\s+(l[àa]|la)\s+(g[ìi]|gi)\b', re.IGNORECASE),
    ]

    _PATIENT_KEYWORDS = ['bệnh nhân', 'benh nhan', 'bn ', 'patient ']

    _MEDICAL_KEYWORDS = [
        'bị', 'bi ', 'viêm', 'vien', 'xơ', 'xo ', 'gãy', 'gay ',
        'sỏi', 'soi ', 'hẹp', 'hep ', 'xẹp', 'xep ',
        'tràn', 'tran ', 'xuất', 'xuat ', 'nhồi', 'nhoi ',
        'đông đặc', 'dong dac', 'di căn', 'di can',
        'khối u', 'khoi u', 'nốt', 'not ',
        'thoát vị', 'thoat vi', 'giãn', 'gian ',
        'ung thư', 'ung thu', 'tiểu đường', 'tieu duong',
        'kết luận', 'ket luan', 'chẩn đoán', 'chan doan',
        'tìm', 'tim', 'search', 'bệnh', 'benh',
        'phổi', 'phoi', 'lung', 'gan', 'liver', 'não', 'nao', 'brain',
        'ct', 'mri', 'x-quang', 'siêu âm', 'sieu am', 'chụp', 'chup',
        'báo cáo', 'bao cao', 'report',
    ]

    # ── Public API ─────────────────────────────────────────────────────

    def detect(self, message: str) -> IntentResult:
        """Phân loại intent.

        Args:
            message: câu hỏi từ user

        Returns:
            IntentResult với intent, confidence, debug info
        """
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

        # 4. PATIENT_LOOKUP
        intent = self._check_patient_lookup(msg_lower)
        if intent:
            return intent

        # 5. SEMANTIC (default for medical queries)
        intent = self._check_semantic(msg_lower)
        if intent:
            return intent

        # 6. Fallback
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

    def _check_patient_lookup(self, msg_lower: str) -> Optional[IntentResult]:
        # Check for patient keywords
        for kw in self._PATIENT_KEYWORDS:
            if kw in msg_lower:
                # But not if it has medical condition keywords
                has_medical = any(mk in msg_lower for mk in self._MEDICAL_KEYWORDS)
                if has_medical:
                    return IntentResult(INTENT_SEMANTIC, confidence=0.85,
                                        debug={"override": "medical_condition"})
                return IntentResult(INTENT_PATIENT_LOOKUP, confidence=0.9,
                                    debug={"matched_keyword": kw})

        # Check for Vietnamese name pattern (uppercase first letter)
        vn_name_pattern = re.compile(r'[A-Z][a-z]+ [A-Z][a-z]+')
        if vn_name_pattern.search(message):
            return IntentResult(INTENT_PATIENT_LOOKUP, confidence=0.8,
                                debug={"matched_pattern": "vn_name"})

        return None

    def _check_semantic(self, msg_lower: str) -> Optional[IntentResult]:
        # Check for medical keywords
        for kw in self._MEDICAL_KEYWORDS:
            if kw in msg_lower:
                return IntentResult(INTENT_SEMANTIC, confidence=0.8,
                                    debug={"matched_keyword": kw})
        return None


# ── Singleton ────────────────────────────────────────────────────────────

_detector: Optional[MedicalIntentDetector] = None


def get_detector() -> MedicalIntentDetector:
    global _detector
    if _detector is None:
        _detector = MedicalIntentDetector()
    return _detector


def detect_intent(message: str) -> IntentResult:
    """Backward-compatible wrapper."""
    return get_detector().detect(message)
