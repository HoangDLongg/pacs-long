# HOÀNG ĐỨC LONG

> **Vị trí ứng tuyển:** AI / Backend Developer Intern  
> **Email:** [your.email@example.com]  
> **GitHub:** [github.com/your-username]  
> **Điện thoại:** [0xxx-xxx-xxx]

---

## 🎯 MỤC TIÊU NGHỀ NGHIỆP

Sinh viên Công nghệ Thông tin đam mê lĩnh vực AI ứng dụng và phát triển hệ thống backend. Có kinh nghiệm thực tế xây dựng hệ thống **full-stack** tích hợp **AI/ML** từ thiết kế kiến trúc đến triển khai sản phẩm. Mong muốn được đóng góp vào các dự án thực tế trong lĩnh vực **AI Engineering**, **MLOps**, hoặc **Backend Development**.

---

## 🏥 DỰ ÁN NỔI BẬT: PACS++ — Hệ thống PACS tích hợp AI RAG Search

> **Thời gian:** 03/2026 – 05/2026 (3 tháng)  
> **Vai trò:** Full-stack Developer & AI Engineer (1 người duy nhất)  
> **Quy mô:** ~15,000 dòng code | 11 tài liệu thiết kế | 75+ chức năng  
> **Repository:** [Link GitHub]

### Tổng quan

Thiết kế và phát triển **PACS++** — hệ thống lưu trữ và truyền tải hình ảnh y tế (Picture Archiving and Communication System) tích hợp công nghệ AI, cho phép bác sĩ tìm kiếm kết quả chẩn đoán hình ảnh (CT, MRI, X-ray, Mammography) bằng **ngôn ngữ tự nhiên tiếng Việt** thông qua kiến trúc **RAG (Retrieval-Augmented Generation)**.

---

### 🏗️ Kiến trúc hệ thống

```
┌───────────────────────────────────────────────────────────────┐
│         Frontend — React 18 + Vite 5 (8 trang)               │
│   Login │ Worklist │ Viewer │ Report │ Search │ Admin │ ...   │
└──────────────────────┬────────────────────────────────────────┘
                       │ REST API (JWT Auth)
┌──────────────────────▼────────────────────────────────────────┐
│              FastAPI Backend (Python 3.12)                     │
│   10 API Routers │ RAG Engine │ NL2SQL │ Query Router          │
└───┬───────────────────┬──────────────────────┬────────────────┘
    │                   │                      │
┌───▼────────────┐ ┌────▼──────────────┐ ┌─────▼──────────────┐
│ PostgreSQL 16  │ │ Orthanc DICOM     │ │ Ollama (Local LLM) │
│ + pgvector     │ │ Server            │ │ gemma4 / qwen2.5   │
│ (1024d vector) │ │ 13,495 DICOM files│ │                    │
└────────────────┘ └───────────────────┘ └────────────────────┘
```

---

### ⚙️ Tech Stack chi tiết

| Layer | Công nghệ | Chi tiết |
|-------|-----------|----------|
| **Backend** | FastAPI, Python 3.12, Uvicorn | 10 API routers, 15+ endpoints |
| **Frontend** | React 18, Vite 5, React Router v6 | 8 trang, Hospital Dark Theme, Vanilla CSS |
| **Database** | PostgreSQL 16 + pgvector | Vector similarity search, IVFFlat index |
| **DICOM Server** | Orthanc (Docker) | Lưu trữ 13,495 ảnh DICOM, WADO streaming |
| **Embedding Model** | `intfloat/multilingual-e5-large` (1024d) | Fine-tuned cho y tế tiếng Việt |
| **Search Engine** | Dense + BM25 + RRF Hybrid | pgvector cosine + rank-bm25 + Reciprocal Rank Fusion |
| **NL2SQL** | Ollama (gemma4:e4b) / Gemini Flash | Natural Language → SQL → Execute |
| **Auth** | JWT (python-jose) + bcrypt | 4-role access control, refresh token |
| **PDF Export** | ReportLab | Xuất báo cáo chẩn đoán dạng PDF |
| **Infrastructure** | Docker Compose | PostgreSQL + Orthanc + Backend + Frontend |
| **Testing** | pytest, Gold-set benchmark | Router eval, RAG eval, Refusal eval |

---

### 🔍 Tính năng chính & Đóng góp kỹ thuật

#### 1. RAG Hybrid Search Pipeline
- Thiết kế pipeline tìm kiếm **3 tầng**: Dense (pgvector cosine) + BM25 (sparse) + RRF Fusion
- Encode 75 báo cáo chẩn đoán thành vector 1024 chiều bằng `multilingual-e5-large`
- Đạt **P@5 = 0.68** và **nDCG@10 = 0.96** trên bộ gold test 17 câu query
- Xử lý truy vấn tiếng Việt không dấu bằng **Diacritics Restoration Pipeline** (dictionary + XLM-RoBERTa fallback)

#### 2. Query Router — Phân loại ý định tự động
- Xây dựng bộ phân loại query thành 4 intent: `PATIENT_LOOKUP`, `STRUCTURED`, `SEMANTIC`, `HYBRID`
- Sử dụng heuristic + embedding similarity, đạt **accuracy 98.6%** trên 74 gold test cases
- Tự động chọn phương pháp xử lý phù hợp (SQL / RAG / Both)

#### 3. NL2SQL Engine — Hỏi đáp bằng ngôn ngữ tự nhiên
- Pipeline 3 tầng fallback: Rule-based Regex → Ollama (gemma4:e4b) → Gemini Flash
- LLM đọc schema DB thật (`information_schema`) rồi sinh SQL
- SQL Validator: chỉ chấp nhận `SELECT`, chặn injection

#### 4. Embedding Fine-tuning
- Fine-tune `multilingual-e5-large` trên dữ liệu y tế tiếng Việt (9,335 QA pairs + 50 PACS-specific pairs)
- Training trên Kaggle GPU T4, sử dụng `MultipleNegativesRankingLoss`
- Benchmark A/B: **MRR tăng lên 1.0**, margin cải thiện **6x** so với model gốc

#### 5. DICOM Management
- Upload/Download DICOM qua Orthanc REST API
- Parse metadata tự động bằng `pydicom` (PatientName, Modality, BodyPart, StudyUID)
- WADO streaming cho browser-based DICOM viewer
- Quản lý **13,495 ảnh DICOM** từ nhiều nguồn (NCI IDC, Kaggle)

#### 6. Phân quyền & Bảo mật
- Hệ thống 4-role: Admin, Doctor, Technician, Patient
- JWT access + refresh token, bcrypt password hashing
- Audit logging cho các thao tác nhạy cảm
- Refusal logic: chặn câu hỏi chẩn đoán/điều trị (accuracy **100%**, 30/30 gold test)

#### 7. Frontend — Hospital Dark Theme
- Thiết kế 8 trang SPA: Login, Worklist, Viewer, Report, Search, MyStudies, Admin, Compare
- Custom design system: Hospital Dark Theme với glassmorphism, micro-animations
- Responsive layout với Sidebar + Topbar navigation
- Real-time dashboard thống kê (total/pending/reported/verified)

#### 8. Báo cáo chẩn đoán
- CRUD đầy đủ cho báo cáo chẩn đoán hình ảnh
- Auto-embed vector khi tạo/cập nhật báo cáo
- Xuất PDF chuyên nghiệp (ReportLab) với tiêu đề bệnh viện, thông tin bệnh nhân

---

### 📊 Kết quả Benchmark

| Module | Metric | Kết quả |
|--------|--------|---------|
| **Query Router** | Accuracy (74 test cases) | **98.6%** |
| **RAG Search** | Precision@5 (17 queries) | **0.68** |
| **RAG Search** | nDCG@10 | **0.96** |
| **RAG Search** | Mean latency | **~210ms/query** |
| **Refusal Logic** | Accuracy (30 test cases) | **100%** |
| **Fine-tuned Embedding** | MRR improvement | **6x** (so với baseline) |

---

### 📐 Quy mô dự án

| Hạng mục | Số lượng |
|----------|----------|
| Tổng chức năng | **75+** |
| Use Cases | **18** |
| API Endpoints | **20+** |
| Frontend Pages | **8** |
| Database Tables | **5** (users, patients, studies, diagnostic_reports, refresh_tokens) |
| Roles | **4** (Admin, Doctor, Technician, Patient) |
| DICOM Files | **13,495** ảnh |
| Báo cáo chẩn đoán | **75** (100% embedded) |
| Tài liệu thiết kế | **11** files |
| Backend Core Modules | **15** files |

---

### 📚 Tài liệu dự án

Viết **11 tài liệu thiết kế** chi tiết bao gồm:
- Tổng quan dự án & Kiến trúc hệ thống
- ERD & Database Schema
- Backend Architecture & API Documentation
- Frontend Architecture & UI Wireframes
- Sprint Roadmap & Feature List
- 18 Use Cases (UML)
- Graph RAG Analysis (planned)
- Benchmark Report & Test Plan
- Deployment Guide & CI/CD

---

## 🛠️ KỸ NĂNG KỸ THUẬT

| Nhóm | Kỹ năng |
|------|---------|
| **Ngôn ngữ** | Python, JavaScript, SQL, HTML/CSS |
| **Backend** | FastAPI, Uvicorn, REST API, JWT Auth, psycopg2 |
| **Frontend** | React 18, Vite, React Router, Vanilla CSS |
| **AI/ML** | Sentence Transformers, Fine-tuning (e5-large), RAG, BM25, RRF, NL2SQL |
| **Database** | PostgreSQL, pgvector, Vector Similarity Search, IVFFlat Index |
| **DevOps** | Docker, Docker Compose, Git, GitHub |
| **Y tế** | DICOM, Orthanc, PACS, pydicom, WADO |
| **LLM** | Ollama, Gemini API, Prompt Engineering, Query Routing |
| **Testing** | pytest, Benchmark evaluation (P@K, nDCG, MRR) |

---

## 🎓 HỌC VẤN

| | |
|---|---|
| **Trường** | [Tên trường đại học] |
| **Ngành** | Công nghệ Thông tin |
| **Thời gian** | [20xx – 20xx] |
| **GPA** | [x.x / 4.0] |

---

## 📜 CHỨNG CHỈ & KHÓA HỌC

- [Liệt kê các chứng chỉ liên quan, ví dụ:]
- Google AI / Machine Learning Certificate
- AWS Cloud Practitioner
- Coursera Deep Learning Specialization

---

## 🌐 NGÔN NGỮ

| Ngôn ngữ | Trình độ |
|----------|----------|
| Tiếng Việt | Bản ngữ |
| Tiếng Anh | [Đọc hiểu tài liệu kỹ thuật / IELTS x.x / TOEIC xxx] |

---

> **Ghi chú:** Dự án PACS++ được phát triển như đồ án luận văn tốt nghiệp, thể hiện khả năng thiết kế và triển khai hệ thống full-stack phức tạp tích hợp AI từ đầu đến cuối, bao gồm: kiến trúc hệ thống, backend API, frontend SPA, AI/ML pipeline, database design, Docker deployment, testing & benchmarking.
