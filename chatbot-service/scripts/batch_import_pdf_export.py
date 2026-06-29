"""Batch import all PDFs from pdf_export into chatbot_embeddings."""
import asyncio
import glob
import os
import sys

CHATBOT_ROOT = os.path.join(os.path.dirname(__file__), "..")
BACKEND_ROOT = os.path.join(CHATBOT_ROOT, "..", "backend-v2")
sys.path.insert(0, BACKEND_ROOT)
sys.path.insert(0, CHATBOT_ROOT)

PDF_DIR = os.path.join(BACKEND_ROOT, "..", "_archive", "backend-v2", "pdf_export")


async def main():
    from main_simple import init_db, extract_pdf, store_pdf, get_db, release_db

    init_db()
    pdfs = sorted(glob.glob(os.path.join(PDF_DIR, "*.pdf")))
    print(f"Found {len(pdfs)} PDFs in {PDF_DIR}")

    ok, fail, chunks_total = 0, 0, 0
    for i, path in enumerate(pdfs, 1):
        name = os.path.basename(path)
        try:
            with open(path, "rb") as f:
                content = f.read()
            text, method = await extract_pdf(content, name)
            if not text or len(text.strip()) < 50:
                print(f"[{i}/{len(pdfs)}] SKIP {name} — no text ({method})")
                fail += 1
                continue
            result = store_pdf(text, name)
            ok += 1
            chunks_total += result["embedded_chunks"]
            print(
                f"[{i}/{len(pdfs)}] OK {name} — "
                f"{result['embedded_chunks']}/{result['total_chunks']} chunks ({method})"
            )
        except Exception as e:
            fail += 1
            print(f"[{i}/{len(pdfs)}] FAIL {name} — {e}")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM chatbot_embeddings WHERE source='upload'")
    total_chunks = cur.fetchone()[0]
    cur.execute("SELECT COUNT(DISTINCT metadata->>'filename') FROM chatbot_embeddings WHERE source='upload'")
    total_files = cur.fetchone()[0]
    cur.close()
    release_db(conn)

    print(f"\nDone: {ok} imported, {fail} failed/skipped")
    print(f"DB stats: {total_files} files, {total_chunks} chunks")


if __name__ == "__main__":
    asyncio.run(main())
