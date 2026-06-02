# 🏥 PACS++ — Hệ thống PACS tích hợp AI RAG Search

**Medical Imaging Management System with AI-Powered Intelligent Search**

> Hệ thống PACS mở rộng, tích hợp RAG (Retrieval-Augmented Generation) để hỗ trợ bác sĩ tìm kiếm và tra cứu kết quả chẩn đoán hình ảnh y tế thông minh.

---

## ✨ Tính năng chính

| Tính năng | Mô tả |
|---|---|
| 🔐 **4-Role Access Control** | Admin, Doctor, Technician, Patient — phân quyền đầy đủ |
| 🖼️ **DICOM Management** | Upload, lưu trữ, xem ảnh y tế (CT, MR, X-ray, MG) qua Orthanc |
| 📋 **Worklist** | Quản lý danh sách ca chụp với filter, sort, thống kê dashboard |
| 📝 **Diagnostic Reports** | Viết, sửa, xem báo cáo chẩn đoán + xuất PDF |
| 🧑 **Patient Portal** | Bệnh nhân xem lịch sử khám và kết quả của mình |
| 🔍 **RAG Hybrid Search** | Dense (pgvector) + BM25 Sparse + RRF Fusion + Reranker |
| 🧠 **RAG Generator** | LLM tóm tắt context + citation validation + grounding guard |
| 🛡️ **RAG Safety** | Từ chối câu hỏi chẩn đoán/điều trị + hallucination guard |
| 🇻🇳 **Diacritics Restoration** | Query không dấu → có dấu (dictionary + RoBERTa fallback) |
| 🎨 **Hospital Dark Theme** | Giao diện tối chuyên nghiệp, phù hợp phòng đọc phim |

---

## 🏗️ Kiến trúc hệ thống

```mermaid
graph TB
    subgraph Frontend["🖥️ Frontend — React 18 + Vite (Port 5173)"]
        FE["10 Pages: Login, Worklist, Viewer,<br/>Report, Search, MyStudies, Admin,<br/>Compare, Help, ChangePassword"]
    end

    subgraph Backend["⚙️ Backend — FastAPI (Port 8000)"]
        AUTH["Auth API<br/>(JWT + Refresh Token)"]
        WL["Worklist API"]
        DICOM_API["DICOM API"]
        REPORT["Report API"]
        SEARCH["Search API<br/>(RAG)"]
        ASK["Ask API<br/>(RAG Pipeline)"]
        ADMIN_API["Admin API"]
        STATS["Stats API"]
        EXPORT["Export API"]
    end

    subgraph AI["🧠 AI Engine"]
        EMB["Embedding Model<br/>e5-large-medical-vn<br/>(fine-tuned, 1024d)"]
        ROUTER["Query Router<br/>(2-Intent Classifier)"]
        RAG["Hybrid Search<br/>Dense + BM25 + RRF"]
        SAFETY["RAG Safety<br/>Refusal + Grounding"]
        GEN["RAG Generator<br/>LLM Summarize + Citation"]
        DIAC["Diacritics Restore<br/>Dict + RoBERTa"]
    end

    subgraph Infrastructure["☁️ Docker Compose"]
        PG["PostgreSQL 16<br/>+ pgvector<br/>Port 5432"]
        ORTHANC["Orthanc DICOM<br/>Port 8042/4242"]
    end

    subgraph LLM["🤖 Local LLM"]
        OLLAMA["Ollama (Port 11434)<br/>qwen2.5-coder:7b"]
    end

    FE -->|"fetch /api/*"| Backend
    ASK --> ROUTER
    ROUTER --> RAG
    RAG --> EMB
    EMB --> DIAC
    RAG --> GEN
    GEN --> SAFETY
    GEN --> OLLAMA
    EMB --> PG
    DICOM_API --> ORTHANC
    AUTH --> PG
    WL --> PG
    REPORT --> PG
```

---

## 🔍 RAG Search Pipeline

```mermaid
flowchart TD
    Q["User nhập câu hỏi"] --> SAFE["RAG Safety<br/>(Refusal Check)"]
    SAFE -->|"Từ chối"| REFUSE["Trả lời: Không hỗ trợ<br/>chẩn đoán/điều trị"]
    SAFE -->|"OK"| ROUTER["Query Router<br/>(2-Intent Classifier)"]

    ROUTER -->|"PATIENT_LOOKUP<br/>(tên người Việt/mã BN)"| PS["patient_search()<br/>ILIKE on full_name"]
    ROUTER -->|"SEMANTIC<br/>(mọi câu khác)"| PIPELINE["RAG Pipeline"]

    subgraph PIPELINE["Full RAG Pipeline"]
        DIAC["Diacritics Restore<br/>'viem phoi' → 'viêm phổi'"]
        PARSE["Query Parser<br/>Extract: modality, date, status"]
        REWRITE["Query Rewriter<br/>Synonym expansion"]
        DENSE["Dense Search<br/>e5-large-medical-vn + pgvector"]
        BM25["BM25 Sparse<br/>rank-bm25"]
        RRF["RRF Fusion<br/>score = w/(k+rank_d) + w/(k+rank_s)"]
        FILTER["Metadata Post-Filter<br/>modality/date/status"]
        GEN["RAG Generator<br/>Ollama summarize"]
        CITE["Citation Validation<br/>Anti-hallucination"]
        GROUND["Grounding Guard<br/>Keyword overlap check"]
    end

    DIAC --> PARSE --> REWRITE
    REWRITE --> DENSE & BM25
    DENSE & BM25 --> RRF
    RRF --> FILTER --> GEN --> CITE --> GROUND

    GROUND --> RESULT["Kết quả → Frontend"]
    PS --> RESULT

    style ROUTER fill:#fbbc04,color:#000
    style PS fill:#34a853,color:#fff
    style PIPELINE fill:#1a1a2e,color:#fff
    style REFUSE fill:#ef4444,color:#fff
    style SAFE fill:#ff6d00,color:#fff
```

### Pipeline chi tiết

| Step | Module | Chức năng |
|---|---|---|
| 0. Safety check | `core/rag_safety.py` | Từ chối câu hỏi chẩn đoán/điều trị (regex patterns) |
| 1. Nhận query | `api/ask.py` + `api/search.py` | Frontend gọi `/api/ask` và `/api/search/keyword` |
| 2. Phân loại | `core/query_router.py` | 2-intent: PATIENT_LOOKUP hoặc SEMANTIC |
| 3a. Tìm bệnh nhân | `core/rag_engine.py → patient_search()` | ILIKE chỉ trên `full_name` + `patient_id` |
| 3b. Diacritics | `core/embeddings.py → restore_diacritics()` | Dict + corpus + RoBERTa khôi phục dấu |
| 3c. Parse filters | `core/query_parser.py → parse_filters()` | Extract modality/date/status/anatomy |
| 3d. Rewrite | `core/query_rewriter.py → rewrite()` | Synonym expansion + LLM multi-query |
| 3e. Hybrid search | `core/rag_engine.py → hybrid_search()` | Dense (pgvector) + BM25 + RRF fusion |
| 4. Summarize | `core/rag_generator.py → summarize()` | LLM tóm tắt + citation extraction |
| 5. Grounding | `core/grounding.py → apply_grounding_guard()` | Kiểm tra answer dựa trên context |

---

## 📊 Database Schema

```mermaid
erDiagram
    patients ||--o{ studies : "1 BN → N ca chụp"
    studies ||--o| diagnostic_reports : "1 ca → 0..1 báo cáo"
    users ||--o{ studies : "technician upload"
    users ||--o{ diagnostic_reports : "doctor viết"
    users ||--o| patients : "patient account linked"
    users ||--o{ refresh_tokens : "JWT tokens"
    users ||--o{ rag_sessions : "phiên hỏi đáp"
    rag_sessions ||--o{ rag_turns : "các lượt hỏi-đáp"

    patients {
        int id PK
        varchar patient_id UK
        varchar full_name
        char gender
        date birth_date
    }

    users {
        int id PK
        varchar username UK
        varchar password_hash
        varchar full_name
        varchar role "admin|doctor|technician|patient"
        boolean is_active
        boolean must_change_password
        int linked_patient_id FK
    }

    studies {
        int id PK
        varchar study_uid UK
        int patient_id FK
        date study_date
        varchar modality "CR|CT|MR|US|DX|MG"
        varchar body_part
        varchar status "PENDING|REPORTED|VERIFIED"
        int technician_id FK
        varchar orthanc_id
    }

    diagnostic_reports {
        int id PK
        int study_id FK
        int doctor_id FK
        text findings
        text conclusion
        text recommendation
        vector embedding "e5-large-medical-vn 1024d"
    }

    refresh_tokens {
        int id PK
        int user_id FK
        varchar token_hash UK
        timestamptz expires_at
        boolean revoked
    }

    rag_sessions {
        int id PK
        int user_id FK
        varchar title
    }

    rag_turns {
        int id PK
        int session_id FK
        int turn_number
        text question
        text answer
        varchar intent
    }
```

---

## 🔑 Phân quyền (4 Roles)

| Chức năng | 👑 Admin | 👨‍⚕️ Doctor | 🔧 Technician | 🧑 Patient |
|---|:---:|:---:|:---:|:---:|
| Xem Worklist | ✅ | ✅ | ✅ | ❌ |
| Upload DICOM | ✅ | ❌ | ✅ | ❌ |
| Xem ảnh DICOM | ✅ | ✅ | ✅ | Của mình |
| Viết báo cáo | ✅ | ✅ | ❌ | ❌ |
| Xem báo cáo | ✅ | ✅ | ✅ (readonly) | Của mình |
| AI Search | ✅ | ✅ | ❌ | ❌ |
| Admin Panel | ✅ | ❌ | ❌ | ❌ |
| My Studies | ❌ | ❌ | ❌ | ✅ |

---

## 📁 Cấu trúc dự án

```
pacs_rag_system/
├── docker-compose.yml                # PostgreSQL + Orthanc + dev services
├── orthanc/orthanc.json              # Orthanc config
│
├── backend-v2/                       # ⚙️ FastAPI Backend (Python 3.12)
│   ├── main.py                       # Entry point — 10 routers + rate limiter
│   ├── config.py                     # .env reader
│   ├── .env                          # DB, JWT, Ollama, Embedding config
│   ├── requirements.txt              # Dependencies
│   ├── Dockerfile                    # Docker build
│   │
│   ├── api/                          # API Endpoints (10 routers)
│   │   ├── auth.py                   # /api/auth — JWT login/register/refresh
│   │   ├── worklist.py               # /api/worklist — CRUD + filter + stats
│   │   ├── dicom.py                  # /api/dicom — Upload/download/instances
│   │   ├── report.py                 # /api/report — CRUD + PDF export
│   │   ├── search.py                 # /api/search — RAG search (UC12-14)
│   │   ├── ask.py                    # /api/ask — RAG hỏi đáp (UC15)
│   │   ├── admin.py                  # /api/admin — User management
│   │   ├── dicom_editor.py           # /api/editor — Sửa metadata DICOM
│   │   ├── stats.py                  # /api/stats — Dashboard statistics
│   │   └── export.py                 # /api/export — Data export
│   │
│   ├── core/                         # Business Logic (15 modules)
│   │   ├── auth_utils.py             # JWT + bcrypt + refresh token
│   │   ├── embeddings.py             # e5-large-medical-vn (1024d) + BM25 + diacritics
│   │   ├── rag_engine.py             # Keyword + Dense + Hybrid + Patient search
│   │   ├── rag_generator.py          # LLM summarize + citation validation
│   │   ├── rag_safety.py             # Refusal logic (chẩn đoán/điều trị)
│   │   ├── grounding.py              # Hallucination guard (keyword/embedding)
│   │   ├── query_router.py           # 2-intent classifier (PATIENT_LOOKUP/SEMANTIC)
│   │   ├── query_parser.py           # Metadata filter parser (modality/date/status)
│   │   ├── query_rewriter.py         # Synonym expansion + LLM multi-query
│   │   ├── reranker.py               # Cross-encoder reranking (bge-reranker-v2-m3)
│   │   ├── nl2sql_engine.py          # [DEPRECATED] NL → SQL
│   │   ├── orthanc_client.py         # Orthanc REST client
│   │   ├── dicom_parser.py           # pydicom tag parser
│   │   └── audit_logger.py           # Action audit logging
│   │
│   ├── config/                       # Configuration Data
│   │   ├── medical_vocab_vn.json     # Medical vocabulary (10KB, diacritics restore)
│   │   ├── medical_synonyms.json     # Synonym dictionary (query rewriting)
│   │   └── vocab.json                # VN name detection (surnames/given names)
│   │
│   ├── database/                     # Database
│   │   ├── connection.py             # Connection pool (psycopg2)
│   │   ├── base.py                   # CRUD helpers
│   │   └── init_db.sql               # Schema: 7 tables + pgvector
│   │
│   ├── models/                       # Data Models
│   │   ├── patient.py, study.py, report.py, user.py, refresh_token.py
│   │
│   └── scripts/                      # Utility Scripts (75+ files)
│       ├── seed_data.py              # Seed accounts + patients
│       ├── seed_reports.py           # Seed 75 báo cáo y tế
│       ├── embed_existing.py         # Batch embed reports → vector
│       ├── bulk_upload.py            # Bulk upload DICOM
│       ├── ab_benchmark.py           # A/B benchmark embedding models
│       ├── benchmark_search.py       # Search method benchmarks
│       └── integrate_finetuned_model.py  # Ship fine-tuned model
│
├── frontend-react/                   # 🖥️ React 18 Frontend (Vite 5)
│   ├── vite.config.js                # Proxy /api → :8000
│   └── src/
│       ├── App.jsx                   # Router + Auth guard + RoleGuard
│       ├── api/                      # 6 API wrappers (auth, worklist, dicom, report, search, patient)
│       ├── hooks/useAuth.js          # JWT state management
│       ├── components/               # Layout (Sidebar, Topbar) + Shared (FilterBar, StatusBadge...)
│       ├── pages/                    # 10 pages (see below)
│       └── styles/                   # Hospital dark theme (variables, base, layout, components)
│
├── embedding_finetuning/             # 🧠 Fine-tuning Pipeline
│   ├── scripts/                      # Training scripts (Kaggle GPU)
│   ├── data/                         # Training pairs (PACS + HuggingFace)
│   └── models/e5-large-medical-vn/   # Fine-tuned model (production)
│
└── docs/                             # 📚 Tài liệu thiết kế (30 files)
```

---

## 🌐 Frontend Pages

```mermaid
graph LR
    LOGIN["/login<br/>🔐 Đăng nhập"] -->|Staff| WORKLIST["/worklist<br/>📋 Worklist"]
    LOGIN -->|Patient| MYSTUDIES["/my-studies<br/>🧑 Lịch sử khám"]

    WORKLIST --> VIEWER["/viewer<br/>🖼️ DICOM Viewer"]
    WORKLIST --> REPORT["/report<br/>📝 Báo cáo"]
    WORKLIST --> SEARCH["/search<br/>🔍 AI Search"]
    WORKLIST -->|Admin| ADMIN["/admin<br/>👑 Quản trị"]
    WORKLIST --> COMPARE["/compare<br/>🔀 So sánh"]

    MYSTUDIES --> VIEWER
    MYSTUDIES --> REPORT

    WORKLIST --> HELP["/help<br/>❓ Trợ giúp"]
    WORKLIST --> CHANGEPW["/change-password<br/>🔒 Đổi mật khẩu"]

    style LOGIN fill:#4CAF50,color:#fff
    style WORKLIST fill:#2196F3,color:#fff
    style VIEWER fill:#FF9800,color:#fff
    style REPORT fill:#9C27B0,color:#fff
    style SEARCH fill:#E91E63,color:#fff
    style MYSTUDIES fill:#00BCD4,color:#fff
    style ADMIN fill:#F44336,color:#fff
    style COMPARE fill:#FF5722,color:#fff
    style HELP fill:#607D8B,color:#fff
    style CHANGEPW fill:#795548,color:#fff
```

---

## 📡 API Endpoints

### Auth (`/api/auth`)
| Method | Endpoint | Auth | Mô tả |
|---|---|---|---|
| POST | `/api/auth/login` | ❌ | Đăng nhập → access + refresh token |
| POST | `/api/auth/register` | ❌ | Đăng ký tài khoản |
| POST | `/api/auth/refresh` | ✅ | Refresh access token |
| GET | `/api/auth/me` | ✅ | Thông tin user hiện tại |

### Worklist & DICOM
| Method | Endpoint | Auth | Mô tả |
|---|---|---|---|
| GET | `/api/worklist` | ✅ | Danh sách ca chụp (filter, sort, paginate) |
| GET | `/api/worklist/stats/dashboard` | ✅ | Thống kê: total, pending, reported, verified |
| GET | `/api/worklist/{id}` | ✅ | Chi tiết 1 ca chụp |
| POST | `/api/dicom/upload` | ✅ | Upload file .dcm → Orthanc |
| GET | `/api/dicom/instances/{id}` | ✅ | Lấy DICOM instances |

### Report
| Method | Endpoint | Auth | Mô tả |
|---|---|---|---|
| POST | `/api/report` | ✅ | Tạo báo cáo (auto-embed vector) |
| PUT | `/api/report/{id}` | ✅ | Cập nhật báo cáo |
| GET | `/api/report/{study_id}` | ✅ | Xem báo cáo |
| GET | `/api/report/{id}/pdf` | ✅ | Xuất PDF |

### AI Search & Ask
| Method | Endpoint | Auth | Mô tả |
|---|---|---|---|
| GET | `/api/search/keyword?q=` | ✅ | UC12: Keyword search (ILIKE) |
| POST | `/api/search` | ✅ | UC13-14: Dense / Hybrid search |
| POST | `/api/ask` | ✅ | UC15: RAG hỏi đáp (2-intent router) |

### Admin, Stats & Other
| Method | Endpoint | Auth | Mô tả |
|---|---|---|---|
| GET | `/api/admin/users` | ✅👑 | Danh sách users |
| PUT | `/api/admin/users/{id}` | ✅👑 | Cập nhật user |
| GET | `/api/stats/*` | ✅ | Dashboard statistics |
| GET | `/api/export/*` | ✅ | Data export |
| GET | `/health` | ❌ | Health check (DB + Orthanc) |

📖 Swagger UI: http://localhost:8000/docs

---

## 🚀 Hướng dẫn cài đặt

### Yêu cầu
- Python 3.12+
- Node.js 18+
- Docker Desktop
- Ollama

### 1. Khởi động Docker

```bash
cd pacs_rag_system
docker-compose up -d          # PostgreSQL 16 + Orthanc
```

### 2. Setup Backend

```bash
cd backend-v2
python -m venv venv
venv\Scripts\activate         # Windows
pip install -r requirements.txt
python scripts/seed_data.py   # Tạo data mẫu
python main.py                # → http://localhost:8000
```

### 3. Setup Frontend

```bash
cd frontend-react
npm install
npm run dev                   # → http://localhost:5173
```

### 4. Setup Ollama (AI)

```bash
ollama serve                  # → http://localhost:11434
ollama pull qwen2.5-coder:7b  # RAG summarize
```

---

## 🔑 Test Accounts

| Username | Password | Role |
|---|---|---|
| admin | admin123 | 👑 Admin |
| dr.nam | doctor123 | 👨‍⚕️ Doctor |
| dr.lan | doctor123 | 👨‍⚕️ Doctor |
| tech.hung | tech123 | 🔧 Technician |
| tech.mai | tech123 | 🔧 Technician |

Patient accounts: `{PatientID}` / `{PatientID}@`

---

## 🛠️ Tech Stack

| Layer | Công nghệ |
|---|---|
| **Backend** | FastAPI, Python 3.12, Uvicorn, slowapi (rate limiting) |
| **Database** | PostgreSQL 16 + pgvector (1024d vectors) |
| **DICOM Server** | Orthanc (Docker) |
| **Embedding** | e5-large-medical-vn (fine-tuned intfloat/multilingual-e5-large) — *xem mục dưới* |
| **RAG Summarize** | Ollama (qwen2.5-coder:7b) |
| **Search** | BM25 (rank-bm25) + pgvector cosine + RRF fusion |
| **Reranker** | BAAI/bge-reranker-v2-m3 (optional, CPU-heavy) |
| **Diacritics** | Dictionary + Corpus + XLM-RoBERTa fallback |
| **Auth** | JWT (python-jose) + bcrypt + refresh token rotation |
| **Frontend** | React 18 + Vite 5 + React Router v6 |
| **CSS** | Vanilla CSS — Hospital Dark Theme |
| **PDF** | ReportLab |
| **Infrastructure** | Docker Compose |

---

## 🧠 Embedding model — Source of Truth

> **Model production hiện tại: `e5-large-medical-vn` (fine-tuned từ intfloat/multilingual-e5-large, 1024 dim).**
>
> A/B Benchmark kết quả: **MRR = 1.000, margin +6x, nDCG +2.0%** so với vanilla e5-large.
> Fine-tuned trên 9,385 medical QA pairs (HuggingFace) + 50 PACS-specific pairs.

| | Giá trị |
|---|---|
| Model | `e5-large-medical-vn` (local path: `embedding_finetuning/models/e5-large-medical-vn`) |
| Base | `intfloat/multilingual-e5-large` |
| Dim | 1024 |
| Prefix document | `passage: {findings} {conclusion}` |
| Prefix query | `query: {text}` |
| Normalize | `True` (cosine = dot product) |
| Diacritics | Auto-restore query không dấu → có dấu (3-tier pipeline) |
| File code | `backend-v2/core/embeddings.py` |
| Config | `backend-v2/config.py` → `EMBEDDING_MODEL` |

Khi đổi model → bắt buộc:
1. Cập nhật mục này + bảng tech stack ở trên.
2. Chạy `scripts/embed_existing.py` re-embed 100% báo cáo.
3. Drop + tạo lại index pgvector (`idx_reports_embedding`).

---

## 📈 Dữ liệu hiện có

| Bảng | Số lượng |
|---|---|
| patients | 21 bệnh nhân |
| users | 26 tài khoản (5 staff + 21 patient) |
| studies | 75 ca chụp |
| diagnostic_reports | 75 báo cáo (100% embedded) |
| DICOM files (Orthanc) | 13,495 ảnh |

---

## ✅ Roadmap

- [x] Sprint 0: Infrastructure (Docker, PostgreSQL, Orthanc, Ollama)
- [x] Sprint 1: Backend core (Auth, Worklist, DICOM, Report, Seed data, Bulk upload 13K DICOM)
- [x] Sprint 2: Frontend 10 pages (Login, Worklist, Viewer, Report, Search, MyStudies, Admin, Compare, Help, ChangePassword)
- [x] Sprint 3: RAG Engine (e5-large embedding, Dense/Hybrid search, Query Router, BM25)
- [x] Sprint 4: Advanced RAG (Fine-tuned embedding, RAG Generator, Safety, Grounding, Diacritics, Reranker, Query Rewriter)
- [x] Sprint 5: Polish (PDF export, Admin CRUD, Rate limiting, Audit logging, Patient portal)
- [ ] Sprint 6: Graph RAG (NetworkX + Gemma 4 entity extraction) — [planned](docs/09_graph_rag_plan.md)

---

## 📚 Tài liệu

Xem thư mục [docs/](docs/) cho tài liệu thiết kế chi tiết.

---

## 👤 Tác giả

**Hoàng Đức Long** — JAVIS AI

## 📄 License

This project is for educational purposes.
