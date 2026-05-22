"""scripts/warm_models.py — Pre-load embedding + optional reranker before demo/deploy.

Tránh cold start 30s–5 phút trên request đầu tiên.

Usage:
    cd backend-v2
    python -m scripts.warm_models
    python -m scripts.warm_models --rerank   # also load cross-encoder (~2GB)
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--rerank",
        action="store_true",
        help="Also warm BAAI/bge-reranker-v2-m3 (slow, ~2GB download first time)",
    )
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("=" * 50)
    print("PACS++ Model Warm-up")
    print("=" * 50)

    t0 = time.time()
    from core.embeddings import EmbeddingModel

    EmbeddingModel.encode_query("warmup query phổi gan")
    print(f"[OK] Embedding model ({time.time() - t0:.1f}s)")

    t1 = time.time()
    from core.rag_engine import hybrid_search

    hybrid_search("tổn thương phổi", top_k=3, use_reranker=False)
    print(f"[OK] hybrid_search cold path ({time.time() - t1:.1f}s)")

    if args.rerank:
        import config

        if not getattr(config, "RERANK_ENABLED", True):
            print("[SKIP] RERANK_ENABLED=false in config")
        else:
            t2 = time.time()
            from core.reranker import rerank

            dummy = [
                {
                    "report_id": 1,
                    "findings": "nốt phổi",
                    "conclusion": "theo dõi",
                    "score": 0.9,
                }
            ]
            rerank("u gan", dummy, top_k=1)
            print(f"[OK] reranker model ({time.time() - t2:.1f}s)")

    print("=" * 50)
    print(f"Total: {time.time() - t0:.1f}s — ready for demo")
    print("=" * 50)


if __name__ == "__main__":
    main()
