"""scripts/_export_review_md.py — Export rag_gold review document with FULL report content.

Output: docs/RAG_GOLD_REVIEW.md
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from database.connection import engine as get_engine_obj


def get_engine():
    return get_engine_obj

GOLD = Path("tests/data/rag_gold_curated.jsonl")
OUT = Path("../docs/RAG_GOLD_REVIEW.md")


def load_reports(report_ids: set[int]) -> dict[int, dict]:
    if not report_ids:
        return {}
    eng = get_engine()
    rows = {}
    with eng.connect() as conn:
        q = text(
            "SELECT r.id, r.findings, r.conclusion, s.modality, p.full_name "
            "FROM diagnostic_reports r JOIN studies s ON r.study_id = s.id "
            "JOIN patients p ON s.patient_id = p.id "
            "WHERE r.id = ANY(:ids)"
        )
        for row in conn.execute(q, {"ids": list(report_ids)}).mappings():
            rows[row["id"]] = dict(row)
    return rows


def main():
    items = [json.loads(l) for l in GOLD.read_text(encoding="utf-8").splitlines() if l.strip()]
    all_ids: set[int] = set()
    for it in items:
        for cid in it.get("candidate_report_ids", []) or []:
            all_ids.add(cid)
    reports = load_reports(all_ids)
    print(f"Loaded {len(reports)} reports for {len(items)} queries")

    lines = [
        "# RAG Gold — Review Document",
        "",
        f"Tổng: {len(items)} queries. Mục tiêu: với mỗi query, đánh dấu (✅) các report ID **thực sự liên quan**.",
        "",
        "**Cách dùng:**",
        "1. Đọc query + full content mỗi candidate.",
        "2. Quyết định ID nào đúng → ghi vào cột **Decision** dưới mỗi query (hoặc trong chat).",
        "3. Nếu không có ID đúng → đánh dấu `no_corpus_match: true`.",
        "",
        "---",
        "",
    ]

    for it in items:
        qid = it["id"]
        query = it["query"]
        auto = it.get("relevant_report_ids", [])
        cands = it.get("candidate_report_ids", []) or []
        tags = ", ".join(it.get("tags", []))

        lines.append(f"## {qid} — `{query}`")
        lines.append("")
        lines.append(f"- **tags**: {tags}")
        lines.append(f"- **auto-curated `relevant_report_ids`**: {auto}")
        lines.append(f"- **candidates** ({len(cands)}): {cands}")
        lines.append("")

        for cid in cands:
            r = reports.get(cid)
            if not r:
                lines.append(f"### Report #{cid} — (NOT FOUND)\n")
                continue
            mod = r["modality"] or "-"
            patient = r["full_name"] or ""
            findings = (r["findings"] or "").strip()
            concl = (r["conclusion"] or "").strip()
            mark = " ⭐ AUTO" if cid in auto else ""
            lines.append(f"### Report #{cid} — {mod} — {patient}{mark}")
            lines.append("")
            lines.append("**Findings:**")
            lines.append("")
            lines.append("```")
            lines.append(findings if findings else "(empty)")
            lines.append("```")
            lines.append("")
            lines.append(f"**Conclusion:** {concl if concl else '(empty)'}")
            lines.append("")

        lines.append("**Decision (điền vào):**")
        lines.append("")
        lines.append(f"- Relevant IDs: `[ ]`  ← bạn điền")
        lines.append(f"- `no_corpus_match`: false")
        lines.append("")
        lines.append("---")
        lines.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT.resolve()} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
