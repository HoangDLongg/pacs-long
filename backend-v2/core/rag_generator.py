"""
core/rag_generator.py — RAG Generation Engine cho PACS++ v2

Task 2.1: LLM summarize context retrieved → answer tự nhiên.
Task 2.2: Citation extraction + validation (anti-hallucinated IDs).

Nguyên tắc bất di bất dịch:
  1. LLM KHÔNG sinh SQL, KHÔNG chạm DB.
  2. LLM CHỈ đọc context đã retrieve.
  3. Mỗi câu trong answer PHẢI có citation.
  4. Khi không chắc → từ chối, không đoán.
"""

import re
import logging
from typing import Dict, List, Optional

import requests

import config

logger = logging.getLogger(__name__)

# ============================================================
# System prompt — Medical RAG summarizer
# ============================================================

SYSTEM_PROMPT = """Bạn là trợ lý tìm kiếm báo cáo y khoa cho bác sĩ X-quang.
Nhiệm vụ: TỔNG HỢP thông tin từ các báo cáo được cung cấp để trả lời câu hỏi.

QUY TẮC BẮT BUỘC:
1. CHỈ dùng thông tin từ <context>. Không thêm kiến thức ngoài.
2. KHÔNG chẩn đoán, KHÔNG kê đơn, KHÔNG khuyên điều trị.
3. Nếu context không đủ → trả lời "Không đủ dữ liệu để trả lời chính xác."
4. Trả lời ngắn gọn, có cấu trúc.
5. Tiếng Việt, không dịch thuật ngữ y khoa.

QUY TẮC CITATION:
- Mỗi thông tin lấy từ báo cáo nào → ghi [BC #ID] cuối câu.
- Ví dụ: "Có 3 ca tràn dịch màng phổi phải [BC #12, BC #47, BC #88]."
- KHÔNG bịa BC ID. Chỉ dùng ID có trong <context>."""


# ============================================================
# Context builder
# ============================================================

def build_context(retrieved: List[Dict], max_chars: int = 3000) -> str:
    """Build context string từ retrieved reports cho LLM prompt."""
    parts = []
    total = 0
    for i, r in enumerate(retrieved, 1):
        findings = r.get("findings", "") or ""
        conclusion = r.get("conclusion", "") or ""
        patient = r.get("patient_name", "") or ""
        modality = r.get("modality", "") or ""
        report_id = r.get("report_id", i)

        text = (f"[Báo cáo #{report_id}] ({modality}, BN: {patient})\n"
                f"Findings: {findings}\n"
                f"Kết luận: {conclusion}\n")

        if total + len(text) > max_chars:
            break
        parts.append(text)
        total += len(text)
    return "\n---\n".join(parts)


# ============================================================
# Citation extraction + validation
# ============================================================

def extract_citations(text: str) -> List[int]:
    """Trích xuất tất cả BC #ID từ answer text."""
    matches = re.findall(r'BC\s*#?\s*(\d+)', text, re.IGNORECASE)
    return list(set(int(m) for m in matches))


def validate_citations(cited: List[int], retrieved_ids: List[int]) -> Dict:
    """Validate citation IDs against retrieved report IDs."""
    valid = [c for c in cited if c in retrieved_ids]
    hallucinated = [c for c in cited if c not in retrieved_ids]
    return {"valid": valid, "hallucinated": hallucinated}


def _clean_hallucinated_citations(answer: str, hallucinated_ids: List[int]) -> str:
    """Replace hallucinated BC IDs with [?] in answer text."""
    for hid in hallucinated_ids:
        answer = re.sub(rf'\[BC\s*#?\s*{hid}\]', '[?]', answer, flags=re.IGNORECASE)
    return answer


# ============================================================
# LLM Summarize
# ============================================================

def summarize(question: str, retrieved: List[Dict]) -> Dict:
    """Tổng hợp context retrieved → answer với citation.

    Args:
        question: câu hỏi user
        retrieved: list of report dicts from hybrid_search

    Returns:
        {
            "answer": str,
            "used_report_ids": [int],
            "citations": {"cited_report_ids": [...], "hallucinated_ids": [...]},
            "model": str,
            "fallback": bool,
        }
    """
    if not retrieved:
        return {
            "answer": "Không tìm thấy báo cáo liên quan.",
            "used_report_ids": [],
            "citations": {"cited_report_ids": [], "hallucinated_ids": []},
            "model": None,
            "fallback": True,
        }

    top_reports = retrieved[:5]
    context = build_context(top_reports)
    used_ids = [r["report_id"] for r in top_reports]

    prompt = (f"{SYSTEM_PROMPT}\n\n"
              f"<context>\n{context}\n</context>\n\n"
              f"Câu hỏi: {question}\n\nTrả lời:")

    # Call Ollama
    answer = None
    fallback = False
    try:
        resp = requests.post(
            f"{config.OLLAMA_URL}/api/generate",
            json={
                "model": config.OLLAMA_SUMMARIZE_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.2, "num_predict": 400},
            },
            timeout=config.OLLAMA_TIMEOUT,
        )
        if resp.status_code == 200:
            answer = resp.json().get("response", "").strip()
            logger.info(f"[RAG] Summarize OK ({len(answer)} chars)")
        else:
            logger.warning(f"[RAG] Ollama returned {resp.status_code}")
    except Exception as e:
        logger.error(f"[RAG] Summarize failed: {e}")

    # Fallback khi Ollama timeout / down / lỗi — vẫn trả rag_results cho FE
    if not answer:
        ids_preview = ", ".join(f"#{rid}" for rid in used_ids[:5])
        answer = (
            f"Không thể tạo tóm tắt (LLM tạm không khả dụng). "
            f"Tìm thấy **{len(top_reports)}** báo cáo liên quan ({ids_preview}). "
            f"Vui lòng xem danh sách nguồn bên dưới."
        )
        fallback = True

    # Citation extraction + validation
    cited = extract_citations(answer)
    citation_result = validate_citations(cited, used_ids)

    if citation_result["hallucinated"]:
        logger.warning(f"[RAG] Hallucinated citations: {citation_result['hallucinated']}")
        answer = _clean_hallucinated_citations(answer, citation_result["hallucinated"])

    return {
        "answer": answer,
        "used_report_ids": used_ids,
        "citations": {
            "cited_report_ids": citation_result["valid"],
            "hallucinated_ids": citation_result["hallucinated"],
        },
        "model": config.OLLAMA_SUMMARIZE_MODEL if not fallback else None,
        "fallback": fallback,
    }
