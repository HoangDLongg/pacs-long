import os
from dotenv import load_dotenv

load_dotenv()

# Database
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "pacs_db")
DB_USER = os.getenv("DB_USER", "pacs_user")
DB_PASS = os.getenv("DB_PASS", "pacs_pass")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Orthanc
ORTHANC_URL = os.getenv("ORTHANC_URL", "http://localhost:8042")

# JWT
JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise ValueError("JWT_SECRET phải được thiết lập trong .env với độ dài ít nhất 32 ký tự (khuyến nghị 64+)")

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# OLLAMA
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_SUMMARIZE_MODEL = os.getenv("OLLAMA_SUMMARIZE_MODEL", "qwen2.5-coder:7b")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))

# OPENROUTER — primary cloud LLM
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODELS = [m.strip() for m in os.getenv(
    "OPENROUTER_MODELS",
    "nvidia/nemotron-3-ultra-550b-a55b:free,nvidia/nemotron-3.5-lightning:free,nvidia/nemotron-3.5-super-vl:free,openrouter/free"
).split(",") if m.strip()]

# GROQ — fallback LLM #1
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3-32b")

# GEMINI — fallback LLM #2
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# NL2SQL — deprecated in v2 (security: LLM không sinh SQL trên DB y tế)
NL2SQL_ENABLED = os.getenv("NL2SQL_ENABLED", "false").lower() == "true"

# Embedding model — intfloat/multilingual-e5-large (bản gốc)
# Benchmark: nDCG@10=0.904, MRR=0.944 trên 75 báo cáo y khoa tiếng Việt
# Nếu có fine-tuned model, set EMBEDDING_MODEL trong .env
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-large")

# Reranker (Task 2.7 + Cải tiến 5)
# Lightweight model (MiniLM-L-6): ~80MB, CPU <300ms → enabled by default
# RERANK_MODEL=lightweight|full (default: lightweight)
RERANK_ENABLED = os.getenv("RERANK_ENABLED", "true").lower() == "true"
RERANK_MODEL = os.getenv("RERANK_MODEL", "lightweight")

# App settings
APP_ENV = os.getenv("APP_ENV", "development")
DEBUG = APP_ENV == "development"
ALLOWED_ORIGINS = [origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")]