"""Benchmark search latency — do thoi gian tung buoc"""
import sys, os, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
logging.basicConfig(level=logging.WARNING)

from core.embeddings import EmbeddingModel, restore_diacritics
from core.reranker import get_reranker, RERANK_ENABLED
from core.rag_engine import dense_search, sparse_search, hybrid_search

# Warm up
print("Warming up models...")
t0 = time.perf_counter()
EmbeddingModel.get_model()
t_embed_load = time.perf_counter() - t0

t0 = time.perf_counter()
if RERANK_ENABLED:
    get_reranker()
t_reranker_load = time.perf_counter() - t0

# Warm up diacritics dict
restore_diacritics("test warmup")

print(f"  Embedding model load: {t_embed_load:.1f}s")
print(f"  Reranker load: {t_reranker_load:.1f}s")
print(f"  Reranker enabled: {RERANK_ENABLED}")
print()

queries = [
    ("CO DAU", "tổn thương phổi dạng mờ kính"),
    ("CO DAU", "bóng tim to kèm dịch màng phổi"),
    ("CO DAU", "thoát vị đĩa đệm cột sống"),
    ("CO DAU", "gãy xương sườn bên trái"),
    ("KHONG DAU", "ton thuong phoi dang mo kinh"),
    ("KHONG DAU", "bong tim to kem dich mang phoi"),
    ("KHONG DAU", "thoat vi dia dem cot song"),
    ("KHONG DAU", "gay xuong suon ben trai"),
]

results = []
print(f"{'Type':<12} {'Query':<40} {'Diacr':>6} {'Dense':>6} {'Sparse':>7} {'Hybrid':>7} {'D#':>3} {'H#':>3} {'TopSim':>7}")
print("-" * 100)

for qtype, q in queries:
    # Diacritics
    t0 = time.perf_counter()
    restored = restore_diacritics(q)
    t_diac = (time.perf_counter() - t0) * 1000

    # Dense
    t0 = time.perf_counter()
    dr = dense_search(q, top_k=5)
    t_dense = (time.perf_counter() - t0) * 1000

    # Sparse
    t0 = time.perf_counter()
    sr = sparse_search(q, top_k=5)
    t_sparse = (time.perf_counter() - t0) * 1000

    # Hybrid
    t0 = time.perf_counter()
    hr = hybrid_search(q, top_k=5)
    t_hybrid = (time.perf_counter() - t0) * 1000

    top_sim = hr[0]["score"] if hr else 0

    print(f"{qtype:<12} {q:<40} {t_diac:>5.0f}ms {t_dense:>5.0f}ms {t_sparse:>6.0f}ms {t_hybrid:>6.0f}ms {len(dr):>3} {len(hr):>3} {top_sim:>7.4f}")
    results.append({
        "type": qtype, "query": q,
        "t_diac": t_diac, "t_dense": t_dense,
        "t_sparse": t_sparse, "t_hybrid": t_hybrid,
        "d_count": len(dr), "h_count": len(hr), "top_sim": top_sim
    })

# Summary
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
avg_dense = sum(r["t_dense"] for r in results) / len(results)
avg_sparse = sum(r["t_sparse"] for r in results) / len(results)
avg_hybrid = sum(r["t_hybrid"] for r in results) / len(results)
avg_diac = sum(r["t_diac"] for r in results) / len(results)

cd = [r for r in results if r["type"] == "CO DAU"]
kd = [r for r in results if r["type"] == "KHONG DAU"]

avg_hybrid_cd = sum(r["t_hybrid"] for r in cd) / len(cd)
avg_hybrid_kd = sum(r["t_hybrid"] for r in kd) / len(kd)

print(f"  Diacritics restore:  avg {avg_diac:.1f}ms")
print(f"  Dense search:        avg {avg_dense:.0f}ms")
print(f"  Sparse search:       avg {avg_sparse:.0f}ms")
print(f"  Hybrid search:       avg {avg_hybrid:.0f}ms")
print(f"    - Co dau:          avg {avg_hybrid_cd:.0f}ms")
print(f"    - Khong dau:       avg {avg_hybrid_kd:.0f}ms")
print(f"  Reranker enabled:    {RERANK_ENABLED}")

# Breakdown hybrid
print(f"\n  Hybrid breakdown (estimated):")
print(f"    Encode query:      ~{avg_dense:.0f}ms")
print(f"    DB vector search:  ~50ms")
print(f"    BM25 sparse:       ~{avg_sparse:.0f}ms")
reranker_est = avg_hybrid - avg_dense - avg_sparse - 50
print(f"    Reranker:          ~{max(0, reranker_est):.0f}ms")
print(f"    Total:             ~{avg_hybrid:.0f}ms")

target = 3000
status = "PASS" if avg_hybrid < target else "FAIL"
print(f"\n  Target: <{target}ms => {status} ({avg_hybrid:.0f}ms)")
print("\n[DONE]")
