import os
import sys
import json
import hmac
import time
import base64
import hashlib
import logging
import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv, dotenv_values

# Add local path and append backend-v2 to avoid shadowing local folders (like api/)
sys.path.insert(0, os.path.dirname(__file__))
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend-v2"))

from api.chat_router import router as chat_router
from api.upload_router import router as upload_router
from hybrid.llm_stream import (
    USE_OPENROUTER, OPENROUTER_MODELS,
    USE_GROQ, GROQ_MODEL,
    USE_GEMINI, GEMINI_MODEL,
    get_circuit_status,
)
from utils.database import init_db
from utils.models import get_embedding_model, get_knowledge_graph

load_dotenv()
log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")

API_KEY = os.getenv("API_KEY", "")
_backend_env = dotenv_values(os.path.join(os.path.dirname(__file__), "..", "backend-v2", ".env"))
JWT_SECRET = os.getenv("JWT_SECRET") or _backend_env.get("JWT_SECRET", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

def _verify_jwt(token: str) -> dict | None:
    """Verify HS256 access JWT issued by backend-v2."""
    if not JWT_SECRET:
        return None
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
        sig = base64.urlsafe_b64decode(parts[2] + "=" * (-len(parts[2]) % 4))
        expected = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        if payload.get("type") != "access" or payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None

app = FastAPI(
    title="PACS RAG Chatbot (Hybrid + Graph)",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "https://pacs.noace.dev",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def auth_middleware(request, call_next):
    if request.url.path == "/health" or request.method == "OPTIONS":
        return await call_next(request)
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return JSONResponse(status_code=401, content={"detail": "Authentication required"})
    token = auth[7:]
    if API_KEY and token == API_KEY:
        return await call_next(request)
    payload = _verify_jwt(token)
    if not payload:
        return JSONResponse(status_code=401, content={"detail": "Invalid or expired token"})
    if request.url.path.startswith("/upload/") and payload.get("role") not in ("admin", "doctor", "technician"):
        return JSONResponse(status_code=403, content={"detail": "Insufficient permissions"})
    return await call_next(request)

@app.get("/health")
async def health():
    from harness.tools import get_tool_registry
    active_model = (
        OPENROUTER_MODELS[0] if (USE_OPENROUTER and OPENROUTER_MODELS)
        else GROQ_MODEL if USE_GROQ
        else GEMINI_MODEL if USE_GEMINI
        else OLLAMA_MODEL
    )
    reg = get_tool_registry()
    return {
        "status": "ok",
        "model": active_model,
        "rag": "agentic-harness-7-pillar (memory+tools+mcp+graph+hybrid+verifier)",
        "tools_registered": [s.name for s in reg.list_specs()],
        "circuit_breaker": get_circuit_status(),
    }


@app.get("/api/harness/tools")
async def list_harness_tools():
    """List registered read-only clinical tools (MCP schema format)."""
    from harness.tools import get_tool_registry
    reg = get_tool_registry()
    return {
        "count": len(reg.list_specs()),
        "tools": reg.list_mcp_tools(),
    }


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    """JSON-RPC 2.0 Model Context Protocol endpoint (tools/list, tools/call, resources/read)."""
    from harness.mcp_server import handle_mcp_request
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
        )
    resp = handle_mcp_request(payload)
    if resp is None:
        return JSONResponse(status_code=204, content=None)
    return resp

# Include routers
app.include_router(chat_router, prefix="/api/chat", tags=["Chat"])
# upload router has /upload prefix mapped already in the router definitions
app.include_router(upload_router, tags=["Upload"])

if __name__ == "__main__":
    import uvicorn
    init_db()
    
    # Preload models, BM25 index & diacritics dict so first user query has zero cold-start
    get_embedding_model()
    get_knowledge_graph()
    try:
        from hybrid.pdf_search import _pdf_retriever
        _pdf_retriever.build_index()
    except Exception as e:
        log.warning(f"BM25 preload skipped: {e}")
    try:
        from core.embeddings import restore_diacritics
        restore_diacritics("benh cam cum")
    except Exception as e:
        log.warning(f"Diacritics dict preload skipped: {e}")
    
    # Check Ollama
    try:
        r = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5.0)
        if r.status_code == 200:
            log.info(f"Ollama OK: {[m['name'] for m in r.json().get('models', [])]}")
    except Exception:
        log.warning("Ollama not running!")
        
    uvicorn.run(app, host="127.0.0.1", port=8001)
