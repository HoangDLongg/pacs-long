"""
core/document_ingestion.py — Document Ingestion Pipeline cho RAG

Flow: Upload file → Extract text → Chunk → Embed → Store

Adapted from RAGCHATBOTV2 pattern.
"""

import logging
import re
from typing import List, Dict, Optional

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)

# Chunk config
CHUNK_SIZE = 512      # tokens per chunk
CHUNK_OVERLAP = 64    # overlap tokens


def ingest_document(
    file_bytes: bytes,
    filename: str,
    file_type: str,
    user_id: int,
    session_id: Optional[int] = None,
) -> Dict:
    """
    Ingest document vào RAG pipeline.
    
    Args:
        file_bytes: Nội dung file
        filename: Tên file
        file_type: Loại file ('pdf', 'dicom', 'txt')
        user_id: ID user upload
        session_id: ID chat session (optional)
        
    Returns:
        Dict với document_id, total_chunks, message
    """
    # 1. Extract text
    raw_text = _extract_text(file_bytes, filename, file_type)
    if not raw_text or len(raw_text.strip()) < 50:
        return {
            "success": False,
            "message": "Không thể trích xuất đủ text từ file",
            "document_id": None,
            "total_chunks": 0,
        }
    
    # 2. Chunk text
    chunks = _chunk_text(raw_text)
    if not chunks:
        return {
            "success": False,
            "message": "Không thể chia text thành chunks",
            "document_id": None,
            "total_chunks": 0,
        }
    
    # 3. Generate embeddings
    embeddings = _generate_embeddings(chunks)
    
    # 4. Store vào database
    document_id = _store_document(
        filename=filename,
        file_type=file_type,
        user_id=user_id,
        session_id=session_id,
        raw_text=raw_text,
        chunks=chunks,
        embeddings=embeddings,
    )
    
    logger.info("Ingested document %s: %d chunks", filename, len(chunks))
    
    return {
        "success": True,
        "message": f"Đã ingest {len(chunks)} chunks từ {filename}",
        "document_id": document_id,
        "total_chunks": len(chunks),
    }


def _extract_text(file_bytes: bytes, filename: str, file_type: str) -> str:
    """Extract text từ file dựa vào loại."""
    try:
        if file_type == "pdf":
            from core.pdf_extractor import extract_text_from_bytes
            return extract_text_from_bytes(file_bytes, filename)
        
        elif file_type == "dicom":
            from core.dicom_ocr import extract_text_from_dicom
            return extract_text_from_dicom(file_bytes)
        
        elif file_type == "txt":
            return file_bytes.decode("utf-8", errors="ignore")
        
        else:
            logger.warning("Unsupported file type: %s", file_type)
            return ""
    except Exception as e:
        logger.error("Text extraction failed for %s: %s", filename, e)
        return ""


def _chunk_text(text: str) -> List[str]:
    """
    Chia text thành chunks với overlap.
    
    Strategy:
    1. Chia theo paragraph trước
    2. Nếu paragraph quá dài, chia theo sentence
    3. Merge các chunk nhỏ
    """
    if not text:
        return []
    
    # Clean text
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Split thành paragraphs
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    
    chunks = []
    current_chunk = ""
    
    for para in paragraphs:
        # Nếu paragraph đủ nhỏ, thêm vào current chunk
        if len(current_chunk) + len(para) < CHUNK_SIZE * 4:  # ~4 chars per token
            current_chunk += "\n\n" + para if current_chunk else para
        else:
            # Lưu current chunk nếu có
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # Nếu paragraph quá dài, chia theo sentence
            if len(para) > CHUNK_SIZE * 4:
                sentences = _split_sentences(para)
                sub_chunk = ""
                for sent in sentences:
                    if len(sub_chunk) + len(sent) < CHUNK_SIZE * 4:
                        sub_chunk += " " + sent if sub_chunk else sent
                    else:
                        if sub_chunk:
                            chunks.append(sub_chunk.strip())
                        sub_chunk = sent
                if sub_chunk:
                    current_chunk = sub_chunk
                else:
                    current_chunk = ""
            else:
                current_chunk = para
    
    # Thêm chunk cuối
    if current_chunk and current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    # Thêm overlap
    if CHUNK_OVERLAP > 0 and len(chunks) > 1:
        chunks = _add_overlap(chunks)
    
    return chunks


def _split_sentences(text: str) -> List[str]:
    """Chia text thành sentences."""
    # Vietnamese sentence splitting
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]


def _add_overlap(chunks: List[str]) -> List[str]:
    """Thêm overlap giữa các chunks."""
    if len(chunks) <= 1:
        return chunks
    
    overlapped = [chunks[0]]
    for i in range(1, len(chunks)):
        # Lấy cuối chunk trước
        prev_words = chunks[i-1].split()
        overlap_words = prev_words[-CHUNK_OVERLAP:] if len(prev_words) > CHUNK_OVERLAP else prev_words
        overlap_text = " ".join(overlap_words)
        
        # Thêm vào đầu chunk hiện tại
        overlapped.append(overlap_text + " " + chunks[i])
    
    return overlapped


def _generate_embeddings(chunks: List[str]) -> List[List[float]]:
    """Generate embeddings cho tất cả chunks."""
    try:
        from core.embeddings import EmbeddingModel
        model = EmbeddingModel()
        return model.encode(chunks)
    except Exception as e:
        logger.error("Embedding generation failed: %s", e)
        return [[] for _ in chunks]


def _store_document(
    filename: str,
    file_type: str,
    user_id: int,
    session_id: Optional[int],
    raw_text: str,
    chunks: List[str],
    embeddings: List[List[float]],
) -> int:
    """Lưu document và chunks vào database."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        # Insert document
        cursor.execute("""
            INSERT INTO rag_documents (filename, file_type, user_id, session_id, total_chunks, raw_text)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (filename, file_type, user_id, session_id, len(chunks), raw_text[:10000]))
        
        document_id = cursor.fetchone()["id"]
        
        # Insert chunks
        for i, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
            # Convert embedding list to string format for pgvector
            embedding_str = f"[{','.join(str(x) for x in embedding)}]" if embedding else None
            
            cursor.execute("""
                INSERT INTO rag_document_chunks (document_id, chunk_index, chunk_text, embedding)
                VALUES (%s, %s, %s, %s::vector)
            """, (document_id, i, chunk_text, embedding_str))
        
        conn.commit()
        return document_id
        
    except Exception as e:
        conn.rollback()
        logger.error("Failed to store document: %s", e)
        raise
    finally:
        release_connection(conn)


def search_document_chunks(
    query_embedding: List[float],
    top_k: int = 5,
    min_similarity: float = 0.4,
) -> List[Dict]:
    """
    Search document chunks bằng vector similarity.
    
    Args:
        query_embedding: Query embedding vector
        top_k: Số kết quả trả về
        min_similarity: Ngưỡng similarity tối thiểu
        
    Returns:
        List các document chunks match
    """
    if not query_embedding:
        return []
    
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        embedding_str = f"[{','.join(str(x) for x in query_embedding)}]"
        
        cursor.execute("""
            SELECT 
                dc.id,
                dc.chunk_text,
                dc.chunk_index,
                d.filename,
                d.file_type,
                1 - (dc.embedding <=> %s::vector) as similarity
            FROM rag_document_chunks dc
            JOIN rag_documents d ON dc.document_id = d.id
            WHERE 1 - (dc.embedding <=> %s::vector) > %s
            ORDER BY dc.embedding <=> %s::vector
            LIMIT %s
        """, (embedding_str, embedding_str, min_similarity, embedding_str, top_k))
        
        return cursor.fetchall()
        
    except Exception as e:
        logger.error("Document chunk search failed: %s", e)
        return []
    finally:
        release_connection(conn)


def ingest_report_text(
    report_id: int,
    study_id: int,
    text: str,
    doctor_id: int,
) -> Dict:
    """
    Auto-ingest report text khi bác sĩ tạo/cập nhật báo cáo.
    
    Args:
        report_id: ID của report trong diagnostic_reports
        study_id: ID của study
        text: Full text (findings + conclusion + recommendation)
        doctor_id: ID bác sĩ tạo report
        
    Returns:
        Dict với success, total_chunks
    """
    if not text or len(text.strip()) < 50:
        return {"success": False, "total_chunks": 0}
    
    # Chunk text
    chunks = _chunk_text(text)
    if not chunks:
        return {"success": False, "total_chunks": 0}
    
    # Generate embeddings
    embeddings = _generate_embeddings(chunks)
    
    # Store vào database
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        # Insert document record
        cursor.execute("""
            INSERT INTO rag_documents (filename, file_type, user_id, total_chunks, raw_text)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """, (
            f"report_{report_id}_study_{study_id}",
            "report",
            doctor_id,
            len(chunks),
            text[:10000],
        ))
        
        document_id = cursor.fetchone()["id"]
        
        # Insert chunks
        for i, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
            embedding_str = f"[{','.join(str(x) for x in embedding)}]" if embedding else None
            
            cursor.execute("""
                INSERT INTO rag_document_chunks (document_id, chunk_index, chunk_text, embedding)
                VALUES (%s, %s, %s, %s::vector)
            """, (document_id, i, chunk_text, embedding_str))
        
        conn.commit()
        logger.info("Ingested report %s: %d chunks", report_id, len(chunks))
        
        return {"success": True, "total_chunks": len(chunks)}
        
    except Exception as e:
        conn.rollback()
        logger.error("Failed to ingest report %s: %s", report_id, e)
        return {"success": False, "total_chunks": 0}
    finally:
        release_connection(conn)
