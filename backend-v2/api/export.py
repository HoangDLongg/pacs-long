"""
api/export.py — Export Q&A PDF cho PACS++ v2

Task 2.12: Export câu hỏi + answer + sources thành PDF.
"""

import os
import sys
import io
import logging
from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from models.user import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/export", tags=["Export"])


class ExportRequest(BaseModel):
    question: str
    answer: str
    sources: List[dict] = Field(default_factory=list)
    citations: Optional[dict] = None


def _build_pdf(data: ExportRequest, username: str) -> bytes:
    """Build PDF bytes from Q&A data.

    Dùng fpdf2 nếu có, fallback plain text.
    """
    try:
        from fpdf import FPDF

        # Load DejaVu font cho Unicode
        font_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fonts")
        font_path = os.path.join(font_dir, "DejaVuSans.ttf")

        pdf = FPDF()
        pdf.add_page()

        # Nếu có font DejaVu → dùng nó (hỗ trợ tiếng Việt)
        if os.path.exists(font_path):
            pdf.add_font("DejaVu", "", font_path, uni=True)
            pdf.set_font("DejaVu", size=11)
        else:
            pdf.set_font("Helvetica", size=11)

        pdf.cell(0, 10, "PACS++ - Ket qua hoi dap", ln=True, align="C")
        pdf.cell(0, 8, f"Ngay: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True)
        pdf.cell(0, 8, f"Nguoi dung: {username}", ln=True)
        pdf.ln(5)

        pdf.set_font(pdf.font_family, size=12)
        pdf.cell(0, 8, "Cau hoi:", ln=True)
        pdf.set_font(pdf.font_family, size=11)
        pdf.multi_cell(0, 7, data.question)
        pdf.ln(3)

        pdf.set_font(pdf.font_family, size=12)
        pdf.cell(0, 8, "Tra loi:", ln=True)
        pdf.set_font(pdf.font_family, size=11)
        pdf.multi_cell(0, 7, data.answer)
        pdf.ln(3)

        if data.sources:
            pdf.set_font(pdf.font_family, size=12)
            pdf.cell(0, 8, f"Nguon ({len(data.sources)} bao cao):", ln=True)
            pdf.set_font(pdf.font_family, size=9)
            for i, src in enumerate(data.sources[:5], 1):
                patient = src.get("patient_name", "")
                modality = src.get("modality", "")
                score = src.get("score", 0)
                pdf.multi_cell(0, 6, f"  [{i}] {patient} ({modality}) - score: {score:.2f}")

        return pdf.output()

    except ImportError:
        # Fallback: plain text
        lines = [
            "PACS++ - Ket qua hoi dap",
            f"Ngay: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"User: {username}", "",
            f"Cau hoi: {data.question}", "",
            f"Tra loi: {data.answer}", "",
        ]
        if data.sources:
            lines.append(f"Nguon ({len(data.sources)}):")
            for i, src in enumerate(data.sources[:5], 1):
                lines.append(f"  [{i}] {src.get('patient_name', '')} ({src.get('modality', '')})")
        return "\n".join(lines).encode("utf-8")


@router.post("/pdf")
def export_pdf(
    body: ExportRequest,
    current_user: User = Depends(AuthUtils.require_roles("admin", "doctor")),
):
    """POST /api/export/pdf — Export Q&A → PDF download."""
    pdf_bytes = _build_pdf(body, current_user.username)

    filename = f"pacs_qa_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
