import json
import logging
from fastapi import APIRouter, HTTPException, UploadFile, File
from utils.database import get_db, release_db

log = logging.getLogger(__name__)

session_router = APIRouter()
upload_router = APIRouter()

async def extract_pdf(content: bytes, filename: str = "upload.pdf") -> tuple:
    try:
        import fitz
        from core.pdf_extractor import extract_text_from_bytes, _detect_ocr_engine

        doc = fitz.open(stream=content, filetype="pdf")
        direct = "".join(page.get_text("text") + "\n" for page in doc)
        doc.close()

        if len(direct.strip()) >= 50:
            log.info(f"[PDF] {filename}: {len(direct.strip())} chars via pymupdf")
            return direct.strip(), "pymupdf"

        engine = _detect_ocr_engine()
        text = extract_text_from_bytes(content, filename)
        method = "paddleocr" if engine == "paddle" else engine
        log.info(f"[PDF] {filename}: {len(text.strip())} chars via {method} (OCR fallback)")
        return text, method
    except Exception as e:
        log.error(f"[PDF] extract failed ({filename}): {e}")
        return "", "error"


def store_pdf(text: str, filename: str) -> dict:
    from core.chunking import chunk_by_sections
    from core.chunk_store import store_section_chunks

    chunks = chunk_by_sections(text)
    if not chunks:
        return {"total_chunks": 0, "embedded_chunks": 0}

    return store_section_chunks(
        chunks,
        source="upload",
        metadata_base={"filename": filename},
        dedupe_metadata_key="filename",
        dedupe_metadata_value=filename,
    )


@session_router.post("/sessions/{sid}/upload")
async def upload_file(sid: str, file: UploadFile = File(...)):
    try:
        content = await file.read()
        name = file.filename.lower()
        if name.endswith(".txt"):
            text = content.decode("utf-8", errors="ignore")
            extract_method = "txt"
        elif name.endswith(".pdf"):
            text, extract_method = await extract_pdf(content, file.filename)
        else:
            raise HTTPException(400, "Chỉ hỗ trợ PDF và TXT")
        
        if not text or len(text.strip()) < 50:
            raise HTTPException(400, "Không đọc được nội dung")
        
        store_result = store_pdf(text, file.filename)
        return {
            "message": f"Đã ingest {file.filename}",
            "total_chunks": store_result["total_chunks"],
            "embedded_chunks": store_result["embedded_chunks"],
            "embedding_dim": 1024,
            "extraction_method": extract_method,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@upload_router.post("/upload/pdf")
async def upload_pdf_standalone(file: UploadFile = File(...)):
    try:
        content = await file.read()
        name = file.filename.lower()
        if name.endswith(".txt"):
            text = content.decode("utf-8", errors="ignore")
            extract_method = "txt"
        elif name.endswith(".pdf"):
            text, extract_method = await extract_pdf(content, file.filename)
        else:
            raise HTTPException(400, "Chỉ hỗ trợ PDF và TXT")
        
        if not text or len(text.strip()) < 50:
            raise HTTPException(400, "Không đọc được nội dung")
        
        store_result = store_pdf(text, file.filename)
        return {
            "message": f"Đã ingest {file.filename}",
            "total_chunks": store_result["total_chunks"],
            "embedded_chunks": store_result["embedded_chunks"],
            "embedding_dim": 1024,
            "filename": file.filename,
            "extraction_method": extract_method,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@upload_router.get("/upload/pdf/stats")
async def upload_pdf_stats():
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM chatbot_embeddings WHERE source = 'upload'")
        total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(DISTINCT metadata->>'filename') FROM chatbot_embeddings WHERE source = 'upload'")
        files = cur.fetchone()[0]
        cur.close()
        release_db(conn)
        return {"total_chunks": total, "total_files": files}
    except Exception as e:
        return {"error": str(e)}


@upload_router.get("/upload/pdf/chunks")
async def upload_pdf_chunks(filename: str, source: str = "upload"):
    if not filename or not filename.strip():
        raise HTTPException(400, "filename required")
    try:
        conn = get_db()
        cur = conn.cursor()
        if source == "report":
            cur.execute(
                """
                SELECT id, chunk_index, content, metadata, (embedding IS NOT NULL) AS has_embedding
                FROM chatbot_embeddings
                WHERE source = 'report' AND metadata->>'report_id' = %s
                ORDER BY chunk_index
                """,
                (filename.strip(),),
            )
        else:
            cur.execute(
                """
                SELECT id, chunk_index, content, metadata, (embedding IS NOT NULL) AS has_embedding
                FROM chatbot_embeddings
                WHERE source = 'upload' AND metadata->>'filename' = %s
                ORDER BY chunk_index
                """,
                (filename.strip(),),
            )
        rows = cur.fetchall()
        cur.close()
        release_db(conn)
        chunks = []
        for row in rows:
            meta = row[3]
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except Exception:
                    meta = {}
            content = row[2] or ""
            chunks.append({
                "id": row[0],
                "chunk_index": row[1],
                "section": (meta or {}).get("section", "general"),
                "content": content,
                "char_count": len(content),
                "has_embedding": bool(row[4]),
                "preview": content[:200] + ("…" if len(content) > 200 else ""),
            })
        return {"filename": filename.strip(), "total": len(chunks), "chunks": chunks}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
