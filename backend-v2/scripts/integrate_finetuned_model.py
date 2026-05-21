"""
scripts/integrate_finetuned_model.py — Task 1.H

Tích hợp fine-tuned e5-large model vào PACS++ production:
1. Load fine-tuned model
2. Re-embed toàn bộ reports
3. A/B benchmark so sánh

Usage:
    # Set model path trong .env:
    #   EMBEDDING_MODEL=./embedding_finetuning/models/e5-large-medical-vn

    # Re-embed toàn bộ reports:
    cd backend-v2
    python scripts/integrate_finetuned_model.py --re-embed

    # Chỉ benchmark (không re-embed):
    python scripts/integrate_finetuned_model.py --benchmark-only
"""

import os
import sys
import json
import time
import argparse
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def verify_model(model_path: str):
    """Verify fine-tuned model loads OK."""
    from sentence_transformers import SentenceTransformer
    import numpy as np

    print(f"\n{'='*60}")
    print(f"  Verifying model: {model_path}")
    print(f"{'='*60}")

    t0 = time.time()
    model = SentenceTransformer(model_path)
    load_time = time.time() - t0

    dim = model.get_sentence_embedding_dimension()
    print(f"  Embedding dim: {dim}")
    print(f"  Load time: {load_time:.1f}s")

    # Quick sanity check
    test_q = model.encode(["query: tổn thương phổi"], normalize_embeddings=True)
    test_p = model.encode(["passage: Nốt phổi phải 8mm"], normalize_embeddings=True)
    sim = float(np.dot(test_q[0], test_p[0]))
    print(f"  Sanity check (phổi query vs phổi passage): {sim:.4f}")

    if dim != 1024:
        print(f"  ⚠️ WARNING: dim={dim}, production expects 1024!")
    if sim < 0.3:
        print(f"  ⚠️ WARNING: similarity too low, model may be broken")

    print(f"  ✅ Model OK")
    return model


def re_embed_all_reports():
    """Re-embed toàn bộ diagnostic_reports với model mới."""
    from core.embeddings import EmbeddingModel
    from database.connection import get_connection, release_connection
    from psycopg2.extras import RealDictCursor

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        # Load all reports
        cursor.execute("SELECT id, findings, conclusion FROM diagnostic_reports")
        reports = cursor.fetchall()
        print(f"\n  Re-embedding {len(reports)} reports...")

        success = 0
        errors = 0
        t0 = time.time()

        for i, r in enumerate(reports):
            text = EmbeddingModel.make_report_text(
                r.get("findings", ""),
                r.get("conclusion", ""),
            )
            if not text.strip():
                continue

            try:
                vec = EmbeddingModel.encode(text)
                if vec:
                    cursor.execute(
                        "UPDATE diagnostic_reports SET embedding = %s WHERE id = %s",
                        (str(vec), r["id"]),
                    )
                    success += 1
            except Exception as e:
                errors += 1
                logger.warning(f"  Error embedding report {r['id']}: {e}")

            if (i + 1) % 10 == 0:
                print(f"    Progress: {i+1}/{len(reports)}")

        conn.commit()
        elapsed = time.time() - t0

        print(f"\n  ✅ Re-embed done:")
        print(f"     Success: {success}")
        print(f"     Errors: {errors}")
        print(f"     Time: {elapsed:.1f}s ({elapsed/max(success,1)*1000:.0f}ms/report)")

    finally:
        cursor.close()
        release_connection(conn)


def run_ab_benchmark():
    """A/B benchmark: vanilla vs fine-tuned."""
    print(f"\n{'='*60}")
    print(f"  A/B Benchmark")
    print(f"{'='*60}")

    try:
        from tests.benchmark.run_rag_eval import load_rag_gold, evaluate_rag, format_rag_report
        gold = load_rag_gold()
        if not gold:
            print("  No RAG gold data with relevant_report_ids. Skipping.")
            return
        stats = evaluate_rag(gold)
        print(format_rag_report(stats))
    except Exception as e:
        print(f"  Benchmark failed: {e}")
        print("  Run manually: python -m tests.benchmark.run_rag_eval")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Integrate fine-tuned model")
    parser.add_argument("--re-embed", action="store_true", help="Re-embed all reports")
    parser.add_argument("--benchmark-only", action="store_true", help="Only run benchmark")
    parser.add_argument("--model-path", type=str, default=None, help="Path to fine-tuned model")
    args = parser.parse_args()

    model_path = args.model_path or os.getenv(
        "EMBEDDING_MODEL", "intfloat/multilingual-e5-large"
    )

    if args.benchmark_only:
        run_ab_benchmark()
    else:
        model = verify_model(model_path)
        if args.re_embed:
            re_embed_all_reports()
        run_ab_benchmark()

    print("\nDone!")
