# api/report_suggest.py
"""
POST /api/report/suggest — AI-Assisted Report Suggestion
Pipeline: study metadata → hybrid_search → LLM generate suggestions

Bác sĩ là core — AI chỉ gợi ý, bác sĩ quyết định.
"""

import os
import sys
import re
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.auth_utils import AuthUtils
from core.audit_logger import log_action, AuditAction
from models.user import User
from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor
import config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/report", tags=["Report Suggest"])


# ====================== Schemas ======================
class SuggestRequest(BaseModel):
    study_id: int = Field(..., description="ID ca chụp cần gợi ý báo cáo")
    modality: Optional[str] = Field(None, description="Modality (CR, CT, MR...)")
    study_description: Optional[str] = Field(None, description="Mô tả ca chụp")
    body_part: Optional[str] = Field(None, description="Vùng cơ thể")


# ====================== System Prompt ======================

SUGGEST_SYSTEM_PROMPT = """Bạn là trợ lý gợi ý báo cáo chẩn đoán hình ảnh cho bác sĩ X-quang.
Nhiệm vụ: Dựa trên các báo cáo TƯƠNG TỰ đã có, gợi ý MẪU nội dung cho bác sĩ tham khảo.

QUY TẮC BẮT BUỘC:
1. CHỈ tham khảo pattern/cấu trúc từ <context>. Không bịa thông tin mới.
2. KHÔNG chẩn đoán cụ thể cho bệnh nhân hiện tại.
3. Gợi ý phải mang tính MẪU — bác sĩ sẽ tự điều chỉnh cho phù hợp.
4. Giữ thuật ngữ y khoa tiếng Việt chuẩn.
5. Viết theo cấu trúc báo cáo X-quang chuẩn.

ĐỊNH DẠNG TRẢ LỜI (bắt buộc):
FINDINGS:
[Mô tả mẫu dựa trên pattern từ các báo cáo tương tự]

CONCLUSION:
[Kết luận mẫu dựa trên pattern từ các báo cáo tương tự]"""


# ====================== Helpers ======================

def _get_study_info(study_id: int) -> Optional[dict]:
    """Lấy thông tin study từ DB."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT s.id, s.modality, s.study_date, s.description, s.status,
                   s.body_part,
                   p.full_name AS patient_name, p.patient_id AS patient_code
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            WHERE s.id = %s
        """, (study_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        cursor.close()
        release_connection(conn)


def _build_search_query(study: dict, modality: str = None, description: str = None, body_part: str = None) -> str:
    """Tạo search query từ metadata study."""
    parts = []

    # Modality context
    mod = modality or study.get("modality", "")
    if mod:
        modality_names = {
            "CR": "X-quang", "DX": "X-quang",
            "CT": "chụp cắt lớp CT", "MR": "cộng hưởng từ MRI",
            "US": "siêu âm", "MG": "nhũ ảnh",
        }
        parts.append(modality_names.get(mod.upper(), mod))

    # Body part — dịch sang tiếng Việt y khoa
    bp = body_part or study.get("body_part", "")
    if bp:
        body_part_vn = {
            "CHEST": "ngực phổi", "PORT CHEST": "ngực phổi",
            "ABDOMEN": "bụng", "PELVIS": "chậu",
            "HEAD": "sọ não", "BRAIN": "não",
            "SPINE": "cột sống", "CSPINE": "cột sống cổ",
            "LSPINE": "cột sống thắt lưng",
            "EXTREMITY": "chi", "KNEE": "gối",
            "SHOULDER": "vai", "HIP": "hông",
            "LIVER": "gan", "KIDNEY": "thận",
            "LUNG": "phổi",
        }
        bp_upper = bp.strip().upper()
        parts.append(body_part_vn.get(bp_upper, bp))

    # Description — dịch các từ DICOM phổ biến sang tiếng Việt
    desc = description or study.get("description", "")
    if desc:
        desc_vn = desc
        # Dịch các cụm tiếng Anh DICOM phổ biến
        translations = {
            "CHEST AP": "X-quang ngực thẳng",
            "CHEST AP PORT": "X-quang ngực",
            "CT THORAX": "CT ngực",
            "CT ABD": "CT bụng",
            "CT HEAD": "CT sọ não",
            "CT BRAIN": "CT não",
            "PELVIS": "chậu",
            "W/O CONT": "không tiêm thuốc cản quang",
            "W/CONT": "có tiêm thuốc cản quang",
            "W/CONTRAST": "có tiêm thuốc cản quang",
            "PET LUNG": "PET phổi",
        }
        for eng, vn in translations.items():
            if eng.upper() in desc.upper():
                desc_vn = vn
                break
        parts.append(desc_vn)

    if not parts:
        parts.append("chẩn đoán hình ảnh")

    return " ".join(parts)


def _build_suggest_context(reports: list, max_reports: int = 3) -> str:
    """Build context từ top reports cho LLM prompt."""
    parts = []
    for r in reports[:max_reports]:
        findings = r.get("findings", "") or ""
        conclusion = r.get("conclusion", "") or ""
        modality = r.get("modality", "") or ""
        report_id = r.get("report_id", "?")

        text = (f"[Báo cáo #{report_id}] ({modality})\n"
                f"Findings: {findings}\n"
                f"Kết luận: {conclusion}")
        parts.append(text)
    return "\n\n---\n\n".join(parts)


def _parse_llm_response(text: str) -> dict:
    """Parse LLM response thành findings + conclusion."""
    findings = ""
    conclusion = ""

    # Try parsing FINDINGS: ... CONCLUSION: ... format
    findings_match = re.search(
        r'FINDINGS?:\s*\n?(.*?)(?=\nCONCLUSION|\nKẾT LUẬN|\Z)',
        text, re.DOTALL | re.IGNORECASE
    )
    conclusion_match = re.search(
        r'(?:CONCLUSION|KẾT LUẬN):\s*\n?(.*?)(?:\Z)',
        text, re.DOTALL | re.IGNORECASE
    )

    if findings_match:
        findings = findings_match.group(1).strip()
    if conclusion_match:
        conclusion = conclusion_match.group(1).strip()

    # Fallback: nếu không parse được format → dùng toàn bộ text
    if not findings and not conclusion:
        lines = text.strip().split("\n")
        mid = len(lines) // 2
        findings = "\n".join(lines[:mid]).strip()
        conclusion = "\n".join(lines[mid:]).strip()

    return {"findings": findings, "conclusion": conclusion}


def _template_suggestion(reports: list) -> dict:
    """Fallback: tạo gợi ý từ template (không cần LLM)."""
    if not reports:
        return {
            "findings": "",
            "conclusion": "",
        }

    # Lấy top-1 report làm template
    top = reports[0]
    findings = (top.get("findings") or "").strip()
    conclusion = (top.get("conclusion") or "").strip()

    # Prefix to indicate this is a template
    prefix = "[Mẫu tham khảo từ báo cáo tương tự]\n"

    return {
        "findings": f"{prefix}{findings}" if findings else "",
        "conclusion": f"{prefix}{conclusion}" if conclusion else "",
    }


# ====================== Endpoint ======================

@router.post("/suggest")
def suggest_report(
    request: Request,
    body: SuggestRequest,
    current_user: User = Depends(AuthUtils.require_roles("admin", "doctor")),
):
    """POST /api/report/suggest — AI gợi ý nội dung báo cáo

    Pipeline:
      1. Lấy study info → build search query
      2. hybrid_search() → top-5 báo cáo tương tự
      3. Ollama LLM → sinh findings/conclusion gợi ý
      4. Fallback: template từ top-1 report nếu LLM lỗi

    Returns: { findings_suggestion, conclusion_suggestion, similar_reports, model, source }
    """
    import requests as http_requests

    try:
        return _do_suggest(request, body, current_user, http_requests)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Suggest] Unexpected error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Lỗi AI gợi ý: {str(e)}")


def _do_suggest(request, body, current_user, http_requests):

    # 1. Get study info
    study = _get_study_info(body.study_id)
    if not study:
        raise HTTPException(status_code=404, detail="Không tìm thấy ca chụp")

    # 2. Build search query & retrieve similar reports
    search_query = _build_search_query(
        study,
        modality=body.modality,
        description=body.study_description,
        body_part=body.body_part,
    )
    logger.info(f"[Suggest] study_id={body.study_id}, query='{search_query}'")

    from core.rag_engine import hybrid_search, dense_search
    similar = hybrid_search(search_query, top_k=5, use_reranker=False)

    # Fallback: nếu hybrid trả 0 → thử dense search với query đơn giản hơn
    if not similar:
        # Thử chỉ với body part tiếng Việt
        bp = study.get("body_part", "") or ""
        body_simple = {"CHEST": "phổi ngực", "HEAD": "sọ não", "ABDOMEN": "bụng",
                       "PELVIS": "chậu", "SPINE": "cột sống", "LUNG": "phổi"}
        fallback_query = body_simple.get(bp.strip().upper(), "chẩn đoán hình ảnh")
        logger.info(f"[Suggest] Hybrid=0, fallback dense query: '{fallback_query}'")
        similar = dense_search(fallback_query, top_k=5)

    # Filter: chỉ lấy reports cùng modality nếu có modality
    target_mod = (body.modality or study.get("modality", "")).upper()
    if target_mod and similar:
        same_mod = [r for r in similar if (r.get("modality") or "").upper() == target_mod]
        # Nếu có ≥2 cùng modality → ưu tiên, else giữ nguyên
        if len(same_mod) >= 2:
            similar = same_mod

    # Prepare similar_reports cho response (bỏ embedding, giới hạn fields)
    similar_preview = []
    for r in similar[:3]:
        similar_preview.append({
            "report_id": r.get("report_id"),
            "study_id": r.get("study_id"),
            "patient_name": r.get("patient_name"),
            "modality": r.get("modality"),
            "study_date": str(r.get("study_date", "")),
            "findings": (r.get("findings") or "")[:300],
            "conclusion": (r.get("conclusion") or "")[:200],
            "score": r.get("score", 0),
        })

    # 3. LLM generate suggestion
    source = "no_data"
    model_used = None
    suggestion = {"findings": "", "conclusion": ""}

    if not similar:
        logger.info(f"[Suggest] No similar reports found for study {body.study_id}")
        return {
            "findings_suggestion": "",
            "conclusion_suggestion": "",
            "similar_reports": [],
            "model": None,
            "source": "no_data",
            "message": "Không tìm thấy báo cáo tương tự để gợi ý.",
        }

    context = _build_suggest_context(similar[:3])

    # Try Ollama
    try:
        prompt = (
            f"{SUGGEST_SYSTEM_PROMPT}\n\n"
            f"Thông tin ca chụp hiện tại: {search_query}\n\n"
            f"<context>\n{context}\n</context>\n\n"
            f"Dựa trên các báo cáo tương tự trên, hãy gợi ý MẪU nội dung báo cáo "
            f"cho ca chụp {target_mod or 'hình ảnh'} này.\n\n"
            f"Trả lời:"
        )

        read_timeout = min(max(int(config.OLLAMA_TIMEOUT), 60), 90)
        resp = http_requests.post(
            f"{config.OLLAMA_URL}/api/generate",
            json={
                "model": config.OLLAMA_SUMMARIZE_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3, "num_predict": 300},
            },
            timeout=(10, read_timeout),
        )

        if resp.status_code == 200:
            raw = resp.json().get("response", "").strip()
            if raw:
                suggestion = _parse_llm_response(raw)
                source = "rag_llm"
                model_used = config.OLLAMA_SUMMARIZE_MODEL
                logger.info(f"[Suggest] LLM OK ({len(raw)} chars, {model_used})")
            else:
                logger.warning("[Suggest] Ollama empty response → template fallback")
        else:
            logger.warning(f"[Suggest] Ollama returned {resp.status_code}")

    except Exception as e:
        logger.error(f"[Suggest] LLM failed: {e}")

    # 4. Fallback to template
    if source != "rag_llm":
        suggestion = _template_suggestion(similar)
        source = "rag_template"
        logger.info(f"[Suggest] Using template fallback from {len(similar)} similar reports")

    # Audit log
    try:
        log_action(
            request, AuditAction.RAG_QUERY,
            detail=f"report_suggest study_id={body.study_id} source={source}",
            user_id=current_user.id, username=current_user.username, role=current_user.role,
        )
    except Exception as audit_err:
        logger.warning(f"[Suggest] Audit log failed: {audit_err}")

    return {
        "findings_suggestion": suggestion["findings"],
        "conclusion_suggestion": suggestion["conclusion"],
        "similar_reports": similar_preview,
        "model": model_used,
        "source": source,
    }
