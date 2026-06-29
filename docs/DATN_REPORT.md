# BÁO CÁO ĐỒ ÁN TỐT NGHIỆP
## Hệ thống PACS tích hợp RAG cho Chatbot Y khoa và Phân tích AI

---

## MỤC LỤC

1. [Giới thiệu](#1-giới-thiệu)
2. [Tổng quan hệ thống](#2-tổng-quan-hệ-thống)
3. [Công nghệ sử dụng](#3-công-nghệ-sử-dụng)
4. [Kiến trúc hệ thống](#4-kiến-trúc-hệ-thống)
5. [Cơ sở dữ liệu](#5-cơ-sở-dữ-liệu)
6. [Backend — API Services](#6-backend--api-services)
7. [Frontend — User Interface](#7-frontend--user-interface)
8. [Hệ thống Chat RAG](#8-hệ-thống-chat-rag)
9. [Phân tích AI — TorchXRayVision](#9-phân-tích-ai--torchxrayvision)
10. [Kết quả và đánh giá](#10-kết-quả-và-đánh-giá)
11. [Kết luận và hướng phát triển](#11-kết-luận-và-hướng-phát-triển)

---

## 1. Giới thiệu

### 1.1 Bối cảnh

Hệ thống PACS (Picture Archiving and Communication System) là nền tảng quan trọng trong lĩnh vực y khoa, cho phép lưu trữ, quản lý và truy xuất hình ảnh y khoa số. Tuy nhiên, các hệ thống PACS truyền thống thường thiếu khả năng:

- **Tìm kiếm thông minh**: Không thể tìm kiếm báo cáo bằng ngôn ngữ tự nhiên
- **Hỗ trợ chẩn đoán**: Không tích hợp AI để hỗ trợ bác sĩ đọc phim
- **Chatbot y khoa**: Không có khả năng trả lời câu hỏi dựa trên dữ liệu bệnh nhân
- **Quy trình làm việc**: Thiếu tích hợp end-to-end từ upload đến báo cáo

### 1.2 Mục tiêu

Xây dựng hệ thống PACS hiện đại tích hợp:
1. **RAG (Retrieval-Augmented Generation)** cho chatbot y khoa
2. **AI Analysis** sử dụng TorchXRayVision cho chẩn đoán hình ảnh
3. **Hybrid Search** kết hợp vector search và BM25
4. **Graph RAG** sử dụng NetworkX cho knowledge graph
5. **Multi-LLM** với fallback chain (Groq → Gemini → Ollama)

### 1.3 Phạm vi

Hệ thống phục vụ 4 nhóm người dùng:
- **Admin**: Quản lý hệ thống, database, users
- **Bác sĩ (Doctor)**: Đọc phim, viết báo cáo, chat AI
- **Kỹ thuật viên (Technician)**: Upload DICOM, quản lý worklist
- **Bệnh nhân (Patient)**: Xem kết quả, chat hỏi đáp

---

## 2. Tổng quan hệ thống

### 2.1 Các thành phần chính

| Thành phần | Công nghệ | Port | Mô tả |
|-----------|-----------|------|-------|
| Backend API | FastAPI (Python) | 8000 | REST API, business logic |
| Chatbot Service | FastAPI (Python) | 8001 | RAG chatbot, Graph RAG |
| Frontend | React + Vite | 3000 | User interface |
| PostgreSQL | pgvector extension | 5432 | Database + vector storage |
| Orthanc | DICOM server | 8042 | Lưu trữ DICOM images |

### 2.2 Tính năng chính

**Quản lý DICOM:**
- Upload file .dcm → parse metadata → lưu database
- Tự động tạo tài khoản bệnh nhân
- Hiển thị trên worklist real-time
- Xóa study kèm tất cả dữ liệu liên quan

**Báo cáo chẩn đoán:**
- Tạo/sửa báo cáo (Doctor/Admin)
- Xuất PDF với header bệnh viện
- Tích hợp kết quả AI trong báo cáo
- Autosave draft

**Chatbot RAG:**
- Trả lời câu hỏi ngôn ngữ tự nhiên
- 8 loại intent: patient_info, study_info, report_search, statistics, semantic, general, greeting, farewell
- Hybrid search: Vector (pgvector) + BM25 (keyword)
- Reciprocal Rank Fusion (RRF)
- Graph RAG với NetworkX (275 nodes, 354 edges)
- Streaming response (SSE)

**Phân tích AI:**
- TorchXRayVision DenseNet121
- 18 loại bệnh lý ngực X-ray
- Tự động chạy khi upload DICOM
- Hiển thị trên trang báo cáo

**Admin Panel:**
- Database overview (7 bảng)
- Vector explorer
- OCR test
- User management

---

## 3. Công nghệ sử dụng

### 3.1 Backend

| Công nghệ | Phiên bản | Vai trò |
|-----------|-----------|---------|
| Python | 3.10+ | Ngôn ngữ chính |
| FastAPI | 0.111.0 | Web framework |
| psycopg2 | 2.9.9 | PostgreSQL driver |
| pgvector | 0.2.5 | Vector similarity search |
| pydicom | 2.4.4 | DICOM parsing |
| TorchXRayVision | 1.0+ | AI chest X-ray analysis |
| sentence-transformers | 2.7+ | Embedding model |
| rank-bm25 | 0.2.2 | BM25 search |
| reportlab | 4.2.0 | PDF generation |
| PaddleOCR | 3.1+ | OCR cho PDF |
| PyMuPDF | 1.24+ | PDF text extraction |

### 3.2 Frontend

| Công nghệ | Phiên bản | Vai trò |
|-----------|-----------|---------|
| React | 18.x | UI framework |
| Vite | 5.x | Build tool |
| React Router | 6.x | Client routing |
| Cornerstone3D | latest | DICOM viewer |

### 3.3 AI/ML Models

| Model | Dimensions | Vai trò |
|-------|-----------|---------|
| intfloat/multilingual-e5-large-instruct | 1024 | Embedding (semantic search) |
| DenseNet121-res224-all | - | Chest X-ray analysis (18 pathologies) |
| Groq (LLaMA) | - | LLM chính |
| Gemini | - | LLM fallback |
| Ollama (local) | - | LLM fallback cuối |

### 3.4 Infrastructure

| Công nghệ | Vai trò |
|-----------|---------|
| Docker + Docker Compose | Containerization |
| PostgreSQL 16 + pgvector | Database + vector storage |
| Orthanc | DICOM server |

---

## 4. Kiến trúc hệ thống

### 4.1 Kiến trúc tổng quan

Hệ thống áp dụng kiến trúc **Client-Server** với các service tách biệt:

```
┌─────────────────────────────────────────────────────────┐
│                    Client Layer                          │
│                   (Web Browser)                          │
└─────────────┬───────────────────────┬───────────────────┘
              │ REST API              │ SSE Stream
              ▼                       ▼
┌─────────────────────┐   ┌─────────────────────┐
│   Backend (8000)    │   │  Chatbot (8001)     │
│   FastAPI           │   │  FastAPI            │
│   - 16 API routers  │   │  - Graph RAG        │
│   - 27 core modules │   │  - LLM Client       │
│   - Auth (JWT)      │   │  - Query Processor  │
└──────────┬──────────┘   └──────────┬──────────┘
           │                         │
           ▼                         ▼
┌─────────────────────────────────────────────┐
│              PostgreSQL + pgvector           │
│              (12 tables)                     │
└─────────────────────────────────────────────┘
```

### 4.2 Luồng xử lý DICOM Upload

1. Technician upload file .dcm qua frontend
2. Backend parse DICOM metadata (PatientID, StudyUID, Modality, etc.)
3. Upsert patient vào database
4. Upload file lên Orthanc server
5. Upsert study vào database
6. Auto-create patient account (username = patient_id)
7. Background: AI analysis (TorchXRayVision)
8. Frontend refresh worklist

### 4.3 Luồng Chat RAG

1. User nhập câu hỏi
2. Frontend gửi POST /api/chat (SSE)
3. Chatbot service detect intent (8 loại)
4. Tùy intent:
   - **patient/study**: NL2SQL → SQL query
   - **semantic**: Hybrid search (vector + BM25 + RRF)
   - **statistics**: SQL aggregation
   - **general**: Graph RAG (NetworkX)
5. Build context từ kết quả
6. Gọi LLM (Groq → Gemini → Ollama)
7. Stream response qua SSE

---

## 5. Cơ sở dữ liệu

### 5.1 Schema (12 bảng)

**Core tables (7):**
- `patients` — Thông tin bệnh nhân
- `users` — Tài khoản người dùng (4 roles)
- `studies` — Ca chụp DICOM
- `diagnostic_reports` — Báo cáo chẩn đoán (có embedding vector 1024d)
- `refresh_tokens` — JWT refresh tokens
- `rag_sessions` — Phiên chat
- `rag_turns` — Lượt hỏi-đáp

**Auto-migration tables (2):**
- `rag_pipeline_logs` — Log pipeline xử lý
- `ai_analysis` — Kết quả phân tích AI

**Chatbot tables (3):**
- `chatbot_embeddings` — PDF report chunks (vector 1024d)
- `chatbot_conversations` — Chat sessions
- `chatbot_messages` — Chat messages

### 5.2 Indexes

- **B-tree**: patient_id, study_date, status, created_at
- **IVFFlat (pgvector)**: embedding vector cosine similarity
- **GIN**: JSONB metadata columns

### 5.3 Vector Storage

- Model: `intfloat/multilingual-e5-large-instruct`
- Dimensions: 1024
- Similarity: Cosine distance
- Storage: PostgreSQL pgvector extension
- Index: IVFFlat (lists=10 cho <1000 documents)

---

## 6. Backend — API Services

### 6.1 API Endpoints (~40+ endpoints)

| Router | Prefix | Endpoints chính |
|--------|--------|----------------|
| auth | /api/auth | login, register, refresh, change-password |
| worklist | /api/worklist | GET list, GET detail, DELETE study, GET stats |
| dicom | /api/dicom | POST upload, GET instances, GET wado |
| report | /api/report | GET, POST, PUT, export PDF |
| ai_analysis | /api/ai | POST analyze, GET status, POST batch |
| chat | /api/chat | POST message (SSE), GET sessions |
| search | /api/search | POST hybrid search |
| admin | /api/admin | DB overview, table data, vector explorer |
| ask | /api/ask | POST question (legacy) |
| export | /api/export | GET CSV, Excel |
| stats | /api/stats | GET dashboard stats |
| report_suggest | /api/report/suggest | POST AI suggest |
| dicom_editor | /api/dicom-editor | GET/POST editor |
| search | /api/search | POST search |

### 6.2 Core Modules (27 modules)

**Authentication & Security:**
- `auth_utils.py` — JWT token, password hashing
- `audit_logger.py` — Audit trail logging
- `rag_safety.py` — Input validation, SQL injection prevention

**DICOM & Images:**
- `dicom_parser.py` — Parse DICOM metadata
- `dicom_ocr.py` — OCR burned-in text
- `orthanc_client.py` — Orthanc REST API client

**RAG & Search:**
- `rag_engine.py` — Hybrid search engine
- `embeddings.py` — Embedding model (e5-large)
- `rag_generator.py` — RAG response generation
- `query_router.py` — Intent-based routing
- `query_parser.py` — Query filter extraction
- `query_rewriter.py` — Query rewriting
- `reranker.py` — Result reranking
- `nl2sql_engine.py` — Natural language to SQL
- `grounding.py` — Response grounding verification

**AI & ML:**
- `ai_analysis.py` — TorchXRayVision integration
- `intent_classifier.py` — Intent classification
- `chat_orchestrator.py` — Chat flow orchestration

**Document Processing:**
- `pdf_extractor.py` — PDF text extraction (PyMuPDF + OCR)
- `document_ingestion.py` — Document chunking & embedding
- `pdf_fonts.py` — PDF font handling

**Infrastructure:**
- `database.py` — Database connection pool
- `pipeline_logger.py` — Pipeline logging
- `study_status.py` — Study status sync

---

## 7. Frontend — User Interface

### 7.1 Các trang (11 pages)

| Trang | Route | Chức năng |
|-------|-------|-----------|
| Login | /login | Đăng nhập |
| Worklist | / | Danh sách ca chụp, upload DICOM, xóa study |
| Viewer | /viewer/:id | Xem ảnh DICOM (Cornerstone3D) |
| Report | /report/:id | Xem/sửa báo cáo, AI analysis, xuất PDF |
| Chat | /chat | Chatbot RAG |
| Search | /search | Tìm kiếm báo cáo |
| Admin | /admin | Quản lý DB, users, OCR test |
| PDF Import | /import | Import PDF báo cáo |
| My Studies | /my-studies | Bệnh nhân xem ca chụp |
| Compare | /compare/:id1/:id2 | So sánh 2 ca chụp |
| Help | /help | Hướng dẫn sử dụng |

### 7.2 Components (12 reusable components)

- `AppLayout` — Layout chính (sidebar + topbar)
- `Sidebar` — Menu điều hướng
- `Topbar` — Header với user info
- `StatCard` — Card thống kê
- `StatusBadge` — Badge trạng thái
- `FilterBar` — Bộ lọc worklist
- `UploadZone` — Kéo thả upload DICOM
- `RoleGuard` — Phân quyền route
- `AppIcon` — Icon component
- `ErrorBoundary` — Error handling
- `LoadingScreen` — Loading state

### 7.3 API Integration (8 modules)

- `auth.js` — Login, register, token management
- `worklist.js` — Worklist CRUD, stats
- `dicom.js` — DICOM upload, instances
- `report.js` — Report CRUD, export PDF
- `chat.js` — Chat sessions, messages
- `search.js` — Hybrid search
- `patient.js` — Patient data
- `gateway.js` — Gateway API

---

## 8. Hệ thống Chat RAG

### 8.1 Kiến trúc Graph RAG

Hệ thống sử dụng **NetworkX** để xây dựng knowledge graph:

- **275 nodes**: patients, studies, diseases, findings
- **354 edges**: relationships giữa các entities
- **Persistence**: Lưu file JSON, load khi startup
- **Query**: Python graph traversal

### 8.2 Intent Detection (8 loại)

| Intent | Ví dụ | Xử lý |
|--------|-------|-------|
| patient_info | "Bệnh nhân Nguyễn Văn A?" | SQL query |
| study_info | "Ca chụp #123?" | SQL query |
| report_search | "Tìm báo cáo có xẹp phổi" | Hybrid search |
| statistics | "Có bao nhiêu ca CT?" | SQL aggregation |
| semantic | "Bệnh nhân nào có nốt mờ?" | Vector + BM25 |
| general | "Xẹp phổi là gì?" | Graph RAG + LLM |
| greeting | "Xin chào" | Template response |
| farewell | "Tạm biệt" | Template response |

### 8.3 Hybrid Search

Kết hợp 2 phương pháp tìm kiếm:

**Vector Search (Semantic):**
- Embed query bằng e5-large (1024d)
- Tìm nearest neighbors trong pgvector
- Cosine similarity

**BM25 Search (Keyword):**
- Tokenize query
- Tìm documents chứa keywords
- BM25 scoring

**Reciprocal Rank Fusion (RRF):**
- Kết hợp kết quả từ 2 phương thức
- Công thức: `RRF(d) = Σ 1/(k + rank_i(d))`
- k = 60 (default)

### 8.4 Multi-LLM Fallback

```
Groq (LLaMA 3.1) → Gemini → Ollama (local)
```

- **Groq**: Nhanh nhất, miễn phí, rate limited
- **Gemini**: Chất lượng cao, cần API key
- **Ollama**: Chạy local, không giới hạn

---

## 9. Phân tích AI — TorchXRayVision

### 9.1 Model

- **Architecture**: DenseNet121
- **Weights**: densenet121-res224-all
- **Input**: 224×224 grayscale image
- **Output**: 18 pathology probabilities

### 9.2 18 loại bệnh lý phát hiện

| # | Pathology | Mô tả |
|---|-----------|-------|
| 1 | Atelectasis | Xẹp phổi |
| 2 | Consolidation | Đông đặc phổi |
| 3 | Infiltration | Thâm nhiễm |
| 4 | Pneumothorax | Tràn khí màng phổi |
| 5 | Edema | Phù phổi |
| 6 | Emphysem | Khí phế thũng |
| 7 | Fibrosis | Xơ phổi |
| 8 | Effusion | Tràn dịch màng phổi |
| 9 | Pneumonia | Viêm phổi |
| 10 | Pleural_Thickening | Dày màng phổi |
| 11 | Cardiomegaly | Tim to |
| 12 | Nodule | Nốt phổi |
| 13 | Mass | Khối u |
| 14 | Hernia | Thoát vị |
| 15 | Lung Lesion | Tổn thương phổi |
| 16 | Fracture | Gãy xương |
| 17 | Lung Opacity | Mờ phổi |
| 18 | Enlarged Cardiomediastinum | Trung thất to |

### 9.3 Flow xử lý

1. Upload DICOM → file bytes
2. Write temp file → pydicom read
3. Extract pixel array → normalize
4. Resize 224×224 → add channel dimension
5. Model inference → 18 probabilities
6. Filter significant findings (>0.5)
7. Store in `ai_analysis` table
8. Display in Report page + PDF export

---

## 10. Kết quả và đánh giá

### 10.1 Số liệu thống kê

| Metric | Giá trị |
|--------|---------|
| Studies trong DB | 75+ |
| Patients | 21+ |
| DICOM files | 13,495+ |
| API endpoints | 40+ |
| Frontend pages | 11 |
| Database tables | 12 |
| AI pathologies | 18 |
| Graph nodes | 275 |
| Graph edges | 354 |
| Embedding dimensions | 1024 |

### 10.2 Hiệu năng

| Operation | Thời gian |
|-----------|-----------|
| DICOM upload + parse | < 2s |
| AI analysis (single image) | ~5s (first load: ~15s) |
| Hybrid search | < 1s |
| LLM response (Groq) | ~2-5s |
| PDF export | < 3s |
| Worklist load (200 items) | < 1s |

### 10.3 Đánh giá ưu nhược điểm

**Ưu điểm:**
- Tích hợp end-to-end: Upload → AI → Report → Chat
- Hybrid search cho kết quả chính xác
- Multi-LLM fallback đảm bảo availability
- AI analysis hỗ trợ bác sĩ chẩn đoán
- Responsive UI, dễ sử dụng

**Nhược điểm:**
- AI model cần GPU để inference nhanh
- NetworkX giới hạn khi data lớn (>10K nodes)
- Chưa có authentication OAuth2
- Chưa có CI/CD pipeline hoàn chỉnh

---

## 11. Kết luận và hướng phát triển

### 11.1 Kết luận

Đồ án đã xây dựng thành công hệ thống PACS tích hợp RAG với các tính năng:
1. Quản lý DICOM toàn diện (upload, view, report)
2. Chatbot RAG với hybrid search
3. AI analysis cho chest X-ray
4. Multi-role user management
5. Export PDF chuyên nghiệp

### 11.2 Hướng phát triển

1. **Scaling**: Migration từ NetworkX sang Neo4j khi data > 10K nodes
2. **AI Models**: Tích hợp thêm models cho CT, MR
3. **Authentication**: OAuth2, SSO
4. **CI/CD**: GitHub Actions, automated testing
5. **Mobile**: React Native app cho bệnh nhân
6. **Multi-language**: Hỗ trợ tiếng Anh
7. **Analytics**: Dashboard thống kê nâng cao

---

## Tài liệu tham khảo

1. FastAPI Documentation — https://fastapi.tiangolo.com/
2. pgvector — https://github.com/pgvector/pgvector
3. TorchXRayVision — https://github.com/mlmed/torchxrayvision
4. sentence-transformers — https://www.sbert.net/
5. Cornerstone3D — https://www.cornerstonejs.org/
6. Orthanc — https://www.orthanc-server.com/
7. RAG Paper — Lewis et al., 2020
8. DenseNet — Huang et al., 2017
