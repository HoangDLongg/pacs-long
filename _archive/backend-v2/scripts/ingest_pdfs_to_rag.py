"""
ingest_pdfs_to_rag.py — Ingest PDF reports vào RAG system

Đọc tất cả PDF từ thư mục → extract text → chunk → embed → lưu vào DB.

Chạy: python scripts/ingest_pdfs_to_rag.py [pdf_dir]
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_connection, release_connection
from core.pdf_extractor import extract_text_from_pdf
from core.document_ingestion import ingest_report_text


def ingest_pdfs(pdf_dir: str = "./pdf_reports"):
    """Ingest all PDFs from directory into RAG."""
    if not os.path.exists(pdf_dir):
        print(f"ERROR: Directory not found: {pdf_dir}")
        return
    
    pdf_files = list(Path(pdf_dir).glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files in {pdf_dir}\n")
    
    if not pdf_files:
        print("No PDF files found!")
        return
    
    success = 0
    failed = 0
    
    for pdf_path in pdf_files:
        try:
            print(f"Processing: {pdf_path.name}...")
            
            # Extract text from PDF
            text = extract_text_from_pdf(str(pdf_path))
            
            if not text or len(text.strip()) < 50:
                print(f"  [SKIP] No text extracted")
                failed += 1
                continue
            
            # Extract patient info from filename (format: CODE_Name.pdf)
            filename = pdf_path.stem
            parts = filename.split('_', 1)
            patient_code = parts[0] if len(parts) > 0 else 'unknown'
            patient_name = parts[1].replace('_', ' ') if len(parts) > 1 else filename
            
            # Ingest into RAG
            metadata = {
                'source': 'pdf_export',
                'patient_code': patient_code,
                'patient_name': patient_name,
                'filename': pdf_path.name,
            }
            
            ingest_report_text(
                text=text,
                report_id=f"pdf_{patient_code}",
                metadata=metadata,
            )
            
            print(f"  [OK] Ingested ({len(text)} chars)")
            success += 1
            
        except Exception as e:
            print(f"  [ERROR] {e}")
            failed += 1
    
    print(f"\n{'='*40}")
    print(f"Done! Success: {success}, Failed: {failed}")
    print(f"{'='*40}")


if __name__ == "__main__":
    pdf_dir = sys.argv[1] if len(sys.argv) > 1 else "./pdf_reports"
    ingest_pdfs(pdf_dir)
