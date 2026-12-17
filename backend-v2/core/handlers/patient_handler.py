"""Handler cho intent PATIENT_LOOKUP — tìm kiếm bệnh nhân theo tên/mã."""

import re
import logging
from datetime import datetime
from typing import Any, Dict

from core.database import db_cursor

logger = logging.getLogger(__name__)

# Prefixes to remove when extracting patient name
_PATIENT_PREFIXES = [
    r'b[ạa]n\s+bi[ếe]t\s+b[ệe]nh\s+nh[âa]n\s+',
    r't[ìi]m\s+b[ệe]nh\s+nh[âa]n\s+',
    r'cho\s+t[ôo]i\s+bi[ếe]t\s+',
    r'xem\s+th[ôo]ng\s+tin\s+',
    r'b[ạa]n\s+',
    r'bệnh\s+nhân\s+',
    r'benh\s+nhan\s+',
    r'bn\s+',
    r'patient\s+',
]

_PATIENT_PREFIX_PATTERN = re.compile(
    '|'.join(f'({p})' for p in _PATIENT_PREFIXES),
    re.IGNORECASE
)


def _extract_patient_name(message: str) -> str:
    """Extract patient name from message by removing common prefixes."""
    # Remove prefixes
    cleaned = _PATIENT_PREFIX_PATTERN.sub('', message).strip()
    
    # If cleaned is empty or too short, return original
    if not cleaned or len(cleaned) < 2:
        return message.strip()
    
    return cleaned


def _row_to_serializable(row: dict) -> dict:
    """Convert psycopg2 RealDictRow to JSON-serializable dict."""
    out = {}
    for k, v in row.items():
        if isinstance(v, (datetime,)):
            out[k] = v.isoformat()
        elif hasattr(v, "isoformat"):
            out[k] = v.isoformat()
        elif isinstance(v, (list, tuple)):
            out[k] = list(v)
        else:
            out[k] = v
    return out


async def handle_patient_lookup(message: str, user_id: int, **kwargs) -> Dict[str, Any]:
    """Xử lý câu hỏi về bệnh nhân cụ thể.

    Tìm bệnh nhân theo tên, sau đó lấy các ca chụp gần nhất.
    """
    # Extract patient name from message
    patient_name = _extract_patient_name(message)
    logger.info("[PatientLookup] Original: '%s' → Extracted: '%s'", message[:50], patient_name[:50])
    
    with db_cursor(commit=False) as cursor:
        # Tìm bệnh nhân theo tên
        cursor.execute("""
            SELECT p.id, p.patient_id, p.full_name, p.birth_date, p.gender,
                   COUNT(s.id) as study_count,
                   MAX(s.study_date) as last_study_date
            FROM patients p
            LEFT JOIN studies s ON s.patient_id = p.id
            WHERE p.full_name ILIKE %s
            GROUP BY p.id
            LIMIT 10
        """, (f"%{patient_name}%",))

        patients = cursor.fetchall()

        if not patients:
            return {
                "answer": f"Không tìm thấy bệnh nhân nào với tên '{patient_name}'.",
                "studies": [],
            }

        # Lấy studies cho bệnh nhân đầu tiên
        patient = patients[0]
        cursor.execute("""
            SELECT s.id as study_id, s.study_date, s.modality, s.body_part, s.description, s.status,
                   r.findings, r.conclusion,
                   p.full_name as patient_name
            FROM studies s
            LEFT JOIN diagnostic_reports r ON r.study_id = s.id
            LEFT JOIN patients p ON s.patient_id = p.id
            WHERE s.patient_id = %s
            ORDER BY s.study_date DESC
            LIMIT 10
        """, (patient["id"],))

        studies = cursor.fetchall()

        # Format answer
        answer_lines = [f"Tìm thấy **{len(patients)}** bệnh nhân:"]
        for p in patients[:5]:
            answer_lines.append(
                f"- {p['full_name']} (Mã: {p['patient_id']}, "
                f"Giới tính: {'Nam' if p['gender'] == 'M' else 'Nữ'}, "
                f"Số ca chụp: {p['study_count']})"
            )
        
        # Add report content if available
        for study in studies[:3]:
            findings = (study.get('findings') or '').strip()
            conclusion = (study.get('conclusion') or '').strip()
            
            if findings or conclusion:
                answer_lines.append(f"\n**Báo cáo ({study.get('modality', '')} - {study.get('study_date', '')}):**")
                if findings:
                    answer_lines.append(f"- Mô tả: {findings[:300]}")
                if conclusion:
                    answer_lines.append(f"- Kết luận: {conclusion[:300]}")

        return {
            "answer": "\n".join(answer_lines),
            "studies": [_row_to_serializable(s) for s in studies],
        }
