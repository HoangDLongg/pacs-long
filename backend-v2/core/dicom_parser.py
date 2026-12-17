import pydicom
import logging
from io import BytesIO

logger = logging.getLogger(__name__)


class DicomParser:
    """Đọc metadata và report text từ file .dcm"""

    @classmethod
    def parse(cls, file_bytes: bytes) -> dict:
        """Đọc file DICOM binary → trả dict metadata"""
        ds = pydicom.dcmread(BytesIO(file_bytes), stop_before_pixels=True)

        # Hàm helper — lấy giá trị, trả '' nếu tag không tồn tại
        def get(tag, default=""):
            value = getattr(ds, tag, default)
            return str(value).strip() if value else default

        # Chuyển ngày DICOM "20260301" → "2026-03-01"
        def parse_date(tag):
            raw = get(tag)
            if raw and len(raw) == 8:
                return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
            return None

        return {
            "patient_id": get("PatientID"),
            "patient_name": get("PatientName"),
            "patient_sex": get("PatientSex"),
            "patient_age": get("PatientAge"),
            "patient_birth_date": parse_date("PatientBirthDate"),
            "study_uid": get("StudyInstanceUID"),
            "study_date": parse_date("StudyDate"),
            "study_description": get("StudyDescription"),
            "modality": get("Modality"),
            "body_part": get("BodyPartExamined"),
            "series_uid": get("SeriesInstanceUID"),
        }

    @classmethod
    def extract_report_text(cls, file_bytes: bytes) -> str:
        """
        Trích xuất report text từ DICOM file.
        
        Hỗ trợ:
        - DICOM SR (Structured Report): ContentSequence
        - DICOM với burned-in text: pixel data OCR
        - DICOM với report tags: StudyComments, AdmittingDiagnosesDescription
        
        Returns:
            Report text hoặc rỗng nếu không tìm thấy
        """
        try:
            ds = pydicom.dcmread(BytesIO(file_bytes))
        except Exception as e:
            logger.error("Failed to read DICOM: %s", e)
            return ""

        modality = getattr(ds, "Modality", "")
        
        # 1. DICOM SR (Structured Report)
        if modality == "SR":
            return cls._extract_sr_text(ds)
        
        # 2. Check common report tags
        report_text = cls._extract_common_tags(ds)
        if report_text:
            return report_text
        
        # 3. Image with burned-in text → OCR
        if hasattr(ds, "PixelData"):
            return cls._extract_ocr_text(ds)
        
        return ""

    @classmethod
    def _extract_sr_text(cls, ds) -> str:
        """Trích xuất text từ DICOM SR (Structured Report)."""
        texts = []
        
        # ContentSequence chứa các content items
        if hasattr(ds, "ContentSequence"):
            cls._walk_content_sequence(ds.ContentSequence, texts)
        
        # Nếu không có ContentSequence, thử các tag khác
        if not texts:
            # TextValue trong root
            if hasattr(ds, "TextValue"):
                texts.append(str(ds.TextValue))
            # ContinuityOfContent
            if hasattr(ds, "ContinuityOfContent"):
                texts.append(f"Continuity: {ds.ContinuityOfContent}")
        
        # ConceptNameCodeSequence → tên section
        if hasattr(ds, "ConceptNameCodeSequence"):
            for item in ds.ConceptNameCodeSequence:
                code_meaning = getattr(item, "CodeMeaning", "")
                if code_meaning:
                    texts.insert(0, f"[{code_meaning}]")
        
        result = "\n".join(texts).strip()
        if result:
            logger.info("SR extracted %d chars", len(result))
        return result

    @classmethod
    def _walk_content_sequence(cls, content_seq, texts: list, depth: int = 0):
        """Đệ quy duyệt ContentSequence trong DICOM SR."""
        for item in content_seq:
            # ValueType cho biết loại content
            value_type = getattr(item, "ValueType", "")
            
            # TextValue
            if hasattr(item, "TextValue"):
                text = str(item.TextValue).strip()
                if text:
                    # Thêm prefix nếu có concept name
                    prefix = ""
                    if hasattr(item, "ConceptNameCodeSequence"):
                        for cn in item.ConceptNameCodeSequence:
                            cm = getattr(cn, "CodeMeaning", "")
                            if cm:
                                prefix = f"[{cm}] "
                                break
                    texts.append(f"{'  ' * depth}{prefix}{text}")
            
            # ConceptCodeSequence (code values)
            if value_type == "CODE" and hasattr(item, "ConceptCodeSequence"):
                for code in item.ConceptCodeSequence:
                    meaning = getattr(code, "CodeMeaning", "")
                    if meaning:
                        texts.append(f"{'  ' * depth}[Code] {meaning}")
            
            # NumericValue
            if value_type == "NUM" and hasattr(item, "NumericValue"):
                num_val = str(item.NumericValue)
                unit = ""
                if hasattr(item, "MeasurementUnitCodeSequence"):
                    for mu in item.MeasurementUnitCodeSequence:
                        unit = getattr(mu, "CodeMeaning", "")
                        break
                texts.append(f"{'  ' * depth}[Numeric] {num_val} {unit}".strip())
            
            # Đệ quy vào ContentSequence con
            if hasattr(item, "ContentSequence"):
                cls._walk_content_sequence(item.ContentSequence, texts, depth + 1)

    @classmethod
    def _extract_common_tags(cls, ds) -> str:
        """Trích xuất text từ các tag thường chứa report."""
        texts = []
        
        # Các tag có thể chứa report text
        report_tags = [
            "StudyComments",
            "AdmittingDiagnosesDescription",
            "AdditionalPatientHistory",
            "PatientState",
            "DischargeDiagnosisDescription",
            "ReferencedStudySequence",
        ]
        
        for tag in report_tags:
            value = getattr(ds, tag, None)
            if value:
                if isinstance(value, str) and value.strip():
                    texts.append(value.strip())
                elif hasattr(value, "__iter__"):
                    # Sequence → lấy CodeMeaning hoặc TextValue
                    for item in value:
                        for attr in ["CodeMeaning", "TextValue", "StringValue"]:
                            v = getattr(item, attr, None)
                            if v and str(v).strip():
                                texts.append(str(v).strip())
        
        return "\n".join(texts).strip()

    @classmethod
    def _extract_ocr_text(cls, ds) -> str:
        """OCR từ burned-in text trong DICOM image — Tesseract > PaddleOCR > EasyOCR."""
        try:
            from PIL import Image
            import numpy as np
        except ImportError:
            logger.warning("PIL/numpy not available for OCR")
            return ""

        try:
            pixel_array = ds.pixel_array

            # Normalize
            if pixel_array.dtype != np.uint8:
                pixel_array = ((pixel_array - pixel_array.min()) /
                              (pixel_array.max() - pixel_array.min()) * 255).astype(np.uint8)

            if len(pixel_array.shape) == 2:
                image = Image.fromarray(pixel_array, mode='L')
            elif len(pixel_array.shape) == 3:
                image = Image.fromarray(pixel_array, mode='RGB')
            else:
                return ""

            img_array = np.array(image)

            # 1. Tesseract
            try:
                import pytesseract
                pytesseract.get_tesseract_version()
                text = pytesseract.image_to_string(image, lang="vie+eng")
                if text and text.strip():
                    logger.info("DICOM OCR (Tesseract) extracted %d chars", len(text))
                    return text.strip()
            except Exception:
                pass

            # 2. PaddleOCR (disabled - v3 incompatible)
            # try:
            #     from paddleocr import PaddleOCR
            #     ...

            # 3. EasyOCR
            try:
                import easyocr
                reader = easyocr.Reader(['vi', 'en'], gpu=False)
                results = reader.readtext(img_array, detail=0)
                text = "\n".join(results)
                if text and text.strip():
                    logger.info("DICOM OCR (EasyOCR) extracted %d chars", len(text))
                    return text.strip()
            except ImportError:
                logger.warning("No OCR engine available. Install: pip install paddleocr")
            except Exception as e:
                logger.warning("EasyOCR failed: %s", e)

            return ""

        except Exception as e:
            logger.error("DICOM OCR failed: %s", e)
            return ""
