"""
core/query_rewriter.py — Multi-Turn Query Rewriter cho PACS++ v2

Giải quyết bài toán: Khi chat nhiều lượt, câu hỏi tiếp nối có thể thiếu ngữ cảnh.
Ví dụ:
  Lượt 1: "Có ca chấn thương sọ não nào không?"
  Lượt 2: "Bệnh nhân đó có bị xuất huyết không?"
→ Nếu gửi nguyên câu L2 cho embedding model → kết quả sai lệch.
→ Rewrite thành: "Bệnh nhân chấn thương sọ não có bị xuất huyết không?"

Approach:
  1. Lightweight rule-based rewrite (fast, no LLM call)
  2. LLM-based rewrite (accurate, use Ollama) nếu rule-based không đủ
"""

import re
import logging
import requests
from typing import List, Dict, Optional

import config

logger = logging.getLogger(__name__)


# ============================================================
# Rule-based rewrite — fast, no LLM call
# ============================================================

# Pronouns/demonstratives cần resolve (cả có dấu và không dấu)
_PRONOUNS_VI = [
    'đó', 'do', 'này', 'nay', 'kia', 'ấy', 'ay', 'nọ', 'ta', 'họ',
    'bệnh nhân đó', 'benh nhan do', 'ca đó', 'ca do', 'ca này', 'ca nay',
    'bệnh nhân này', 'benh nhan nay',
    'kết quả đó', 'ket qua do', 'kết quả này', 'ket qua nay',
    'báo cáo đó', 'bao cao do', 'báo cáo này', 'bao cao nay',
    'người đó', 'nguoi do', 'người này', 'nguoi nay',
    'bn đó', 'bn do', 'bn này', 'bn nay',
    'bệnh nhân bị', 'benh nhan bi',
]

# Anaphoric patterns: "Bệnh nhân đó có bị X không?" (cả có dấu và không dấu)
_ANAPHORIC_RE = re.compile(
    r'^(bệnh nhân|benh nhan|bn|ca|người|nguoi|kết quả|ket qua|báo cáo|bao cao)?\s*(đó|do|này|nay|kia|ấy|ay|nọ)\s+',
    re.IGNORECASE
)


def _extract_topic_from_history(history: List[Dict]) -> Optional[str]:
    """Trích xuất topic chính từ lượt chat trước.

    Tìm các keywords y khoa quan trọng trong tin nhắn user gần nhất.
    """
    if not history:
        return None

    # Lấy tin nhắn user cuối cùng
    last_user_msg = None
    for msg in reversed(history):
        if msg.get("role") == "user":
            last_user_msg = msg.get("content", "")
            break

    if not last_user_msg:
        return None

    # Medical keywords cần giữ lại (cả có dấu và không dấu)
    medical_patterns = [
        r'(?:chấn thương|chan thuong)\s+\S+(?:\s+\S+)?',
        r'(?:viêm|vien)\s+\S+',
        r'(?:gãy|gay)\s+\S+',
        r'(?:sỏi|soi)\s+\S+',
        r'(?:tràn dịch|tran dich)\s+\S+',
        r'(?:xuất huyết|xuat huyet)\s*\S*',
        r'(?:đông đặc|dong dac)\s+\S+',
        r'(?:nhồi máu|nhoi mau)\s+\S+',
        r'(?:di căn|di can)\s*\S*',
        r'(?:khối u|khoi u)\s*\S*',
        r'(?:nốt|not)\s+\S+',
        r'(?:xẹp|xep)\s+\S+',
        r'(?:hẹp|hep)\s+\S+',
        r'(?:xơ gan|xo gan)',
        r'(?:sọ não|so nao)',
        r'(?:phổi|phoi|lung)',
        r'(?:não|nao|brain)',
        r'(?:gan|liver)',
        r'(?:tim mạch|tim mach|heart)',
        r'(?:xương|suong|bone)',
        r'(?:thận|than|kidney)',
    ]
    
    # Also try to extract patient name from assistant response
    patient_name_pattern = re.compile(
        r'(?:Tìm thấy|Tim thay)\s+\d+\s+bệnh nhân:\s*\n-\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
        re.IGNORECASE
    )

    topics = []
    for pattern in medical_patterns:
        matches = re.findall(pattern, last_user_msg, re.IGNORECASE)
        topics.extend(matches)

    if topics:
        return ' '.join(topics[:3])  # Giới hạn 3 topic chính

    # Try to extract patient name from assistant response
    for msg in reversed(history):
        if msg.get("role") == "assistant":
            content = msg.get("content", "")
            match = patient_name_pattern.search(content)
            if match:
                patient_name = match.group(1)
                logger.info("[QueryRewrite] Extracted patient name from history: '%s'", patient_name)
                return patient_name

    return None


def rewrite_rule_based(query: str, history: List[Dict]) -> Optional[str]:
    """Rule-based rewrite: resolve anaphoric references bằng context từ history.

    Returns: rewritten query nếu cần, None nếu query đã standalone.
    """
    if not history:
        return None

    # Check nếu query chứa pronoun/demonstrative
    query_lower = query.lower().strip()
    has_pronoun = any(p in query_lower for p in _PRONOUNS_VI)
    if not has_pronoun:
        return None

    # Extract topic từ history
    topic = _extract_topic_from_history(history)
    if not topic:
        return None

    # Replace anaphoric reference với topic
    rewritten = _ANAPHORIC_RE.sub(f'{topic} ', query, count=1)
    if rewritten != query:
        logger.info("[QueryRewrite] Rule-based: '%s' → '%s'", query, rewritten)
        return rewritten

    # Simple replacement: "có bị X không?" → thêm topic
    if query_lower.startswith(('có ', 'có bị ', 'có phải ')):
        rewritten = f"{topic} {query}"
        logger.info("[QueryRewrite] Rule-based (prepend): '%s' → '%s'", query, rewritten)
        return rewritten

    # Handle "bệnh nhân bị bệnh gì?" - prepend topic
    if 'bệnh nhân' in query_lower or 'benh nhan' in query_lower:
        rewritten = f"{topic} {query}"
        logger.info("[QueryRewrite] Rule-based (patient prepend): '%s' → '%s'", query, rewritten)
        return rewritten

    return None


# ============================================================
# LLM-based rewrite — accurate, use Ollama
# ============================================================

_REWRITE_PROMPT = """Dựa trên lịch sử hội thoại, hãy viết lại câu hỏi mới thành một câu truy vấn y khoa độc lập (standalone query).

QUY TẮC:
1. Giữ nguyên thuật ngữ y khoa.
2. Thay thế đại từ/chỉ dẫn ("đó", "này", "bệnh nhân đó") bằng thông tin cụ thể từ lịch sử.
3. Chỉ output câu hỏi đã viết lại, KHÔNG giải thích.
4. Nếu câu hỏi đã standalone (không có đại từ tham chiếu), trả về nguyên văn.

{history_text}

Câu hỏi mới cần viết lại: {query}

Câu hỏi độc lập:"""


def rewrite_llm(query: str, history: List[Dict]) -> Optional[str]:
    """LLM-based rewrite: Groq → Gemini → Ollama để viết lại câu hỏi thành standalone query.

    Returns: rewritten query hoặc None nếu lỗi.
    """
    if not history:
        return None

    # Build history text
    history_lines = []
    for i, msg in enumerate(history[-6:], 1):
        role = "Bác sĩ" if msg.get("role") == "user" else "AI"
        content = (msg.get("content", "") or "")[:200]
        history_lines.append(f"Lượt {i} [{role}]: {content}")

    history_text = "\n".join(history_lines)
    prompt = _REWRITE_PROMPT.format(history_text=history_text, query=query)

    messages = [
        {"role": "system", "content": "Bạn là trợ lý viết lại câu hỏi y khoa."},
        {"role": "user", "content": prompt},
    ]

    # LLM #0: OpenRouter
    if getattr(config, "OPENROUTER_API_KEY", ""):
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
                        "temperature": 0.1,
                        "max_tokens": 512,
                        "reasoning": {"effort": "low"},
                    },
                    timeout=(10, 30),
                )
                if resp.status_code == 200:
                    rewritten = (resp.json().get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
                    if rewritten and rewritten != query:
                        logger.info("[QueryRewrite] OpenRouter (%s): '%s' → '%s'", or_model, query, rewritten)
                        return rewritten
            except Exception as e:
                logger.warning("[QueryRewrite] OpenRouter %s failed: %s", or_model, e)

    # LLM #1: Groq
    if config.GROQ_API_KEY:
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
                    "temperature": 0.1,
                    "max_tokens": 128,
                },
                timeout=(10, 30),
            )
            if resp.status_code == 200:
                rewritten = resp.json()["choices"][0]["message"]["content"].strip()
                if rewritten and rewritten != query:
                    logger.info("[QueryRewrite] Groq: '%s' → '%s'", query, rewritten)
                    return rewritten
        except Exception as e:
            logger.warning("[QueryRewrite] Groq failed: %s", e)

    # LLM #2: Gemini
    if config.GEMINI_API_KEY:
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
                json={"contents": contents, "generationConfig": {"temperature": 0.1, "maxOutputTokens": 128}},
                timeout=(10, 30),
            )
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    rewritten = candidates[0]["content"]["parts"][0]["text"].strip()
                    if rewritten and rewritten != query:
                        logger.info("[QueryRewrite] Gemini: '%s' → '%s'", query, rewritten)
                        return rewritten
        except Exception as e:
            logger.warning("[QueryRewrite] Gemini failed: %s", e)

    # LLM #3: Ollama
    read_timeout = min(max(int(config.OLLAMA_TIMEOUT), 30), 60)
    try:
        resp = requests.post(
            f"{config.OLLAMA_URL}/api/generate",
            json={
                "model": config.OLLAMA_SUMMARIZE_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 128, "top_p": 0.9},
            },
            timeout=(10, read_timeout),
        )
        if resp.status_code == 200:
            rewritten = resp.json().get("response", "").strip()
            if rewritten and rewritten != query:
                logger.info("[QueryRewrite] Ollama: '%s' → '%s'", query, rewritten)
                return rewritten
    except Exception as e:
        logger.warning("[QueryRewrite] Ollama failed: %s", e)

    return None


# ============================================================
# Public API
# ============================================================

def rewrite_query(query: str, history: List[Dict]) -> str:
    """Rewrite multi-turn query thành standalone query.

    Pipeline:
      1. Check nếu query đã standalone (không có pronoun) → skip hết
      2. Rule-based rewrite (fast, no LLM)
      3. LLM rewrite nếu rule-based không đủ
      4. Fallback: nguyên gốc query

    Args:
        query: câu hỏi hiện tại
        history: list of {"role": "user"|"assistant", "content": "..."}

    Returns:
        Standalone query (đã rewrite hoặc nguyên gốc)
    """
    if not history:
        return query

    # Chỉ rewrite nếu có > 1 turn (tức có lịch sử user messages)
    user_turns = sum(1 for m in history if m.get("role") == "user")
    if user_turns < 1:
        return query

    # Quick check: nếu query không chứa pronoun/anaphoric → skip hết (tiết kiệm LLM call)
    query_lower = query.lower().strip()
    has_pronoun = any(p in query_lower for p in _PRONOUNS_VI)
    if not has_pronoun:
        logger.debug("[QueryRewrite] No pronouns detected, skipping rewrite: '%s'", query[:50])
        return query

    # 1. Rule-based (fast)
    rule_result = rewrite_rule_based(query, history)
    if rule_result:
        return rule_result

    # 2. LLM-based (accurate, nhưng tốn thời gian)
    llm_result = rewrite_llm(query, history)
    if llm_result:
        return llm_result

    # 3. Fallback
    return query


# ============================================================
# Medical Synonym Query Expansion (Task 2.8 / Harness Step 2)
# ============================================================

_SYNONYMS_CACHE: Optional[Dict[str, List[str]]] = None


def _load_medical_synonyms() -> Dict[str, List[str]]:
    global _SYNONYMS_CACHE
    if _SYNONYMS_CACHE is not None:
        return _SYNONYMS_CACHE
    import json
    from pathlib import Path
    path = Path(__file__).parent.parent / "config" / "medical_synonyms.json"
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        _SYNONYMS_CACHE = {
            k.lower(): [s.lower() for s in v if isinstance(s, str)]
            for k, v in raw.items()
            if isinstance(v, list)
        }
    except Exception as e:
        logger.warning("[QueryRewrite] Failed to load medical_synonyms.json: %s", e)
        _SYNONYMS_CACHE = {}
    return _SYNONYMS_CACHE


_VN_CHARS_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡ"
    r"ùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)


def _is_vietnamese_term(s: str) -> bool:
    """Return True if term contains Vietnamese diacritics or is a known Vietnamese phrase."""
    if _VN_CHARS_RE.search(s):
        return True
    # Pure ASCII abbreviations / English terms ("lesion", "atelectasis", "tdmf", "vp") hurt VN e5-large
    return False


def rewrite(query: str, use_llm: bool = False, max_variants: int = 3) -> List[str]:
    """Expand a single query into synonym variants for multi-query RRF retrieval.

    Loads `config/medical_synonyms.json`, matches longest clinical phrases first
    (both canonical keys and reverse synonym lookup), and returns up to
    `max_variants` distinct queries starting with the original query.
    For Vietnamese queries, filters out pure-English/abbreviation expansions that
    degrade fine-tuned Vietnamese e5-large rankings.
    """
    q = (query or "").strip()
    if not q:
        return []

    synonyms = _load_medical_synonyms()
    if not synonyms:
        return [q]

    q_lower = q.lower()
    is_vn_query = _is_vietnamese_term(q_lower)
    variants: List[str] = [q]
    seen = {q_lower}

    # Build lookup pairs sorted longest-phrase-first so specific terms
    # ("sỏi đường tiết niệu", "tích tụ dịch khoang màng phổi") beat short words ("phổi").
    match_pairs = []
    for canonical, syns in synonyms.items():
        if len(canonical) >= 4:
            match_pairs.append((canonical, syns))
        for s in syns:
            if len(s) >= 5 and s not in synonyms:
                match_pairs.append((s, [canonical] + [x for x in syns if x != s]))

    match_pairs.sort(key=lambda item: len(item[0]), reverse=True)

    for term, replacements in match_pairs:
        if len(variants) >= max_variants:
            break
        if re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', q_lower):
            for rep in replacements:
                if len(variants) >= max_variants:
                    break
                if rep == term or rep in q_lower:
                    continue
                if is_vn_query and not _is_vietnamese_term(rep):
                    continue
                new_q = re.sub(
                    r'(?<!\w)' + re.escape(term) + r'(?!\w)',
                    rep,
                    q_lower,
                    count=1,
                ).strip()
                if new_q and new_q not in seen:
                    seen.add(new_q)
                    variants.append(new_q)

    return variants

