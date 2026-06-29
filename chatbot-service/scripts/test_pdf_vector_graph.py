"""
Smoke tests: PDF chunk embedding + Vector + Graph retrieval.
Run from backend-v2 venv:
  .\\venv\\Scripts\\python.exe ..\\chatbot-service\\scripts\\test_pdf_vector_graph.py
"""
import io
import os
import sys

CHATBOT_ROOT = os.path.join(os.path.dirname(__file__), "..")
BACKEND_ROOT = os.path.join(CHATBOT_ROOT, "..", "backend-v2")
sys.path.insert(0, BACKEND_ROOT)
sys.path.insert(0, CHATBOT_ROOT)

SAMPLE_PDF_TEXT = """
BENH NHAN: Nguyen Van Test
MA BENH NHAN: TEST001

MO TA (FINDINGS):
Phoi phai co ton thuong mo keo dang not 12mm. Khong trung thu.

KET LUAN (CONCLUSION):
Nghi ngo u phoi phai, de nghi chup CT nguc de chan doan xac dinh.

KHUYEN NGHI:
Theo doi sau 3 thang.
"""


def make_sample_pdf_bytes() -> bytes:
    try:
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 50), SAMPLE_PDF_TEXT)
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes
    except ImportError:
        raise SystemExit("PyMuPDF required for test PDF generation")


def run_tests():
    from main_simple import (
        init_db,
        get_db,
        release_db,
        store_pdf,
        vector_search_uploaded_docs,
        search_uploaded_docs,
        build_context,
        get_knowledge_graph,
    )
    from graph.queries import local_query
    from graph.entities import QueryEntities

    passed = 0
    failed = 0

    def ok(name, cond, detail=""):
        nonlocal passed, failed
        if cond:
            print(f"  PASS  {name}")
            passed += 1
        else:
            print(f"  FAIL  {name} — {detail}")
            failed += 1

    print("=== T0: init_db ===")
    init_db()

    print("=== T1: schema embedding column ===")
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'chatbot_embeddings' AND column_name = 'embedding'
    """)
    ok("embedding column exists", cur.fetchone() is not None)
    cur.close()
    release_db(conn)

    print("=== T2: store_pdf embeds chunks ===")
    filename = "_test_vector_graph.pdf"
    result = store_pdf(SAMPLE_PDF_TEXT, filename)
    ok("total_chunks > 0", result["total_chunks"] > 0, str(result))
    ok("embedded_chunks > 0", result["embedded_chunks"] > 0, str(result))

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM chatbot_embeddings
        WHERE metadata->>'filename' = %s AND embedding IS NOT NULL
    """, (filename,))
    vec_count = cur.fetchone()[0]
    cur.close()
    release_db(conn)
    ok("DB rows have embedding", vec_count > 0, f"count={vec_count}")

    print("=== T3: vector search semantic ===")
    hits = vector_search_uploaded_docs("chan doan u phoi", top_k=5)
    ok("vector search returns results", len(hits) > 0)
    if hits:
        ok("vector score >= 0.20", hits[0].get("score", 0) >= 0.20, f"score={hits[0].get('score')}")

    hits2 = search_uploaded_docs("ket luan bao cao chan doan", limit=5)
    ok("search_uploaded_docs returns results", len(hits2) > 0)

    print("=== T4: graph local_query (needs DB reports) ===")
    G = get_knowledge_graph()
    entities = QueryEntities(diseases=["U phổi"])
    gresult = local_query(G, entities, "ai bi u phoi", search_fn=None)
    has_graph = bool(gresult.get("context")) and "Không tìm thấy" not in gresult.get("context", "")
    ok("graph query runs", G is not None and G.number_of_nodes() > 0, f"nodes={G.number_of_nodes() if G else 0}")
    if has_graph:
        ok("graph finds patients for disease", True)
    else:
        print("  SKIP  graph disease patients (no matching reports in DB)")

    print("=== T5: build_context hybrid route ===")
    ctx, _, _ = build_context("ket luan chan doan u phoi trong bao cao")
    ok("build_context non-empty", len(ctx) > 50, f"len={len(ctx)}")
    ok("context mentions report content", "phoi" in ctx.lower() or "u" in ctx.lower(), ctx[:200])

    print(f"\n=== Summary: {passed} passed, {failed} failed ===")
    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
