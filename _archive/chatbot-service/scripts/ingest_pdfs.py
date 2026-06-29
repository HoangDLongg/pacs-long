"""
ingest_pdfs.py — Ingest PDF reports vào Chatbot RAG

Đọc PDF từ thư mục → extract text → chunk → embed → lưu vào pgvector.
Sau khi chạy script này, chatbot sẽ có thể trả lời câu hỏi về bệnh nhân.

Chạy: python scripts/ingest_pdfs.py [pdf_dir]

Ví dụ:
    python scripts/ingest_pdfs.py
    python scripts/ingest_pdfs.py ../backend-v2/pdf_export
"""

import sys
import os
import re
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# PDF extraction - PyMuPDF (fitz) tốt hơn cho tiếng Việt
try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False
    print("WARNING: PyMuPDF not installed. Install with: pip install PyMuPDF")

# Fallback to PyPDF2 if PyMuPDF not available
if not HAS_PYMUPDF:
    try:
        import PyPDF2
        HAS_PYPDF2 = True
    except ImportError:
        HAS_PYPDF2 = False
        print("WARNING: Neither PyMuPDF nor PyPDF2 installed")
    else:
        HAS_PYPDF2 = True
else:
    HAS_PYPDF2 = False

# OCR - PaddleOCR (tốt nhất cho tiếng Việt)
try:
    from paddleocr import PaddleOCR
    HAS_PADDLE_OCR = True
except ImportError:
    HAS_PADDLE_OCR = False
    print("WARNING: PaddleOCR not installed. Install with: pip install paddleocr paddlepaddle")

# Embeddings
try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False
    print("WARNING: sentence-transformers not installed")

import psycopg2
from psycopg2.extras import RealDictCursor


# ── Config ─────────────────────────────────────────────────
POSTGRES_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://pacs_user:pacs_pass@localhost:5432/pacs_db"
)

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-large")
EMBEDDING_DIM = 1024  # e5-large output dimension

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64


# ── OCR Singleton ──────────────────────────────────────────
_ocr_engine = None

def get_ocr_engine():
    """Get or create PaddleOCR engine (singleton)."""
    global _ocr_engine
    if _ocr_engine is None:
        if not HAS_PADDLE_OCR:
            raise ImportError("PaddleOCR not installed. Install: pip install paddleocr paddlepaddle")
        print("Initializing PaddleOCR...")
        _ocr_engine = PaddleOCR(use_angle_cls=True, lang='vi', show_log=False)
        print("PaddleOCR ready!")
    return _ocr_engine


def ocr_image(image_path: str) -> str:
    """OCR an image file using PaddleOCR."""
    engine = get_ocr_engine()
    result = engine.ocr(image_path, cls=True)
    
    text = ""
    if result and result[0]:
        for line in result[0]:
            if line and len(line) > 1:
                text += line[1][0] + "\n"
    return text.strip()


def ocr_pdf_page(page) -> str:
    """OCR a single PDF page by converting to image first."""
    # Convert page to image
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
    img_path = f"/tmp/ocr_page_{page.number}.png"
    pix.save(img_path)
    
    try:
        text = ocr_image(img_path)
    finally:
        # Clean up temp file
        if os.path.exists(img_path):
            os.remove(img_path)
    
    return text


# ── PDF Extraction ─────────────────────────────────────────
def extract_text_from_pdf(pdf_path: str, use_ocr: bool = True) -> str:
    """
    Extract text from PDF file.
    
    Strategy:
    1. Try PyMuPDF text extraction first
    2. If text is too short (likely scanned PDF), use OCR
    """
    
    if not HAS_PYMUPDF:
        raise ImportError("PyMuPDF required. Install: pip install PyMuPDF")
    
    doc = fitz.open(pdf_path)
    text = ""
    pages_needing_ocr = []
    
    # Step 1: Extract embedded text
    for page in doc:
        page_text = page.get_text()
        if page_text and len(page_text.strip()) > 50:
            text += page_text + "\n"
        else:
            pages_needing_ocr.append(page)
    
    doc.close()
    
    # Step 2: OCR pages with little/no text (scanned PDFs)
    if use_ocr and pages_needing_ocr and HAS_PADDLE_OCR:
        print(f"  OCR {len(pages_needing_ocr)} scanned pages...")
        doc = fitz.open(pdf_path)
        for page_num in pages_needing_ocr:
            page = doc[page_num.number]
            ocr_text = ocr_pdf_page(page)
            if ocr_text:
                text += ocr_text + "\n"
        doc.close()
    
    return text.strip()


def parse_patient_info(filename: str) -> dict:
    """Parse patient info from filename (format: CODE_Name.pdf)."""
    stem = Path(filename).stem
    parts = stem.split('_', 1)
    
    return {
        'patient_code': parts[0] if len(parts) > 0 else 'unknown',
        'patient_name': parts[1].replace('_', ' ') if len(parts) > 1 else stem,
    }


# ── Medical Report Section Detection ───────────────────────

MEDICAL_SECTIONS = [
    # (pattern, section_name, priority)
    (r'(?i)(?:thông\s+tin|patient)\s*(?:bệnh\s*nhân|info)', 'patient_info', 1),
    (r'(?i)(?:lâm\s*sàng|clinical|chỉ\s*định)', 'clinical', 2),
    (r'(?i)(?:kỹ\s*thuật|technique|phương\s*pháp)', 'technique', 3),
    (r'(?i)(?:mô\s*tả|findings|kết\s*quả|phát\s*hiện)', 'findings', 4),
    (r'(?i)(?:kết\s*luận|conclusion|chẩn\s*đoán)', 'conclusion', 5),
    (r'(?i)(?:khuyến\s*nghị|recommendation|đề\s*nghị)', 'recommendation', 6),
    (r'(?i)(?:tiền\s*sử|history|bệnh\s*sử)', 'history', 7),
    (r'(?i)(?:soi|xét\s*nghiệm|lab)', 'lab_results', 8),
]


def detect_sections(text: str) -> list:
    """
    Detect medical report sections and return list of (section_name, content).
    Falls back to paragraph-based splitting if no sections found.
    """
    lines = text.split('\n')
    sections = []
    current_section = 'general'
    current_content = []
    
    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            if current_content:
                current_content.append('')
            continue
        
        # Check if this line is a section header
        found_section = None
        for pattern, section_name, _ in MEDICAL_SECTIONS:
            if re.search(pattern, line_stripped) and len(line_stripped) < 100:
                found_section = section_name
                break
        
        if found_section and found_section != current_section:
            # Save previous section
            if current_content:
                content = '\n'.join(current_content).strip()
                if len(content) > 20:  # Skip tiny sections
                    sections.append((current_section, content))
            current_section = found_section
            current_content = [line_stripped]
        else:
            current_content.append(line_stripped)
    
    # Save last section
    if current_content:
        content = '\n'.join(current_content).strip()
        if len(content) > 20:
            sections.append((current_section, content))
    
    return sections


def chunk_by_sections(text: str) -> list:
    """
    Chunk medical report by sections.
    If no sections detected, fall back to paragraph splitting.
    """
    sections = detect_sections(text)
    
    if len(sections) <= 1:
        # No clear sections - split by paragraphs
        paragraphs = re.split(r'\n\s*\n', text)
        chunks = []
        for p in paragraphs:
            p = p.strip()
            if len(p) > 30:
                # If paragraph is too long, split further
                if len(p) > CHUNK_SIZE:
                    sub_chunks = chunk_fixed_size(p)
                    chunks.extend(sub_chunks)
                else:
                    chunks.append(p)
        return chunks if chunks else [text]
    
    # Return each section as a chunk
    chunks = []
    for section_name, content in sections:
        # Add section label for context
        label = section_name.replace('_', ' ').title()
        chunk = f"[{label}]\n{content}"
        
        # If section is too long, split it
        if len(chunk) > CHUNK_SIZE * 2:
            sub_chunks = chunk_fixed_size(content)
            for i, sc in enumerate(sub_chunks):
                chunks.append(f"[{label} - Part {i+1}]\n{sc}")
        else:
            chunks.append(chunk)
    
    return chunks


def chunk_fixed_size(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list:
    """Fallback: split text into overlapping chunks."""
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        
        if end < len(text):
            for sep in ['. ', '.\n', '\n\n', '\n']:
                last_sep = text[start:end].rfind(sep)
                if last_sep > chunk_size // 2:
                    end = start + last_sep + len(sep)
                    break
        
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        start = end - overlap
        if start >= len(text):
            break
    
    return chunks


def chunk_text(text: str) -> list:
    """Main chunking function - tries section-based first, falls back to fixed."""
    return chunk_by_sections(text)


# ── Embedding ──────────────────────────────────────────────
_embedding_model = None

def get_embedding_model():
    """Get or create embedding model (singleton)."""
    global _embedding_model
    if _embedding_model is None:
        if not HAS_SENTENCE_TRANSFORMERS:
            raise ImportError("sentence-transformers is required")
        print(f"Loading embedding model: {EMBEDDING_MODEL}...")
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL, device='cpu')
        print("Model loaded!")
    return _embedding_model


def encode_text(text: str) -> list:
    """Encode text to embedding vector."""
    model = get_embedding_model()
    # e5-large requires "query: " prefix for retrieval
    if 'e5' in EMBEDDING_MODEL.lower():
        text = f"query: {text}"
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()


# ── Database Operations ────────────────────────────────────
def init_db():
    """Initialize database tables if not exists."""
    conn = psycopg2.connect(POSTGRES_URL)
    cur = conn.cursor()
    
    # Create chatbot_embeddings table (same as main_simple.py)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS chatbot_embeddings (
            id SERIAL PRIMARY KEY,
            content TEXT NOT NULL,
            chunk_index INTEGER DEFAULT 0,
            source VARCHAR(100),
            patient_id VARCHAR(100),
            patient_name VARCHAR(200),
            metadata JSONB DEFAULT '{}',
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    
    # Add missing columns if table already exists
    for col, coltype in [
        ('chunk_index', 'INTEGER DEFAULT 0'),
        ('source', 'VARCHAR(100)'),
        ('patient_id', 'VARCHAR(100)'),
        ('patient_name', 'VARCHAR(200)'),
    ]:
        cur.execute(f"""
            DO $$ BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'chatbot_embeddings' AND column_name = '{col}'
                ) THEN
                    ALTER TABLE chatbot_embeddings ADD COLUMN {col} {coltype};
                END IF;
            END $$;
        """)
    
    conn.commit()
    cur.close()
    conn.close()
    print("Database initialized!")


def store_chunk(content: str, embedding: list, metadata: dict):
    """Store a chunk with its embedding in chatbot_embeddings."""
    conn = psycopg2.connect(POSTGRES_URL)
    cur = conn.cursor()
    
    cur.execute("""
        INSERT INTO chatbot_embeddings 
        (content, chunk_index, source, patient_id, patient_name, metadata)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        content,
        metadata.get('chunk_index', 0),
        metadata.get('source', 'pdf'),
        metadata.get('patient_id'),
        metadata.get('patient_name'),
        psycopg2.extras.Json(metadata),
    ))
    
    conn.commit()
    cur.close()
    conn.close()


def clear_old_data(source: str = 'pdf'):
    """Clear old embeddings from same source."""
    conn = psycopg2.connect(POSTGRES_URL)
    cur = conn.cursor()
    cur.execute("DELETE FROM chatbot_embeddings WHERE source = %s", (source,))
    deleted = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    return deleted


# ── Main Ingestion ─────────────────────────────────────────
def ingest_pdfs(pdf_dir: str = "./pdf_export"):
    """Ingest all PDFs from directory into RAG."""
    if not os.path.exists(pdf_dir):
        print(f"ERROR: Directory not found: {pdf_dir}")
        return
    
    pdf_files = list(Path(pdf_dir).glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files in {pdf_dir}\n")
    
    if not pdf_files:
        print("No PDF files found!")
        return
    
    # Initialize database
    init_db()
    
    # Clear old PDF data
    deleted = clear_old_data('pdf')
    if deleted > 0:
        print(f"Cleared {deleted} old PDF chunks\n")
    
    # Process each PDF
    total_chunks = 0
    success_files = 0
    
    for pdf_path in pdf_files:
        try:
            print(f"Processing: {pdf_path.name}...")
            
            # Extract text
            text = extract_text_from_pdf(str(pdf_path))
            
            if not text or len(text) < 50:
                print(f"  [SKIP] No text extracted")
                continue
            
            # Parse patient info
            patient_info = parse_patient_info(pdf_path.name)
            
            # Chunk text by sections
            chunks = chunk_text(text)
            print(f"  Chunks: {len(chunks)}")
            
            # Detect sections for metadata
            sections = detect_sections(text)
            section_names = [s[0] for s in sections] if sections else ['general']
            
            # Encode and store each chunk
            for i, chunk in enumerate(chunks):
                embedding = encode_text(chunk)
                
                # Extract section name from chunk prefix
                section = 'general'
                for sn in section_names:
                    if f'[{sn.replace("_", " ").title()}]' in chunk:
                        section = sn
                        break
                
                metadata = {
                    'source': 'pdf',
                    'filename': pdf_path.name,
                    'patient_id': patient_info['patient_code'],
                    'patient_name': patient_info['patient_name'],
                    'chunk_index': i,
                    'total_chunks': len(chunks),
                    'section': section,
                    'ingested_at': datetime.now().isoformat(),
                }
                
                store_chunk(chunk, embedding, metadata)
                total_chunks += 1
            
            print(f"  [OK] {len(chunks)} chunks stored ({', '.join(section_names)})")
            success_files += 1
            
        except Exception as e:
            print(f"  [ERROR] {e}")
    
    print(f"\n{'='*50}")
    print(f"Ingestion completed!")
    print(f"Files processed: {success_files}/{len(pdf_files)}")
    print(f"Total chunks: {total_chunks}")
    print(f"{'='*50}")
    print(f"\nChatbot is now ready to answer questions!")


if __name__ == "__main__":
    pdf_dir = sys.argv[1] if len(sys.argv) > 1 else "./pdf_export"
    ingest_pdfs(pdf_dir)
