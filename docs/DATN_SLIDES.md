# SLIDES TRÌNH BÀY — ĐỒ ÁN TỐT NGHIỆP
## Hệ thống PACS tích hợp RAG cho Chatbot Y khoa và Phân tích AI

---

## Slide 1: Trang bìa

**Tiêu đề:** Hệ thống PACS tích hợp RAG cho Chatbot Y khoa và Phân tích AI

**Thông tin:**
- Họ tên: [Tên sinh viên]
- Mã số: [MSSV]
- Giảng viên hướng dẫn: [Tên GV]
- Bộ môn: [Tên bộ môn]
- Ngày bảo vệ: [Ngày]

---

## Slide 2: Mục lục

1. Giới thiệu & Bối cảnh
2. Mục tiêu đề tài
3. Tổng quan hệ thống
4. Kiến trúc hệ thống
5. Công nghệ sử dụng
6. Cơ sở dữ liệu
7. Backend API
8. Frontend UI
9. Hệ thống Chat RAG
10. Phân tích AI
11. Demo
12. Kết quả & Đánh giá
13. Kết luận

---

## Slide 3: Giới thiệu & Bối cảnh

**Vấn đề:**
- PACS truyền thống thiếu tìm kiếm thông minh
- Không tích hợp AI hỗ trợ chẩn đoán
- Không có chatbot y khoa
- Quy trình rời rạc, thiếu tích hợp

**Giải pháp:**
- PACS + RAG + AI = Hệ thống thông minh

---

## Slide 4: Mục tiêu đề tài

1. Xây dựng hệ thống PACS hiện đại
2. Tích hợp RAG cho chatbot y khoa
3. Sử dụng AI phân tích X-ray
4. Hybrid search (vector + keyword)
5. Multi-LLM fallback

---

## Slide 5: Tổng quan hệ thống

**5 thành phần chính:**
```
Frontend (React) → Backend (FastAPI) → PostgreSQL
                     ↓
              Chatbot Service → LLM APIs
                     ↓
              Orthanc (DICOM Server)
```

**4 vai trò:**
- Admin, Doctor, Technician, Patient

---

## Slide 6: Kiến trúc hệ thống

[Sơ đồ kiến trúc tổng quan]

- Client-Server architecture
- Microservices: Backend + Chatbot
- REST API + SSE Stream
- PostgreSQL + pgvector

---

## Slide 7: Công nghệ sử dụng

**Backend:** FastAPI, psycopg2, pgvector, pydicom, TorchXRayVision

**Frontend:** React, Vite, Cornerstone3D

**AI/ML:** DenseNet121, e5-large (1024d), Groq/Gemini/Ollama

**Infrastructure:** Docker, PostgreSQL, Orthanc

---

## Slide 8: Cơ sở dữ liệu

**12 bảng:**
- Core: patients, users, studies, diagnostic_reports
- AI: ai_analysis, chatbot_embeddings
- Chat: rag_sessions, rag_turns

**Vector storage:**
- pgvector extension
- 1024 dimensions
- Cosine similarity

---

## Slide 9: Backend API

**40+ endpoints, 16 routers:**
- Auth: Login, Register, JWT
- Worklist: CRUD, Stats
- DICOM: Upload, View
- Report: CRUD, PDF Export
- AI: Analysis, Status
- Chat: RAG, SSE

---

## Slide 10: Frontend UI

**11 pages:**
- Login, Worklist, Viewer, Report
- Chat, Search, Admin, PDF Import
- My Studies, Compare, Help

**Key features:**
- DICOM Viewer (Cornerstone3D)
- Drag & drop upload
- Real-time worklist
- AI analysis display

---

## Slide 11: Hệ thống Chat RAG

**8 intent types:**
- patient_info, study_info, report_search
- statistics, semantic, general
- greeting, farewell

**Hybrid Search:**
- Vector (pgvector) + BM25
- Reciprocal Rank Fusion

**Graph RAG:**
- NetworkX: 275 nodes, 354 edges

---

## Slide 12: Hybrid Search Flow

[Sơ đồ Hybrid Search]

1. Query → Intent Detection
2. SQL Path / Semantic Path / Graph Path
3. Vector Search + BM25 Search
4. RRF Fusion → Rerank
5. Context → LLM → Answer

---

## Slide 13: Multi-LLM Fallback

```
Groq (LLaMA 3.1) → Gemini → Ollama (local)
```

- Groq: Nhanh, miễn phí
- Gemini: Chất lượng cao
- Ollama: Local, không giới hạn

---

## Slide 14: Phân tích AI — TorchXRayVision

**Model:** DenseNet121 (pretrained)

**18 pathologies:**
- Atelectasis, Consolidation, Pneumothorax
- Edema, Pneumonia, Nodule, Mass
- Cardiomegaly, Effusion, Fibrosis
- ...

**Flow:** DICOM → Preprocess → Predict → Store

---

## Slide 15: AI Analysis Pipeline

[Sơ đồ AI Pipeline]

1. Upload DICOM
2. Parse metadata
3. Preprocess (224×224)
4. DenseNet121 inference
5. 18 pathology probabilities
6. Filter significant (>0.5)
7. Store & Display

---

## Slide 16: Demo

**Demo scenarios:**
1. Upload DICOM → Worklist update
2. AI Analysis → Results display
3. Create Report → PDF export
4. Chat with RAGbot
5. Admin database overview

---

## Slide 17: Kết quả

| Metric | Giá trị |
|--------|---------|
| Studies | 75+ |
| Patients | 21+ |
| DICOM files | 13,495+ |
| API endpoints | 40+ |
| AI pathologies | 18 |
| Graph nodes | 275 |

---

## Slide 18: Đánh giá

**Ưu điểm:**
- End-to-end integration
- Hybrid search chính xác
- AI hỗ trợ chẩn đoán
- Multi-LLM availability

**Nhược điểm:**
- Cần GPU cho AI
- NetworkX giới hạn scale
- Chưa OAuth2

---

## Slide 19: Hướng phát triển

1. Neo4j cho graph lớn
2. Multi-modal AI (CT, MR)
3. OAuth2 + SSO
4. Mobile app
5. CI/CD pipeline

---

## Slide 20: Kết luận

Đồ án đã xây dựng thành công:
- Hệ thống PACS hiện đại
- Chatbot RAG với hybrid search
- AI analysis cho chest X-ray
- Multi-role management
- PDF export chuyên nghiệp

---

## Slide 21: Cảm ơn

**Cảm ơn thầy/cô và hội đồng đã lắng nghe!**

**Questions?**
