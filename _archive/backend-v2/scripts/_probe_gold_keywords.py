"""scripts/_probe_gold_keywords.py — ILIKE probe corpus per gold query.

For each gold query, list reports whose findings/conclusion contain
specific Vietnamese/English keywords. This separates corpus gap from
annotation gap.

Output: docs/RAG_GOLD_PROBE.md
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from database.connection import engine


PROBES = [
    ("RAG001", "tổn thương phổi dạng nốt", ["nốt mờ phổi", "nốt phổi", "nốt đặc", "nodule"]),
    ("RAG002", "viêm phổi", ["viêm phổi", "đông đặc", "pneumonia", "consolidation"]),
    ("RAG003", "tràn dịch màng phổi", ["tràn dịch", "màng phổi", "pleural effusion"]),
    ("RAG004", "u gan", ["nốt gan", "khối gan", "u gan", "gan to", "tổn thương gan", "liver mass", "hcc"]),
    ("RAG005", "nhồi máu não", ["nhồi máu", "nhũn não", "infarct", "stroke", "đột quỵ"]),
    ("RAG006", "gãy xương đùi", ["gãy", "fracture", "xương đùi", "femur", "femoral"]),
    ("RAG007", "hẹp động mạch vành", ["động mạch vành", "coronary", "hẹp mạch vành", "stenosis vành"]),
    ("RAG008", "xuất huyết não", ["xuất huyết não", "tụ máu", "hematoma", "hemorrhage", "nội sọ"]),
    ("RAG009", "di căn xương", ["di căn", "metastasis", "thay thế tủy", "bone met"]),
    ("RAG010", "sỏi thận", ["sỏi thận", "sỏi bể thận", "renal calculus", "kidney stone", "nephrolithiasis"]),
    ("RAG011", "xẹp phổi", ["xẹp phổi", "atelectasis", "atelectatic"]),
    ("RAG012", "đau ngực", ["đau ngực"]),  # symptom — usually in clinical info, may not exist in findings
    ("RAG013", "u tuyến tiền liệt", ["tiền liệt", "prostate", "BPH", "tuyến tiền liệt"]),
    ("RAG014", "nodule lung", ["nodule", "pulmonary nodule", "nốt phổi"]),
    ("RAG015", "chest pneumonia", ["pneumonia", "viêm phổi", "consolidation"]),
    ("RAG016", "hemorrhage brain", ["hemorrhage", "intracranial", "xuất huyết não"]),
    ("RAG017", "lesion liver", ["liver lesion", "hepatic lesion", "tổn thương gan", "nốt gan"]),
    ("RAG018", "chẩn đoán xơ gan", ["xơ gan", "cirrhosis", "gan to", "hepatic fibrosis"]),
    ("RAG019", "ca tương tự viêm phổi", ["viêm phổi", "đông đặc", "consolidation"]),
    ("RAG020", "nốt phổi nghi ác tính", ["nốt phổi", "ác tính", "nghi ngờ", "spiculated", "irregular margin"]),
    ("RAG021", "tổn thương gan dạng nốt", ["nốt gan", "tổn thương gan", "khối gan", "gan to"]),
    ("RAG022", "phù phổi cấp", ["phù phổi", "pulmonary edema", "phổi cấp"]),
    ("RAG023", "dày thành bàng quang", ["bàng quang", "thành dày", "bladder wall thickening"]),
    ("RAG024", "vôi hóa động mạch chủ", ["vôi hóa", "calcification", "động mạch chủ", "aortic calcification", "quai động mạch chủ"]),
    ("RAG025", "giãn phế quản", ["giãn phế quản", "bronchiectasis", "phế quản giãn"]),
]


def probe(keyword: str) -> list[dict]:
    q = text(
        "SELECT r.id, s.modality, p.full_name, "
        "       LEFT(r.findings, 250) AS findings, "
        "       LEFT(r.conclusion, 200) AS conclusion "
        "FROM diagnostic_reports r "
        "JOIN studies s ON r.study_id = s.id "
        "JOIN patients p ON s.patient_id = p.id "
        "WHERE r.findings ILIKE :pat OR r.conclusion ILIKE :pat "
        "ORDER BY r.id"
    )
    with engine.connect() as c:
        return [dict(row) for row in c.execute(q, {"pat": f"%{keyword}%"}).mappings()]


def main():
    out = Path(__file__).parent.parent.parent / "docs" / "RAG_GOLD_PROBE.md"
    lines = [
        "# RAG Gold — ILIKE Corpus Probe",
        "",
        "Mục đích: với mỗi query, probe ILIKE corpus để biết report nào **thật sự chứa** keyword (gap thực tế vs gap annotation).",
        "",
        f"Corpus: 75 reports (id 419-493).",
        "",
        "---",
        "",
    ]

    for qid, query, kws in PROBES:
        lines.append(f"## {qid} — `{query}`")
        lines.append("")
        any_match = False
        for kw in kws:
            rows = probe(kw)
            ids = [r["id"] for r in rows]
            lines.append(f"- **`ILIKE %{kw}%`** → {len(ids)} reports: {ids}")
            if rows:
                any_match = True
        lines.append("")
        if not any_match:
            lines.append("> **NO_CORPUS_MATCH** — không report nào chứa keyword.")
            lines.append("")
            lines.append("---")
            lines.append("")
            continue

        union_ids: list[int] = []
        seen: set[int] = set()
        for kw in kws:
            for r in probe(kw):
                if r["id"] not in seen:
                    seen.add(r["id"])
                    union_ids.append(r["id"])

        lines.append(f"**Union {len(union_ids)} candidates** (top 10 chi tiết):")
        lines.append("")
        for rid in union_ids[:10]:
            for r in probe(kws[0]) + sum((probe(k) for k in kws[1:]), []):
                if r["id"] == rid:
                    lines.append(f"### Report #{rid} — {r['modality'] or '-'}")
                    lines.append("")
                    lines.append("**Findings (250 chars):**")
                    lines.append("")
                    lines.append("```")
                    lines.append((r["findings"] or "").strip())
                    lines.append("```")
                    lines.append(f"**Conclusion:** {(r['conclusion'] or '').strip()}")
                    lines.append("")
                    break
        lines.append("---")
        lines.append("")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.resolve()}")


if __name__ == "__main__":
    main()
