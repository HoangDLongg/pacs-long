# PACS++ — Hướng dẫn Deploy (Task W3-02)

> Mục tiêu: Người mới deploy được trong ≤2h theo tài liệu này.

---

## 1. Prerequisites

| Phần mềm | Version | Ghi chú |
|-----------|---------|---------|
| Docker + Docker Compose | ≥24.0 | Cho PostgreSQL + Orthanc |
| Python | 3.12+ | Backend |
| Node.js | 20+ | Frontend build |
| Ollama | Latest | LLM local (gemma4:e4b) |
| Git | Latest | Clone repo |

**Hardware tối thiểu:** 8GB RAM, 20GB disk (model ~5GB), GPU tùy chọn (Ollama chạy CPU OK nhưng chậm).

---

## 2. Clone & Cấu hình

```powershell
git clone <repo_url>
cd pacs_rag_system
```

### 2.1 Tạo `.env` (backend-v2)

```bash
# backend-v2/.env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=pacs_db
DB_USER=pacs_user
DB_PASS=pacs_pass

JWT_SECRET=<RANDOM_64_CHAR_STRING>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

ORTHANC_URL=http://localhost:8042

OLLAMA_URL=http://localhost:11434
OLLAMA_SUMMARIZE_MODEL=gemma4:e4b
OLLAMA_TIMEOUT=120

EMBEDDING_MODEL=intfloat/multilingual-e5-large
RERANK_ENABLED=true

APP_ENV=production
ALLOWED_ORIGINS=https://your-domain.com
```

> ⚠️ **QUAN TRỌNG:** `JWT_SECRET` phải ≥64 ký tự ngẫu nhiên. Tạo bằng: `python -c "import secrets; print(secrets.token_hex(32))"`

---

## 3. Khởi động Infrastructure

```powershell
# PostgreSQL + Orthanc
docker compose up -d

# Verify
docker compose ps   # postgres + orthanc phải Running
```

### 3.1 Migrate Database

```powershell
cd backend-v2
psql -h localhost -U pacs_user -d pacs_db -f database/init_db.sql
```

---

## 4. Backend

```powershell
cd backend-v2
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt

# Seed dữ liệu ban đầu
python scripts/seed_data.py
python scripts/bulk_upload.py       # Upload DICOM
python scripts/seed_from_backup.py  # Seed 75 reports
python scripts/embed_existing.py    # Tạo embeddings

# Chạy backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

---

## 5. Ollama

```powershell
ollama serve
ollama pull gemma4:e4b

# Pre-warm models
cd backend-v2
python scripts/warm_models.py
```

---

## 6. Frontend

```powershell
cd frontend-react
npm install
npm run build

# Serve static build (production)
npx serve -s dist -l 3000
```

---

## 7. Reverse Proxy (HTTPS)

### Caddy (recommended)

```
# Caddyfile
your-domain.com {
    handle /api/* {
        reverse_proxy localhost:8000
    }
    handle {
        root * /path/to/frontend-react/dist
        file_server
        try_files {path} /index.html
    }
}
```

---

## 8. Cron Jobs

```powershell
# Daily 03:00 — cleanup expired tokens
schtasks /create /sc daily /st 03:00 /tn "PACS_TokenCleanup" `
  /tr "python scripts/cleanup_refresh_tokens.py"

# On startup — pre-warm models
schtasks /create /sc onstart /tn "PACS_Warmup" `
  /tr "python scripts/warm_models.py"
```

---

## 9. Verify Deploy

```powershell
# E2E smoke test
.\scripts\e2e_smoke.ps1
```

---

## 10. Accounts

| Username | Password | Role |
|----------|----------|------|
| admin | admin123 | admin |
| dr.nam | doctor123 | doctor |
| dr.lan | doctor123 | doctor |
| tech.hung | tech123 | technician |
| tech.mai | tech123 | technician |
| {PatientID} | {PatientID}@ | patient |

---

## 11. Rollback

```powershell
# Rollback database
python scripts/_full_rollback.py

# Rollback Orthanc
# (Orthanc data stored in Docker volume — docker compose down -v to reset)
```

---

## 12. Troubleshooting

| Vấn đề | Giải pháp |
|--------|-----------|
| Ollama timeout | Tăng `OLLAMA_TIMEOUT` trong .env, chạy `warm_models.py` |
| JWT_SECRET error | Đảm bảo ≥64 ký tự trong .env |
| DB connection refused | Kiểm tra Docker: `docker compose ps` |
| Embedding model download | Cần internet lần đầu (~2GB), sau đó cache local |
