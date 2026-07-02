"""
LLM Service - Groq/Gemini/Ollama
Port: 8004
Dependencies: LLM APIs
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, AsyncGenerator
import uvicorn
import os
import logging
import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="LLM Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Models
class LLMRequest(BaseModel):
    prompt: str
    system_prompt: Optional[str] = None
    model: Optional[str] = None  # groq, gemini, ollama
    stream: bool = False
    max_tokens: int = 1024
    temperature: float = 0.7


class LLMResponse(BaseModel):
    response: str
    model_used: str
    tokens_used: int


# Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3-32b")
GEMINI_API_KEYS = [k.strip() for k in os.getenv("GEMINI_API_KEY", "").split(",") if k.strip()]
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

def get_random_gemini_key():
    return random.choice(GEMINI_API_KEYS) if GEMINI_API_KEYS else ""


# Health check
@app.get("/health")
async def health():
    return {"status": "ok", "service": "llm-service"}


# LLM endpoints
@app.post("/generate", response_model=LLMResponse)
async def generate(req: LLMRequest):
    """Generate text using LLM (non-streaming)"""
    try:
        # Try models in order: Groq -> Gemini -> Ollama
        models_to_try = []
        
        if req.model:
            models_to_try = [req.model]
        else:
            if GROQ_API_KEY:
                models_to_try.append("groq")
            if len(GEMINI_API_KEYS) > 0:
                models_to_try.append("gemini")
            models_to_try.append("ollama")
        
        for model in models_to_try:
            try:
                if model == "groq":
                    return await generate_groq(req)
                elif model == "gemini":
                    return await generate_gemini(req)
                elif model == "ollama":
                    return await generate_ollama(req)
            except Exception as e:
                logger.warning(f"[LLM] {model} failed: {e}")
                continue
        
        raise HTTPException(status_code=500, detail="All LLM models failed")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Generate error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def generate_groq(req: LLMRequest) -> LLMResponse:
    """Generate using Groq API"""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": req.system_prompt or "You are a helpful assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                "max_tokens": req.max_tokens,
                "temperature": req.temperature,
            },
            timeout=30.0,
        )
        
        if resp.status_code != 200:
            raise Exception(f"Groq API error: {resp.status_code} {resp.text}")
        
        data = resp.json()
        return LLMResponse(
            response=data["choices"][0]["message"]["content"],
            model_used=f"groq/{GROQ_MODEL}",
            tokens_used=data.get("usage", {}).get("total_tokens", 0),
        )


async def generate_gemini(req: LLMRequest) -> LLMResponse:
    """Generate using Gemini API"""
    from google import genai
    
    client = genai.Client(api_key=get_random_gemini_key())
    
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=req.prompt,
        config=genai.types.GenerateContentConfig(
            system_instruction=req.system_prompt or "You are a helpful assistant.",
            max_output_tokens=req.max_tokens,
            temperature=req.temperature,
        ),
    )
    
    return LLMResponse(
        response=response.text,
        model_used=f"gemini/{GEMINI_MODEL}",
        tokens_used=response.usage_metadata.total_token_count if response.usage_metadata else 0,
    )


async def generate_ollama(req: LLMRequest) -> LLMResponse:
    """Generate using Ollama API"""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": req.system_prompt or "You are a helpful assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                "stream": False,
                "options": {
                    "num_predict": req.max_tokens,
                    "temperature": req.temperature,
                },
            },
            timeout=60.0,
        )
        
        if resp.status_code != 200:
            raise Exception(f"Ollama API error: {resp.status_code} {resp.text}")
        
        data = resp.json()
        return LLMResponse(
            response=data["message"]["content"],
            model_used=f"ollama/{OLLAMA_MODEL}",
            tokens_used=data.get("eval_count", 0),
        )


@app.post("/generate/stream")
async def generate_stream(req: LLMRequest):
    """Generate text using LLM (streaming)"""
    try:
        # Try models in order
        if GROQ_API_KEY:
            return StreamingResponse(
                stream_groq(req),
                media_type="text/event-stream",
            )
        elif len(GEMINI_API_KEYS) > 0:
            return StreamingResponse(
                stream_gemini(req),
                media_type="text/event-stream",
            )
        else:
            return StreamingResponse(
                stream_ollama(req),
                media_type="text/event-stream",
            )
    except Exception as e:
        logger.error(f"Stream error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def stream_groq(req: LLMRequest) -> AsyncGenerator[str, None]:
    """Stream from Groq"""
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": req.system_prompt or "You are a helpful assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                "max_tokens": req.max_tokens,
                "temperature": req.temperature,
                "stream": True,
            },
            timeout=30.0,
        ) as resp:
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        import json
                        chunk = json.loads(data)
                        content = chunk["choices"][0]["delta"].get("content", "")
                        if content:
                            yield f"data: {json.dumps({'content': content})}\n\n"
                    except:
                        pass


async def stream_gemini(req: LLMRequest) -> AsyncGenerator[str, None]:
    """Stream from Gemini"""
    from google import genai
    from google.genai import types
    import json
    
    client = genai.Client(api_key=get_random_gemini_key())
    
    for chunk in client.models.generate_content_stream(
        model=GEMINI_MODEL,
        contents=req.prompt,
        config=genai.types.GenerateContentConfig(
            system_instruction=req.system_prompt or "You are a helpful assistant.",
            max_output_tokens=req.max_tokens,
            temperature=req.temperature,
        ),
    ):
        if chunk.text:
            yield f"data: {json.dumps({'content': chunk.text})}\n\n"


async def stream_ollama(req: LLMRequest) -> AsyncGenerator[str, None]:
    """Stream from Ollama"""
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": req.system_prompt or "You are a helpful assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                "stream": True,
                "options": {
                    "num_predict": req.max_tokens,
                    "temperature": req.temperature,
                },
            },
            timeout=60.0,
        ) as resp:
            import json
            async for line in resp.aiter_lines():
                try:
                    data = json.loads(line)
                    content = data.get("message", {}).get("content", "")
                    if content:
                        yield f"data: {json.dumps({'content': content})}\n\n"
                except:
                    pass


@app.get("/models")
async def list_models():
    """List available LLM models"""
    models = []
    
    if GROQ_API_KEY:
        models.append({"name": f"groq/{GROQ_MODEL}", "status": "available"})
    if len(GEMINI_API_KEYS) > 0:
        models.append({"name": f"gemini/{GEMINI_MODEL}", "status": "available"})
    models.append({"name": f"ollama/{OLLAMA_MODEL}", "status": "available"})
    
    return {"models": models}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
