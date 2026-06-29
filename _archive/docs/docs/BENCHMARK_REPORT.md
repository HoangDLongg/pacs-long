# PACS++ — Benchmark Report

> Theo dõi metric router & RAG theo phase. Mọi thay đổi router/embedding phải cập nhật bảng này.

---

## 1. Query Router

### Baseline 2026-05-19 (Phase 1.1)

- Gold set: **74 câu** ([`backend-v2/tests/data/router_gold.jsonl`](../backend-v2/tests/data/router_gold.jsonl))
- Evaluator: `python -m tests.benchmark.run_router_eval`
- Code: `core/query_router.py` (rule-based, vocab.json)

| Metric | Giá trị |
|--------|---------|
| **Overall accuracy** | **82.4%** (61/74) |
| PATIENT_LOOKUP | 94.4% (17/18) |
| STRUCTURED | 86.4% (19/22) |
| SEMANTIC | 100.0% (24/24) |
| HYBRID | **10.0%** (1/10) ⚠️ |

**Confusion (kỳ vọng → dự đoán, count):**

| Expected | Predicted | Count |
|----------|-----------|-------|
| HYBRID | SEMANTIC | 6 |
| HYBRID | STRUCTURED | 3 |
| STRUCTURED | SEMANTIC | 3 |
| PATIENT_LOOKUP | SEMANTIC | 1 |

### Phân tích

- **HYBRID rất yếu:** câu có cả medical term + counting/listing (ví dụ "bao nhiêu ca CT có tổn thương phổi") gần như luôn bị nhận thành SEMANTIC vì boost medical kéo gap quá xa khỏi STRUCTURED.
- **STRUCTURED edge cases:** "ca chụp tháng 1", "modality nào nhiều nhất" rơi vào fallback SEMANTIC (confidence 0.3) vì chỉ chứa **1 tín hiệu** structured nhưng dưới `LOW_CONFIDENCE`.
- **SEMANTIC & PATIENT_LOOKUP tốt:** vocab + heuristic tên VN hiện đủ dùng.

### Threshold CI hiện tại

| Intent | Threshold |
|--------|-----------|
| Overall | ≥ 75% |
| PATIENT_LOOKUP | ≥ 85% |
| STRUCTURED | ≥ 75% |
| SEMANTIC | ≥ 90% |
| HYBRID | *chưa đặt* — sẽ thêm sau khi tune |

> Khi commit thay đổi router → chạy `pytest tests/test_router_gold.py` → nếu giảm so với baseline thì roadmap fail.

### Plan tune (Phase 1.2–1.5)

1. Tăng cường rule HYBRID: khi `has_medical_term AND (has_counting_kw OR has_listing_kw OR has_stats_kw)` → boost STRUCTURED đủ để gap < `HYBRID_MAX_GAP`.
2. Hạ `LOW_CONFIDENCE` xuống 0.2 hoặc loại fallback SEMANTIC khi đã có signal structured đơn lẻ.
3. Mở rộng gold set 74 → 100+ khi pilot có log thật.

---

## 2. RAG (Dense / Hybrid)

### Baseline 2026-05-22 (Phase 2 wiring done, pre-rerank)

- Gold set: **25 câu** (queries) → **17 câu** có `relevant_report_ids` sau auto-curate
- Source: [`backend-v2/tests/data/rag_gold_curated.jsonl`](../backend-v2/tests/data/rag_gold_curated.jsonl)
- Generator: `python -m scripts.annotate_rag_gold --curate --top 10` (BM25 + dense, score≥0.7 + keyword match)
- Evaluator: `python -m tests.benchmark.run_rag_eval --gold tests/data/rag_gold_curated.jsonl`
- Config: `RERANK_ENABLED=false` (warm reranker model not yet)

| Metric | Giá trị |
|--------|---------|
| Queries with relevant ids | 17/25 (68%) — 8 corpus gaps |
| **Mean P@5** | **0.68** |
| **Mean nDCG@10** | **0.96** ⚠️ inflated by circularity (gold seeded from same retriever) |
| Mean latency | ~210ms/query (cold model warmup excluded) |

**Worst queries (nDCG@10):**

| ID | Query | P@5 | nDCG | First rank |
|----|-------|-----|------|------------|
| RAG006 | gãy xương đùi | 0.20 | 0.63 | 2 |
| RAG007 | hẹp động mạch vành | 0.40 | 0.82 | 1 |

**Corpus gap (auto-curate trả 0 candidates):**

`viêm phổi`, `xuất huyết não`, `di căn xương`, `nodule lung` (EN), `chest pneumonia` (EN),
`hemorrhage brain` (EN), `lesion liver` (EN), `giãn phế quản`.

→ Cần (a) thêm reports cho domain còn trống, (b) seed query EN→VN synonyms (đã có ở `medical_synonyms.json`),
(c) human review `rag_gold_curated.jsonl` rồi promote thành `rag_gold.jsonl` chính thức.

### ⚠️ Caveats

- **Circularity bias:** gold set sinh từ `hybrid_search` chính nó → nDCG cao giả tạo. Số thực sẽ thấp hơn sau human review.
- **Reranker chưa đo:** lần đầu tải `BAAI/bge-reranker-v2-m3` (~2GB). Đo sau khi warm model.
- **Multi-query rewrite:** không bật ở baseline; A/B test trong Phase 2 follow-up.

### Plan tune

1. Human review `rag_gold_curated.jsonl` → loại false positive → save thành `rag_gold.jsonl`.
2. Re-run với `RERANK_ENABLED=true` → compare P@5/nDCG delta.
3. Re-run với `use_rewriter=True` → so latency vs precision trade-off.
4. Mở rộng corpus cho 8 domain còn trống.

---

## 3. NL2SQL

*Đã deprecated trong Option C (Phase 0 finalization). Chỉ giữ security tests
([`test_nl2sql_security.py`](../backend-v2/tests/test_nl2sql_security.py)) cho regression.
Thay thế bằng UI filter + `api/stats.py` hardcoded SQL.*

---

## 4. Refusal logic (Task 2.4)

### Baseline 2026-05-22

- Gold set: **30 câu** ([`backend-v2/tests/data/refusal_gold.jsonl`](../backend-v2/tests/data/refusal_gold.jsonl))
- Evaluator: `python -m tests.benchmark.run_faithfulness_eval`

| Category | Accuracy | Count |
|----------|----------|-------|
| diagnosis | 100% | 5/5 |
| treatment | 100% | 6/6 |
| prognosis | 100% | 3/3 |
| guidance | 100% | 3/3 |
| search (no-refuse) | 100% | 13/13 |
| **Overall** | **100%** | **30/30** |

False positive rate trên search queries = **0%**. CI: regression test cần ≥95%.

---

## Lịch sử thay đổi

| Date | Metric | Trước | Sau | Commit |
|------|--------|-------|-----|--------|
| 2026-05-19 | Router accuracy (4-intent) | — | 82.4% | baseline |
| 2026-05-22 | Router accuracy (2-intent, sau Option C) | 82.4% | 98.6% | (user commit) |
| 2026-05-22 | RAG P@5 (curated, 17 cases) | — | 0.68 | annotate script |
| 2026-05-22 | RAG nDCG@10 (curated, biased) | — | 0.96 | annotate script |
| 2026-05-22 | Refusal accuracy | — | 100% | refusal_gold |
