import os
import json
import logging
import asyncio
import httpx
import random

from dotenv import load_dotenv
load_dotenv()

log = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
USE_OLLAMA = os.getenv("USE_OLLAMA", "true").lower() == "true"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_API_KEYS = [k.strip() for k in os.getenv("GEMINI_API_KEY", "").split(",") if k.strip()]
USE_GEMINI = os.getenv("USE_GEMINI", "true").lower() == "true" and len(GEMINI_API_KEYS) > 0

def get_random_gemini_key():
    return random.choice(GEMINI_API_KEYS) if GEMINI_API_KEYS else ""

GROQ_API_KEYS = [k.strip() for k in os.getenv("GROQ_API_KEY", "").split(",") if k.strip()]
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3-32b")
USE_GROQ = os.getenv("USE_GROQ", "true").lower() == "true" and len(GROQ_API_KEYS) > 0


def get_random_groq_key() -> str:
    return random.choice(GROQ_API_KEYS) if GROQ_API_KEYS else ""


def _is_groq_key_rotatable(err: str) -> bool:
    err_l = err.lower()
    return any(x in err_l for x in ("429", "403", "401", "rate", "quota", "limit"))
# Groq 413 = payload quá lớn — giữ input nhỏ hơn Gemini/Ollama
GROQ_MAX_CTX_CHARS = int(os.getenv("GROQ_MAX_CTX_CHARS", "10000"))
GROQ_MAX_HISTORY_CHARS = int(os.getenv("GROQ_MAX_HISTORY_CHARS", "1500"))
LLM_MAX_HISTORY_CHARS = int(os.getenv("LLM_MAX_HISTORY_CHARS", "3000"))
GROQ_MAX_OUTPUT_TOKENS = int(os.getenv("GROQ_MAX_OUTPUT_TOKENS", "2048"))
LLM_MAX_CTX_CHARS = int(os.getenv("LLM_MAX_CTX_CHARS", "30000"))

def get_active_model_name() -> str:
    """Return the name of the LLM model that will be used."""
    if USE_GROQ: return f"Groq ({GROQ_MODEL})"
    if USE_GEMINI: return f"Gemini ({GEMINI_MODEL})"
    return f"Ollama ({OLLAMA_MODEL})"

SYSTEM_PROMPT = """Bạn là một chuyên gia y tế giàu kinh nghiệm nhưng đang trò chuyện thân mật như một người bạn đồng nghiệp với người dùng. 

# NGUYÊN TẮC CỐT LÕI:
1. **Xưng hô thân thiện:** Xưng "mình" và gọi người dùng là "bạn" hoặc "cậu". Giọng văn tự nhiên, mạch lạc như hai người bạn đang bàn về một ca bệnh.
2. **Trình bày:** Tuyệt đối KHÔNG gạch đầu dòng, KHÔNG đánh số (1, 2, 3), KHÔNG kẻ bảng, KHÔNG dùng format báo cáo khô khan. Hãy kể lại thông tin dưới dạng đoạn văn trôi chảy, mạch lạc.
3. **Chuẩn xác y khoa:** Dù nói chuyện thân thiện nhưng kiến thức y khoa phải chuẩn xác 100%.

# BẮT BUỘC KHI TRẢ LỜI (NẾU CÓ DỮ LIỆU PACS):
- Nếu ngữ cảnh ghi "kiến thức lâm sàng" hoặc không có tên bệnh nhân/c báo cáo cụ thể: trả lời thuần kiến thức y khoa, KHÔNG bịa tên bệnh nhân từ hệ thống.
- **Phân tích AI:** Tùy thuộc vào dữ liệu được cung cấp, nếu BẠN THẤY RÕ MỤC "PHÂN TÍCH AI:" trong phần dữ liệu, bạn mới được phép báo cáo lại kết quả AI dự đoán kèm tỷ lệ %. NẾU KHÔNG CÓ MỤC ĐÓ, TUYỆT ĐỐI KHÔNG ĐƯỢC TỰ BỊA RA XÁC SUẤT HOẶC PHẦN TRĂM DỰ ĐOÁN NÀO CẢ.
- **Tài liệu PDF/TXT:** Nếu có sử dụng thông tin từ BÁO CÁO PDF/TXT hoặc TÀI LIỆU Y KHOA ĐÍNH KÈM, BẮT BUỘC phải trích dẫn tên file (VD: "Nguồn: lao_phoi.txt" hoặc "Nguồn: abc.pdf") và tóm tắt nội dung một cách tự nhiên.
- **Dẫn chứng bệnh nhân:** Dẫn dắt tự nhiên khi có dữ liệu PACS hoặc tài liệu liên quan.

Hãy bắt đầu câu trả lời một cách tự nhiên và ấm áp nhất nhé!"""


def _trim_text(text: str, max_chars: int, label: str = "context") -> str:
    if not text or len(text) <= max_chars:
        return text or ""
    cut = text[:max_chars].rfind("\n")
    if cut > max_chars * 0.6:
        trimmed = text[:cut] + f"\n...({label} đã cắt bớt)"
    else:
        trimmed = text[:max_chars] + f"\n...({label} đã cắt bớt)"
    log.info(f"[LLM] Trim {label}: {len(text)} → {len(trimmed)} chars")
    return trimmed


def _build_user_msg(question: str, context: str, history: str = "") -> str:
    history_block = f"=== LỊCH SỬ TRÒ CHUYỆN ===\n{history}\n\n" if history else ""
    return f"{history_block}=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {question}"


async def ask_gemini_stream(question: str, context: str, history: str = ""):
    """Stream response from Gemini 2.5 Flash."""
    try:
        from google import genai
        from google.genai import types
        
        client = genai.Client(api_key=get_random_gemini_key())
        user_msg = _build_user_msg(question, context, history)
        
        def _gemini_generate():
            response = client.models.generate_content_stream(
                model=GEMINI_MODEL,
                contents=user_msg,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=1024,
                    temperature=0.3,
                )
            )
            chunks = []
            for chunk in response:
                if chunk.text:
                    chunks.append(chunk.text)
            return chunks
        
        chunks = await asyncio.to_thread(_gemini_generate)
        
        chunk_count = 0
        for text in chunks:
            chunk_count += 1
            yield text
            
    except Exception as e:
        log.error(f"[Gemini] Error: {e}")
        raise


async def ask_ollama_stream(question: str, context: str, history: str = ""):
    """Stream response from Ollama."""
    user_msg = _build_user_msg(question, context, history)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n/no_think"},
        {"role": "user", "content": user_msg},
    ]
    
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0, read=30.0)) as client:
            async with client.stream("POST", f"{OLLAMA_BASE_URL}/api/chat",
                                     json={"model": OLLAMA_MODEL, "messages": messages, "stream": True,
                                           "options": {"num_predict": 1024}}) as resp:
                log.info(f"[Ollama] Connected, status={resp.status_code}")
                chunk_count = 0

                async def iter_with_timeout(aiter, timeout=30.0):
                    while True:
                        try:
                            item = await asyncio.wait_for(aiter.__anext__(), timeout=timeout)
                            yield item
                        except StopAsyncIteration:
                            break
                        except asyncio.TimeoutError:
                            log.warning(f"[Ollama] No data for {timeout}s, aborting stream")
                            return

                async for line in iter_with_timeout(resp.aiter_lines(), timeout=30.0):
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if "message" in data and "content" in data["message"]:
                                content = data["message"]["content"]
                                chunk_count += 1
                                yield content
                        except json.JSONDecodeError:
                            continue
    except httpx.ReadTimeout:
        log.error("[Ollama] Timeout!")
        yield "\n\n[Timeout: LLM phản hồi quá chậm]"
    except Exception as e:
        log.error(f"[Ollama] Error: {e}")
        raise


async def ask_groq_stream(user_msg: str, max_output_tokens: int = None, api_key: str = None):
    """Stream response from Groq API."""
    max_output_tokens = max_output_tokens or GROQ_MAX_OUTPUT_TOKENS
    api_key = api_key or get_random_groq_key()
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        "max_tokens": max_output_tokens,
        "temperature": 0.3,
        "stream": True,
    }
    if "qwen3" in GROQ_MODEL.lower():
        payload["reasoning_effort"] = "none"

    log.info(f"[Groq] Request size: system={len(SYSTEM_PROMPT)} user={len(user_msg)} chars")

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0, read=30.0)) as client:
            async with client.stream(
                "POST",
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            ) as resp:
                log.info(f"[Groq] Connected, status={resp.status_code}")
                if resp.status_code != 200:
                    body = await resp.aread()
                    log.error(f"[Groq] Error {resp.status_code}: {body[:500]}")
                    raise Exception(f"Groq API error: {resp.status_code}")
                
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue
    except Exception as e:
        log.error(f"[Groq] Error: {e}")
        raise


async def ask_llm_stream(question: str, context: str, history: str = ""):
    """Main LLM entry point - uses Groq > Gemini > Ollama."""
    context = _trim_text(context, LLM_MAX_CTX_CHARS, "context")
    history_for_llm = _trim_text(history, LLM_MAX_HISTORY_CHARS, "history") if history else ""
    history_groq = _trim_text(history, GROQ_MAX_HISTORY_CHARS, "history") if history else ""

    groq_context = _trim_text(context, GROQ_MAX_CTX_CHARS, "groq_context")
    user_msg_groq = _build_user_msg(question, groq_context, history_groq)

    if USE_GROQ:
        groq_attempts = [
            ("normal", user_msg_groq),
            ("compact", _build_user_msg(
                question,
                _trim_text(context, max(4000, GROQ_MAX_CTX_CHARS // 2), "groq_retry"),
                _trim_text(history, 800, "history") if history else "",
            )),
        ]
        for label, user_msg in groq_attempts:
            keys = GROQ_API_KEYS[:]
            random.shuffle(keys)
            retry_compact = False
            groq_gave_up = False
            for key_i, api_key in enumerate(keys):
                try:
                    log.info(
                        f"[Groq] Attempt: {label} key {key_i + 1}/{len(keys)} "
                        f"({len(user_msg)} chars)"
                    )
                    async for chunk in ask_groq_stream(user_msg, api_key=api_key):
                        yield chunk
                    return
                except Exception as e:
                    err = str(e)
                    if "413" in err:
                        if label == "normal":
                            retry_compact = True
                        log.warning(
                            f"[Groq] 413 payload too large — "
                            f"{'retry compact' if label == 'normal' else 'giving up'}"
                        )
                        groq_gave_up = True
                        break
                    if _is_groq_key_rotatable(err) and key_i < len(keys) - 1:
                        log.warning(f"[Groq] Key {key_i + 1}/{len(keys)} limited, rotating")
                        continue
                    groq_gave_up = True
                    log.warning(f"[Fallback] Groq failed ({label}): {e}")
                    break
            if retry_compact:
                continue
            if groq_gave_up:
                break

    if USE_GEMINI:
        try:
            async for chunk in ask_gemini_stream(question, context, history_for_llm):
                yield chunk
            return
        except Exception as e:
            log.warning(f"[Fallback] Gemini failed, switching to Ollama: {e}")
            
    if USE_OLLAMA:
        async for chunk in ask_ollama_stream(question, context, history_for_llm):
            yield chunk
        return
        
    yield "Xin lỗi, hiện tại không có mô hình AI nào (Groq/Gemini/Ollama) khả dụng."
