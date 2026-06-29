# PACS++ — Kế hoạch 4 tuần FULL (Demo → Pilot-ready)

> **Mục đích tài liệu:** Bạn (hoặc dev khác) đọc xong biết **làm gì, file nào, verify thế nào, khi nào xong** — không cần hỏi lại context chat.
>
> **Phạm vi:** 4 tuần làm việc (solo dev ~30–40h/tuần). Kết thúc tuần 4 = **pilot nội bộ 3–5 user**, không phải production hospital-grade.
>
> **Liên quan:**
> - Chi tiết từng task dài hạn: [IMPLEMENTATION_PLAYBOOK.md](./IMPLEMENTATION_PLAYBOOK.md)
> - Roadmap 6–12 tháng: [DEVELOPMENT_ROADMAP.md](./DEVELOPMENT_ROADMAP.md)
> - Vấn đề kỹ thuật: [ISSUES_AND_FIX_PLAN.md](./ISSUES_AND_FIX_PLAN.md)
> - Metric: [BENCHMARK_REPORT.md](./BENCHMARK_REPORT.md)

**Cập nhật:** 2026-05-22

---

## Mục lục

1. [North Star & Definition of Done 4 tuần](#1-north-star--definition-of-done-4-tuần)
2. [Hiện trạng snapshot (đã xong / chưa xong)](#2-hiện-trạng-snapshot-đã-xong--chưa-xong)
3. [Phân tích gốc rễ vấn đề RAG](#3-phân-tích-gốc-rễ-vấn-đề-rag)
4. [Kiến trúc Pipeline tổng thể](#4-kiến-trúc-pipeline-tổng-thể)
5. [Tuần 1 — Đo đúng & Data Quality](#tuần-1--đo-đúng--data-quality)
6. [Tuần 2 — Test & RAG Quality](#tuần-2--test--rag-quality)
7. [Tuần 3 — Hardening & UX Pilot](#tuần-3--hardening--ux-pilot)
8. [Tuần 4 — Deploy Stage & UAT](#tuần-4--deploy-stage--uat)
9. [Ma trận verify tổng hợp](#9-ma-trận-verify-tổng-hợp)
10. [Benchmark gates (CI fail nếu dưới ngưỡng)](#10-benchmark-gates-ci-fail-nếu-dưới-ngưỡng)
11. [Backlog sau 4 tuần](#11-backlog-sau-4-tuần)
12. [Phụ lục — Lệnh, account demo, file index](#12-phụ-lục--lệnh-account-demo-file-index)

---

## 1. North Star & Definition of Done 4 tuần

### 1.1 Một câu mục tiêu

> Sau 4 tuần: **Bác sĩ nội bộ login → tìm ca bằng tiếng Việt → nhận câu trả lời có citation → xem DICOM → xuất PDF** — chạy ổn trên môi trường stage, có metric đo được và test regression.

### 1.2 Definition of Done (DoD) cuối tuần 4

| # | Tiêu chí | Cách verify |
|---|----------|-------------|
| D1 | Stack stage chạy 1 lệnh (`docker compose` + backend + FE build) | `scripts/e2e_smoke.sh` exit 0 |
| D2 | RAG gold **25/25** có `relevant_report_ids` human-reviewed HOẶC ghi rõ `no_corpus_match` | `run_rag_eval` chạy 25 query, 0 skip |
| D3 | Router 2-intent ≥ **98%** trên gold 74 câu | `pytest tests/test_router_gold.py` pass |
| D4 | Refusal ≥ **95%** trên gold 30 câu | `run_faithfulness_eval` pass |
| D5 | Unit + integration tests ≥ **160** case, CI xanh | GitHub Actions `backend-tests` |
| D6 | RAG P@5 ≥ **0.75**, nDCG@10 ≥ **0.85** (post-review, rerank ON) | [BENCHMARK_REPORT.md](./BENCHMARK_REPORT.md) |
| D7 | 3 user pilot dùng 5 ngày, **0 P0 bug** | UAT log |
| D8 | [DEPLOYMENT.md](./DEPLOYMENT.md) — người khác deploy được trong ≤2h | Dry-run deploy |

### 1.3 Anti-goals (KHÔNG làm trong 4 tuần)

- Multi-tenant, billing, HL7/FHIR đầy đủ
- Graph RAG (đã defer — xem [09_graph_rag_plan.md](./09_graph_rag_plan.md))
- NL2SQL production (Option C: đã tắt)
- Fine-tune embedding bắt buộc (optional tuần 2 nếu còn giờ)
- Scale >500 reports với BM25 in-memory (chỉ chuẩn bị plan, không migrate FTS)

---

## 2. Hiện trạng snapshot (đã xong / chưa xong)

### 2.1 Đã hoàn thành (baseline 2026-05-22)

| Nhóm | Item | Commit / file |
|------|------|---------------|
| Foundation | DB refactor, health check, CI pytest, .env, docker profiles | Phase 0 |
| Router | 2-intent (PATIENT_LOOKUP + SEMANTIC), gold 74 câu, ~98.6% | `core/query_router.py` |
| RAG retrieval | hybrid_search + parser + reranker + rewriter wired | `core/rag_engine.py` |
| RAG generation | summarize, citation, grounding, refusal | `rag_generator.py`, `grounding.py`, `rag_safety.py` |
| API | `/ask`, `/search`, worklist filter, stats, export registered | `main.py` |
| Security | WADO ownership fix, FE routes protected | `api/dicom.py`, `App.jsx` |
| Eval data | refusal 30, faithfulness 20, rag 25 queries (17 curated auto) | `tests/data/*.jsonl` |
| Tests | 114 pytest pass (router + nl2sql security + rag_safety 60) | `backend-v2/tests/` |

### 2.2 Chưa xong / cần làm trong 4 tuần

| # | Gap | Impact | Tuần |
|---|-----|--------|------|
| G1 | 8/25 RAG gold thiếu annotation (vocab mismatch, không phải corpus gap) | Metric sai, không tin benchmark | 1 |
| G2 | RAG over-fetching (dense noise, RAG006 report 100 rank #1) | Demo trả kết quả sai | 1–2 |
| G3 | Rerank baseline chưa đo (model 2GB) | Không biết rerank giúp bao nhiêu | 1–2 |
| G4 | Unit test thiếu: parser, grounding, generator, WADO, `/ask` integration | Regression risk | 2 |
| G5 | Ollama fallback khi summarize fail | Demo crash nếu Ollama down | 2 |
| G6 | Audit log chưa verify đủ endpoint | Compliance gap | 3 |
| G7 | DEPLOYMENT.md chưa có | Không deploy stage được | 3 |
| G8 | E2E smoke script chưa có | Không verify full flow tự động | 3 |
| G9 | Multi-turn / follow-up chưa có | Playbook Phase 2 feature | 4 (optional) |
| G10 | Corpus chỉ 75 reports — 8 domain mỏng | Query EN / viêm phổi yếu | 1, 4 |

---

## 3. Phân tích gốc rễ vấn đề RAG

### 3.1 Missing annotations (8/25 `relevant_report_ids: []`)

**Triệu chứng:** RAG002 "viêm phổi", RAG008 "xuất huyết não", RAG009 "di căn xương", 4 câu EN — auto-curate trả 0 ID dù hybrid_search có score 0.6–0.8.

**Gốc rễ (3 lớp):**

| Lớp | Giải thích | Ví dụ |
|-----|------------|-------|
| **L1 — Heuristic quá cứng** | Auto-curate yêu cầu token query literal trong snippet + score≥0.7 | "viêm phổi" ∉ snippet; snippet dùng "đông đặc", "mờ kính" |
| **L2 — Vocab mismatch** | Query ngắn ≠ style báo cáo radiology VN | Bác sĩ gõ "viêm phổi", BC ghi "hình ảnh đám mờ đông đặc thùy dưới" |
| **L3 — Corpus thật sự mỏng** | Một số domain ít/không có report | "hemorrhage brain" EN, "giãn phế quản" |

**Hướng giải quyết:**

```
Query → expand_synonyms() → hybrid_search → candidates
      → human review snippet → relevant_report_ids
      → nếu 0 match sau synonym: chạy ILIKE keyword probe (scripts/_check_corpus_coverage.py)
      → nếu vẫn 0: ghi "no_corpus_match": true + seed thêm reports tuần 4
```

### 3.2 Over-fetching (RAG006 "gãy xương đùi")

**Triệu chứng:** Report 136 (đúng, gãy L1) rank #2; report 100 (phổi sáng đều) rank #1 score 0.90.

**Gốc rễ:**

| Nguyên nhân | Cơ chế |
|-------------|--------|
| Corpus nhỏ (75 doc) | Dense embedding bị **background bias** — nhiều report phổi/gan kéo centroid |
| Bi-encoder (e5-large) | Encode query + doc độc lập → không so sánh cặp trực tiếp |
| RRF fusion | Doc chỉ có dense cao vẫn lên top dù sparse=0 |
| Rerank tắt trong baseline | Cross-encoder chưa chạy → không lọc noise |

**Hướng giải quyết (theo thứ tự ưu tiên):**

1. **Bật reranker** production (`RERANK_ENABLED=true`) — Task 2.7 đã wired
2. **Tăng ngưỡng dense-only** trong `hybrid_search`: nếu sparse_score=0 và dense < 0.85 → penalize (optional tune)
3. **Mở rộng corpus** lên 150–200 reports, giảm bias
4. **Query rewriting** (`use_rewriter=True`) — synonym "gãy xương" ↔ "gãy lún" ↔ "fracture"

---

## 4. Kiến trúc Pipeline tổng thể

### 4.1 Ba pipeline song song

```mermaid
flowchart TB
    subgraph DATA["Pipeline A — Data"]
        D1[DICOM upload / seed] --> D2[PostgreSQL]
        D2 --> D3[embed_existing.py]
        D3 --> D4[BM25 cache rebuild]
        D4 --> D5[annotate_rag_gold.py]
        D5 --> D6[Human review gold]
    end

    subgraph EVAL["Pipeline B — Evaluation"]
        E1[router_gold.jsonl] --> E2[run_router_eval]
        E3[rag_gold.jsonl] --> E4[run_rag_eval]
        E5[refusal_gold.jsonl] --> E6[run_faithfulness_eval]
        E2 --> E7[BENCHMARK_REPORT.md]
        E4 --> E7
        E6 --> E7
    end

    subgraph CI["Pipeline C — CI/CD"]
        C1[git push] --> C2[pytest 160+]
        C2 --> C3[benchmark gates]
        C3 --> C4[FE build]
        C4 --> C5{main?}
        C5 -->|yes| C6[deploy stage]
        C6 --> C7[e2e_smoke]
        C7 --> C8[pilot UAT]
    end

    D6 --> E3
    E7 --> C3
```

### 4.2 RAG runtime pipeline (production)

```
POST /api/ask
  │
  ├─ should_refuse? ──yes──► canned refusal (Task 2.4)
  │
  ├─ classify() ──PATIENT_LOOKUP──► patient_search()
  │
  └─ SEMANTIC
       ├─ parse_filters()          (Task 2.6)
       ├─ rewrite() [optional]     (Task 2.8/2.9)
       ├─ dense_search + sparse_search
       ├─ RRF fusion
       ├─ metadata post-filter
       ├─ rerank() [RERANK_ENABLED] (Task 2.7)
       ├─ summarize() via Ollama    (Task 2.1)
       └─ apply_grounding_guard() (Task 2.3)
```

---

## Tuần 1 — Đo đúng & Data Quality

**Mục tiêu tuần:** Có **benchmark tin cậy** — gold set human-reviewed, biết rerank giúp bao nhiêu, corpus gap được document.

**Deliverables:**
- `tests/data/rag_gold.jsonl` — 25/25 reviewed
- `docs/BENCHMARK_REPORT.md` — 4-row matrix (rerank × rewriter)
- `scripts/_check_corpus_coverage.py` — chạy được
- `scripts/warm_models.py` — pre-warm e5 + reranker

---

### Task W1-01 — Cải thiện auto-curate (synonym-aware)

| Field | Nội dung |
|-------|----------|
| **ID** | W1-01 |
| **Mục tiêu** | Giảm false empty từ 8/25 → ≤3/25 trước human review |
| **File** | `backend-v2/scripts/annotate_rag_gold.py` |
| **Phụ thuộc** | `core/query_rewriter.expand_synonyms` |

**Cách làm:**

1. Trong `auto_curate()`, trước khi check token match:
   ```python
   from core.query_rewriter import expand_synonyms
   expanded_tokens = set()
   for variant in expand_synonyms(query):
       expanded_tokens.update(_query_tokens(variant))
   ```
2. Match nếu **bất kỳ** token từ expanded set có trong snippet.
3. Hạ `min_score` 0.70 → **0.65** cho query ≤3 từ (viêm phổi, u gan).
4. Thêm field `"auto_curate_reason"` vào output JSONL để reviewer biết vì sao promote.

**Verify:**

```powershell
cd backend-v2
python -m scripts.annotate_rag_gold --curate --top 10 --force
# Expect: ≥22/25 có candidate_report_ids
```

**Done khi:** Output log `Annotated: ≥22/25`.

---

### Task W1-02 — Human review rag_gold (BẮT BUỘC — người)

| Field | Nội dung |
|-------|----------|
| **ID** | W1-02 |
| **Mục tiêu** | Mỗi query có 1–5 ID verified hoặc flag `no_corpus_match` |
| **File** | `tests/data/rag_gold_curated.jsonl` → promote `rag_gold.jsonl` |
| **Thời gian** | ~2–3 giờ |

**Quy trình review (từng dòng JSONL):**

1. Đọc `query`
2. Xem `candidates_preview[].snippet` — tick ID **thật sự liên quan**
3. Xóa ID false positive (vd RAG011 "xẹp phổi" match mọi report có "phổi")
4. Nếu không có ID nào đúng sau đọc snippet → `"relevant_report_ids": []`, `"no_corpus_match": true`, `"notes": "lý do"`
5. Save → copy thành `rag_gold.jsonl`

**Verify:**

```powershell
python -c "
import json
from pathlib import Path
p = Path('tests/data/rag_gold.jsonl')
items = [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
reviewed = sum(1 for i in items if i.get('relevant_report_ids') or i.get('no_corpus_match'))
print(f'Reviewed: {reviewed}/{len(items)}')
assert reviewed == len(items)
"
```

**Done khi:** 25/25 reviewed.

---

### Task W1-03 — Corpus coverage probe

| Field | Nội dung |
|-------|----------|
| **ID** | W1-03 |
| **Mục tiêu** | Phân biệt corpus gap vs annotation gap |
| **File** | `backend-v2/scripts/_check_corpus_coverage.py` |

**Cách làm:** Script đã có skeleton — chạy ILIKE với keyword groups VN+EN cho 8 query gap.

**Verify:**

```powershell
python -m scripts._check_corpus_coverage
# Ghi kết quả vào docs/BENCHMARK_REPORT.md § Corpus gaps
```

**Done k khi:** Bảng "query → số ILIKE match → kết luận gap/annotation" trong BENCHMARK_REPORT.

---

### Task W1-04 — Pre-warm models script

| Field | Nội dung |
|-------|----------|
| **ID** | W1-04 |
| **Mục tiêu** | Lần request đầu không timeout demo |
| **File mới** | `backend-v2/scripts/warm_models.py` |

**Spec script:**

```python
# 1. EmbeddingModel.encode_query("warmup")
# 2. hybrid_search("tổn thương phổi", top_k=3, use_reranker=False)
# 3. if RERANK_ENABLED: rerank("u gan", candidates[:5], top_k=3)
# 4. Print elapsed ms each step
```

**Verify:** Chạy 2 lần liên tiếp — lần 2 < 20% thời gian lần 1.

---

### Task W1-05 — RAG benchmark matrix (4 configs)

| Field | Nội dung |
|-------|----------|
| **ID** | W1-05 |
| **Mục tiêu** | Baseline thật post human-review |
| **File** | `tests/benchmark/run_rag_eval.py`, `docs/BENCHMARK_REPORT.md` |

**Matrix chạy:**

| Run | RERANK_ENABLED | use_rewriter | Ghi chú |
|-----|----------------|--------------|---------|
| A | false | false | Baseline nhanh |
| B | true | false | + rerank |
| C | false | true | + synonym rewrite |
| D | true | true | Full pipeline |

**Lệnh:**

```powershell
$env:RERANK_ENABLED="true"
python -m scripts.warm_models
python -m tests.benchmark.run_rag_eval --gold tests/data/rag_gold.jsonl
```

**Done khi:** 4 hàng trong BENCHMARK_REPORT § RAG matrix.

---

### Task W1-06 — Synonym dict mở rộng (8 gap queries)

| Field | Nội dung |
|-------|----------|
| **ID** | W1-06 |
| **File** | `backend-v2/config/medical_synonyms.json` |

**Thêm entries (ví dụ):**

```json
{
  "viêm phổi": ["đông đặc", "pneumonia", "viêm phổi thùy", "mờ kính phổi"],
  "xuất huyết não": ["máu tụ", "hemorrhage", "intracranial", "tụ máu nội sọ"],
  "di căn xương": ["metastasis", "tổn thương xương", "thay thế tủy"],
  "nodule lung": ["nốt phổi", "nốt mờ phổi"],
  "pneumonia": ["viêm phổi", "đông đặc"]
}
```

**Verify:** `expand_synonyms("viêm phổi")` trả ≥3 variants; re-run W1-01.

---

### Checklist cuối tuần 1

- [ ] W1-01 auto-curate synonym-aware merged
- [ ] W1-02 rag_gold.jsonl 25/25 human-reviewed
- [ ] W1-03 corpus probe documented
- [ ] W1-04 warm_models.py works
- [ ] W1-05 benchmark matrix 4 runs recorded
- [ ] W1-06 synonyms extended
- [ ] `pytest tests/ -q` still ≥114 pass

---

## Tuần 2 — Test & RAG Quality

**Mục tiêu tuần:** Regression-safe — test coverage ≥160, RAG quality tune, Ollama resilient.

**Deliverables:**
- 6 test files mới
- Ollama fallback trong `/ask`
- Tune hybrid threshold (optional)
- Faithfulness eval với mock Ollama (offline)

---

### Task W2-01 — Unit test `query_parser`

| Field | Nội dung |
|-------|----------|
| **File mới** | `backend-v2/tests/test_query_parser.py` |
| **Cases** | ≥20 |

**Spec cases:**

| Input | Expected |
|-------|----------|
| `"ca CT phổi tuần này"` | modality=CT, anatomy=phổi, date_from=monday this week |
| `"danh sách PENDING"` | status=PENDING |
| `"u gan"` | anatomy=gan, remaining_text="u gan" |
| `"tổn thương phổi"` | anatomy=phổi, no false modality |

**Verify:** `pytest tests/test_query_parser.py -v` — 20/20 pass.

---

### Task W2-02 — Unit test `grounding`

| Field | Nội dung |
|-------|----------|
| **File mới** | `backend-v2/tests/test_grounding.py` |
| **Cases** | ≥12 |

**Spec:**

- Answer overlap cao với context → `grounded=True`
- Answer bịa term không có trong context → `grounded=False`
- Empty answer → fail gracefully

---

### Task W2-03 — Unit test `rag_generator` (mock Ollama)

| Field | Nội dung |
|-------|----------|
| **File mới** | `backend-v2/tests/test_rag_generator.py` |

**Spec:**

- `build_context()` truncate đúng max_chars
- `extract_citations("[BC #12]")` → `[12]`
- `validate_citations([12], [12,13])` → valid
- `validate_citations([99], [12])` → invalid, cleaned
- `summarize()` mock `requests.post` → return fixture JSON

**Pattern mock:**

```python
@patch("core.rag_generator.requests.post")
def test_summarize_ok(mock_post):
    mock_post.return_value.status_code = 200
    mock_post.return_value.json.return_value = {"response": "..."}
```

---

### Task W2-04 — Unit test WADO ownership

| Field | Nội dung |
|-------|----------|
| **File mới** | `backend-v2/tests/test_wado_ownership.py` |

**Spec cases:**

| Scenario | HTTP |
|----------|------|
| No token | 401 |
| Patient, own study instance | 200 (mock Orthanc stream) |
| Patient, other patient's instance | 403 |
| Doctor, any instance | 200 |
| Invalid objectId | 404 |

**Mock:** `OrthancClient.get_instance`, `get_connection`.

---

### Task W2-05 — Integration test `/api/ask`

| Field | Nội dung |
|-------|----------|
| **File mới** | `backend-v2/tests/integration/test_ask_flow.py` |

**5 flows:**

1. SEMANTIC → mock hybrid_search + summarize → 200 + citations
2. PATIENT_LOOKUP → mock patient_search → 200
3. Refusal query → refused=True, rag_results=[]
4. Grounding fail → warning in response
5. NL2SQL_ENABLED=false → STRUCTURED intent không chạy SQL

**Verify:** `pytest tests/integration/ -v` — không cần DB/Ollama thật.

---

### Task W2-06 — Ollama fallback trong `/ask`

| Field | Nội dung |
|-------|----------|
| **File** | `backend-v2/api/ask.py`, `core/rag_generator.py` |

**Spec behavior:**

```
summarize() fail (timeout, connection, invalid JSON)
  → answer = "Không thể tạo tóm tắt. Vui lòng xem danh sách báo cáo liên quan bên dưới."
  → rag_results vẫn trả đầy đủ
  → fallback=True trong response
  → KHÔNG 500 error
```

**Verify:**

```python
# test: Ollama down → POST /api/ask vẫn 200, len(rag_results) > 0
```

---

### Task W2-07 — Tune hybrid noise filter (optional)

| Field | Nội dung |
|-------|----------|
| **File** | `backend-v2/core/rag_engine.py` |

**Thay đổi đề xuất (chỉ nếu W1-05 Run B vẫn chưa fix RAG006):**

Trong RRF loop, thêm rule:
```python
# Nếu chỉ dense, không sparse, và dense < 0.85 → skip (stricter than 0.70)
if dense_score > 0 and sparse_score == 0 and dense_score < 0.85:
    continue
```

**Verify:** Re-run `run_rag_eval` — RAG006 first_relevant_rank = 1, P@5 không giảm >0.05 trên toàn bộ set.

---

### Task W2-08 — CI: benchmark gates

| Field | Nội dung |
|-------|----------|
| **File** | `.github/workflows/backend-tests.yml` |

**Thêm step:**

```yaml
- name: Router gold gate
  run: python -m pytest tests/test_router_gold.py -q

- name: Refusal gold gate
  run: python -m tests.benchmark.run_faithfulness_eval
  # Parse output: fail if accuracy < 0.95

- name: RAG gold gate (offline only — skip if no DB)
  run: python -m tests.benchmark.run_rag_eval || true
  # Phase 2: require DB service in CI
```

---

### Checklist cuối tuần 2

- [ ] W2-01..05 tests merged — total ≥160 pass
- [ ] W2-06 Ollama fallback works
- [ ] W2-07 tune (if needed) + benchmark updated
- [ ] W2-08 CI gates added
- [ ] Coverage report: `pytest --cov=core --cov=api --cov-report=term-missing` ≥65%

---

## Tuần 3 — Hardening & UX Pilot

**Mục tiêu tuần:** Pilot-ready UX, audit, deploy guide, E2E smoke.

---

### Task W3-01 — Audit log coverage audit

| Field | Nội dung |
|-------|----------|
| **Files** | `api/ask.py`, `api/dicom.py`, `api/export.py`, `api/auth.py` |

**Matrix bắt buộc:**

| Endpoint | AuditAction | detail |
|----------|-------------|--------|
| POST /api/ask (SEMANTIC) | RAG_QUERY | question[:100] |
| POST /api/ask (refused) | RAG_REFUSAL | reason |
| GET /api/dicom/wado | WADO_ACCESS | objectId |
| POST /api/export/pdf | EXPORT_PDF | study_id |
| POST /api/auth/login | LOGIN | username |
| POST /api/auth/change-password | PASSWORD_CHANGE | user_id |

**Verify:**

```powershell
rg "log_action" backend-v2/api/
# Mỗi endpoint trên phải có match
grep RAG_QUERY backend-v2/logs/audit.log  # sau 1 request test
```

---

### Task W3-02 — DEPLOYMENT.md

| Field | Nội dung |
|-------|----------|
| **File mới** | `docs/DEPLOYMENT.md` |

**Sections bắt buộc:**

1. Prerequisites (Docker, Python 3.12, Node 20, Ollama)
2. `.env` production template (không commit secrets)
3. `docker compose -f docker-compose.yml --profile prod up -d`
4. Migrate DB: `psql -f database/init_db.sql`
5. Seed + embed
6. nginx/Caddy reverse proxy + HTTPS
7. Pre-warm cron: `warm_models.py` @reboot
8. Backup cron: `scripts/backup_db.sh`
9. Refresh token cleanup cron (SQL delete expired)
10. Rollback procedure

**Verify:** Người chưa biết project deploy được trong ≤2h theo doc.

---

### Task W3-03 — E2E smoke script

| Field | Nội dung |
|-------|----------|
| **File mới** | `scripts/e2e_smoke.sh` (+ `.ps1` cho Windows) |

**Steps (exit 1 nếu fail bất kỳ):**

```
1. curl /health → ok
2. POST /api/auth/login (dr.nam) → token
3. GET /api/worklist → len ≥ 1
4. POST /api/ask {"question":"tổn thương phổi dạng nốt"} → rag_results ≥ 1
5. POST /api/ask {"question":"có ung thư không"} → refused=true
6. GET /api/stats → 200
```

---

### Task W3-04 — FE polish (4 trang pilot)

| Trang | Việc cần làm | Verify |
|-------|--------------|--------|
| Search | Hiện refusal banner, grounding warning, citations clickable | Manual + screenshot |
| Report | Link [BC #id] → viewer | Click test |
| Worklist | Filter modality/status persist URL | Refresh không mất filter |
| Help | Link từ navbar | Login → /help loads |

---

### Task W3-05 — Export PDF end-to-end

| Field | Nội dung |
|-------|----------|
| **File** | `api/export.py`, FE Report page |

**Verify:**

```powershell
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/export/pdf?study_id=1" \
  -o test.pdf
# file test.pdf > 1KB, mở được
```

---

### Task W3-06 — Refresh token cleanup

| Field | Nội dung |
|-------|----------|
| **File mới** | `backend-v2/scripts/cleanup_refresh_tokens.py` |

**Spec:** `DELETE FROM refresh_tokens WHERE expires_at < NOW() OR revoked = true`

**Cron:** daily 03:00

---

### Task W3-07 — Structured logging + request ID

| Field | Nội dung |
|-------|----------|
| **File** | `main.py` middleware |

**Spec:** Mỗi request có `X-Request-ID` header; log `[Ask]` lines include request_id.

---

### Checklist cuối tuần 3

- [ ] W3-01 audit matrix green
- [ ] W3-02 DEPLOYMENT.md complete
- [ ] W3-03 e2e_smoke pass 3/3
- [ ] W3-04 FE polish done
- [ ] W3-05 PDF export works
- [ ] W3-06 cleanup script + cron doc
- [ ] W3-07 request ID (optional P2)

---

## Tuần 4 — Deploy Stage & UAT

**Mục tiêu tuần:** Stage live, 3–5 user pilot, corpus mở rộng, demo script final.

---

### Task W4-01 — Deploy stage environment

| Field | Nội dung |
|-------|----------|
| **Target** | VPS hoặc máy lab nội bộ |

**Checklist deploy:**

- [ ] HTTPS valid (self-signed OK cho nội bộ)
- [ ] JWT_SECRET rotated (≠ dev)
- [ ] Ollama chạy cùng host hoặc LAN
- [ ] `warm_models.py` chạy post-deploy
- [ ] `e2e_smoke.sh` pass trên stage URL

---

### Task W4-02 — Mở rộng corpus (75 → 150+ reports)

| Field | Nội dung |
|-------|----------|
| **Files** | `scripts/seed_reports.py`, `scripts/embed_existing.py` |

**Ưu tiên domain gap:**

- viêm phổi / pneumonia (≥10 reports)
- xuất huyết não (≥5)
- di căn xương (≥5)
- giãn phế quản (≥3)
- EN findings mixed (≥5)

**Verify:** Re-run W1-03 probe — 8 gap queries có ≥1 ILIKE match.

---

### Task W4-03 — UAT với 3 user (5 ngày)

| Role | User | Tasks UAT |
|------|------|-----------|
| Doctor | dr.nam | Search 10 câu, viết report, export PDF |
| Technician | tech.hung | Upload DICOM, worklist |
| Patient | P001001@ | Login, change password, xem own study only |

**Form feedback (Google Form / markdown):**

1. Câu hỏi nào trả lời sai?
2. Thời gian phản hồi chấp nhận được không?
3. UI khó ở đâu?
4. Có tin citation không?
5. NPS 1–10

**Done khi:** 0 P0 bug mở, ≤3 P1 bug documented.

---

### Task W4-04 — DEMO_SCRIPT.md (bản chính thức)

| Field | Nội dung |
|-------|----------|
| **File mới** | `docs/DEMO_SCRIPT.md` |

**Nội dung:** Script 15 phút + 7 câu hỏi đã verify trên stage + Plan B table.

---

### Task W4-05 — Multi-turn conversation (optional — nếu còn giờ)

| Field | Nội dung |
|-------|----------|
| **Spec** | Playbook Task 2.10 |

**Minimum viable:**

- `POST /api/ask` nhận optional `session_id`
- Redis hoặc in-memory dict lưu 3 turn gần nhất
- Rewrite query: `"còn ca nào tương tự?"` → prepend context từ turn trước

**Defer nếu:** UAT chưa xong.

---

### Task W4-06 — Final benchmark & sign-off

**Chạy full eval suite, cập nhật BENCHMARK_REPORT:**

| Metric | Gate |
|--------|------|
| Router accuracy | ≥ 98% |
| Refusal accuracy | ≥ 95% |
| RAG P@5 (rerank ON) | ≥ 0.75 |
| RAG nDCG@10 | ≥ 0.85 |
| `/ask` p95 latency (warm) | ≤ 8s |
| pytest | ≥ 160 pass |

**Sign-off:** Checklist DoD §1.2 — tất cả D1–D8 tick.

---

### Checklist cuối tuần 4

- [ ] W4-01 stage deployed
- [ ] W4-02 corpus ≥150 reports
- [ ] W4-03 UAT complete, bugs triaged
- [ ] W4-04 DEMO_SCRIPT.md
- [ ] W4-05 multi-turn (optional)
- [ ] W4-06 benchmark sign-off

---

## 9. Ma trận verify tổng hợp

| Task ID | Deliverable | Lệnh verify | Pass criteria |
|---------|-------------|-------------|---------------|
| W1-01 | annotate script | `python -m scripts.annotate_rag_gold --curate --force` | ≥22/25 candidates |
| W1-02 | rag_gold.jsonl | Python assert 25/25 reviewed | 100% |
| W1-05 | benchmark | `run_rag_eval --gold rag_gold.jsonl` | Matrix 4 rows in doc |
| W2-01..05 | tests | `pytest tests/ -q` | ≥160 pass |
| W2-06 | fallback | mock Ollama down | 200 + rag_results |
| W3-03 | smoke | `scripts/e2e_smoke.sh` | exit 0 |
| W3-05 | PDF | curl export | valid PDF |
| W4-03 | UAT | form responses | 0 P0 |
| W4-06 | sign-off | DoD §1.2 | 8/8 |

---

## 10. Benchmark gates (CI fail nếu dưới ngưỡng)

```yaml
# Thêm vào .github/workflows/backend-tests.yml (tuần 2)

- name: Gate — router accuracy
  run: |
    cd backend-v2
    python -m pytest tests/test_router_gold.py -q
    # pytest đã assert ≥98% trong test file

- name: Gate — refusal accuracy
  run: |
    cd backend-v2
    python -m tests.benchmark.run_faithfulness_eval | tee /tmp/faith.txt
    python -c "
    import re, sys
    txt = open('/tmp/faith.txt').read()
    m = re.search(r'Accuracy:\s+([\d.]+)%', txt)
    assert m and float(m.group(1)) >= 95.0, 'Refusal below 95%'
    "
```

**Ngưỡng đề xuất (cập nhật khi có baseline thật post W1-02):**

| Suite | Gate | Hiện tại |
|-------|------|----------|
| Router overall | ≥ 98% | ~98.6% |
| Refusal | ≥ 95% | 100% |
| RAG P@5 | ≥ 0.75 | 0.68 (pre-review) |
| RAG nDCG@10 | ≥ 0.85 | 0.96* (*biased) |
| pytest count | ≥ 160 | 114 |

---

## 11. Backlog sau 4 tuần

| Item | Phase | Lý do defer |
|------|-------|-------------|
| PostgreSQL FTS thay BM25 in-memory | Phase 3 | Cần >500 reports |
| Multi-turn full (Redis session) | Phase 2+ | Optional tuần 4 |
| Fine-tuned e5 A/B | Phase 1.G | Cần gold + GPU time |
| Semantic cache | Phase 2 | Sau UAT latency data |
| IVFFlat → HNSW index tune | Phase 3 | Sau 500 embeddings |
| Graph RAG | Deferred | [09_graph_rag_plan.md](./09_graph_rag_plan.md) |
| Mobile responsive FE | Phase 2 | Pilot desktop first |

---

## 12. Phụ lục — Lệnh, account demo, file index

### 12.1 Khởi động dev stack

```powershell
# Terminal 1 — infra
cd e:\HoangDucLong_javisai\pacs_rag_system
docker compose up -d

# Terminal 2 — backend
cd backend-v2
.\venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn main:app --reload --port 8000

# Terminal 3 — Ollama
ollama serve
ollama pull gemma4:e4b

# Terminal 4 — frontend
cd frontend-react
npm install
npm run dev

# Pre-warm (trước demo)
cd backend-v2
python -m scripts.warm_models
```

### 12.2 Account seed (`scripts/seed_data.py`)

| Username | Password | Role |
|----------|----------|------|
| admin | admin123 | admin |
| dr.nam | doctor123 | doctor |
| dr.lan | doctor123 | doctor |
| tech.hung | tech123 | technician |
| patient | `{PatientID}@` | patient |

### 12.3 File index theo task

| Task | Files chính |
|------|-------------|
| Router | `core/query_router.py`, `tests/data/router_gold.jsonl` |
| RAG search | `core/rag_engine.py`, `core/query_parser.py`, `core/reranker.py`, `core/query_rewriter.py` |
| RAG gen | `core/rag_generator.py`, `core/grounding.py`, `core/rag_safety.py`, `api/ask.py` |
| Gold / eval | `tests/data/rag_gold.jsonl`, `scripts/annotate_rag_gold.py`, `tests/benchmark/run_rag_eval.py` |
| Synonyms | `config/medical_synonyms.json` |
| Security | `api/dicom.py` (WADO), `core/auth_utils.py` |
| FE | `frontend-react/src/pages/Search`, `Report`, `Help`, `ChangePassword` |
| Infra | `docker-compose.yml`, `.github/workflows/backend-tests.yml`, `scripts/backup_db.sh` |

### 12.4 Thứ tự đọc tài liệu cho người mới

1. [README.md](../README.md) — overview
2. **FOUR_WEEK_FULL_PLAN.md** (file này) — làm gì 4 tuần tới
3. [IMPLEMENTATION_PLAYBOOK.md](./IMPLEMENTATION_PLAYBOOK.md) — spec chi tiết từng task
4. [BENCHMARK_REPORT.md](./BENCHMARK_REPORT.md) — số liệu
5. [DEPLOYMENT.md](./DEPLOYMENT.md) — deploy (tạo tuần 3)

---

## Theo dõi tiến độ (copy vào issue tracker)

| Tuần | Task | Status | Owner | Done date |
|------|------|--------|-------|-----------|
| 1 | W1-01 auto-curate synonym | ⬜ | | |
| 1 | W1-02 human review gold | ⬜ | | |
| 1 | W1-03 corpus probe | ⬜ | | |
| 1 | W1-04 warm_models | ⬜ | | |
| 1 | W1-05 benchmark matrix | ⬜ | | |
| 1 | W1-06 synonyms extend | ⬜ | | |
| 2 | W2-01..05 tests | ⬜ | | |
| 2 | W2-06 Ollama fallback | ⬜ | | |
| 2 | W2-07 hybrid tune | ⬜ | | |
| 2 | W2-08 CI gates | ⬜ | | |
| 3 | W3-01 audit coverage | ⬜ | | |
| 3 | W3-02 DEPLOYMENT.md | ⬜ | | |
| 3 | W3-03 e2e smoke | ⬜ | | |
| 3 | W3-04 FE polish | ⬜ | | |
| 3 | W3-05 PDF export E2E | ⬜ | | |
| 3 | W3-06 token cleanup | ⬜ | | |
| 4 | W4-01 stage deploy | ⬜ | | |
| 4 | W4-02 corpus 150+ | ⬜ | | |
| 4 | W4-03 UAT 5 days | ⬜ | | |
| 4 | W4-04 DEMO_SCRIPT | ⬜ | | |
| 4 | W4-05 multi-turn | ⬜ optional | | |
| 4 | W4-06 sign-off | ⬜ | | |

---

*Tài liệu này là source of truth cho sprint 4 tuần. Cập nhật cột Status khi hoàn thành task. Mọi thay đổi benchmark phải sync [BENCHMARK_REPORT.md](./BENCHMARK_REPORT.md).*
