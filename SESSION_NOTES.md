# 📋 SESSION NOTES — PACS++ v2
> Hoàng Đức Long — JAVIS AI  
> Cập nhật: 26/05/2026

---

## 🧠 Trạng Thái Dự Án (Tháng 5/2026)

### Tổng quan
- **Code đầy đủ** tại `e:\HoangDucLong_javisai\pacs_rag_system\`
- **Backend v2**: `backend-v2/` (FastAPI, 10 routers, 15 core modules)
- **Frontend**: `frontend-react/` (React 18 + Vite 5, 10 pages)
- **Hệ thống ĐÃ HOẠT ĐỘNG** — tất cả sprint 0-5 hoàn thành

### Embedding — SHIPPED
- **Model production**: `e5-large-medical-vn` (fine-tuned)
- A/B Benchmark: MRR = 1.000, margin +6x
- Diacritics restoration: 3-tier pipeline (dictionary + corpus + RoBERTa)

### RAG Pipeline — SHIPPED
- 2-Intent Router (PATIENT_LOOKUP + SEMANTIC)
- Hybrid Search (Dense + BM25 + RRF)
- RAG Generator (LLM summarize + citation validation)
- RAG Safety (refusal logic)
- Grounding Guard (hallucination check)
- NL2SQL: **DEPRECATED** (gated behind flag)

---

## 🏗️ PHÂN TÍCH HỆ THỐNG

### 10 Module chức năng

| Module | Chức năng | Trạng thái |
|--------|-----------|-----------|
| 1. Auth | JWT login/register + refresh token + rate limit | ✅ Done |
| 2. Worklist | Danh sách ca chụp, filter, stats | ✅ Done |
| 3. DICOM | Upload .dcm, Orthanc integration, metadata editor | ✅ Done |
| 4. Báo cáo | CRUD + PDF + auto embedding | ✅ Done |
| 5. RAG Search | Hybrid (Dense + BM25 + RRF) + diacritics | ✅ Done |
| 6. RAG Generator | LLM summarize + citation + grounding | ✅ Done |
| 7. RAG Safety | Refusal + hallucination guard | ✅ Done |
| 8. Admin Panel | User CRUD + system info | ✅ Done |
| 9. Patient Portal | My Studies (bệnh nhân xem ca) | ✅ Done |
| 10. Stats/Export | Dashboard statistics + data export | ✅ Done |

### 5 tài khoản staff mặc định
```
admin      / admin123   → Quản trị
dr.nam     / doctor123  → Bác sĩ
dr.lan     / doctor123  → Bác sĩ
tech.hung  / tech123    → Kỹ thuật viên
tech.mai   / tech123    → Kỹ thuật viên
Patient accounts: {PatientID} / {PatientID}@
```

---

## 🗄️ THIẾT KẾ CSDL

### 7 bảng
```
patients → studies → diagnostic_reports
                         ↓
                 embedding vector(1024) ← e5-large-medical-vn

users → refresh_tokens
users → rag_sessions → rag_turns
```

### Luồng chính
```
Upload .dcm → Orthanc lưu → DB lưu study (PENDING)
Bác sĩ viết báo cáo → e5-medical-vn encode → vector lưu vào DB (REPORTED)
Tìm kiếm → diacritics restore → hybrid search → LLM summarize → kết quả
```

---

## 🎨 THIẾT KẾ WEB (Frontend)

### Design System — Hospital Dark Theme
```
Màu nền:      #09111f  (dark navy)
Màu card:     #0d1829
Màu accent:   #3b82f6  (blue)
Font:         Inter + JetBrains Mono
```

### 10 trang
| Trang | Đường dẫn | Trạng thái |
|-------|-----------|-----------|
| Đăng nhập | /login | ✅ Done |
| Worklist | /worklist | ✅ Done |
| DICOM Viewer | /viewer/:id | ✅ Done |
| Báo cáo | /report/:id | ✅ Done |
| Tìm kiếm | /search | ✅ Done |
| My Studies | /my-studies | ✅ Done |
| Admin Panel | /admin | ✅ Done |
| So sánh | /compare/:leftId/:rightId | ✅ Done |
| Trợ giúp | /help | ✅ Done |
| Đổi mật khẩu | /change-password | ✅ Done |

---

## 📦 DỮ LIỆU

| Bảng | Số lượng |
|------|---------|
| patients | 21 bệnh nhân |
| users | 26 tài khoản |
| studies | 75 ca chụp |
| diagnostic_reports | 75 (100% embedded) |
| DICOM files (Orthanc) | 13,495 ảnh |

---

## 🚀 LỆNH KHỞI CHẠY

```powershell
# 1. Docker (PostgreSQL + Orthanc)
cd pacs_rag_system
docker compose up -d

# 2. Ollama
ollama serve
# ollama pull qwen2.5-coder:7b

# 3. Backend
cd backend-v2
.\venv\Scripts\activate
python main.py
# → http://localhost:8000/docs

# 4. Frontend
cd ..\frontend-react
npm run dev
# → http://localhost:5173
```

---

## 📁 Cấu trúc thư mục quan trọng
```
pacs_rag_system/
├── backend-v2/              ← Backend chính (v2)
│   ├── main.py              ← Entry point (10 routers)
│   ├── config.py            ← .env reader
│   ├── api/                 ← 10 API routers
│   ├── core/                ← 15 business logic modules
│   │   ├── embeddings.py    ← e5-large-medical-vn + BM25 + diacritics
│   │   ├── rag_engine.py    ← Hybrid search
│   │   ├── rag_generator.py ← LLM summarize + citation
│   │   ├── rag_safety.py    ← Refusal logic
│   │   ├── grounding.py     ← Hallucination guard
│   │   ├── query_router.py  ← 2-intent classifier
│   │   └── ...
│   ├── config/              ← medical_vocab, synonyms, vocab
│   ├── database/            ← init_db.sql (7 tables)
│   └── scripts/             ← 75+ utility scripts
├── frontend-react/          ← React 18 (10 pages)
├── embedding_finetuning/    ← Fine-tuning pipeline
│   └── models/e5-large-medical-vn/  ← Production model
├── orthanc/orthanc.json     ← DICOM server config
└── docker-compose.yml       ← PostgreSQL + Orthanc + dev services
```

---

## 🔑 ĐIỂM MẠNH CỦA DỰ ÁN

| Tính năng | Đóng góp |
|-----------|---------| 
| Fine-tuned Embedding (e5-medical-vn) | MRR 1.0, +6x margin so với vanilla |
| Hybrid Search (Dense + BM25 + RRF) | Kết hợp ngữ nghĩa + từ khóa |
| Diacritics Restoration (3-tier) | Query không dấu vẫn search chính xác |
| RAG Generator + Citation | LLM tóm tắt + trích dẫn BC ID |
| RAG Safety + Grounding Guard | Từ chối chẩn đoán, chống hallucination |
| 2-Intent Router | Phân loại tên BN vs câu hỏi y khoa |
| 4-Role Access Control | Admin/Doctor/Tech/Patient phân quyền |
| Rate Limiting | 60/min global, 10/min RAG queries |

---

## ⏳ VIỆC CÒN LẠI

- [ ] Sprint 6: Graph RAG (NetworkX + entity extraction) — PLANNED
- [ ] Cornerstone.js DICOM Viewer nâng cao (WW/WL, multi-frame)
- [ ] Mobile responsive hoàn thiện

---

*File này lưu toàn bộ context trạng thái dự án, cập nhật 26/05/2026.*
