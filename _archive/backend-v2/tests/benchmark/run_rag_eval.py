"""
tests/benchmark/run_rag_eval.py — RAG Benchmark (P@5, nDCG@10, latency)

Task 1.F: Baseline evaluation cho hybrid_search quality.
Cần Postgres + embedded reports để chạy.

Usage:
    cd backend-v2
    python -m tests.benchmark.run_rag_eval
"""

import json
import math
import os
import sys
import time
import logging
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

logger = logging.getLogger(__name__)


def load_rag_gold(path: Path = None) -> list:
    """Load RAG gold set. Default: tests/data/rag_gold.jsonl."""
    gold_path = path or (Path(__file__).parent.parent / "data" / "rag_gold.jsonl")
    items = []
    with open(gold_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                item = json.loads(line)
                # Chỉ eval câu có relevant_report_ids
                if item.get("relevant_report_ids"):
                    items.append(item)
    return items


def compute_p_at_k(retrieved_ids: list, relevant_ids: set, k: int = 5) -> float:
    """Precision@K."""
    top_k = retrieved_ids[:k]
    if not top_k:
        return 0.0
    return len(set(top_k) & relevant_ids) / k


def compute_ndcg(retrieved_ids: list, relevant_ids: set, k: int = 10) -> float:
    """Normalized Discounted Cumulative Gain @K."""
    dcg = sum(
        1 / math.log2(i + 2)
        for i, d in enumerate(retrieved_ids[:k])
        if d in relevant_ids
    )
    ideal = sum(
        1 / math.log2(i + 2)
        for i in range(min(len(relevant_ids), k))
    )
    return dcg / ideal if ideal > 0 else 0.0


def evaluate_rag(
    gold: list,
    use_reranker: bool | None = None,
    use_rewriter: bool = False,
) -> dict:
    """Run RAG evaluation."""
    from core.rag_engine import hybrid_search

    results = []
    for item in gold:
        t0 = time.time()
        retrieved = hybrid_search(
            item["query"],
            top_k=10,
            use_reranker=use_reranker,
            use_rewriter=use_rewriter,
        )
        latency_ms = (time.time() - t0) * 1000

        ids = [r["report_id"] for r in retrieved]
        relevant = set(item["relevant_report_ids"])

        p5 = compute_p_at_k(ids, relevant, 5)
        ndcg10 = compute_ndcg(ids, relevant, 10)
        first_rank = next(
            (i + 1 for i, d in enumerate(ids) if d in relevant),
            None,
        )

        results.append({
            "id": item["id"],
            "query": item["query"],
            "p5": round(p5, 4),
            "ndcg10": round(ndcg10, 4),
            "latency_ms": round(latency_ms, 1),
            "first_relevant_rank": first_rank,
            "retrieved_count": len(ids),
        })

    # Aggregate
    n = len(results) or 1
    mean_p5 = sum(r["p5"] for r in results) / n
    mean_ndcg10 = sum(r["ndcg10"] for r in results) / n
    mean_latency = sum(r["latency_ms"] for r in results) / n

    # Worst queries
    worst = sorted(results, key=lambda r: r["ndcg10"])[:5]

    return {
        "total": len(results),
        "mean_p5": round(mean_p5, 4),
        "mean_ndcg10": round(mean_ndcg10, 4),
        "mean_latency_ms": round(mean_latency, 1),
        "worst_queries": worst,
        "per_query": results,
        "use_reranker": use_reranker,
        "use_rewriter": use_rewriter,
    }


def run_benchmark_matrix(gold: list) -> list:
    """Run 4 configs: rerank ON/OFF × rewriter ON/OFF."""
    configs = [
        ("rerank=OFF rewrite=OFF", False, False),
        ("rerank=OFF rewrite=ON", False, True),
        ("rerank=ON  rewrite=OFF", True, False),
        ("rerank=ON  rewrite=ON", True, True),
    ]
    rows = []
    for label, rerank, rewrite in configs:
        print(f"\n>>> {label} ...")
        stats = evaluate_rag(gold, use_reranker=rerank, use_rewriter=rewrite)
        rows.append({"label": label, **stats})
    return rows


def format_matrix_report(rows: list) -> str:
    lines = [
        "",
        "=" * 72,
        "RAG BENCHMARK MATRIX (rerank × rewriter)",
        "=" * 72,
        f"{'Config':<28} {'P@5':>8} {'nDCG@10':>10} {'Latency':>10}",
        "-" * 72,
    ]
    best_p5 = max(r["mean_p5"] for r in rows)
    best_ndcg = max(r["mean_ndcg10"] for r in rows)
    for r in rows:
        p5_mark = " *" if r["mean_p5"] == best_p5 else ""
        ndcg_mark = " *" if r["mean_ndcg10"] == best_ndcg else ""
        lines.append(
            f"{r['label']:<28} {r['mean_p5']:>8.4f}{p5_mark:<2} "
            f"{r['mean_ndcg10']:>10.4f}{ndcg_mark:<2} {r['mean_latency_ms']:>8.0f}ms"
        )
    lines.append("-" * 72)
    lines.append("* = best in column")
    lines.append("=" * 72)
    return "\n".join(lines)


def format_rag_report(stats: dict) -> str:
    lines = [
        "=" * 60,
        "RAG GOLD EVALUATION",
        "=" * 60,
        f"Total queries:      {stats['total']}",
        f"Mean P@5:           {stats['mean_p5']:.4f}",
        f"Mean nDCG@10:       {stats['mean_ndcg10']:.4f}",
        f"Mean latency:       {stats['mean_latency_ms']:.1f}ms",
        "",
        "Worst 5 queries (by nDCG@10):",
    ]
    for w in stats["worst_queries"]:
        lines.append(
            f"  [{w['id']}] '{w['query'][:40]}' "
            f"P@5={w['p5']:.2f} nDCG={w['ndcg10']:.2f} "
            f"lat={w['latency_ms']:.0f}ms rank1={w['first_relevant_rank']}"
        )
    lines.append("=" * 60)
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", type=str, default=None,
                        help="Path to gold JSONL (default: tests/data/rag_gold.jsonl)")
    parser.add_argument("--matrix", action="store_true",
                        help="Run 4-config benchmark matrix (rerank × rewriter)")
    parser.add_argument("--rerank", choices=["on", "off"], default=None,
                        help="Override reranker (default: config.RERANK_ENABLED)")
    parser.add_argument("--rewrite", action="store_true",
                        help="Enable query rewriter (synonym expansion)")
    args = parser.parse_args()

    gold = load_rag_gold(Path(args.gold) if args.gold else None)
    if not gold:
        print("No RAG gold items with relevant_report_ids. "
              "Populate tests/data/rag_gold.jsonl first.")
        print("Run: python -m scripts.annotate_rag_gold --curate")
        sys.exit(0)

    if args.matrix:
        rows = run_benchmark_matrix(gold)
        print(format_matrix_report(rows))
        best = max(rows, key=lambda r: (r["mean_p5"], r["mean_ndcg10"]))
        print(f"\nBest P@5 config: {best['label']}")
    else:
        use_reranker = None
        if args.rerank == "on":
            use_reranker = True
        elif args.rerank == "off":
            use_reranker = False
        stats = evaluate_rag(gold, use_reranker=use_reranker, use_rewriter=args.rewrite)
        print(format_rag_report(stats))
