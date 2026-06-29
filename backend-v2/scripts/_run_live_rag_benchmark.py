"""One-shot live RAG benchmark — Keyword / Dense / BM25 / Hybrid on PostgreSQL."""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.rag_engine import keyword_search, dense_search, sparse_search, hybrid_search

GOLD = (
    Path(__file__).resolve().parents[2]
    / "_archive"
    / "backend-v2"
    / "tests"
    / "data"
    / "rag_gold_curated.jsonl"
)


def load_gold():
    items = []
    for line in GOLD.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        if item.get("relevant_report_ids"):
            items.append(item)
    return items


def p_at_k(ids, rel, k=5):
    top = ids[:k]
    return len(set(top) & set(rel)) / k if top else 0.0


def mrr(ids, rel):
    rel_set = set(rel)
    for i, rid in enumerate(ids):
        if rid in rel_set:
            return 1.0 / (i + 1)
    return 0.0


def ndcg(ids, rel, k=10):
    rel_set = set(rel)
    dcg = sum(1 / math.log2(i + 2) for i, d in enumerate(ids[:k]) if d in rel_set)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(rel_set), k)))
    return dcg / ideal if ideal else 0.0


def main():
    gold = load_gold()
    methods = {
        "Keyword (ILIKE)": lambda q: keyword_search(q, limit=10),
        "Dense (pgvector)": lambda q: dense_search(q, top_k=10),
        "BM25": lambda q: sparse_search(q, top_k=10),
        "Hybrid+RRF": lambda q: hybrid_search(q, top_k=10, use_reranker=False),
        "Hybrid+Rerank": lambda q: hybrid_search(q, top_k=10, use_reranker=True),
    }

    print("=" * 72)
    print("LIVE RAG BENCHMARK — PostgreSQL")
    print(f"Gold set: {len(gold)} queries | Source: rag_gold_curated.jsonl")
    print("=" * 72)
    print(f"{'Method':<22} {'P@5':>8} {'MRR':>8} {'nDCG@10':>10} {'Avg ms':>10}")
    print("-" * 72)

    for name, fn in methods.items():
        p5s, mrrs, ndcgs, lats = [], [], [], []
        for item in gold:
            t0 = time.time()
            res = fn(item["query"])
            lat = (time.time() - t0) * 1000
            ids = [r["report_id"] for r in res if r.get("report_id")]
            rel = item["relevant_report_ids"]
            p5s.append(p_at_k(ids, rel, 5))
            mrrs.append(mrr(ids, rel))
            ndcgs.append(ndcg(ids, rel, 10))
            lats.append(lat)
        print(
            f"{name:<22} {sum(p5s)/len(p5s):>8.3f} {sum(mrrs)/len(mrrs):>8.3f} "
            f"{sum(ndcgs)/len(ndcgs):>10.3f} {sum(lats)/len(lats):>9.0f}ms"
        )

    print("-" * 72)
    print("Worst 5 queries (Hybrid+RRF):")
    scored = []
    for item in gold:
        res = hybrid_search(item["query"], top_k=10, use_reranker=False)
        ids = [r["report_id"] for r in res if r.get("report_id")]
        rel = item["relevant_report_ids"]
        scored.append(
            (ndcg(ids, rel, 10), item["id"], item["query"], p_at_k(ids, rel, 5))
        )
    for nd, qid, q, p5 in sorted(scored)[:5]:
        print(f"  [{qid}] P@5={p5:.2f} nDCG={nd:.2f} | {q[:50]}")
    print("=" * 72)


if __name__ == "__main__":
    main()
