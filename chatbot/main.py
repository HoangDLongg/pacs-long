import os
import sys
import logging
import httpx
import warnings
from contextlib import asynccontextmanager
warnings.filterwarnings("ignore")
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

# Add local path and append backend-v2 to avoid shadowing local folders (like api/)
sys.path.insert(0, os.path.dirname(__file__))
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend-v2"))

from api.chat_router import router as chat_router
from api.upload_router import session_router, upload_router
from utils.database import init_db
from utils.models import get_embedding_model, get_knowledge_graph

load_dotenv()
log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")

API_KEY = os.getenv("API_KEY", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")


def _startup():
    init_db()
    get_embedding_model()
    get_knowledge_graph()
    try:
        r = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5.0)
        if r.status_code == 200:
            log.info(f"Ollama OK: {[m['name'] for m in r.json().get('models', [])]}")
    except Exception:
        log.warning("Ollama not running!")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _startup()
    yield


app = FastAPI(title="PACS RAG Chatbot (Hybrid + Graph)", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.middleware("http")
async def auth_middleware(request, call_next):
    if request.url.path == "/health" or request.method == "OPTIONS":
        return await call_next(request)
    if API_KEY:
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or auth[7:] != API_KEY:
            return JSONResponse(status_code=401, content={"error": "Invalid API key"})
    return await call_next(request)

@app.get("/health")
async def health():
    return {"status": "ok", "model": OLLAMA_MODEL, "rag": "hybrid (vector+bm25+graph+pdf)"}

# Include routers
app.include_router(chat_router, prefix="/api/chat", tags=["Chat"])
app.include_router(session_router, prefix="/api/chat", tags=["Upload"])
app.include_router(upload_router, tags=["Upload"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
