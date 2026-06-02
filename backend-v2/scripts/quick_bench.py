"""Quick benchmark after fix — queries co dau (thuc te)"""
import sys, os, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
logging.basicConfig(level=logging.WARNING)

from core.embeddings import EmbeddingModel
EmbeddingModel.get_model()

from core.reranker import get_reranker, RERANK_ENABLED
if RERANK_ENABLED:
    get_reranker()

print("Models warm. Running benchmark...\n")

queries = [
    "tổn thương phổi dạng mờ kính",
    "bóng tim to kèm dịch màng phổi",
    "thoát vị đĩa đệm cột sống",
    "viêm phổi thùy phải",
    "gãy xương sườn bên trái",
]

from core.rag_engine import hybrid_search, dense_search

for q in queries:
    # Dense only
    t0 = time.perf_counter()
    dr = dense_search(q, top_k=5)
    t_dense = (time.perf_counter() - t0) * 1000

    # Hybrid full
    t0 = time.perf_counter()
    hr = hybrid_search(q, top_k=5)
    t_hybrid = (time.perf_counter() - t0) * 1000

    print(f'Query: "{q}"')
    print(f'  Dense:  {len(dr)} results in {t_dense:.0f}ms', end="")
    if dr:
        print(f' (top: {dr[0]["score"]:.4f})')
    else:
        print(" (NO RESULTS)")
    print(f'  Hybrid: {len(hr)} results in {t_hybrid:.0f}ms', end="")
    if hr:
        print(f' (top: {hr[0]["score"]:.4f})')
        # Show top result
        top = hr[0]
        print(f'    Top: #{top["report_id"]} dense={top.get("dense_score",0):.4f} sparse={top.get("sparse_score",0):.4f}')
        print(f'    -> {(top.get("conclusion") or "")[:80]}')
    else:
        print(" (NO RESULTS)")
    print()

print("[DONE]")
