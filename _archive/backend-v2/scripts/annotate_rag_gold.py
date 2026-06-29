"""scripts/annotate_rag_gold.py — Auto-suggest relevant_report_ids for rag_gold.jsonl

Problem: rag_gold.jsonl ships with empty relevant_report_ids → RAG eval impossible.
Solution: for each query, run BM25 + dense search, suggest top-N candidates,
write back as `candidate_report_ids` + snippets. Human reviews + promotes
to `relevant_report_ids`.

Pipeline:
  load gold → for each query: hybrid_search top 10 → collect (id, snippet, score)
  → write augmented file: tests/data/rag_gold_candidates.jsonl

Usage:
    cd backend-v2
    python -m scripts.annotate_rag_gold              # write candidates file
    python -m scripts.annotate_rag_gold --in-place   # OVERWRITE rag_gold.jsonl (dangerous)
    python -m scripts.annotate_rag_gold --top 5      # suggest top-5 only

Output schema (candidate file):
  {
    "id": "RAG001",
    "query": "tổn thương phổi dạng nốt",
    "relevant_report_ids": [],          # ← unchanged (human fills)
    "candidate_report_ids": [12, 47, 8], # ← auto-suggested by hybrid_search
    "candidates_preview": [
      {"id": 12, "score": 0.83, "snippet": "Findings: nốt đặc thùy trên phổi phải..."},
      ...
    ],
    "tags": [...]
  }

Workflow:
  1. Reviewer opens rag_gold_candidates.jsonl
  2. For each candidate snippet: if relevant → add id to relevant_report_ids
  3. Save curated file as tests/data/rag_gold.jsonl
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


GOLD_PATH = Path(__file__).parent.parent / "tests" / "data" / "rag_gold.jsonl"
CAND_PATH = Path(__file__).parent.parent / "tests" / "data" / "rag_gold_candidates.jsonl"


def load_gold(path: Path) -> List[dict]:
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def truncate(text: str, n: int = 160) -> str:
    text = (text or "").strip().replace("\n", " ")
    return text[:n] + ("..." if len(text) > n else "")


def annotate_one(query: str, top_k: int) -> List[dict]:
    """Run hybrid_search and return preview list."""
    from core.rag_engine import hybrid_search

    # Disable reranker for speed; we want raw recall, not precision
    results = hybrid_search(query, top_k=top_k, use_reranker=False)
    return [
        {
            "id": r["report_id"],
            "score": round(float(r.get("score", 0)), 4),
            "modality": r.get("modality"),
            "snippet": truncate(
                f"{r.get('findings', '')} | {r.get('conclusion', '')}"
            ),
        }
        for r in results
    ]


def _query_tokens(query: str) -> List[str]:
    """Strip punctuation, lowercase, keep tokens >= 3 chars (anatomy terms)."""
    import re
    cleaned = re.sub(r"[^\wÀ-ỹ]+", " ", query.lower())
    return [t for t in cleaned.split() if len(t) >= 3]


def _expanded_match_tokens(query: str) -> List[str]:
    """Query tokens + synonym-expanded variants (W1-01)."""
    from core.query_rewriter import expand_synonyms

    tokens = set(_query_tokens(query))
    for variant in expand_synonyms(query):
        tokens.update(_query_tokens(variant))
    return [t for t in tokens if len(t) >= 3]


def auto_curate(
    candidates: List[dict],
    query: str,
    min_score: float = 0.70,
) -> tuple[List[int], List[str]]:
    """Heuristic: score threshold + synonym-aware token match in snippet.

    Returns (relevant_ids, match_tokens_used) for reviewer audit trail.
    """
    tokens = _expanded_match_tokens(query)
    if not tokens:
        return [], []

    # Short queries (≤3 words): slightly lower threshold — dense scores vary
    word_count = len(query.split())
    threshold = 0.65 if word_count <= 3 else min_score

    relevant = []
    for c in candidates:
        score = c.get("score", 0)
        snippet = (c.get("snippet") or "").lower()
        if score < threshold:
            continue
        if any(tok in snippet for tok in tokens):
            relevant.append(c["id"])
    return relevant, tokens


def main():
    parser = argparse.ArgumentParser(description="Auto-suggest relevant_report_ids for rag_gold.jsonl")
    parser.add_argument("--top", type=int, default=10, help="Top-K candidates per query")
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="OVERWRITE rag_gold.jsonl (only use after manual review)",
    )
    parser.add_argument("--force", action="store_true", help="Re-annotate even if relevant_report_ids non-empty")
    parser.add_argument(
        "--curate",
        action="store_true",
        help="Auto-curate: promote candidates with score>=0.7 + keyword match into relevant_report_ids. "
        "Writes to rag_gold_curated.jsonl (still review before use!)",
    )
    parser.add_argument("--min-score", type=float, default=0.70, help="Curate threshold (default 0.70)")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    if not GOLD_PATH.exists():
        print(f"ERROR: gold file not found: {GOLD_PATH}", file=sys.stderr)
        sys.exit(1)

    items = load_gold(GOLD_PATH)
    print(f"Loaded {len(items)} gold queries from {GOLD_PATH.name}")

    # Smoke check DB before heavy loop
    try:
        from database.connection import get_connection, release_connection
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM diagnostic_reports WHERE embedding IS NOT NULL")
        n = cur.fetchone()[0]
        cur.close()
        release_connection(conn)
        print(f"DB OK: {n} reports with embeddings available")
        if n == 0:
            print("WARN: no embedded reports — hybrid_search will return []. "
                  "Run scripts/embed_existing.py first.")
    except Exception as e:
        print(f"ERROR: DB unavailable ({e})", file=sys.stderr)
        print("Hint: ensure docker-compose up postgres + .env DB_* configured", file=sys.stderr)
        sys.exit(2)

    annotated = []
    for it in items:
        if not args.force and it.get("relevant_report_ids"):
            print(f"  [{it['id']}] already annotated ({len(it['relevant_report_ids'])} ids), skipping")
            annotated.append(it)
            continue

        try:
            previews = annotate_one(it["query"], top_k=args.top)
        except Exception as e:
            print(f"  [{it['id']}] FAILED: {e}", file=sys.stderr)
            previews = []

        cand_ids = [p["id"] for p in previews]
        new_item = {
            **it,
            "candidate_report_ids": cand_ids,
            "candidates_preview": previews,
        }
        if args.curate:
            curated, match_tokens = auto_curate(
                previews, it["query"], min_score=args.min_score
            )
            new_item["relevant_report_ids"] = curated
            new_item["auto_curate_match_tokens"] = match_tokens[:20]
        annotated.append(new_item)
        marker = f" → curated {len(new_item.get('relevant_report_ids', []))}" if args.curate else ""
        print(f"  [{it['id']}] '{it['query'][:40]}' → {len(cand_ids)} candidates{marker}")

    if args.in_place:
        out_path = GOLD_PATH
        confirm = input(f"\nOverwrite {out_path}? (yes/N): ")
        if confirm.strip().lower() != "yes":
            print("Aborted.")
            sys.exit(0)
    elif args.curate:
        out_path = GOLD_PATH.with_name("rag_gold_curated.jsonl")
    else:
        out_path = CAND_PATH

    with open(out_path, "w", encoding="utf-8") as f:
        for it in annotated:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(f"\nWrote {len(annotated)} items to {out_path}")

    if args.curate:
        n_with = sum(1 for it in annotated if it.get("relevant_report_ids"))
        n_empty = len(annotated) - n_with
        print(f"\nCuration stats:")
        print(f"  Annotated:  {n_with}/{len(annotated)}")
        print(f"  Empty (corpus gap or no keyword match): {n_empty}")
        print("\nReview required: human MUST verify auto-promoted ids before training/eval.")

    if not args.in_place:
        print(
            "\nNext steps:\n"
            "  1. Open " + out_path.name + "\n"
            "  2. For each candidate: read snippet, decide if relevant\n"
            "  3. Promote relevant ids into `relevant_report_ids` array\n"
            "  4. Save curated file as tests/data/rag_gold.jsonl\n"
            "  5. Run: python -m tests.benchmark.run_rag_eval"
        )


if __name__ == "__main__":
    main()
