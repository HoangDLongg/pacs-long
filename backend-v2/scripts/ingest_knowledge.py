"""Bulk-ingest knowledge documents (.txt / .pdf) into chatbot_embeddings (source='upload').

Same pipeline as the chatbot upload endpoint (POST /upload/pdf):
    chunk_by_sections(text) -> store_section_chunks(source='upload', metadata={'filename': ...})
so the chat retriever (chatbot/hybrid/pdf_search.py) picks them up.

Resumable: files whose filename is already in chatbot_embeddings are skipped.

Usage (from backend-v2):
    .\\venv\\Scripts\\python.exe scripts\\ingest_knowledge.py ..\\knowledge\\ViMedical_Disease\\Corpus_Redone ..\\knowledge\\ViX-Ray
"""
import argparse
import logging
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
logging.basicConfig(level=logging.WARNING)

from core.chunking import chunk_by_sections
from core.chunk_store import store_section_chunks
from database.connection import get_connection, release_connection


def already_ingested():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT metadata->>'filename' FROM chatbot_embeddings WHERE source='upload'")
    done = {r[0] for r in cur.fetchall()}
    cur.close()
    release_connection(conn)
    return done


def read_text(path):
    if path.lower().endswith(".pdf"):
        import fitz
        with fitz.open(path) as doc:
            return "".join(p.get_text("text") + "\n" for p in doc)
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    args = ap.parse_args()

    files = []
    for folder in args.folders:
        for dp, _, fns in os.walk(folder):
            files += [os.path.join(dp, f) for f in sorted(fns) if f.lower().endswith((".txt", ".pdf"))]
    done = already_ingested()
    todo = [p for p in files if os.path.basename(p) not in done]
    print(f"[INGEST] {len(files)} files, {len(files) - len(todo)} already ingested, {len(todo)} to go", flush=True)

    t0, chunks_total, skipped = time.time(), 0, 0
    for i, path in enumerate(todo, 1):
        name = os.path.basename(path)
        text = read_text(path)
        if len(text.strip()) < 50:
            skipped += 1
            continue
        chunks = chunk_by_sections(text)
        if not chunks:
            skipped += 1
            continue
        res = store_section_chunks(chunks, source="upload",
                                   metadata_base={"filename": name},
                                   dedupe_metadata_key="filename", dedupe_metadata_value=name)
        chunks_total += res.get("total_chunks", 0)
        if i % 100 == 0 or i == len(todo):
            el = time.time() - t0
            eta = el / i * (len(todo) - i)
            print(f"[INGEST] {i}/{len(todo)} files, {chunks_total} chunks, "
                  f"{el/60:.1f} min elapsed, ETA {eta/60:.1f} min", flush=True)
    print(f"[INGEST] DONE: {chunks_total} chunks from {len(todo) - skipped} files "
          f"(skipped {skipped}) in {(time.time() - t0)/60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
