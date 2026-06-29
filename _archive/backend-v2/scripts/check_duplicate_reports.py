"""Kiểm tra báo cáo trùng lặp trong DB — chạy trước khi fine-tune embedding."""
import hashlib
import os
import re
import sys
import unicodedata
from collections import defaultdict

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor


def norm_text(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFC", s.strip().lower())
    s = re.sub(r"\s+", " ", s)
    return s


def content_key(findings: str, conclusion: str) -> str:
    return hashlib.sha256(
        (norm_text(findings) + "|||" + norm_text(conclusion)).encode("utf-8")
    ).hexdigest()[:16]


def main():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("""
        SELECT r.id AS report_id, r.study_id, r.findings, r.conclusion,
               r.recommendation, s.modality, s.study_date, s.orthanc_id,
               p.full_name AS patient_name, p.patient_id AS patient_code
        FROM diagnostic_reports r
        JOIN studies s ON r.study_id = s.id
        JOIN patients p ON s.patient_id = p.id
        ORDER BY r.id
    """)
    rows = cur.fetchall()
    cur.close()
    release_connection(conn)

    total = len(rows)
    print(f"=== DUPLICATE CHECK — {total} reports ===\n")

    # 1. Exact content duplicate (findings + conclusion)
    by_content: dict[str, list] = defaultdict(list)
    for r in rows:
        by_content[content_key(r["findings"], r["conclusion"])].append(r)

    exact_dup_groups = [g for g in by_content.values() if len(g) > 1]
    exact_dup_ids = sum(len(g) - 1 for g in exact_dup_groups)

    print(f"1. Trùng nội dung (findings + conclusion giống hệt): {len(exact_dup_groups)} nhóm, {exact_dup_ids} bản thừa")
    for i, g in enumerate(exact_dup_groups[:15], 1):
        ids = [x["report_id"] for x in g]
        print(f"   Nhóm {i}: report_ids={ids}")
        c = (g[0].get("conclusion") or "")[:100]
        print(f"           conclusion: {c!r}")
        patients = [f"{x['patient_name']} ({x['patient_code']})" for x in g]
        print(f"           patients: {patients}")
    if len(exact_dup_groups) > 15:
        print(f"   ... và {len(exact_dup_groups) - 15} nhóm nữa")

    # 2. Conclusion-only duplicate
    by_conclusion: dict[str, list] = defaultdict(list)
    for r in rows:
        nc = norm_text(r.get("conclusion") or "")
        if nc:
            by_conclusion[nc].append(r)

    con_dup = [g for g in by_conclusion.values() if len(g) > 1]
    print(f"\n2. Trùng conclusion (khác findings): {len(con_dup)} nhóm")
    for i, g in enumerate(con_dup[:10], 1):
        ids = [x["report_id"] for x in g]
        print(f"   Nhóm {i}: ids={ids} | {(g[0].get('conclusion') or '')[:80]!r}")

    # 3. Multiple reports per study
    by_study: dict[int, list] = defaultdict(list)
    for r in rows:
        by_study[r["study_id"]].append(r)

    multi_study = {sid: g for sid, g in by_study.items() if len(g) > 1}
    print(f"\n3. Nhiều report / 1 study: {len(multi_study)} study")
    for sid, g in list(multi_study.items())[:10]:
        print(f"   study_id={sid}: report_ids={[x['report_id'] for x in g]}")

    # 4. Same patient + same study_date + same modality
    by_patient_day: dict[str, list] = defaultdict(list)
    for r in rows:
        key = f"{r['patient_code']}|{r['study_date']}|{r['modality']}"
        by_patient_day[key].append(r)

    same_day = [g for g in by_patient_day.values() if len(g) > 1]
    print(f"\n4. Cùng BN + ngày chụp + modality: {len(same_day)} nhóm")
    for i, g in enumerate(same_day[:10], 1):
        ids = [x["report_id"] for x in g]
        print(f"   Nhóm {i}: ids={ids} | {g[0]['patient_name']} | {g[0]['study_date']} | {g[0]['modality']}")

    # 5. Near-duplicate conclusion prefix (80 chars) — template lặp
    by_prefix: dict[str, list] = defaultdict(list)
    for r in rows:
        c = norm_text(r.get("conclusion") or "")[:80]
        if c:
            by_prefix[c].append(r)

    prefix_dup = [g for g in by_prefix.values() if len(g) > 1]
    prefix_extra = sum(len(g) - 1 for g in prefix_dup)
    print(f"\n5. Conclusion giống 80 ký tự đầu (template): {len(prefix_dup)} nhóm, ~{prefix_extra} bản")
    for i, g in enumerate(sorted(prefix_dup, key=len, reverse=True)[:8], 1):
        ids = [x["report_id"] for x in g]
        print(f"   Nhóm {i} ({len(g)} ca): ids={ids[:8]}{'...' if len(ids)>8 else ''}")
        print(f"           {(g[0].get('conclusion') or '')[:90]!r}")

    # 6. Empty / missing
    empty_f = sum(1 for r in rows if not (r.get("findings") or "").strip())
    empty_c = sum(1 for r in rows if not (r.get("conclusion") or "").strip())
    print(f"\n6. Thiếu dữ liệu: findings rỗng={empty_f}, conclusion rỗng={empty_c}")

    unique_content = len(by_content)
    print(f"\n=== TÓM TẮT ===")
    print(f"  Tổng report:        {total}")
    print(f"  Nội dung unique:    {unique_content}")
    print(f"  Trùng 100% nội dung: {exact_dup_ids} bản có thể bỏ")
    print(f"  Khuyến nghị fine-tune: dùng {unique_content} passage unique (không lặp)")

    if exact_dup_groups:
        print("\n  IDs trùng 100% (giữ 1, xóa phần còn lại nếu dedup):")
        for g in exact_dup_groups:
            keep = min(x["report_id"] for x in g)
            drop = [x["report_id"] for x in g if x["report_id"] != keep]
            print(f"    giữ #{keep}, xóa {drop}")


if __name__ == "__main__":
    main()
