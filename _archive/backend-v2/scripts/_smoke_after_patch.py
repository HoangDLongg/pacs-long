"""scripts/_smoke_after_patch.py — Verify dense + sparse + hybrid sau khi patch normalize."""

import os
import sys
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.WARNING)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    from core.rag_engine import (
        dense_search,
        sparse_search,
        hybrid_search,
        MIN_SIMILARITY_THRESHOLD,
    )

    print(f"MIN_SIMILARITY_THRESHOLD = {MIN_SIMILARITY_THRESHOLD}\n")

    print("=== DENSE ===")
    for q in ["u gan", "gan to nốt", "tổn thương phổi dạng nốt", "viem phoi", "sỏi thận"]:
        rs = dense_search(q, top_k=5)
        ids = [(r["report_id"], r["score"]) for r in rs]
        print(f"  {q!r:35s} → {len(rs)}: {ids}")

    print("\n=== SPARSE (no diacritics) ===")
    for q in ["viem phoi", "u gan", "soi than", "gay xuong", "voi hoa dong mach chu"]:
        rs = sparse_search(q, top_k=5)
        ids = [(r["report_id"], r["score"]) for r in rs]
        print(f"  {q!r:35s} → {len(rs)}: {ids}")

    print("\n=== HYBRID (rerank off) ===")
    for q in ["u gan", "viem phoi", "soi than", "tổn thương phổi"]:
        rs = hybrid_search(q, top_k=5, use_reranker=False)
        ids = [(r["report_id"], r["score"]) for r in rs]
        print(f"  {q!r:35s} → {len(rs)}: {ids}")


if __name__ == "__main__":
    main()
