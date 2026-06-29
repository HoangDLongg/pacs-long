"""Debug script — check whether 8 'corpus gap' queries actually have reports.

Goal:
- Confirm whether RAG002/008/009/etc. are corpus gaps OR auto-curate missed them.
- For RAG006 (noise issue), inspect report 100 to understand why dense ranks it #1.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

# Keyword groups (VN + EN + common synonyms) for the 8 "gap" queries.
PROBES = {
    "RAG002 viêm phổi": ["viêm phổi", "viêm", "pneumonia", "đông đặc", "phổi đông đặc"],
    "RAG008 xuất huyết não": ["xuất huyết", "máu tụ", "hemorrhage", "intracranial", "tụ máu"],
    "RAG009 di căn xương": ["di căn", "metastas", "tổn thương xương", "thay thế tủy"],
    "RAG014 nodule lung": ["nốt phổi", "nodule", "nốt mờ"],
    "RAG015 chest pneumonia": ["pneumonia", "viêm phổi", "đông đặc"],
    "RAG016 hemorrhage brain": ["xuất huyết", "hemorrhage", "máu tụ", "intracranial"],
    "RAG017 lesion liver": ["tổn thương gan", "u gan", "nốt gan", "lesion liver"],
    "RAG025 giãn phế quản": ["giãn phế quản", "bronchiectas", "phế quản giãn"],
}


def find_matches(conn, query_label: str, keywords: list, limit: int = 5):
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        clauses = " OR ".join(
            ["findings ILIKE %s OR conclusion ILIKE %s"] * len(keywords)
        )
        params = []
        for kw in keywords:
            params.extend([f"%{kw}%", f"%{kw}%"])

        sql = f"""
            SELECT r.id, s.modality,
                   LEFT(REPLACE(REPLACE(COALESCE(r.findings,''), CHR(10), ' '), CHR(13), ' '), 140) AS findings_snippet,
                   LEFT(REPLACE(REPLACE(COALESCE(r.conclusion,''), CHR(10), ' '), CHR(13), ' '), 100) AS conclusion_snippet
            FROM diagnostic_reports r
            LEFT JOIN studies s ON r.study_id = s.id
            WHERE {clauses}
            ORDER BY r.id
            LIMIT %s
        """
        cur.execute(sql, params + [limit])
        rows = cur.fetchall()
        return rows
    finally:
        cur.close()


def inspect_report(conn, report_id: int):
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("""
            SELECT r.id, s.modality,
                   LEFT(REPLACE(REPLACE(r.findings, CHR(10), ' '), CHR(13), ' '), 300) AS findings,
                   LEFT(REPLACE(REPLACE(r.conclusion, CHR(10), ' '), CHR(13), ' '), 200) AS conclusion,
                   r.embedding IS NOT NULL AS has_embedding
            FROM diagnostic_reports r
            LEFT JOIN studies s ON r.study_id = s.id
            WHERE r.id = %s
        """, (report_id,))
        return cur.fetchone()
    finally:
        cur.close()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    conn = get_connection()
    try:
        print("=" * 70)
        print("PART 1: Corpus coverage for 8 'gap' queries")
        print("=" * 70)
        for label, keywords in PROBES.items():
            matches = find_matches(conn, label, keywords)
            print(f"\n[{label}] keywords={keywords}")
            if not matches:
                print("  → 0 matches (true corpus gap)")
            else:
                print(f"  → {len(matches)} matches:")
                for m in matches:
                    print(f"    id={m['id']:3d} {m['modality'] or '??':<3} "
                          f"findings='{m['findings_snippet']}'")
                    print(f"        conclusion='{m['conclusion_snippet']}'")

        print()
        print("=" * 70)
        print("PART 2: Report 100 — why does it rank #1 for 'gãy xương đùi'?")
        print("=" * 70)
        for rid in [100, 136, 137]:
            r = inspect_report(conn, rid)
            if r:
                print(f"\n[Report {rid}] modality={r['modality']} embedded={r['has_embedding']}")
                print(f"  Findings:   {r['findings']}")
                print(f"  Conclusion: {r['conclusion']}")
            else:
                print(f"\n[Report {rid}] NOT FOUND")
    finally:
        release_connection(conn)


if __name__ == "__main__":
    main()
