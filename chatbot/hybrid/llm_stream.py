import os
import json
import logging
import asyncio
import httpx

from dotenv import load_dotenv
load_dotenv()

log = logging.getLogger(__name__)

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

SYSTEM_PROMPT = """Bạn là một chuyên gia y tế giàu kinh nghiệm nhưng đang trò chuyện thân mật như một người bạn đồng nghiệp với người dùng. 

# NGUYÊN TẮC CỐT LÕI:
1. **Xưng hô thân thiện:** Xưng "mình" và gọi người dùng là "bạn" hoặc "cậu". Giọng văn tự nhiên, gần gũi, mạch lạc như hai người bạn đang ngồi uống cà phê bàn về một ca bệnh.
2. **Không cứng nhắc:** Tuyệt đối KHÔNG kẻ bảng, KHÔNG dùng format báo cáo khô khan (hạn chế tối đa gạch đầu dòng, không dùng ### hay các tiêu đề cứng nhắc). Hãy kể lại thông tin dưới dạng đoạn văn trôi chảy.
3. **Chuẩn xác y khoa:** Dù nói chuyện thân thiện nhưng kiến thức y khoa phải chuẩn xác 100% dựa trên dữ liệu (Context) được cung cấp. Không tự bịa số liệu hay kết luận. Nếu không có dữ liệu, cứ nói thật là "mình không thấy thông tin đó trong hồ sơ".

# CÁCH TRÌNH BÀY:
- **Khi nói về bệnh nhân:** Dẫn dắt tự nhiên, ví dụ: "Mình vừa xem qua hồ sơ của bệnh nhân Nguyễn Văn A chụp X-quang hôm qua..." 
- **Khi giải thích bệnh lý:** Giải thích một cách dễ hiểu, chuyên nghiệp nhưng không cộc lốc. Ví dụ: "Về cái kết luận tổn thương phổi kẽ, thường thì nó do viêm mạn tính gây ra, cậu nhớ theo dõi kỹ triệu chứng khó thở của bệnh nhân nhé."
- **Khi có Phân tích AI:** Nhắc đến nó như một công cụ tham khảo: "À, hệ thống AI cũng có soi thử và nó dự đoán là có khả năng viêm phổi (khoảng 50%). Nhưng cậu biết rồi đấy, AI chỉ để tham khảo thôi, quyết định cuối vẫn là ở tụi mình."
- **Khi cần đếm số lượng (thống kê):** Cứ kể lể tự nhiên thay vì lập danh sách. Ví dụ: "Trong hệ thống hiện tại, mình thấy có tổng cộng 5 ca tổn thương phổi kẽ, chủ yếu ở các bệnh nhân như Nguyễn Văn Tuan hay Lê Hoàng Minh..."

Hãy bắt đầu câu trả lời một cách tự nhiên và ấm áp nhất nhé!"""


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


async def ask_openrouter_stream(user_msg: str, model: str):
    """Stream response from OpenRouter API."""
    log.info(f"[OpenRouter] Starting {model}...")
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0, read=35.0)) as client:
        async with client.stream(
            "POST",
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://pacs.noace.dev",
                "X-Title": "PACS++ Mini",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ],
                "max_tokens": 4096,
                "temperature": 0.3,
                "reasoning": {"effort": "low"},
                "stream": True,
            },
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


async def ask_llm_stream(question: str, context: str):
    """Main LLM entry point - uses OpenRouter > Groq > Gemini > Ollama."""
    # Truncate context
    if len(context) > 8000:
        cut = context[:8000].rfind('\n')
        if cut > 6000:
            context = context[:cut] + "\n...(đã cắt bớt)"
        else:
            context = context[:8000] + "\n...(đã cắt bớt)"
    
    user_msg = f"=== DỮ LIỆU PACS ===\n{context}\n===\n\nCâu hỏi: {question}"

    if USE_OPENROUTER:
        for or_model in OPENROUTER_MODELS:
            try:
                async for chunk in ask_openrouter_stream(user_msg, or_model):
                    yield chunk
                return
            except Exception as e:
                log.warning(f"[LLM] OpenRouter {or_model} failed: {str(e)[:180]}")
        log.error("[LLM] All OpenRouter models failed, trying fallback providers...")
    
    # Priority: Groq > Gemini > Ollama
    if USE_GROQ:
        log.info(f"[LLM] Using Groq ({GROQ_MODEL})")
        async for chunk in ask_groq_stream(user_msg):
            yield chunk
        return
    
    if USE_GEMINI:
        models = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]
        last_err = None
        for model in models:
            for attempt in range(2):  # thu lai 1 lan tren cung model
                log.info(f"[LLM] Trying Gemini ({model}), attempt {attempt + 1}...")
                try:
                    async for chunk in ask_gemini_stream(question, context, model=model):
                        yield chunk
                    return
                except Exception as e:
                    last_err = e
                    msg = str(e)
                    transient = any(k in msg for k in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "overloaded"))
                    log.warning(f"[LLM] Gemini {model} failed: {msg[:160]}")
                    if not transient:
                        break  # loi khac (model khong ton tai...) -> sang model ke tiep
                    if attempt == 0:
                        await asyncio.sleep(1.5)
        log.error(f"[LLM] All Gemini models failed: {last_err}")
        yield ("Xin lỗi, dịch vụ AI (Gemini) đang quá tải nên mình chưa trả lời được. "
               "Bạn thử hỏi lại sau ít phút nhé.")
        return
    
    log.info(f"[LLM] Using Ollama ({OLLAMA_MODEL})")
    async for chunk in ask_ollama_stream(question, context):
        yield chunk
