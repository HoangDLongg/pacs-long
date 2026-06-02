"""Print per-query RAG eval detail."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.benchmark.run_rag_eval import load_rag_gold, evaluate_rag, format_rag_report

if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    items = [
        json.loads(l)
        for l in Path("tests/data/rag_gold.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    reviewed = sum(1 for i in items if i.get("relevant_report_ids") or i.get("no_corpus_match"))
    print(f"Gold reviewed: {reviewed}/{len(items)}")
    print(f"Evaluable: {sum(1 for i in items if i.get('relevant_report_ids'))}/{len(items)}")
    print(f"RERANK_ENABLED env: {os.environ.get('RERANK_ENABLED', '(config default)')}\n")

    stats = evaluate_rag(load_rag_gold())
    print(format_rag_report(stats))
    print("\nAll queries:")
    for r in stats["per_query"]:
        print(
            f"  [{r['id']}] P@5={r['p5']:.2f} nDCG={r['ndcg10']:.2f} "
            f"rank1={r['first_relevant_rank']} lat={r['latency_ms']:.0f}ms"
        )
