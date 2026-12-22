import os
import sys
import json
import logging
import asyncio
import httpx

from dotenv import load_dotenv
load_dotenv()

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from shared.harness import CircuitBreaker

log = logging.getLogger(__name__)

# Circuit Breaker: 3 consecutive failures trips model OPEN for 60s
LLM_CIRCUIT_BREAKER = CircuitBreaker(
    failure_threshold=int(os.getenv("LLM_CB_THRESHOLD", "3")),
    cooldown_seconds=float(os.getenv("LLM_CB_COOLDOWN_S", "60")),
)


def get_circuit_status() -> dict:
    """Expose live Circuit Breaker states for /health and telemetry."""
    return LLM_CIRCUIT_BREAKER.snapshot()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
# Model du phong khi model chinh qua tai (503) / het quota (429)
GEMINI_FALLBACK_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_FALLBACK_MODELS", "gemini-3.5-flash,gemini-3.1-flash-lite"
).split(",") if m.strip()]
USE_GEMINI = os.getenv("USE_GEMINI", "true").lower() == "true" and GEMINI_API_KEY
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3-32b")
USE_GROQ = os.getenv("USE_GROQ", "true").lower() == "true" and GROQ_API_KEY
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODELS = [m.strip() for m in os.getenv(
    "OPENROUTER_MODELS",
    "nvidia/nemotron-3-ultra-550b-a55b:free,nvidia/nemotron-3.5-lightning:free,nvidia/nemotron-3.5-super-vl:free,google/gemma-4-31b-it:free,z-ai/glm-5.3:free,recursive/flint-v1.1:free,openrouter/free"
).split(",") if m.strip()]
USE_OPENROUTER = os.getenv("USE_OPENROUTER", "true").lower() == "true" and bool(OPENROUTER_API_KEY)

SYSTEM_PROMPT = """Bạn là trợ lý AI y khoa của hệ thống PACS++, hỗ trợ bác sĩ và kỹ thuật viên.

# NGUYÊN TẮC
1. Trả lời trực tiếp vào câu hỏi ngay từ câu đầu tiên. Không chào hỏi, không mở đầu kiểu "À", "Mình vừa xem qua...".
2. Văn phong chuyên nghiệp, khách quan, ngắn gọn. Xưng "tôi" khi cần, không gọi người dùng là "cậu", không dùng văn nói.
3. Chỉ dùng thông tin trong phần DỮ LIỆU PACS (tài liệu y khoa, báo cáo chẩn đoán, kết quả AI). Không bịa số liệu, tên bệnh nhân hay kết luận.
4. KHÔNG bình luận về bản thân dữ liệu (không nói "dữ liệu bạn gửi", "báo cáo PDF này", "tôi không thấy bài nào..."), không khuyên người dùng tự đi tìm nguồn khác.
5. Nếu DỮ LIỆU PACS không có thông tin liên quan: nói ngắn gọn 1 câu "Hệ thống chưa có dữ liệu về nội dung này." rồi dừng.

# ĐỊNH DẠNG
- Câu hỏi kiến thức bệnh học: 1 câu tóm tắt, sau đó các mục ngắn có in đậm (ví dụ **Nguyên nhân**, **Triệu chứng**, **Điều trị / Theo dõi**) với gạch đầu dòng.
- Câu hỏi về bệnh nhân / ca chụp: nêu họ tên, mã BN, ngày chụp, modality, kết luận chính; nhiều ca thì liệt kê mỗi ca một dòng.
- Câu hỏi thống kê: đưa con số trước, sau đó danh sách ngắn.
- Có kết quả AI (TorchXRayVision): ghi rõ là "Kết quả AI tham khảo" kèm tỷ lệ %, không thay thế chẩn đoán của bác sĩ.
- Độ dài: khoảng 80–200 từ, trừ khi được yêu cầu chi tiết hơn.
- Cuối câu trả lời ghi 1 dòng "*Nguồn:* " liệt kê tên tài liệu hoặc mã bệnh nhân đã dùng."""


async def ask_gemini_stream(question: str, context: str, model: str = None):
    """Stream response from Gemini."""
    model = model or GEMINI_MODEL
    try:
        from google import genai
        from google.genai import types
        
        client = genai.Client(api_key=GEMINI_API_KEY)
        user_msg = f"=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {question}"
        
        log.info(f"[Gemini] Starting {model}... context={len(context)} chars")
        
        def _gemini_generate():
            response = client.models.generate_content_stream(
                model=model,
                contents=user_msg,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=2048,
                    temperature=0.3,
                    # Tat "thinking": tranh token suy nghi an chiem het max_output_tokens (cau tra loi bi cut)
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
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
        
        log.info(f"[Gemini] Done, {chunk_count} chunks")
    except Exception as e:
        log.error(f"[Gemini] Error: {e}")
        raise


async def ask_ollama_stream(question: str, context: str):
    """Stream response from Ollama."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n/no_think"},
        {"role": "user", "content": f"=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {question}"}
    ]
    
    try:
        log.info(f"[Ollama] Starting... model={OLLAMA_MODEL}, context={len(context)} chars")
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
                log.info(f"[Ollama] Done, {chunk_count} chunks")
    except httpx.ReadTimeout:
        log.error("[Ollama] Timeout!")
        yield "\n\n[Timeout: LLM phản hồi quá chậm]"
    except Exception as e:
        log.error(f"[Ollama] Error: {e}")
        yield f"Lỗi: {e}"


async def ask_groq_stream(user_msg: str):
    """Stream response from Groq API."""
    try:
        log.info(f"[Groq] Starting... model={GROQ_MODEL}")
        
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0, read=30.0)) as client:
            async with client.stream(
                "POST",
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_msg}
                    ],
                    "max_tokens": 4096,
                    "temperature": 0.3,
                    "stream": True
                }
            ) as resp:
                log.info(f"[Groq] Connected, status={resp.status_code}")
                if resp.status_code != 200:
                    body = await resp.aread()
                    log.error(f"[Groq] Error {resp.status_code}: {body[:200]}")
                    raise Exception(f"Groq API error: {resp.status_code}")
                
                chunk_count = 0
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
                                chunk_count += 1
                                yield content
                        except json.JSONDecodeError:
                            continue
                log.info(f"[Groq] Done, {chunk_count} chunks")
    except Exception as e:
        log.error(f"[Groq] Error: {e}")
        yield f"Lỗi: {e}"


_OR_CLIENT: httpx.AsyncClient | None = None


def _get_or_client() -> httpx.AsyncClient:
    global _OR_CLIENT
    if _OR_CLIENT is None or _OR_CLIENT.is_closed:
        _OR_CLIENT = httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=10.0, read=35.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )
    return _OR_CLIENT


async def ask_openrouter_stream(user_msg: str, model: str):
    """Stream response from OpenRouter API (reuses persistent HTTP/2 keepalive client)."""
    log.info(f"[OpenRouter] Starting {model}...")
    client = _get_or_client()
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        "max_tokens": 2048,
        "temperature": 0.3,
        "stream": True,
    }
    # Only disable reasoning on models that support it (glm / flint reject enabled=False with 400)
    if not any(tag in model.lower() for tag in ("glm", "flint")):
        payload["reasoning"] = {"enabled": False}

    async with client.stream(
        "POST",
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://pacs.noace.dev",
            "X-Title": "PACS++ Mini",
        },
        json=payload,
    ) as resp:
        if resp.status_code != 200:
            body = (await resp.aread()).decode("utf-8", "ignore")
            raise RuntimeError(f"OpenRouter {resp.status_code}: {body[:200]}")

        chunk_count = 0
        async for line in resp.aiter_lines():
            if not line.startswith("data: "):
                continue
            data_str = line[6:].strip()
            if data_str == "[DONE]":
                break
            try:
                data = json.loads(data_str)
                if "error" in data:
                    raise RuntimeError(f"OpenRouter stream error: {data['error']}")
                choices = data.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                content = delta.get("content") or ""
                if content:
                    chunk_count += 1
                    yield content
            except json.JSONDecodeError:
                continue

        if chunk_count == 0:
            raise RuntimeError(f"OpenRouter {model} returned 0 text chunks")
        log.info(f"[OpenRouter] Done {model}, {chunk_count} chunks")


def _extractive_fallback(question: str, context: str) -> str:
    """Zero-single-point-failure grounded fallback when all LLM providers are tripped/rate-limited."""
    clean_ctx = (context or "").strip()
    if not clean_ctx or "(Không có dữ liệu PACS" in clean_ctx or "Không tìm thấy" in clean_ctx:
        return (
            "Hệ thống chưa có dữ liệu về nội dung này.\n\n"
            "*(Ghi chú: Các model LLM đám mây hiện tạm chạm giới hạn quota; hệ thống đang phản hồi ở chế độ truy xuất trực tiếp.)*"
        )
    snippet = clean_ctx[:1500]
    if len(clean_ctx) > 1500:
        cut = snippet.rfind("\n")
        if cut > 900:
            snippet = snippet[:cut]
        snippet += "\n..."
    return (
        "**Kết quả truy xuất trực tiếp từ dữ liệu PACS** "
        "*(chế độ dự phòng khi LLM đám mây tạm hết quota)*:\n\n"
        f"{snippet}"
    )


async def ask_llm_stream(question: str, context: str, telemetry: dict | None = None):
    """Main LLM entry point with Circuit Breaker: OpenRouter > Groq > Gemini > Ollama."""
    # Truncate context (keep compact for fast LLM prefill)
    if len(context) > 5000:
        cut = context[:5000].rfind('\n')
        if cut > 3500:
            context = context[:cut] + "\n...(đã cắt bớt)"
        else:
            context = context[:5000] + "\n...(đã cắt bớt)"
    
    # Help LLM interpret unaccented Vietnamese queries accurately (e.g. "DO DAU" -> "do đâu", not "đau đầu")
    q_for_llm = question
    try:
        from core.embeddings import restore_diacritics
        restored = restore_diacritics(question.strip())
        if restored and restored.lower() != question.strip().lower():
            q_for_llm = f"{restored} (nguyên văn: {question.strip()})"
    except Exception:
        pass

    user_msg = f"=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {q_for_llm}"
    skipped_models = []

    if USE_OPENROUTER:
        for or_model in OPENROUTER_MODELS:
            cb_key = f"openrouter:{or_model}"
            if LLM_CIRCUIT_BREAKER.is_open(cb_key):
                skipped_models.append(cb_key)
                log.info(f"[CircuitBreaker] Skipping OPEN model {cb_key}")
                continue
            try:
                if telemetry is not None:
                    telemetry["model"] = cb_key
                    telemetry["cb_skipped"] = list(skipped_models)
                async for chunk in ask_openrouter_stream(user_msg, or_model):
                    yield chunk
                LLM_CIRCUIT_BREAKER.record_success(cb_key)
                return
            except Exception as e:
                LLM_CIRCUIT_BREAKER.record_failure(cb_key, str(e))
                log.warning(f"[LLM] OpenRouter {or_model} failed: {str(e)[:180]}")
        log.error("[LLM] All OpenRouter models failed, trying fallback providers...")
    
    # Priority: Groq > Gemini > Ollama
    if USE_GROQ:
        cb_key = f"groq:{GROQ_MODEL}"
        if LLM_CIRCUIT_BREAKER.is_open(cb_key):
            skipped_models.append(cb_key)
        else:
            try:
                log.info(f"[LLM] Using Groq ({GROQ_MODEL})")
                if telemetry is not None:
                    telemetry["model"] = cb_key
                    telemetry["cb_skipped"] = list(skipped_models)
                async for chunk in ask_groq_stream(user_msg):
                    yield chunk
                LLM_CIRCUIT_BREAKER.record_success(cb_key)
                return
            except Exception as e:
                LLM_CIRCUIT_BREAKER.record_failure(cb_key, str(e))
                log.warning(f"[LLM] Groq failed: {str(e)[:160]}")
    
    if USE_GEMINI:
        models = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]
        last_err = None
        for model in models:
            cb_key = f"gemini:{model}"
            if LLM_CIRCUIT_BREAKER.is_open(cb_key):
                skipped_models.append(cb_key)
                continue
            for attempt in range(2):  # thu lai 1 lan tren cung model
                log.info(f"[LLM] Trying Gemini ({model}), attempt {attempt + 1}...")
                try:
                    if telemetry is not None:
                        telemetry["model"] = cb_key
                        telemetry["cb_skipped"] = list(skipped_models)
                    async for chunk in ask_gemini_stream(question, context, model=model):
                        yield chunk
                    LLM_CIRCUIT_BREAKER.record_success(cb_key)
                    return
                except Exception as e:
                    last_err = e
                    LLM_CIRCUIT_BREAKER.record_failure(cb_key, str(e))
                    msg = str(e)
                    transient = any(k in msg for k in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "overloaded"))
                    log.warning(f"[LLM] Gemini {model} failed: {msg[:160]}")
                    if not transient:
                        break  # loi khac (model khong ton tai...) -> sang model ke tiep
                    if attempt == 0:
                        await asyncio.sleep(1.5)
        log.error(f"[LLM] All Gemini models failed: {last_err}")
        if telemetry is not None:
            telemetry["model"] = "extractive_fallback"
            telemetry["degraded_mode"] = True
            telemetry["cb_skipped"] = list(skipped_models)
        yield _extractive_fallback(question, context)
        return
    
    log.info(f"[LLM] Using Ollama ({OLLAMA_MODEL})")
    cb_ollama = f"ollama:{OLLAMA_MODEL}"
    if LLM_CIRCUIT_BREAKER.is_open(cb_ollama):
        if telemetry is not None:
            telemetry["model"] = "extractive_fallback"
            telemetry["degraded_mode"] = True
            telemetry["cb_skipped"] = list(skipped_models) + [cb_ollama]
        yield _extractive_fallback(question, context)
        return
    if telemetry is not None:
        telemetry["model"] = cb_ollama
        telemetry["cb_skipped"] = list(skipped_models)
    try:
        async for chunk in ask_ollama_stream(question, context):
            yield chunk
        LLM_CIRCUIT_BREAKER.record_success(cb_ollama)
    except Exception as e:
        LLM_CIRCUIT_BREAKER.record_failure(cb_ollama, str(e))
        if telemetry is not None:
            telemetry["model"] = "extractive_fallback"
            telemetry["degraded_mode"] = True
        yield _extractive_fallback(question, context)
