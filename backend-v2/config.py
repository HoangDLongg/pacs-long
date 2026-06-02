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
# qwen2.5-coder:7b nhanh hon gemma4:e4b (~15s vs timeout/rong); doi trong .env neu can
OLLAMA_SUMMARIZE_MODEL = os.getenv("OLLAMA_SUMMARIZE_MODEL", "qwen2.5-coder:7b")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))

# NL2SQL — deprecated in v2 (security: LLM không sinh SQL trên DB y tế)
NL2SQL_ENABLED = os.getenv("NL2SQL_ENABLED", "false").lower() == "true"

# Embedding model — Fine-tuned e5-large-medical-vn (Task 1.H shipped)
# A/B result: MRR 1.000, margin +6x, nDCG +2.0%
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 "embedding_finetuning", "models", "e5-large-medical-vn")
)

# Reranker (Task 2.7)
# Disabled: bge-reranker-v2-m3 (568M) on CPU = ~5s/query (93% latency)
# Dense+BM25 hybrid đã đủ tốt, set RERANK_ENABLED=true trong .env nếu có GPU
RERANK_ENABLED = os.getenv("RERANK_ENABLED", "false").lower() == "true"

# App settings
APP_ENV = os.getenv("APP_ENV", "development")
DEBUG = APP_ENV == "development"
ALLOWED_ORIGINS = [origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")]