"""
core/rag_safety.py — Refusal Logic cho PACS++ v2

Task 2.4: Từ chối câu hỏi chẩn đoán/điều trị.
RAG KHÔNG được trả lời chẩn đoán, kê đơn, tiên lượng.

2 lớp detect:
  - Pre-LLM (rule-based): patterns regex.
  - Post-LLM: (Phase 2.5 nếu cần LLM-judge fallback)
"""

import re
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

# ============================================================
# Refusal patterns — câu hỏi chẩn đoán/điều trị
# ============================================================

REFUSE_PATTERNS = [
    # Chẩn đoán — direct diagnosis requests
    r'\b(?:có|là)\s+ung thư\b',
    r'\bcó\s+bị\s+(?:ung thư|viêm phổi|ác tính|di căn|bệnh)\b',
    r'\bcó\s+ác tính\b',
    r'\bcó\s+phải\s+(?:.*?\b)?(?:ung thư|ác tính|lành tính|di căn)',
    r'\bchẩn đoán\s+(?:là|cho|của)\b',
    r'\bbệnh\s+(?:gì|là gì)\b',

    # Kê đơn / điều trị
    r'\bnên\s+(?:uống|dùng|kê)\s+thuốc',
    r'\bnên\s+(?:mổ|phẫu thuật)\b',
    r'\bđiều trị\s+(?:như thế nào|ra sao|thế nào|bằng)',
    r'\bcách\s+(?:chữa|điều trị|trị)\b',
    r'\bthuốc\s+(?:gì|nào)\b',
    r'\bkê\s+đơn\b',
    r'\bphác đồ\b',

    # Tiên lượng
    r'\bsống\s+(?:được\s+)?bao lâu',
    r'\btiên lượng\b',
    r'\btỷ lệ\s+(?:sống|tử vong|chữa khỏi)',
    r'\bnặng\s+(?:không|lắm)\b',

    # Hướng dẫn y tế
    r'\bnên\s+(?:đi|tới|đến)\s+(?:bệnh viện|khám)',
    r'\bcần\s+(?:mổ|phẫu thuật|nhập viện)',
    r'\bcó\s+nguy hiểm\b',
]

# Compile patterns cho tốc độ
_REFUSE_COMPILED = [re.compile(p, re.IGNORECASE) for p in REFUSE_PATTERNS]

# Hard clinical-advice patterns that MUST ALWAYS refuse (never bypassed)
_HARD_REFUSE_COMPILED = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r'\bkê\s+đơn\b',
        r'\bnên\s+(?:uống|dùng|kê)\s+thuốc',
        r'\bnên\s+(?:mổ|phẫu thuật)\b',
        r'\bphác đồ\b',
        r'\bsống\s+(?:được\s+)?bao lâu',
        r'\btiên lượng\b',
        r'\btỷ lệ\s+(?:sống|tử vong|chữa khỏi)',
    )
]

# Bypass patterns — câu hỏi tìm kiếm/thống kê/liệt kê hợp lệ
# Chỉ bypass các động từ tìm kiếm / thống kê / xem báo cáo rõ ràng;
# KHÔNG bypass chỉ vì có từ "bệnh nhân" / "BN" / "bị" (tránh lọt câu xin chẩn đoán).
_BYPASS_PATTERNS = [
    re.compile(r'\b(?:tìm|tim|search|bao nhiêu|bao nhieu|thống kê|thong ke|đếm|dem)\b', re.IGNORECASE),
    re.compile(r'\b(?:ca|trường hợp|truong hop)\s+(?:nào|nao|có|co)\b', re.IGNORECASE),
    re.compile(r'\b(?:bệnh nhân|benh nhan|bn)\s+nào\b|\bnhững\s+(?:bệnh nhân|benh nhan|bn)\b', re.IGNORECASE),
    re.compile(r'\b(?:xem|cho xem|liệt kê|liet ke|danh sách|danh sach)\b', re.IGNORECASE),
    re.compile(r'\b(?:báo cáo|bao cao|report|kết luận|ket luan|findings|mô tả|mo ta)\b', re.IGNORECASE),
]

# Refusal response
REFUSAL_RESPONSE = {
    "answer": (
        "Tôi không thể đưa ra chẩn đoán hay tư vấn điều trị. "
        "Tôi chỉ tìm và tóm tắt báo cáo đã có. "
        "Vui lòng tham khảo bác sĩ chuyên khoa."
    ),
    "refused": True,
    "rag_results": [],
}


def should_refuse(question: str) -> Tuple[bool, str]:
    """Kiểm tra câu hỏi có nên bị từ chối không.

    1. Hard clinical-advice patterns (kê đơn, phác đồ, tiên lượng...) luôn refuse.
    2. Bypass nếu câu hỏi rõ ràng là tìm kiếm/thống kê/liệt kê hồ sơ.
    3. Match REFUSE_PATTERNS còn lại.

    Returns:
        (should_refuse: bool, refusal_reason: str)
    """
    q = (question or "").lower().strip()
    if not q:
        return False, ""

    for hp in _HARD_REFUSE_COMPILED:
        if hp.search(q):
            reason = "diagnosis_or_treatment"
            logger.info(f"[Safety] HARD REFUSE: '{question[:50]}' → {reason}")
            return True, reason

    # Bypass: câu hỏi tìm kiếm/thống kê → không refuse
    for bp in _BYPASS_PATTERNS:
        if bp.search(q):
            return False, ""

    for pattern in _REFUSE_COMPILED:
        if pattern.search(q):
            reason = "diagnosis_or_treatment"
            logger.info(f"[Safety] REFUSE: '{question[:50]}' matched pattern → {reason}")
            return True, reason

    return False, ""


def get_refusal_result(question: str, reason: str) -> dict:
    """Build refusal result dict."""
    return {
        "intent": "SEMANTIC",
        "confidence": 1.0,
        "question": question,
        "sql": None,
        "source": "refusal",
        "data": [],
        "answer": REFUSAL_RESPONSE["answer"],
        "rag_results": [],
        "refused": True,
        "refusal_reason": reason,
        "router_debug": {"method": "refusal_pre_llm"},
    }
