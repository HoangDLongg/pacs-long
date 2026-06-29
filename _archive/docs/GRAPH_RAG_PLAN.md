# Graph RAG cho PACS Medical Chatbot

## Tình trạng hiện tại

### Có gì

| Component | Trạng thái | Chi tiết |
|-----------|-----------|----------|
| Chatbot Service | ✅ Chạy tốt | `main_simple.py` port 8001, FastAPI + SSE streaming |
| LLM | ✅ Ollama | `qwen2.5-coder:7b` local |
| Embedding | ✅ e5-large-medical-vn | 1024-dim, fine-tuned cho y khoa Việt |
| Vector Search | ✅ pgvector | HNSW index trên `diagnostic_reports.embedding` |
| BM25 Search | ✅ ILIKE | Tìm theo findings, conclusion, patient_name |
| Hybrid Search | ✅ Vector + BM25 + RRF | Kết hợp 2 phương pháp |
| PDF Ingestion | ✅ Section-based | Chunk theo mục y khoa (findings, conclusion...) |
| Frontend | ✅ React | Chat UI + Worklist table |
| Database | ✅ PostgreSQL | patients, studies, diagnostic_reports, chatbot_embeddings |

### Data sẵn có

| Table | Số lượng | Columns chính |
|-------|----------|---------------|
| `patients` | ~71 | patient_id, full_name, birth_date, gender |
| `studies` | ~68+ | modality, study_date, body_part, status |
| `diagnostic_reports` | ~68 | findings, conclusion, recommendation, embedding |
| `chatbot_embeddings` | 272 chunks | content, metadata (section, patient_name, filename) |
| PDF exports | 68 files | Mã_Tên_StudyID.pdf |

### Vấn đề hiện tại

| Vấn đề | Nguyên nhân | Graph RAG giải quyết |
|--------|-------------|---------------------|
| "Bệnh nhân bị ung thư phổi" → không tìm được | ILIKE keyword matching, không hiểu semantic | Disease entity → traverse patients |
| "Ca tương tự" → không biết cách tìm | Không có relationship giữa các ca | Same disease/body_part connections |
| "So sánh 2 ca" → khó | Không có structured comparison | Graph traversal compare |
| Thống kê theo bệnh → không được | Không extract disease từ reports | Disease node aggregation |
| "Bệnh nhân nào bị X?" → tìm sai | Keyword search miss synonyms | Entity normalization + graph |

---

## Lựa chọn: NetworkX vs Neo4j

| Tiêu chí | NetworkX | Neo4j |
|----------|----------|-------|
| **Setup** | `pip install networkx` — done | Cài Neo4j server, config auth |
| **Dependencies** | Không thêm | Thêm neo4j driver + server |
| **Storage** | In-memory (pickle file) | Persistent DB |
| **Performance** | Đủ cho <10K nodes | Tốt cho >100K nodes |
| **Query** | Python graph traversal | Cypher query language |
| **Docker** | Không cần | Cần thêm container |
| **Phù hợp** | ✅ **71 patients, 68 reports** | Overkill |

**Quyết định: NetworkX** — lightweight, không thêm dependency, đủ cho data hiện tại. Khi nào scale >10K bệnh nhân thì migrate Neo4j.

---

## Graph Schema

```
┌──────────┐     has_study      ┌──────────┐     has_report    ┌──────────────┐
│ Patient  │───────────────────▶│  Study   │─────────────────▶│   Report     │
│          │                    │          │                  │              │
│ id       │                    │ id       │                  │ findings     │
│ name     │                    │ modality │                  │ conclusion   │
│ gender   │                    │ date     │                  │ recommendation│
│ birth    │                    │ body_part│                  │ embedding    │
└──────────┘                    └──────────┘                  └──────────────┘
     │                               │                             │
     │                               │                             │ mentions
     │                               │                             ▼
     │                          modality_node              ┌──────────────┐
     │                               │                     │   Disease    │
     │                               │                     │              │
     │                               │                     │ name         │
     │                               │                     │ category     │
     │                               │                     └──────────────┘
     │                               │                             │
     │                          body_part_node                     │ found_in
     │                               │                             ▼
     │                               │                     [Patient list]
     │                               │
     └───────────────────────────────┴──── treated_by ───▶ Doctor
```

### Node types

| Node | Properties | Source |
|------|-----------|--------|
| `Patient` | id, name, gender, birth_date | `patients` table |
| `Study` | id, modality, date, body_part, status | `studies` table |
| `Report` | id, findings, conclusion, score | `diagnostic_reports` table |
| `Disease` | name, category, icd_code (optional) | Extract từ conclusion/findings |
| `BodyPart` | name | `studies.body_part` |
| `Modality` | name (CT, MRI, CR...) | `studies.modality` |

### Edge types

| Edge | From → To | Ý nghĩa |
|------|----------|---------|
| `HAS_STUDY` | Patient → Study | BN có ca chụp |
| `HAS_REPORT` | Study → Report | Ca chụp có báo cáo |
| `HAS_DISEASE` | Patient → Disease | BN mắc bệnh |
| `HAS_FINDING` | Report → Disease | Báo cáo đề cập bệnh |
| `ON_BODY_PART` | Study → BodyPart | Chụp vùng nào |
| `USES_MODALITY` | Study → Modality | Phương thức chụp |

---

## Kế hoạch thực hiện

### Phase 1: Build Graph (1-2 ngày)

**Mục tiêu:** Tạo graph từ data hiện có

```
chatbot-service/
├── graph/
│   ├── __init__.py
│   ├── builder.py      # Build graph từ DB
│   ├── entities.py     # Extract disease/finding entities
│   ├── queries.py      # Graph query functions
│   └── storage.py      # Save/load graph (pickle)
```

**Tasks:**
1. Tạo `graph/builder.py` — load patients, studies, reports → build NetworkX graph
2. Tạo `graph/entities.py` — extract disease names từ findings/conclusion bằng regex + keyword matching (không cần LLM, tiết kiệm thời gian)
3. Tạo `graph/queries.py` — các hàm query:
   - `find_patients_by_disease("ung thư phổi")` → [patient list + studies]
   - `find_similar_cases(study_id)` → [similar studies]
   - `compare_cases(study_id_1, study_id_2)` → comparison
   - `get_patient_timeline(patient_id)` → [all studies chronologically]
   - `disease_statistics()` → {disease: count}
4. Tạo `graph/storage.py` — save/load graph bằng pickle

### Phase 2: Integrate vào Chatbot (1 ngày)

**Mục tiêu:** Chatbot dùng graph để trả lời

**Tasks:**
1. Update `build_context()` trong `main_simple.py`:
   - Detect intent: disease_search, similar_cases, compare, timeline
   - Route sang graph query functions
   - Format graph results cho context
2. Update prompt để AI trả lời tốt hơn với graph data
3. Test các query mẫu

### Phase 3: Disease Entity Extraction (1 ngày)

**Mục tiêu:** Extract bệnh từ findings/conclusion chính xác

**Approach:** Keyword-based (không cần LLM cho phase này)

```python
DISEASE_KEYWORDS = {
    'ung thư': ['ung thư', 'u ác', 'carcinoma', 'adenocarcinoma'],
    'u phổi': ['u phổi', 'khối u phổi', 'lung mass'],
    'viêm phổi': ['viêm phổi', 'pneumonia', 'thâm nhiễm phổi'],
    'lao phổi': ['lao', 'tuberculosis', 'TB'],
    'gãy xương': ['gãy', 'fracture', 'rạn'],
    'thoái hóa': ['thoái hóa', 'degeneration'],
    'thoát vị': ['thoát vị', 'hernia'],
    # ... thêm theo data thực tế
}
```

---

## Query mẫu sau khi có Graph RAG

| Query | Graph function | Output |
|-------|---------------|--------|
| "Bệnh nhân nào bị u phổi?" | `find_patients_by_disease("u phổi")` | Worklist BN + ca chụp |
| "Ca tương tự ca này" | `find_similar_cases(study_id)` | Worklist ca giống |
| "So sánh ca A và ca B" | `compare_cases(id1, id2)` | Bảng so sánh |
| "Thống kê bệnh" | `disease_statistics()` | {bệnh: số ca} |
| "Timeline bệnh nhân X" | `get_patient_timeline(pid)` | Danh sách theo thời gian |

---

## Files cần tạo mới

| File | Purpose | Lines ước tính |
|------|---------|---------------|
| `graph/__init__.py` | Package init | 5 |
| `graph/builder.py` | Build graph từ DB | ~150 |
| `graph/entities.py` | Disease extraction | ~100 |
| `graph/queries.py` | Graph query functions | ~200 |
| `graph/storage.py` | Save/load pickle | ~30 |

## Files cần sửa

| File | Thay đổi |
|------|---------|
| `main_simple.py` | Thêm graph routing trong `build_context()` |
| `requirements.txt` | Thêm `networkx>=3.0` |

## Dependencies mới

```
networkx>=3.0
```

Chỉ 1 package duy nhất!

---

## Timeline

| Phase | Thời gian | Deliverable |
|-------|-----------|-------------|
| Phase 1 | 1-2 ngày | Graph built, queries work |
| Phase 2 | 1 ngày | Chatbot dùng graph |
| Phase 3 | 1 ngày | Disease extraction chính xác |
| **Tổng** | **3-4 ngày** | Graph RAG hoàn chỉnh |

---

## Risk & Mitigation

| Risk | Mitigation |
|------|-----------|
| Disease extraction không chính xác | Start simple (keyword), improve dần |
| Graph quá nhỏ (68 reports) | Đủ cho demo, scale khi có thêm data |
| LLM không hiểu graph context | Format context rõ ràng, few-shot examples |
| Performance (build graph mỗi restart) | Cache graph bằng pickle, chỉ rebuild khi data thay đổi |
