"""
core/dicom_ocr.py — OCR cho DICOM images.

Trích xuất text từ DICOM files:
- DICOM SR (Structured Report): ContentSequence
- DICOM image với burned-in text: OCR bằng Tesseract

Dependencies:
    pip install pydicom Pillow pytesseract

System requirement:
    - Tesseract OCR với Vietnamese language data
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def extract_text_from_dicom(dicom_bytes: bytes) -> str:
    """
    Trích xuất text từ DICOM file.
    
    Hỗ trợ:
    1. DICOM SR → ContentSequence text extraction
    2. DICOM image → OCR burned-in text
    
    Args:
        dicom_bytes: Nội dung file DICOM dưới dạng bytes
        
    Returns:
        Text đã trích xuất (có thể rỗng)
    """
    try:
        from core.dicom_parser import DicomParser
        return DicomParser.extract_report_text(dicom_bytes)
    except Exception as e:
        logger.error("DICOM text extraction failed: %s", e)
        return ""


def extract_text_from_dicom_path(dicom_path: str) -> str:
    """
    Trích xuất text từ file DICOM trên disk.
    
    Args:
        dicom_path: Đường dẫn đến file DICOM
        
    Returns:
        Text đã trích xuất
    """
    try:
        with open(dicom_path, 'rb') as f:
            return extract_text_from_dicom(f.read())
    except Exception as e:
        logger.error("Failed to read DICOM file %s: %s", dicom_path, e)
        return ""
