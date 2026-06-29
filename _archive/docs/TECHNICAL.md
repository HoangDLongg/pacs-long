# 🔬 TECHNICAL.md — Tài Liệu Kỹ Thuật Chi Tiết

> PACS++ v2 — Advanced RAG System  
> Tài liệu dành cho **developer / giám khảo luận văn** — mô tả kiến trúc, thiết kế hệ thống và đánh giá.

---

## 1. Kiến Trúc Tổng Quan

```
┌─────────────────────────────────────────────────────────────────────┐
│                          WEB BROWSER                                │
│   React 18 SPA (Vite) — 10 pages + RoleGuard                       │
│   Login │ Worklist │ Viewer │ Report │ Search │ MyStudies │ Admin   │
│   Compare │ Help │ ChangePassword                                   │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ HTTP / REST / JWT + Refresh Token
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                FastAPI Backend v2 (:8000)                            │
│  10 Routers: auth, worklist, dicom, report, search, ask,            │
│              admin, editor, stats, export                           │
│                                                                      │
│  Rate Limit: 60/min global, 10/min /api/ask                        │
│                                                                      │
│  AI Core (15 modules):                                              │
│    embeddings.py     → e5-large-medical-vn (1024d) + BM25           │
│    rag_engine.py     → Dense + Hybrid + Patient search              │
│    rag_generator.py  → LLM summarize + citation validation          │
│    rag_safety.py     → Refusal logic (chẩn đoán/điều trị)          │
│    grounding.py      → Hallucination guard                          │
│    query_router.py   → 2-intent classifier                          │
│    query_parser.py   → Metadata filter parser                       │
│    query_rewriter.py → Synonym + multi-query expansion              │
│    reranker.py       → Cross-encoder (optional)                     │
└─────────┬──────────────┬────────────────────────────────────────────┘
          │              │
          ▼              ▼
┌─────────────────┐  ┌───────────────────────────────────────┐
│ PostgreSQL :5432│  │         Orthanc Server :8042           │
│  + pgvector     │  │                                        │
│  7 tables:      │  │  - Lưu file DICOM (.dcm)               │
│  patients       │  │  - REST API: /studies /instances       │
│  users          │  │  - WADO: stream ảnh                    │
│  studies        │  │  - DICOM Protocol port :4242           │
│  diagnostic_    │  └───────────────────────────────────────┘
│   reports       │
│  refresh_tokens │  ┌───────────────────────────────────────┐
│  rag_sessions   │  │  Ollama :11434                         │
│  rag_turns      │  │  qwen2.5-coder:7b (RAG summarize)    │
│  embedding      │  └───────────────────────────────────────┘
│  vector(1024)   │
└─────────────────┘
```

---

## 2. Module Chi Tiết

### 2.1 `backend-v2/core/embeddings.py` — Embedding + Diacritics

**Mô hình**: `e5-large-medical-vn` (fine-tuned từ `intfloat/multilingual-e5-large`)

```python
# Cách hoạt động
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("embedding_finetuning/models/e5-large-medical-vn")

# Document embedding
vector = model.encode(["passage: viêm phổi thùy dưới phải"], normalize_embeddings=True)
# → [0.012, -0.034, ...] (1024 dims)

# Query embedding (auto-restore diacritics)
vector = model.encode(["query: viem phoi"], normalize_embeddings=True)
```

**Tại sao e5-large-medical-vn?**
- Fine-tuned trên 9,385 medical QA pairs + 50 PACS-specific pairs
- A/B Benchmark: **MRR = 1.000, margin +6x** so với vanilla e5-large
- 1024 chiều cho độ chính xác cao
- Hỗ trợ tiếng Việt tốt (multilingual base)

**Diacritics Restoration Pipeline (3 tầng):**

| Tầng | Phương pháp | Tốc độ | Coverage |
|---|---|---|---|
| 1 | Medical vocab dictionary (10KB JSON) | ~0.1ms | ~85% |
| 2 | Corpus-derived dict (từ báo cáo DB) | ~0.1ms | ~10% |
| 3 | XLM-RoBERTa fallback | ~200ms | ~5% |

Ví dụ: `"ton thuong phoi dang mo kinh"` → `"tổn thương phổi dạng mờ kính"`

---

### 2.2 `backend-v2/core/rag_engine.py` — Search Engine

**4 phương thức tìm kiếm:**

| Method | Cách hoạt động | Use case |
|---|---|---|
| `keyword_search()` | SQL ILIKE trên findings/conclusion | UC12: tìm từ khóa |
| `dense_search()` | pgvector cosine similarity | UC13: ngữ nghĩa |
| `sparse_search()` | BM25 (rank-bm25) | Keyword ranking |
| `hybrid_search()` | Dense + BM25 + RRF + filter + rerank | UC14: production |

**Hybrid Search Pipeline:**

```
1. parse_filters(query) → extract modality/date/status
2. rewrite(query) → synonym expansion
3. dense_search(query, top_k*4) → pgvector cosine
4. sparse_search(query, top_k*4) → BM25
5. RRF fusion: score = w_d/(k+rank_d) + w_s/(k+rank_s)
6. metadata_post_filter(results, filters)
7. rerank(query, results) → cross-encoder (optional)
8. return top_k results
```

**Threshold:**
- Dense score < 40% → loại (MIN_SIMILARITY_THRESHOLD = 0.40)
- Short queries (≤3 tokens): dense_weight=0.5, sparse_weight=0.5
- Normal queries: dense_weight=0.6, sparse_weight=0.4

---

### 2.3 `backend-v2/core/rag_generator.py` — RAG Generator

**Nhiệm vụ:** Tóm tắt context retrieved → answer có citation.

```
Input: question + retrieved reports
  → Build context (top 3 reports, snippet 100 chars)
  → Send to Ollama (qwen2.5-coder:7b)
  → Extract citations [BC #ID]
  → Validate citations vs retrieved IDs
  → Clean hallucinated citations → [?]
  → Truncate answer (max 520 chars)
Output: {answer, used_report_ids, citations, model, fallback}
```

**Quy tắc bất di bất dịch:**
1. LLM KHÔNG sinh SQL, KHÔNG chạm DB
2. LLM CHỈ đọc context đã retrieve
3. Mỗi câu trong answer PHẢI có citation [BC #ID]
4. Khi không chắc → từ chối, không đoán

---

### 2.4 `backend-v2/core/rag_safety.py` — RAG Safety

Từ chối câu hỏi chẩn đoán/điều trị bằng regex patterns:
- Chẩn đoán: "có bị ung thư không", "bệnh gì"
- Kê đơn: "nên uống thuốc gì", "phác đồ"
- Tiên lượng: "sống được bao lâu", "tỷ lệ tử vong"

---

### 2.5 `backend-v2/core/grounding.py` — Grounding Guard

Kiểm tra answer có dựa trên context retrieved không:

| Score | Hành động |
|---|---|
| ≥ 0.5 | ✅ OK — answer grounded |
| 0.3 – 0.5 | ⚠️ Warning — có thể không hoàn toàn grounded |
| < 0.3 | ❌ Reject — thay bằng "Không tìm thấy thông tin đáng tin cậy" |

---

### 2.6 `backend-v2/core/query_router.py` — 2-Intent Router

**v2 Design:** Chỉ 2 intents (bỏ STRUCTURED, HYBRID cho an toàn)

| Intent | Trigger | Action |
|---|---|---|
| PATIENT_LOOKUP | Tên VN, mã BN, prefix "BN"/"bệnh nhân" | patient_search() ILIKE |
| SEMANTIC | Mọi câu khác (default) | hybrid_search() + LLM |

**Name detection features:**
- Vietnamese surname matching (vocab.json)
- Patient ID pattern (A000xxx, P12345)
- BN prefix detection
- Name initials (L.T.H)

---

## 3. Schema Cơ Sở Dữ Liệu — 7 Bảng

### Bảng `diagnostic_reports` — **QUAN TRỌNG**
```sql
id              SERIAL PRIMARY KEY
study_id        INT REFERENCES studies(id) UNIQUE  -- 1 study = 1 báo cáo
doctor_id       INT REFERENCES users(id)
findings        TEXT NOT NULL                       -- Mô tả kết quả hình ảnh
conclusion      TEXT NOT NULL                       -- Kết luận chẩn đoán
recommendation  TEXT                                -- Đề nghị xử lý
report_date     TIMESTAMP DEFAULT NOW()
embedding       vector(1024)                        -- e5-large-medical-vn

-- IVFFlat index
CREATE INDEX idx_reports_embedding
ON diagnostic_reports USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 10);
```

### Bảng mới: `rag_sessions` + `rag_turns`
```sql
-- Phiên hỏi đáp RAG
rag_sessions(id, user_id FK, title, created_at, updated_at)
rag_turns(id, session_id FK, turn_number, question, answer, intent, report_ids INT[], created_at)
```

---

## 4. Embedding Fine-tuning

### Training Setup

| Param | Value |
|---|---|
| Base model | `intfloat/multilingual-e5-large` |
| Loss | `MultipleNegativesRankingLoss` |
| Training data | 9,385 medical QA (HuggingFace) + 50 PACS pairs |
| Batch size | 16 |
| Epochs | 3 |
| LR | 2e-5, warmup 10% |
| Platform | Kaggle GPU T4 x2 |

### A/B Benchmark Results

| Metric | Vanilla e5-large | Fine-tuned e5-medical-vn | Delta |
|---|---|---|---|
| MRR | 0.167 | **1.000** | +6x |
| nDCG@10 | 0.886 | **0.904** | +2.0% |

---

## 5. Các Công Nghệ & Phiên Bản

```
# Python packages (requirements.txt)
fastapi==0.111.0          # REST API framework
uvicorn[standard]==0.30.1 # ASGI server
psycopg2-binary==2.9.9    # PostgreSQL adapter
pgvector==0.2.5           # pgvector Python client
sqlalchemy==2.0.30        # ORM (optional)
pydicom==2.4.4            # Đọc file DICOM
requests==2.32.3          # HTTP client
python-jose[cryptography]==3.3.0  # JWT
passlib[bcrypt]==1.7.4    # Mã hóa mật khẩu
bcrypt==4.1.3             # Bcrypt backend
python-multipart==0.0.9   # Upload file
sentence-transformers>=2.7.0  # Embedding model
rank-bm25>=0.2.2          # BM25 sparse search
numpy>=1.26.0             # Numerical
reportlab==4.2.0          # Tạo PDF
slowapi>=0.1.9            # Rate limiting
python-dotenv==1.0.1      # Load .env file
google-generativeai>=0.7.0 # Gemini fallback (optional)

# Docker images
pgvector/pgvector:pg16        # PostgreSQL 16 + pgvector
orthancteam/orthanc:latest    # Orthanc DICOM server

# Frontend
React 18 + Vite 5            # SPA framework
React Router v6              # Client-side routing
Vanilla CSS                  # Hospital Dark Theme
```

---

## 6. Bắt Đầu Từ Đâu?

### Nếu bạn muốn **chạy thử hệ thống ngay**:
```
1. docker compose up -d
2. cd backend-v2 && pip install -r requirements.txt
3. copy .env.example .env
4. python scripts/seed_data.py
5. python main.py
6. cd ../frontend-react && npm install && npm run dev
7. Mở http://localhost:5173 → đăng nhập admin/admin123
```

### Nếu bạn muốn **hiểu cơ chế RAG**:
```
1. Đọc backend-v2/core/embeddings.py → hiểu e5-large encoding + diacritics
2. Đọc backend-v2/core/rag_engine.py → hiểu hybrid search pipeline
3. Đọc backend-v2/core/rag_generator.py → hiểu LLM summarize + citation
4. Đọc backend-v2/core/rag_safety.py → hiểu refusal logic
5. Đọc backend-v2/core/grounding.py → hiểu hallucination guard
6. Test: POST /api/ask {"question": "tổn thương phổi"}
```

---

*Tài liệu này phục vụ mục đích học thuật và luận văn. Không dùng trong môi trường y tế thực tế khi chưa được kiểm định.*
