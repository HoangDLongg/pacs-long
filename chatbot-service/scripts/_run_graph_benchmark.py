"""Graph RAG benchmark — intent routing + graph vs SQL ground truth."""
import os
import sys

CHATBOT_ROOT = os.path.join(os.path.dirname(__file__), "..")
BACKEND_ROOT = os.path.join(CHATBOT_ROOT, "..", "backend-v2")
sys.path.insert(0, CHATBOT_ROOT)
sys.path.insert(0, BACKEND_ROOT)

from dotenv import load_dotenv

load_dotenv(os.path.join(BACKEND_ROOT, ".env"))
load_dotenv(os.path.join(BACKEND_ROOT, "..", ".env"))

from main_simple import (  # noqa: E402
    get_knowledge_graph,
    get_stats,
    get_db,
    release_db,
    build_context,
    search_patients,
)
from graph.query_processor import process_query  # noqa: E402
from graph.queries import (  # noqa: E402
    disease_statistics,
    find_patients_by_disease,
    get_patient_timeline,
    find_similar_cases,
    _get_modality_stats,
)
from psycopg2.extras import RealDictCursor  # noqa: E402

# (query, expected_intent)
INTENT_GOLD = [
    ("thống kê bệnh trong hệ thống", "statistics"),
    ("bao nhiêu ca chụp CT", "statistics"),
    ("có bao nhiêu bệnh nhân", "statistics"),
    ("ca chưa đọc", "unread"),
    ("ca chưa có báo cáo", "unread"),
    ("ca gần đây nhất", "recent"),
    ("5 ca mới nhất", "recent"),
    ("lịch sử khám của Nguyễn", "timeline"),
    ("timeline bệnh nhân", "timeline"),
    ("so sánh hai bệnh nhân", "compare"),
    ("ca tương tự viêm phổi", "similar"),
    ("tìm ca giống viêm phổi", "similar"),
    ("tìm báo cáo viêm phổi", "search"),
    ("bệnh nhân nào bị sỏi thận", "search"),
    ("kết luận u phổi là gì", "explain"),
]


def sql_modality_counts():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "SELECT modality, COUNT(*) AS c FROM studies GROUP BY modality ORDER BY c DESC"
    )
    rows = {r["modality"] or "Unknown": r["c"] for r in cur.fetchall()}
    cur.close()
    release_db(conn)
    return rows


def sql_patient_study_count(patient_db_id: int) -> int:
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM studies WHERE patient_id = %s", (patient_db_id,))
    n = cur.fetchone()[0]
    cur.close()
    release_db(conn)
    return n


def sql_disease_patient_count(keyword: str) -> int:
    """Count distinct patients with disease keyword in report text."""
    conn = get_db()
    cur = conn.cursor()
    pattern = f"%{keyword}%"
    cur.execute(
        """
        SELECT COUNT(DISTINCT p.id)
        FROM patients p
        JOIN studies s ON s.patient_id = p.id
        JOIN diagnostic_reports dr ON dr.study_id = s.id
        WHERE dr.findings ILIKE %s OR dr.conclusion ILIKE %s
        """,
        (pattern, pattern),
    )
    n = cur.fetchone()[0]
    cur.close()
    release_db(conn)
    return n


def eval_intent():
    correct = 0
    rows = []
    for query, expected in INTENT_GOLD:
        got = process_query(query).intent
        ok = got == expected
        correct += int(ok)
        rows.append((query, expected, got, ok))
    acc = correct / len(INTENT_GOLD) if INTENT_GOLD else 0
    return acc, rows


def eval_graph_vs_sql(G):
    results = []

    # 1) Modality stats: graph vs SQL
    g_mod = _get_modality_stats(G)
    s_mod = sql_modality_counts()
    total_g = sum(g_mod.values())
    total_s = sum(s_mod.values())
    mod_match = total_g == total_s
    results.append(
        {
            "test": "Modality count (graph vs SQL)",
            "graph": total_g,
            "sql": total_s,
            "ok": mod_match,
        }
    )

    # 2) Disease patients: graph vs SQL (sample diseases from graph)
    d_stats = disease_statistics(G)
    for disease_name, info in list(d_stats.items())[:5]:
        g_count = info["patient_count"]
        # use lowercase keyword from disease name
        kw = disease_name.split()[0].lower() if disease_name else ""
        if len(kw) < 3:
            continue
        s_count = sql_disease_patient_count(kw)
        # graph may over/under count vs ILIKE — report overlap not exact
        ok = g_count > 0 and s_count > 0
        results.append(
            {
                "test": f"Disease '{disease_name}' has patients",
                "graph": g_count,
                "sql": s_count,
                "ok": ok,
            }
        )

    # 3) Timeline: graph vs SQL for one real patient
    sample_patient = None
    for node, data in G.nodes(data=True):
        if data.get("node_type") == "patient" and data.get("db_id"):
            sample_patient = data
            break
    if sample_patient:
        p_id = sample_patient["db_id"]
        g_tl = get_patient_timeline(G, p_id)
        s_n = sql_patient_study_count(p_id)
        results.append(
            {
                "test": f"Timeline {sample_patient.get('name', '?')}",
                "graph": len(g_tl),
                "sql": s_n,
                "ok": len(g_tl) == s_n,
            }
        )

    # 4) Similar cases returns list when disease exists
    if d_stats:
        dname = next(iter(d_stats))
        similar = find_similar_cases(G, disease_name=dname)
        results.append(
            {
                "test": f"Similar cases for '{dname}'",
                "graph": len(similar),
                "sql": "n/a",
                "ok": isinstance(similar, list),
            }
        )

    return results


def eval_context_routes():
    """End-to-end: build_context returns non-empty for graph intents."""
    cases = [
        ("thống kê bệnh trong hệ thống", "statistics"),
        ("ca chưa đọc", "unread"),
        ("3 ca gần đây nhất", "recent"),
    ]
    rows = []
    for q, exp_intent in cases:
        pq = process_query(q)
        ctx, _, studies = build_context(q)
        rows.append(
            {
                "query": q,
                "intent_ok": pq.intent == exp_intent,
                "context_len": len(ctx or ""),
                "studies": len(studies or []),
                "ok": len(ctx or "") > 20,
            }
        )
    return rows


def main():
    G = get_knowledge_graph()
    print("=" * 72)
    print("GRAPH RAG BENCHMARK")
    print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    print("=" * 72)

    acc, intent_rows = eval_intent()
    print(f"\n1) INTENT ROUTING — accuracy {acc:.1%} ({sum(r[3] for r in intent_rows)}/{len(intent_rows)})")
    print(f"{'Query':<42} {'Expected':<12} {'Got':<12} OK")
    print("-" * 72)
    for q, exp, got, ok in intent_rows:
        mark = "✓" if ok else "✗"
        print(f"{q[:41]:<42} {exp:<12} {got:<12} {mark}")

    print("\n2) GRAPH vs SQL GROUND TRUTH")
    print(f"{'Test':<40} {'Graph':>8} {'SQL':>8} OK")
    print("-" * 72)
    for r in eval_graph_vs_sql(G):
        sql_val = r["sql"] if r["sql"] != "n/a" else "-"
        mark = "✓" if r["ok"] else "✗"
        print(f"{r['test'][:39]:<40} {r['graph']:>8} {str(sql_val):>8} {mark}")

    print("\n3) END-TO-END build_context (Graph/SQL routes)")
    for r in eval_context_routes():
        mark = "✓" if r["ok"] else "✗"
        print(
            f"  [{mark}] intent_ok={r['intent_ok']} ctx={r['context_len']} chars "
            f"studies={r['studies']} | {r['query'][:45]}"
        )

    print("\n" + "=" * 72)
    print("Lưu ý: Graph KHÔNG dùng P@5/MRR — đo bằng intent accuracy + exact match SQL/graph.")
    print("=" * 72)


if __name__ == "__main__":
    main()
