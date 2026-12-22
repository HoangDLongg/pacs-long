"""Handler cho intent PDF_QUERY và GENERAL — Multi-LLM (Groq → Gemini → Ollama) cho PDF và câu hỏi chung."""

import logging
import os
from typing import Any, Dict

logger = logging.getLogger(__name__)


async def _llm_generate(prompt: str, system_prompt: str = "", temperature: float = 0.5, num_predict: int = 300) -> str:
    """Multi-LLM generate: Groq → Gemini → Ollama. Trả về text hoặc rỗng."""
    import httpx

    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    openrouter_models = [m.strip() for m in os.getenv(
        "OPENROUTER_MODELS",
        "nvidia/nemotron-3-ultra-550b-a55b:free,nvidia/nemotron-3.5-lightning:free,openrouter/free"
    ).split(",") if m.strip()]
    groq_key = os.getenv("GROQ_API_KEY", "")
    groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    # LLM #0: OpenRouter
    if openrouter_key:
        for or_model in openrouter_models:
            try:
                async with httpx.AsyncClient(timeout=35.0) as client:
                    resp = await client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {openrouter_key}",
                            "Content-Type": "application/json",
                            "HTTP-Referer": "https://pacs.noace.dev",
                            "X-Title": "PACS++ Mini",
                        },
                        json={
                            "model": or_model,
                            "messages": messages,
                            "temperature": temperature,
                            "max_tokens": max(num_predict, 512),
                            "reasoning": {"effort": "low"},
                        },
                    )
                    if resp.status_code == 200:
                        text = (resp.json().get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
                        if text:
                            logger.info("[PDF] OpenRouter (%s) OK (%d chars)", or_model, len(text))
                            return text
            except Exception as e:
                logger.warning("[PDF] OpenRouter %s failed: %s", or_model, e)

    # LLM #1: Groq
    if groq_key:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {groq_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": groq_model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": num_predict,
                    },
                )
                if resp.status_code == 200:
                    text = resp.json()["choices"][0]["message"]["content"].strip()
                    if text:
                        logger.info("[PDF] Groq OK (%d chars)", len(text))
                        return text
        except Exception as e:
            logger.warning("[PDF] Groq failed: %s", e)

    # LLM #2: Gemini
    if gemini_key:
        try:
            gemini_url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{gemini_model}:generateContent?key={gemini_key}"
            )
            contents = []
            for m in messages:
                role = "model" if m["role"] == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": m["content"]}]})
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    gemini_url,
                    headers={"Content-Type": "application/json"},
                    json={"contents": contents, "generationConfig": {"temperature": temperature, "maxOutputTokens": num_predict}},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0]["content"]["parts"][0]["text"].strip()
                        if text:
                            logger.info("[PDF] Gemini OK (%d chars)", len(text))
                            return text
        except Exception as e:
            logger.warning("[PDF] Gemini failed: %s", e)

    # LLM #3: Ollama
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{ollama_url}/api/generate",
                json={
                    "model": ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": temperature, "num_predict": num_predict},
                },
            )
            response.raise_for_status()
            result = response.json()
            text = result.get("response", "")
            if text:
                logger.info("[PDF] Ollama OK (%d chars)", len(text))
                return text
    except Exception as e:
        logger.warning("[PDF] Ollama failed: %s", e)

    return ""


async def handle_pdf_query(message: str, user_id: int, **kwargs) -> Dict[str, Any]:
    """Xử lý câu hỏi về PDF đã upload.

    Nhận pdf_text qua kwargs, dùng Ollama để trả lời dựa trên nội dung PDF.
    """
    pdf_text = kwargs.get("pdf_text", "")

    if not pdf_text:
        return {
            "answer": "Không có nội dung PDF để phân tích.",
            "studies": [],
        }

    try:
        prompt = f"""Bạn là trợ lý y tế. Hãy trả lời câu hỏi dựa trên nội dung PDF được cung cấp.

## Nội dung PDF

{pdf_text[:3000]}

## Câu hỏi

{message}

## Trả lời ngắn gọn bằng tiếng Việt:"""

        answer = await _llm_generate(prompt, temperature=0.3, num_predict=500)

        return {
            "answer": answer or "Không thể phân tích nội dung PDF.",
            "studies": [],
        }

    except Exception as e:
        logger.error("PDF query failed: %s", e)
        return {
            "answer": f"Lỗi phân tích PDF: {str(e)}",
            "studies": [],
        }


async def handle_general(message: str, user_id: int, **kwargs) -> Dict[str, Any]:
    """Xử lý câu hỏi chung bằng LLM (Ollama)."""
    try:
        prompt = f"""Bạn là trợ lý AI của hệ thống PACS (Picture Archiving and Communication System).
Hãy trả lời câu hỏi của người dùng một cách ngắn gọn và hữu ích.

## Câu hỏi

{message}

## Trả lời bằng tiếng Việt:"""

        answer = await _llm_generate(prompt, temperature=0.5, num_predict=300)

        return {
            "answer": answer or "Xin lỗi, tôi không thể trả lời câu hỏi này.",
            "studies": [],
        }

    except Exception as e:
        logger.error("General query failed: %s", e)
        return {
            "answer": f"Lỗi xử lý: {str(e)}",
            "studies": [],
        }
