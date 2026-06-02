"""
benchmark_search.py — Benchmark latency từng bước trong RAG pipeline
Đo thời gian: classify → embed → dense → sparse → RRF → rerank → summarize → grounding
"""
import time
import sys
import os
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Suppress noisy logs
import logging
logging.basicConfig(level=logging.WARNING)

print("=" * 70)
print("PACS++ RAG Pipeline Latency Benchmark")
print("=" * 70)

# ── Step 0: Warm up embedding model ──────────────────────
print("\n[Step 0] Loading embedding model (cold start)...")
t0 = time.perf_counter()
from core.embeddings import EmbeddingModel
EmbeddingModel.get_model()
t_model_load = time.perf_counter() - t0
print(f"  ✓ Model loaded in {t_model_load:.2f}s")

# ── Step 0.5: Warm up reranker ──────────────────────────
print("\n[Step 0.5] Loading reranker model...")
t0 = time.perf_counter()
try:
    from core.reranker import get_reranker, RERANK_ENABLED
    if RERANK_ENABLED:
        get_reranker()
        t_reranker_load = time.perf_counter() - t0
        print(f"  ✓ Reranker loaded in {t_reranker_load:.2f}s")
    else:
        t_reranker_load = 0
        print(f"  ⏭ Reranker disabled (RERANK_ENABLED=false)")
except Exception as e:
    t_reranker_load = 0
    print(f"  ⚠ Reranker failed: {e}")

# ── Test queries ──────────────────────────────────────────
queries = [
    "tổn thương phổi dạng mờ kính",
    "bóng tim to kèm dịch màng phổi",
    "u não có ngấm thuốc đối quang",
    "gãy xương sườn bên trái",
    "viêm phổi thùy phải",
]

print(f"\n{'─'*70}")
print(f"Testing {len(queries)} queries (models already warm)")
print(f"{'─'*70}")

all_results = []

for qi, query in enumerate(queries, 1):
    print(f"\n{'━'*70}")
    print(f"Query {qi}/{len(queries)}: \"{query}\"")
    print(f"{'━'*70}")
    timings = {"query": query}

    # 1. Query Router (classify)
    t0 = time.perf_counter()
    from core.query_router import classify
    intent, confidence, debug = classify(query)
    t_classify = time.perf_counter() - t0
    timings["classify"] = round(t_classify * 1000, 1)
    print(f"  1. Classify:          {t_classify*1000:8.1f}ms → {intent} ({confidence:.2f})")

    # 2. Query Parser (parse_filters)
    t0 = time.perf_counter()
    from core.query_parser import parse_filters
    filters = parse_filters(query)
    t_parse = time.perf_counter() - t0
    timings["parse_filters"] = round(t_parse * 1000, 1)
    filter_info = f"modality={filters.modality}, anatomy={filters.anatomy}"
    print(f"  2. Parse filters:     {t_parse*1000:8.1f}ms → {filter_info}")

    # 3. Encode query (embedding)
    t0 = time.perf_counter()
    query_vector = EmbeddingModel.encode_query(query)
    t_encode = time.perf_counter() - t0
    timings["encode_query"] = round(t_encode * 1000, 1)
    print(f"  3. Encode query:      {t_encode*1000:8.1f}ms → {len(query_vector)}d vector")

    # 4. Dense search (pgvector)
    t0 = time.perf_counter()
    from core.rag_engine import dense_search
    dense_results = dense_search(query, top_k=40)
    t_dense = time.perf_counter() - t0
    timings["dense_search"] = round(t_dense * 1000, 1)
    print(f"  4. Dense search:      {t_dense*1000:8.1f}ms → {len(dense_results)} results")

    # 5. Sparse search (BM25)
    t0 = time.perf_counter()
    from core.rag_engine import sparse_search
    sparse_results = sparse_search(query, top_k=40)
    t_sparse = time.perf_counter() - t0
    timings["sparse_search"] = round(t_sparse * 1000, 1)
    print(f"  5. Sparse/BM25:       {t_sparse*1000:8.1f}ms → {len(sparse_results)} results")

    # 6. Hybrid search (full pipeline: dense + sparse + RRF + filter + rerank)
    t0 = time.perf_counter()
    from core.rag_engine import hybrid_search
    hybrid_results = hybrid_search(query, top_k=10)
    t_hybrid = time.perf_counter() - t0
    timings["hybrid_search_total"] = round(t_hybrid * 1000, 1)
    print(f"  6. Hybrid (full):     {t_hybrid*1000:8.1f}ms → {len(hybrid_results)} results")

    # 7. Reranker only (if available)
    if RERANK_ENABLED and hybrid_results:
        t0 = time.perf_counter()
        from core.reranker import rerank
        reranked = rerank(query, hybrid_results[:20], top_k=10)
        t_rerank = time.perf_counter() - t0
        timings["rerank"] = round(t_rerank * 1000, 1)
        print(f"  7. Rerank:            {t_rerank*1000:8.1f}ms → {len(reranked)} results")
    else:
        timings["rerank"] = 0
        print(f"  7. Rerank:            SKIPPED")

    # 8. LLM Summarize (Ollama)
    if hybrid_results:
        t0 = time.perf_counter()
        from core.rag_generator import summarize
        gen = summarize(query, hybrid_results)
        t_summarize = time.perf_counter() - t0
        timings["summarize_llm"] = round(t_summarize * 1000, 1)
        fallback = gen.get("fallback", False)
        model = gen.get("model", "N/A")
        answer_len = len(gen.get("answer", ""))
        print(f"  8. LLM Summarize:     {t_summarize*1000:8.1f}ms → {answer_len} chars (model={model}, fallback={fallback})")
    else:
        timings["summarize_llm"] = 0
        print(f"  8. LLM Summarize:     SKIPPED (no results)")

    # 9. Grounding guard
    if hybrid_results and not gen.get("fallback"):
        t0 = time.perf_counter()
        from core.rag_generator import build_context
        from core.grounding import apply_grounding_guard
        context = build_context(hybrid_results[:5])
        guard = apply_grounding_guard(gen["answer"], hybrid_results[:5], context)
        t_ground = time.perf_counter() - t0
        timings["grounding"] = round(t_ground * 1000, 1)
        g_score = guard.get("grounding", {}).get("grounding_score", 0)
        print(f"  9. Grounding:         {t_ground*1000:8.1f}ms → score={g_score:.2f}")
    else:
        timings["grounding"] = 0
        print(f"  9. Grounding:         SKIPPED")

    # ── Total ──
    total = sum(v for k, v in timings.items() if k != "query" and isinstance(v, (int, float)))
    timings["total_ms"] = round(total, 1)
    print(f"  {'─'*50}")
    print(f"  TOTAL:                {total:8.1f}ms")

    all_results.append(timings)

# ── Summary table ──────────────────────────────────────────
print(f"\n\n{'='*90}")
print("SUMMARY TABLE (ms)")
print(f"{'='*90}")
cols = ["classify", "parse_filters", "encode_query", "dense_search", "sparse_search",
        "hybrid_search_total", "rerank", "summarize_llm", "grounding", "total_ms"]
header = f"{'Query':<30}" + "".join(f"{c:>14}" for c in cols)
print(header)
print("─" * len(header))
for r in all_results:
    row = f"{r['query'][:28]:<30}"
    for c in cols:
        row += f"{r.get(c, 0):>14.1f}"
    print(row)

# Averages
print("─" * len(header))
avg_row = f"{'AVERAGE':<30}"
for c in cols:
    vals = [r.get(c, 0) for r in all_results]
    avg = sum(vals) / len(vals) if vals else 0
    avg_row += f"{avg:>14.1f}"
print(avg_row)

# ── Bottleneck analysis ──
print(f"\n{'='*70}")
print("BOTTLENECK ANALYSIS")
print(f"{'='*70}")

avg_timings = {}
for c in cols:
    vals = [r.get(c, 0) for r in all_results]
    avg_timings[c] = sum(vals) / len(vals) if vals else 0

total_avg = avg_timings.get("total_ms", 1)
sorted_steps = sorted(
    [(k, v) for k, v in avg_timings.items() if k != "total_ms" and k != "hybrid_search_total"],
    key=lambda x: x[1], reverse=True
)

for step, ms in sorted_steps:
    pct = (ms / total_avg * 100) if total_avg > 0 else 0
    bar = "█" * int(pct / 2)
    print(f"  {step:<20} {ms:8.1f}ms ({pct:5.1f}%) {bar}")

print(f"\n  Model load (cold start): {t_model_load:.2f}s")
print(f"  Reranker load (cold start): {t_reranker_load:.2f}s")
print(f"\n[DONE]")
