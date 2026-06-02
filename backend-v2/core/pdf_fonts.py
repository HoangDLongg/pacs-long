"""
core/pdf_fonts.py — Font helpers cho PDF export với tiếng Việt.

Hỗ trợ cả ReportLab và fpdf2.
"""
import os
import logging

logger = logging.getLogger(__name__)

# Thư mục chứa font files
FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fonts")

# DejaVu Sans — font Unicode miễn phí, hỗ trợ tiếng Việt
DEJAVU_REGULAR = os.path.join(FONTS_DIR, "DejaVuSans.ttf")
DEJAVU_BOLD = os.path.join(FONTS_DIR, "DejaVuSans-Bold.ttf")


def has_dejavu_fonts() -> bool:
    """Kiểm tra font DejaVu có sẵn không."""
    return os.path.exists(DEJAVU_REGULAR) and os.path.exists(DEJAVU_BOLD)


def register_reportlab_fonts():
    """Đăng ký font DejaVu cho ReportLab. Trả về (regular_name, bold_name) hoặc None."""
    if not has_dejavu_fonts():
        logger.warning("DejaVu fonts not found in %s. Vietnamese characters may not display correctly.", FONTS_DIR)
        return None
    
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        
        pdfmetrics.registerFont(TTFont("DejaVu", DEJAVU_REGULAR))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", DEJAVU_BOLD))
        
        # Đăng ký font family để dùng <b> tags trong Paragraph
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold")
        
        logger.info("Registered DejaVu fonts for ReportLab")
        return ("DejaVu", "DejaVu-Bold")
    except Exception as e:
        logger.error("Failed to register DejaVu fonts: %s", e)
        return None


def get_fpdf_font_info() -> dict:
    """Trả về thông tin font cho fpdf2."""
    if has_dejavu_fonts():
        return {
            "family": "DejaVu",
            "regular_path": DEJAVU_REGULAR,
            "bold_path": DEJAVU_BOLD,
            "has_unicode": True,
        }
    return {
        "family": "Helvetica",
        "regular_path": None,
        "bold_path": None,
        "has_unicode": False,
    }
