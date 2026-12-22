"""
services/chatbot/llm_client.py — Multi-LLM Client cho PACS Chatbot

Fallback chain: Groq → Gemini → Ollama (local LLM).

Supports:
- Streaming (SSE) — Ollama only (Groq/Gemini streaming optional)
- Non-streaming — Groq → Gemini → Ollama
- JSON mode — Ollama only (structured output)
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, AsyncGenerator, Dict, List, Optional

import httpx

import config

log = logging.getLogger(__name__)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(text: str) -> str:
    """Strip control characters that break JSON serialization."""
    if not text:
        return text
    return _CONTROL_CHARS_RE.sub("", text)


async def generate_with_messages_stream(
    messages: List[Dict[str, Any]],
    temperature: float = 0.5,
    model: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Chat completion streaming — yield từng delta text."""
    safe: List[Dict] = []
    for m in messages:
        role = m.get("role", "user")
        content = _sanitize_text(str(m.get("content", "")))
        if content:
            safe.append({"role": role, "content": content})
    if not safe:
        return

    ollama_url = config.OLLAMA_URL
    ollama_model = model or config.OLLAMA_MODEL

    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream(
            "POST",
            f"{ollama_url}/api/chat",
            json={
                "model": ollama_model,
                "messages": safe,
                "stream": True,
                "options": {"temperature": temperature},
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "message" in data:
                            content = data["message"].get("content", "")
                            if content:
                                yield content
                    except json.JSONDecodeError:
                        continue


async def generate_stream(
    prompt: str,
    system: str = "",
    temperature: float = 0.5,
    model: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """
    Gọi Ollama với stream=True.
    Yield từng token (text) cho SSE.
    """
    messages: List[Dict] = []
    if system:
        messages.append({"role": "system", "content": _sanitize_text(system)})
    messages.append({"role": "user", "content": _sanitize_text(prompt)})

    ollama_url = config.OLLAMA_URL
    ollama_model = model or config.OLLAMA_MODEL

    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream(
            "POST",
            f"{ollama_url}/api/chat",
            json={
                "model": ollama_model,
                "messages": messages,
                "stream": True,
                "options": {"temperature": temperature},
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "message" in data:
                            content = data["message"].get("content", "")
                            if content:
                                yield content
                    except json.JSONDecodeError:
                        continue


async def generate_json_object(
    user_prompt: str,
    *,
    system: str = "",
    temperature: float = 0.1,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    """Gọi Ollama và parse response thành JSON object."""
    messages: List[Dict] = []
    if system:
        messages.append({"role": "system", "content": _sanitize_text(system)})
    messages.append({"role": "user", "content": _sanitize_text(user_prompt)})

    ollama_url = config.OLLAMA_URL
    ollama_model = model or config.OLLAMA_MODEL

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{ollama_url}/api/chat",
            json={
                "model": ollama_model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature},
                "format": "json",
            },
        )
        resp.raise_for_status()
        result = resp.json()
        content = result.get("message", {}).get("content", "")

    # Try to parse JSON
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Try to extract JSON from response
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            return json.loads(match.group())
        return {"raw": content, "error": "json_parse_failed"}


async def generate(
    prompt: str,
    *,
    system: str = "",
    temperature: float = 0.5,
    model: Optional[str] = None,
    max_tokens: int = 2048,
) -> str:
    """Multi-LLM generate: OpenRouter → Groq → Gemini → Ollama. Trả về text."""
    messages: List[Dict] = []
    if system:
        messages.append({"role": "system", "content": _sanitize_text(system)})
    messages.append({"role": "user", "content": _sanitize_text(prompt)})

    # LLM #0: OpenRouter
    if getattr(config, "OPENROUTER_API_KEY", ""):
        for or_model in getattr(config, "OPENROUTER_MODELS", []):
            try:
                async with httpx.AsyncClient(timeout=45.0) as client:
                    resp = await client.post(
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
                            "temperature": temperature,
                            "max_tokens": max(max_tokens, 512),
                            "reasoning": {"effort": "low"},
                        },
                    )
                    if resp.status_code == 200:
                        text = (resp.json().get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
                        if text:
                            return text
            except Exception as e:
                log.warning("[LLM] OpenRouter %s failed: %s", or_model, e)

    # LLM #1: Groq
    if config.GROQ_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {config.GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": config.GROQ_MODEL,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                )
                if resp.status_code == 200:
                    text = resp.json()["choices"][0]["message"]["content"].strip()
                    if text:
                        return text
        except Exception as e:
            log.warning("[LLM] Groq failed: %s", e)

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
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    gemini_url,
                    headers={"Content-Type": "application/json"},
                    json={"contents": contents, "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0]["content"]["parts"][0]["text"].strip()
                        if text:
                            return text
        except Exception as e:
            log.warning("[LLM] Gemini failed: %s", e)

    # LLM #3: Ollama
    ollama_url = config.OLLAMA_URL
    ollama_model = model or config.OLLAMA_MODEL
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            f"{ollama_url}/api/chat",
            json={
                "model": ollama_model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        )
        resp.raise_for_status()
        result = resp.json()
        return result.get("message", {}).get("content", "")
