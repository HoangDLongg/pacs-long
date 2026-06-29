"""
core/pdf_extractor.py — PDF text extraction + OCR tiếng Việt.

Hỗ trợ:
- Text extraction từ PDF thông thường (PyMuPDF)
- OCR fallback cho PDF scan: PaddleOCR (ưu tiên) → Tesseract → EasyOCR
- Tiếng Việt + tiếng Anh

Dependencies:
    pip install pymupdf pytesseract Pillow

System requirement:
    - Tesseract OCR installed with Vietnamese language data
    - Windows: https://github.com/UB-Mannheim/tesseract/wiki
    - Linux: sudo apt install tesseract-ocr tesseract-ocr-vie
"""

import os
import re
import logging
import tempfile
from typing import Optional

logger = logging.getLogger(__name__)

# ── Config ──────────────────────────────────────────────────────────────────
MIN_TEXT_LENGTH = 50        # Ngưỡng text tối thiểu để quyết định có cần OCR không
OCR_DPI = 300               # DPI khi render PDF thành ảnh cho OCR
OCR_LANGUAGE = "vie+eng"    # Ngôn ngữ OCR: Vietnamese + English


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Trích xuất text từ PDF.
    - Thử extract text trực tiếp (PyMuPDF)
    - Nếu text quá ít → dùng OCR (Tesseract)
    
    Args:
        pdf_path: Đường dẫn đến file PDF
        
    Returns:
        Text đã trích xuất
        
    Raises:
        FileNotFoundError: Nếu file không tồn tại
        ValueError: Nếu file không phải PDF
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    if not pdf_path.lower().endswith('.pdf'):
        raise ValueError(f"Not a PDF file: {pdf_path}")
    
    # Bước 1: Thử extract text trực tiếp
    text = _extract_text_direct(pdf_path)
    
    if text and len(text.strip()) >= MIN_TEXT_LENGTH:
        logger.info("Direct text extraction successful: %d chars", len(text))
        return _clean_text(text)
    
    # Bước 2: Text quá ít → thử OCR
    logger.info("Direct text insufficient (%d chars), attempting OCR...", len(text or ""))
    ocr_text = _extract_text_ocr(pdf_path)
    
    if ocr_text and len(ocr_text.strip()) >= MIN_TEXT_LENGTH:
        logger.info("OCR extraction successful: %d chars", len(ocr_text))
        return _clean_text(ocr_text)
    
    # Bước 3: Cả hai đều ít → trả về text tốt nhất
    best_text = ocr_text if ocr_text and len(ocr_text) > len(text or "") else text
    if best_text:
        logger.warning("Limited text extracted: %d chars", len(best_text))
        return _clean_text(best_text)
    
    logger.warning("No text extracted from PDF")
    return ""


def _extract_text_direct(pdf_path: str) -> str:
    """Extract text trực tiếp từ PDF bằng PyMuPDF."""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        logger.warning("PyMuPDF not installed. Run: pip install pymupdf")
        return ""
    
    try:
        doc = fitz.open(pdf_path)
        text_parts = []
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            page_text = page.get_text("text")
            if page_text.strip():
                text_parts.append(page_text)
        
        doc.close()
        return "\n\n".join(text_parts)
        
    except Exception as e:
        logger.error("PyMuPDF extraction failed: %s", e)
        return ""


def _extract_text_ocr(pdf_path: str) -> str:
    """OCR PDF scan — tự động chọn engine: Tesseract > PaddleOCR > EasyOCR."""
    import fitz  # PyMuPDF
    from PIL import Image

    engine = _detect_ocr_engine()
    logger.info("[OCR] Using engine: %s", engine)

    if engine == "none":
        logger.warning("[OCR] No OCR engine available. Install: pip install paddleocr")
        return ""

    try:
        doc = fitz.open(pdf_path)
        text_parts = []

        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            mat = fitz.Matrix(OCR_DPI / 72, OCR_DPI / 72)
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            page_text = ""

            if engine == "tesseract":
                import pytesseract
                page_text = pytesseract.image_to_string(img, lang=OCR_LANGUAGE)

            elif engine == "paddle":
                import numpy as np
                img_array = np.array(img)
                ocr = _get_paddle_ocr()
                try:
                    results = ocr.predict(img_array)
                except AttributeError:
                    results = ocr.ocr(img_array, cls=True)
                lines = []
                for res in results or []:
                    if hasattr(res, 'rec_texts'):
                        lines.extend(res.rec_texts)
                    elif isinstance(res, (list, tuple)):
                        for item in res:
                            if isinstance(item, (list, tuple)) and len(item) >= 2:
                                text_part = item[1]
                                if isinstance(text_part, (list, tuple)) and text_part:
                                    lines.append(str(text_part[0]))
                                else:
                                    lines.append(str(text_part))
                page_text = "\n".join(lines)

            elif engine == "easyocr":
                import numpy as np
                img_array = np.array(img)
                results = _get_easyocr_reader().readtext(img_array, detail=0)
                page_text = "\n".join(results)

            if page_text.strip():
                text_parts.append(page_text)

        doc.close()
        return "\n\n".join(text_parts)

    except Exception as e:
        logger.error("OCR extraction failed: %s", e)
        return ""


# ── OCR Engine Detection (singleton) ──────────────────────────────

_ocr_engine = None
_paddle_ocr = None
_easyocr_reader = None


def _detect_ocr_engine() -> str:
    """Detect OCR engine: paddle > tesseract > easyocr > none."""
    global _ocr_engine
    if _ocr_engine is not None:
        return _ocr_engine

    # 1. PaddleOCR (ưu tiên tiếng Việt)
    try:
        from paddleocr import PaddleOCR  # noqa: F401
        _ocr_engine = "paddle"
        return _ocr_engine
    except ImportError:
        pass

    # 2. Tesseract
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        _ocr_engine = "tesseract"
        return _ocr_engine
    except Exception:
        pass

    # 3. EasyOCR
    try:
        import easyocr
        _ocr_engine = "easyocr"
        return _ocr_engine
    except ImportError:
        pass

    _ocr_engine = "none"
    return _ocr_engine


def _get_paddle_ocr():
    global _paddle_ocr
    if _paddle_ocr is None:
        from paddleocr import PaddleOCR
        _paddle_ocr = PaddleOCR(
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            lang='vi',
        )
    return _paddle_ocr


def _get_easyocr_reader():
    global _easyocr_reader
    if _easyocr_reader is None:
        import easyocr
        _easyocr_reader = easyocr.Reader(['vi', 'en'], gpu=False)
    return _easyocr_reader


def _clean_text(text: str) -> str:
    """Làm sạch text trích xuất từ PDF."""
    if not text:
        return ""
    
    # Loại bỏ ký tự điều khiển (giữ lại newline và tab)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    
    # Chuẩn hóa whitespace
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Giới hạn consecutive newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Loại bỏ header/footer lặp lại (page numbers, etc.)
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        # Bỏ qua dòng chỉ có số trang
        if re.match(r'^\d+$', stripped):
            continue
        cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines).strip()


def extract_text_from_bytes(pdf_bytes: bytes, filename: str = "upload.pdf") -> str:
    """
    Trích xuất text từ PDF bytes (dùng cho upload).
    
    Args:
        pdf_bytes: Nội dung PDF dưới dạng bytes
        filename: Tên file (để logging)
        
    Returns:
        Text đã trích xuất
    """
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name
    
    try:
        return extract_text_from_pdf(tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def get_pdf_info(pdf_path: str) -> dict:
    """
    Lấy thông tin cơ bản về PDF.
    
    Returns:
        Dict với keys: pages, has_text, file_size
    """
    try:
        import fitz
    except ImportError:
        return {"error": "PyMuPDF not installed"}
    
    try:
        doc = fitz.open(pdf_path)
        info = {
            "pages": len(doc),
            "file_size": os.path.getsize(pdf_path),
            "has_text": False,
        }
        
        # Kiểm tra có text không
        for page in doc:
            if page.get_text("text").strip():
                info["has_text"] = True
                break
        
        doc.close()
        return info
        
    except Exception as e:
        return {"error": str(e)}
