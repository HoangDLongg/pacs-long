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
import json
import logging
from typing import Dict, List, Optional

import requests

import config

logger = logging.getLogger(__name__)

# Giới hạn độ dài tóm tắt hiển thị UI (đồ án / demo)
MAX_ANSWER_CHARS = 2048
MAX_REPORTS_IN_SUMMARY = 5
SNIPPET_CHARS_PER_REPORT = 300


# ============================================================
# System prompt — Medical RAG summarizer (v2 — chuyên nghiệp)
# ============================================================

SYSTEM_PROMPT = """Bạn là trợ lý phân tích báo cáo chẩn đoán hình ảnh (X-quang, CT, MRI) cho bác sĩ trong hệ thống PACS bệnh viện.

NHIỆM VỤ: Tổng hợp và phân tích thông tin từ các báo cáo y khoa được cung cấp trong <context> để trả lời câu hỏi của bác sĩ.

QUY TẮC BẮT BUỘC:
1. CHỈ sử dụng thông tin từ <context>. Tuyệt đối không bổ sung kiến thức bên ngoài.
2. KHÔNG chẩn đoán bệnh, KHÔNG kê đơn thuốc, KHÔNG đưa ra phác đồ điều trị.
3. Nếu context không đủ → trả lời "Dữ liệu trong hệ thống chưa đủ để trả lời chính xác câu hỏi này."
4. Giữ nguyên thuật ngữ y khoa tiếng Việt, không dịch sang tiếng Anh.
5. Trình bày có cấu trúc rõ ràng, dễ đọc.

ĐỊNH DẠNG TRẢ LỜI:
- Mở đầu: 1-2 câu tóm tắt tổng quan kết quả tìm kiếm.
- Nội dung: Phân tích từng báo cáo liên quan, trích dẫn kết luận chính.
- Mỗi thông tin trích từ báo cáo → ghi [BC #ID] cuối câu.
- Kết thúc: Nhận xét chung (nếu có đủ dữ liệu).

VÍ DỤ OUTPUT TỐT:
"Tìm thấy 3 ca có dấu hiệu tổn thương nhu mô phổi:
• BN Nguyễn Văn A: Đám mờ đông đặc thùy dưới phổi phải, nghi viêm phổi [BC #12].
• BN Trần Thị B: Nhiều nốt mờ rải rác 2 phế trường, cần theo dõi thêm [BC #47].
• BN Lê Văn C: Tràn dịch màng phổi phải lượng ít [BC #88].
Nhìn chung, các ca đều có bất thường ở phổi với mức độ khác nhau."

KHÔNG BỊA BC ID. Chỉ dùng ID có trong <context>."""


# ============================================================
# Context builder (v2 — đầy đủ hơn)
# ============================================================

def build_context(retrieved: List[Dict], max_chars: int = 4000) -> str:
    """Build context string từ retrieved reports cho LLM prompt.
    v2: bao gồm findings + conclusion + recommendation đầy đủ.
    """
    parts = []
    total = 0
    for i, r in enumerate(retrieved, 1):
        findings = (r.get("findings", "") or "").strip()
        conclusion = (r.get("conclusion", "") or "").strip()
        recommendation = (r.get("recommendation", "") or "").strip()
        patient = r.get("patient_name", "") or "N/A"
        modality = r.get("modality", "") or ""
        study_date = r.get("study_date", "") or ""
        report_id = r.get("report_id", i)

        # Truncate nếu quá dài
        if len(findings) > 500:
            findings = findings[:500] + "..."
        if len(conclusion) > 300:
            conclusion = conclusion[:300] + "..."

        text = (
            f"[Báo cáo #{report_id}] Modality: {modality} | BN: {patient} | Ngày: {study_date}\n"
            f"Mô tả hình ảnh: {findings}\n"
            f"Kết luận: {conclusion}\n"
        )
        if recommendation:
            text += f"Đề nghị: {recommendation}\n"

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
# LLM Summarize (v2 — chuyên nghiệp hơn)
# ============================================================

def _truncate_answer(text: str, max_chars: int = MAX_ANSWER_CHARS) -> str:
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    cut = text[: max_chars + 1].rsplit(" ", 1)[0]
    return cut.rstrip(".,;:") + "… (chi tiết xem danh sách báo cáo bên dưới)"


def build_context_brief(retrieved: List[Dict], max_reports: int = MAX_REPORTS_IN_SUMMARY) -> str:
    """Context rút gọn — conclusion + findings ngắn cho mỗi report."""
    parts = []
    for r in retrieved[:max_reports]:
        conclusion = (r.get("conclusion") or "").strip()
        findings = (r.get("findings") or "").strip()
        patient = r.get("patient_name", "") or "N/A"
        modality = r.get("modality", "") or ""

        # Lấy conclusion ưu tiên, fallback findings
        snippet = conclusion or findings
        snippet = " ".join(snippet.split())[:SNIPPET_CHARS_PER_REPORT]
        if snippet:
            parts.append(f"[#{r['report_id']}] ({modality}, BN: {patient}) {snippet}")
    return "\n".join(parts)


def _template_summary(question: str, reports: List[Dict]) -> str:
    """Tóm tắt từ kết luận báo cáo — không cần Ollama (fallback khi LLM lỗi)."""
    n = len(reports)
    lines = [f"Tìm thấy {n} báo cáo liên quan đến «{question}»:\n"]
    for r in reports[:MAX_REPORTS_IN_SUMMARY]:
        conclusion = (r.get("conclusion") or "").strip()
        findings = (r.get("findings") or "").strip()
        patient = r.get("patient_name", "") or "N/A"
        modality = r.get("modality", "") or ""

        snippet = conclusion or findings
        snippet = " ".join(snippet.split())[:SNIPPET_CHARS_PER_REPORT]
        if snippet:
            lines.append(f"• BN {patient} ({modality}): {snippet} [BC #{r['report_id']}]")
    if len(lines) == 1:
        return "Không đủ nội dung trong báo cáo để tóm tắt."

    if n > MAX_REPORTS_IN_SUMMARY:
        lines.append(f"\n(Và {n - MAX_REPORTS_IN_SUMMARY} báo cáo khác)")

    return _truncate_answer("\n".join(lines))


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
            "answer": "Không tìm thấy báo cáo liên quan trong hệ thống.",
            "used_report_ids": [],
            "citations": {"cited_report_ids": [], "hallucinated_ids": []},
            "model": None,
            "fallback": True,
        }

    top_reports = retrieved[:MAX_REPORTS_IN_SUMMARY]
    context = build_context(top_reports)
    used_ids = [r["report_id"] for r in top_reports]

    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"<context>\n{context}\n</context>\n\n"
        f"Câu hỏi của bác sĩ: {question}\n\n"
        f"Phân tích và trả lời (tiếng Việt, có citation [BC #ID]):"
    )

    answer = None
    model_used = None
    fallback = False

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    # --- LLM #0: OpenRouter ---
    if not answer and getattr(config, "OPENROUTER_API_KEY", ""):
        for or_model in getattr(config, "OPENROUTER_MODELS", []):
            try:
                resp = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://pacs.noace.dev",
                        "X-Title": "PACS++ Mini",
                    },
                    json={
                        "model": or_model,
                        "messages": messages,
                        "temperature": 0.3,
                        "max_tokens": 1024,
                        "reasoning": {"effort": "low"},
                    },
                    timeout=(10, 45),
                )
                if resp.status_code == 200:
                    answer = (resp.json().get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
                    if answer:
                        model_used = f"openrouter/{or_model}"
                        logger.info(f"[RAG] Summarize OK ({len(answer)} chars, {model_used})")
                        break
                else:
                    logger.warning(f"[RAG] OpenRouter {or_model} returned {resp.status_code}: {resp.text[:160]}")
            except Exception as e:
                logger.warning(f"[RAG] OpenRouter {or_model} failed: {e}")

    # --- LLM #1: Groq ---
    if not answer and config.GROQ_API_KEY:
        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {config.GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": config.GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.3,
                    "max_tokens": 512,
                },
                timeout=(10, 60),
            )
            if resp.status_code == 200:
                answer = resp.json()["choices"][0]["message"]["content"].strip()
                if answer:
                    model_used = f"groq/{config.GROQ_MODEL}"
                    logger.info(f"[RAG] Summarize OK ({len(answer)} chars, {model_used})")
            else:
                logger.warning(f"[RAG] Groq returned {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            logger.warning(f"[RAG] Groq failed: {e}")

    # --- LLM #2: Gemini ---
    if not answer and config.GEMINI_API_KEY:
        try:
            gemini_url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
            )
            contents = []
            for m in messages:
                role = "model" if m["role"] == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": m["content"]}]})
            resp = requests.post(
                gemini_url,
                headers={"Content-Type": "application/json"},
                json={"contents": contents, "generationConfig": {"temperature": 0.3, "maxOutputTokens": 512}},
                timeout=(10, 60),
            )
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    answer = candidates[0]["content"]["parts"][0]["text"].strip()
                    if answer:
                        model_used = f"gemini/{config.GEMINI_MODEL}"
                        logger.info(f"[RAG] Summarize OK ({len(answer)} chars, {model_used})")
            else:
                logger.warning(f"[RAG] Gemini returned {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            logger.warning(f"[RAG] Gemini failed: {e}")

    # --- LLM #3: Ollama ---
    if not answer:
        read_timeout = min(max(int(config.OLLAMA_TIMEOUT), 60), 120)
        try:
            resp = requests.post(
                f"{config.OLLAMA_URL}/api/generate",
                json={
                    "model": config.OLLAMA_SUMMARIZE_MODEL,
                    "prompt": prompt,
                    "system": SYSTEM_PROMPT,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 512,
                        "top_p": 0.9,
                        "repeat_penalty": 1.1,
                    },
                },
                timeout=(10, read_timeout),
            )
            if resp.status_code == 200:
                answer = resp.json().get("response", "").strip()
                if answer:
                    model_used = f"ollama/{config.OLLAMA_SUMMARIZE_MODEL}"
                    logger.info(f"[RAG] Summarize OK ({len(answer)} chars, {model_used})")
                else:
                    logger.warning(f"[RAG] Ollama empty response ({config.OLLAMA_SUMMARIZE_MODEL})")
            else:
                logger.warning(f"[RAG] Ollama returned {resp.status_code}")
        except Exception as e:
            logger.warning(f"[RAG] Ollama failed: {e}")

    # --- Fallback: template ---
    if not answer:
        answer = _template_summary(question, top_reports)
        fallback = True
        logger.info("[RAG] Using template fallback (no LLM available)")

    # Citation extraction + validation
    cited = extract_citations(answer)
    citation_result = validate_citations(cited, used_ids)

    if citation_result["hallucinated"]:
        logger.warning(f"[RAG] Hallucinated citations: {citation_result['hallucinated']}")
        answer = _clean_hallucinated_citations(answer, citation_result["hallucinated"])

    answer = _truncate_answer(answer)

    return {
        "answer": answer,
        "used_report_ids": used_ids,
        "citations": {
            "cited_report_ids": citation_result["valid"],
            "hallucinated_ids": citation_result["hallucinated"],
        },
        "model": model_used,
        "fallback": fallback,
    }
