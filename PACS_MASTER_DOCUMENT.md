# PACS++ — Tài liệu Thiết kế Toàn diện
> **Phiên bản:** v2.0 — Production  
> **Cập nhật lần cuối:** 2026-05-26  
> **Trạng thái:** Production — Advanced RAG shipped

---

# MỤC LỤC

1. [Tổng quan dự án](#1-tổng-quan-dự-án)
2. [Công nghệ sử dụng](#2-công-nghệ-sử-dụng)
3. [Kiến trúc hệ thống](#3-kiến-trúc-hệ-thống)
4. [ERD — Cơ sở dữ liệu](#4-erd--cơ-sở-dữ-liệu)
5. [Backend API](#5-backend-api)
6. [RAG Engine](#6-rag-engine)
7. [Frontend Architecture](#7-frontend-architecture)
8. [Use Cases](#8-use-cases)
9. [Chức năng theo từng trang](#9-chức-năng-theo-từng-trang)
10. [Ma trận phân quyền](#10-ma-trận-phân-quyền)
11. [Sprint Roadmap](#11-sprint-roadmap)
12. [Lệnh khởi chạy](#12-lệnh-khởi-chạy)

---

# 1. Tổng quan dự án

**PACS++** là hệ thống lưu trữ và truyền tải hình ảnh y tế (PACS) tích hợp AI tìm kiếm thông minh dựa trên RAG (Retrieval-Augmented Generation).

**Mục tiêu:** Giúp bác sĩ và kỹ thuật viên X-quang quản lý, tra cứu kết quả chẩn đoán hình ảnh (CT, MRI, X-ray...) nhanh chóng và thông minh.

### Vai trò người dùng

| Role | Tên | Quyền chính |
|---|---|---|
| `admin` | Quản trị viên | Toàn quyền |
| `doctor` | Bác sĩ | Đọc, viết báo cáo, tìm kiếm AI |
| `technician` | Kỹ thuật viên | Xem worklist, upload DICOM |
| `patient` | Bệnh nhân | Xem ca chụp và báo cáo của mình |

---

# 2. Công nghệ sử dụng

### Backend

| Thành phần | Công nghệ | Mục đích |
|---|---|---|
| Web Framework | **FastAPI** (Python 3.12) | REST API |
| ASGI Server | **Uvicorn** | HTTP server |
| Database | **PostgreSQL 16** | Dữ liệu chính (7 bảng) |
| Vector Extension | **pgvector** | Lưu vector 1024d |
| DICOM Server | **Orthanc** (Docker) | Lưu file DICOM |
| Embedding | **e5-large-medical-vn** (fine-tuned) | Text → Vector 1024d |
| RAG Summarize | **Ollama** (qwen2.5-coder:7b) | Tóm tắt context → answer |
| Reranker | **bge-reranker-v2-m3** (optional) | Cross-encoder reranking |
| Diacritics | Dictionary + **XLM-RoBERTa** | Khôi phục dấu tiếng Việt |
| Auth | **JWT** (python-jose) + bcrypt | Xác thực + refresh token |
| Rate Limit | **slowapi** | 60/min global, 10/min ask |
| PDF | **ReportLab** | Xuất báo cáo PDF |
| Container | **Docker Compose** | PostgreSQL + Orthanc |

### Frontend

| Thành phần | Công nghệ | Mục đích |
|---|---|---|
| Framework | **React 18** | SPA UI |
| Build Tool | **Vite 5** | Dev server + bundling |
| Routing | **React Router v6** | Client-side routing |
| CSS | **Vanilla CSS** | Custom design system |
| Font | Inter + JetBrains Mono | Typography |
| HTTP | fetch API (wrapper) | Gọi REST API |

---

# 3. Kiến trúc hệ thống

```
┌────────────────────────────────────────────────────┐
│              Docker Compose                         │
│  ┌───────────────────┐  ┌────────────────────────┐ │
│  │  PostgreSQL 16    │  │  Orthanc DICOM Server  │ │
│  │  + pgvector       │  │  Port: 8042 (HTTP)     │ │
│  │  Port: 5432       │  │  Port: 4242 (DICOM)    │ │
│  └───────────────────┘  └────────────────────────┘ │
└────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────┐
│          FastAPI Backend — Port 8000                │
│  /api/* → 10 Router xử lý                         │
│  Rate limit: 60/min global, 10/min ask             │
└────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────┐
│          Vite Dev Server — Port 5173                │
│  React SPA — proxy /api/* → localhost:8000          │
│  10 pages + RoleGuard                              │
└────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────┐
│          Ollama — Port 11434                        │
│          Model: qwen2.5-coder:7b (summarize)       │
└────────────────────────────────────────────────────┘
```

### Luồng dữ liệu tổng quát

```mermaid
flowchart LR
    A[Máy chụp X-ray/CT] -->|DICOM file| B[Kỹ thuật viên]
    B -->|Upload .dcm| C[FastAPI]
    C -->|Lưu file| D[Orthanc]
    C -->|Lưu metadata| E[(PostgreSQL)]

    F[Bác sĩ] -->|Xem worklist| G[React Frontend]
    G -->|GET /api/worklist| C
    G -->|Chọn ca chụp| H[DICOM Viewer]
    H -->|Lấy ảnh| D

    F -->|Nhập báo cáo| I[Report Form]
    I -->|POST /api/report| C
    C -->|Lưu text + embedding| E

    F -->|Câu hỏi| J[Search / Ask]
    J -->|POST /api/ask| C
    C -->|e5-medical-vn + pgvector| E
    C -->|Ollama summarize| K[Answer + Citations]
```

---

# 4. ERD — Cơ sở dữ liệu

### 7 bảng

| Bảng | Mô tả | Ghi chú |
|---|---|---|
| `patients` | Bệnh nhân | patient_id unique |
| `users` | Tài khoản | 4 roles, linked_patient_id |
| `studies` | Ca chụp | FK → patients, users |
| `diagnostic_reports` | Báo cáo chẩn đoán | embedding vector(1024) |
| `refresh_tokens` | JWT refresh token | Token rotation |
| `rag_sessions` | Phiên hỏi đáp | FK → users |
| `rag_turns` | Lượt hỏi-đáp | FK → rag_sessions |

### Chi tiết bảng

| Bảng | Rows | Ghi chú |
|---|---|---|
| `users` | 26 | 1 admin, 2 doctor, 2 tech, 21 patient |
| `patients` | 21 | Tên Việt Nam |
| `studies` | 75 | Đa dạng modality, status |
| `diagnostic_reports` | 75 | 100% embedded vector 1024d |
| `refresh_tokens` | dynamic | Auto-cleanup |
| `rag_sessions` | dynamic | Per-user |
| `rag_turns` | dynamic | Per-session |

**Index đặc biệt:**
- `studies`: idx trên `patient_id`, `study_date`, `status`
- `diagnostic_reports`: IVFFlat index trên `embedding` với `vector_cosine_ops`
- `refresh_tokens`: idx trên `user_id`, `expires_at`

---

# 5. Backend API

### Cấu trúc thư mục

```
backend-v2/
├── main.py              # App entry — 10 routers, rate limiter, CORS
├── config.py            # .env reader (DB, JWT, Ollama, Embedding)
├── api/                 # 10 API routers
│   ├── auth.py          # /api/auth/* (login, register, refresh, me)
│   ├── worklist.py      # /api/worklist/*
│   ├── dicom.py         # /api/dicom/*
│   ├── report.py        # /api/report/*
│   ├── search.py        # /api/search/* (UC12-14)
│   ├── ask.py           # /api/ask (UC15 — RAG pipeline)
│   ├── admin.py         # /api/admin/*
│   ├── dicom_editor.py  # /api/editor/*
│   ├── stats.py         # /api/stats/*
│   └── export.py        # /api/export/*
├── core/                # 15 business logic modules
│   ├── auth_utils.py    # JWT, bcrypt, refresh token
│   ├── embeddings.py    # e5-large-medical-vn + BM25 + diacritics
│   ├── rag_engine.py    # Dense + Hybrid + Patient search
│   ├── rag_generator.py # LLM summarize + citation
│   ├── rag_safety.py    # Refusal logic
│   ├── grounding.py     # Hallucination guard
│   ├── query_router.py  # 2-intent classifier
│   ├── query_parser.py  # Metadata filter parser
│   ├── query_rewriter.py# Synonym + LLM rewrite
│   ├── reranker.py      # Cross-encoder reranking
│   ├── nl2sql_engine.py # [DEPRECATED]
│   ├── orthanc_client.py# Orthanc REST
│   ├── dicom_parser.py  # pydicom parser
│   └── audit_logger.py  # Audit logging
├── config/              # Data files
│   ├── medical_vocab_vn.json
│   ├── medical_synonyms.json
│   └── vocab.json
├── database/
│   ├── connection.py
│   └── init_db.sql      # 7 tables
└── scripts/             # 75+ utility scripts
```

### Danh sách API Endpoints

| Method | Endpoint | Auth | Role | Chức năng |
|---|---|:---:|---|---|
| POST | `/api/auth/login` | ❌ | All | Đăng nhập → JWT |
| POST | `/api/auth/register` | ❌ | All | Đăng ký |
| POST | `/api/auth/refresh` | ✅ | All | Refresh token |
| GET | `/api/auth/me` | ✅ | All | Thông tin user |
| GET | `/api/worklist` | ✅ | All staff | Danh sách ca chụp |
| GET | `/api/worklist/{id}` | ✅ | All staff | Chi tiết ca chụp |
| GET | `/api/worklist/stats/dashboard` | ✅ | All staff | Thống kê |
| POST | `/api/dicom/upload` | ✅ | tech/admin | Upload DICOM |
| GET | `/api/report/{study_id}` | ✅ | All | Xem báo cáo |
| POST | `/api/report` | ✅ | doctor/admin | Tạo báo cáo |
| PUT | `/api/report/{id}` | ✅ | doctor/admin | Cập nhật báo cáo |
| GET | `/api/report/{id}/pdf` | ✅ | All | Xuất PDF |
| GET | `/api/search/keyword` | ✅ | doctor/admin | Tìm từ khoá |
| POST | `/api/search` | ✅ | doctor/admin | Dense/Hybrid search |
| POST | `/api/ask` | ✅ | doctor/admin | RAG hỏi đáp (10/min) |
| GET | `/api/admin/users` | ✅ | admin | Danh sách users |
| PUT | `/api/admin/users/{id}` | ✅ | admin | Cập nhật user |
| GET | `/api/stats/*` | ✅ | All | Statistics |
| GET | `/api/export/*` | ✅ | doctor/admin | Export data |
| GET | `/health` | ❌ | - | Health check |

---

# 6. RAG Engine

### v2 Pipeline (2-Intent Router)

```mermaid
flowchart TD
    Q[Câu hỏi người dùng] --> SAFE[Refusal Check]
    SAFE -->|Refuse| REF[Từ chối trả lời]
    SAFE -->|OK| QR[Query Router - 2 Intent]
    QR -->|PATIENT_LOOKUP| PL[patient_search ILIKE]
    QR -->|SEMANTIC| RAG[Full RAG Pipeline]

    subgraph RAG[RAG Pipeline]
        R1[Diacritics Restore] --> R2[Query Parser]
        R2 --> R3[Synonym Rewrite]
        R3 --> R4[Dense e5-medical-vn]
        R3 --> R5[BM25 Sparse]
        R4 & R5 --> R6[RRF Fusion]
        R6 --> R7[Metadata Filter]
        R7 --> R8[LLM Summarize]
        R8 --> R9[Citation Validation]
        R9 --> R10[Grounding Guard]
    end

    PL --> ANS[Câu trả lời]
    R10 --> ANS
```

### Ví dụ phân loại câu hỏi

| Câu hỏi | Intent | Phương pháp |
|---|---|---|
| "Nguyễn Văn A" | PATIENT_LOOKUP | ILIKE tên BN |
| "BN A000801" | PATIENT_LOOKUP | ILIKE mã BN |
| "Tổn thương nốt đơn độc phổi phải" | SEMANTIC | Hybrid search + LLM |
| "Viêm phổi thùy dưới" | SEMANTIC | Hybrid search + LLM |
| "viem phoi" (không dấu) | SEMANTIC | Diacritics restore → Hybrid |

> **Lưu ý:** NL2SQL đã **deprecated** trong v2 (gated behind `NL2SQL_ENABLED=false`). Mọi câu hỏi không phải tìm BN → chạy qua Hybrid Search + LLM summarize.

---

# 7. Frontend Architecture

### Cấu trúc thư mục

```
frontend-react/
├── index.html
├── vite.config.js         ← proxy /api → :8000
├── package.json
└── src/
    ├── main.jsx           ← mount App vào #root
    ├── App.jsx            ← Router + Auth guard + RoleGuard
    ├── styles/
    │   ├── variables.css  ← design tokens
    │   ├── base.css       ← reset, utilities, animations
    │   ├── layout.css     ← sidebar, topbar, app shell
    │   └── components.css ← button, card, table, form, badge
    ├── api/
    │   ├── auth.js, worklist.js, dicom.js
    │   ├── report.js, search.js, patient.js
    ├── hooks/
    │   └── useAuth.js     ← token, user, login/logout
    ├── components/
    │   ├── layout/
    │   │   ├── Sidebar.jsx, Topbar.jsx, AppLayout.jsx
    │   ├── shared/
    │   │   ├── StatusBadge.jsx, StatCard.jsx, etc.
    │   │   └── RoleGuard.jsx
    │   ├── ErrorBoundary.jsx
    │   └── LoadingScreen.jsx
    └── pages/
        ├── Login/         ← Đăng nhập
        ├── Worklist/      ← Danh sách ca chụp
        ├── Viewer/        ← Xem ảnh DICOM
        ├── Report/        ← Báo cáo chẩn đoán
        ├── Search/        ← AI Search (RAG)
        ├── MyStudies/     ← Patient portal
        ├── Admin/         ← Quản trị users
        ├── Compare/       ← So sánh 2 studies
        ├── Help/          ← Trang trợ giúp
        └── ChangePassword/← Đổi mật khẩu
```

### Design System (Hospital Dark Theme)

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--bg-base` | `#09111f` | App background |
| `--bg-surface` | `#0d1829` | Cards, panels |
| `--bg-elevated` | `#132035` | Hover, elevated |
| `--accent` | `#3b82f6` | Primary, link |
| `--success` | `#22c55e` | REPORTED |
| `--warning` | `#f59e0b` | PENDING |
| `--danger` | `#ef4444` | Error |
| `--text-primary` | `#e2eaf4` | Main text |
| `--text-muted` | `#4d6a8a` | Placeholder |
| Font heading | Inter | UI text |
| Font code | JetBrains Mono | UID, code |

---

# 8. Use Cases

## Danh sách 18 Use Cases

| ID | Tên | Actor |
|---|---|---|
| UC01 | Đăng nhập | All |
| UC02 | Đăng xuất | All |
| UC03 | Xem danh sách ca chụp | All staff |
| UC04 | Lọc worklist | All staff |
| UC05 | Xem thống kê dashboard | All staff |
| UC06 | Upload file DICOM | Tech, Admin |
| UC07 | Xem ảnh DICOM | All |
| UC08 | Tạo báo cáo chẩn đoán | Doctor, Admin |
| UC09 | Cập nhật báo cáo | Doctor, Admin |
| UC10 | Xem báo cáo (readonly) | All |
| UC11 | Xuất PDF báo cáo | All |
| UC12 | Tìm kiếm từ khoá | Doctor, Admin |
| UC13 | Tìm kiếm ngữ nghĩa Dense | Doctor, Admin |
| UC14 | Tìm kiếm Hybrid | Doctor, Admin |
| UC15 | Hỏi đáp RAG | Doctor, Admin |
| UC16 | Xem danh sách users | Admin |
| UC17 | Xem thông tin hệ thống | Admin |
| UC18 | Tự động tạo Embedding | System |

---

# 9. Chức năng theo từng trang

### Login
| # | Chức năng | Role |
|---|---|---|
| 1 | Đăng nhập JWT | All |
| 2 | Lưu token localStorage | All |
| 3 | Auto-redirect nếu đã login | All |
| 4 | Hiển thị lỗi đăng nhập | All |
| 5 | Gợi ý tài khoản test | All |

### Worklist
| # | Chức năng | Role |
|---|---|---|
| 6–9 | Stat cards (Tổng/Chờ/Báo cáo/Xác nhận) | All staff |
| 10–13 | Upload DICOM (drag/drop, parse tags, Orthanc, DB) | Tech, Admin |
| 14–17 | Filter (date, modality, status, xoá) | All staff |
| 18–23 | Bảng ca chụp (click→viewer, nút, badges) | All / Role |

### Search
| # | Chức năng | Role |
|---|---|---|
| 44–45 | Keyword SQL ILIKE | Doctor, Admin |
| 46–48 | Hybrid Dense + BM25 + RRF + score bar | Doctor, Admin |
| 49–55 | RAG hỏi đáp (2-intent router → search → summarize) | Doctor, Admin |

### Admin
| # | Chức năng | Role |
|---|---|---|
| 56 | Danh sách users | Admin |
| 57–58 | Tài khoản mặc định, info hệ thống | Admin |
| 59 | Auto-redirect non-admin | System |

---

# 10. Ma trận phân quyền

| Chức năng | Admin | Doctor | Tech | Patient |
|---|:---:|:---:|:---:|:---:|
| Đăng nhập / xuất | ✅ | ✅ | ✅ | ✅ |
| Xem Worklist | ✅ | ✅ | ✅ | ❌ |
| Filter Worklist | ✅ | ✅ | ✅ | ❌ |
| Upload DICOM | ✅ | ❌ | ✅ | ❌ |
| Xem ảnh DICOM | ✅ | ✅ | ✅ | Của mình |
| Tạo báo cáo | ✅ | ✅ | ❌ | ❌ |
| Sửa báo cáo | ✅ | ✅ | ❌ | ❌ |
| Xem báo cáo | ✅ | ✅ | ✅ (readonly) | Của mình |
| Xuất PDF | ✅ | ✅ | ✅ | ✅ |
| Tìm kiếm AI | ✅ | ✅ | ❌ | ❌ |
| Hỏi đáp RAG | ✅ | ✅ | ❌ | ❌ |
| Trang Admin | ✅ | ❌ | ❌ | ❌ |
| My Studies | ❌ | ❌ | ❌ | ✅ |

---

# 11. Sprint Roadmap

| Sprint | Tiêu đề | Trạng thái |
|---|---|---|
| Sprint 0 | Infrastructure (Docker, DB, FastAPI, Seed) | ✅ DONE |
| Sprint 1 | Backend core (Auth, Worklist, DICOM, Report) | ✅ DONE |
| Sprint 2 | React Frontend 10 pages | ✅ DONE |
| Sprint 3 | RAG Engine (e5-large, Dense/Hybrid, BM25, Router) | ✅ DONE |
| Sprint 4 | Advanced RAG (Fine-tuning, Generator, Safety, Grounding) | ✅ DONE |
| Sprint 5 | Polish (PDF, Admin, Rate limit, Audit, Patient portal) | ✅ DONE |
| Sprint 6 | Graph RAG (NetworkX + entity extraction) | ⏳ PLANNED |

---

# 12. Lệnh khởi chạy

```powershell
# ── Bước 1: Start Docker (PostgreSQL + Orthanc)
cd pacs_rag_system
docker compose up -d

# ── Bước 2: Start Ollama (local LLM)
ollama serve
# Lần đầu cần pull model:
# ollama pull qwen2.5-coder:7b

# ── Bước 3: Start Backend
cd backend-v2
.\venv\Scripts\activate
python main.py
# → http://localhost:8000
# → http://localhost:8000/docs  (Swagger UI)

# ── Bước 4: Start Frontend (Dev mode)
cd ..\frontend-react
npm install        # lần đầu
npm run dev
# → http://localhost:5173

# ── Tài khoản mặc định:
# admin     / admin123   (Quản trị viên)
# dr.nam    / doctor123  (Bác sĩ)
# dr.lan    / doctor123  (Bác sĩ)
# tech.hung / tech123    (Kỹ thuật viên)
# tech.mai  / tech123    (Kỹ thuật viên)
# Patient accounts: {PatientID} / {PatientID}@
```

---

> **Tổng số chức năng:** 75+  
> **Use Cases:** 18  
> **API Endpoints:** 20+  
> **Pages:** 10  
> **Database Tables:** 7  
> **Roles:** 4  
> **Core Modules:** 15
