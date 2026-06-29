"""Handler cho intent LIST_STUDIES — liệt kê ca chụp theo bộ lọc."""

import logging
import re
from datetime import datetime
from typing import Any, Dict

from core.database import db_cursor

logger = logging.getLogger(__name__)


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


async def handle_list_studies(message: str, user_id: int, **kwargs) -> Dict[str, Any]:
    """Xử lý yêu cầu xem/liệt kê ca chụp.

    Hỗ trợ parse số lượng, tháng/năm, modality từ câu hỏi.
    """
    msg_lower = message.lower()

    # Parse số lượng từ câu hỏi
    limit = 10
    num_match = re.search(r'(\d+)\s*ca', msg_lower)
    if num_match:
        limit = min(int(num_match.group(1)), 50)

    # Parse tháng/năm
    month_filter = None
    year_filter = None
    month_match = re.search(r'th[áa]ng\s*(\d{1,2})', msg_lower)
    if month_match:
        month_filter = int(month_match.group(1))
    year_match = re.search(r'n[ăa]m\s*(20\d{2})', msg_lower)
    if year_match:
        year_filter = int(year_match.group(1))

    # Parse modality
    modality_filter = None
    for mod in ['ct', 'mr', 'us', 'cr', 'dx', 'mg']:
        if re.search(r'\b' + mod + r'\b', msg_lower):
            modality_filter = mod.upper()
            break

    try:
        with db_cursor(commit=False) as cursor:
            where_clauses = []
            params = []

            if month_filter:
                if year_filter:
                    where_clauses.append(
                        "EXTRACT(MONTH FROM s.study_date) = %s AND EXTRACT(YEAR FROM s.study_date) = %s"
                    )
                    params.extend([month_filter, year_filter])
                else:
                    where_clauses.append("EXTRACT(MONTH FROM s.study_date) = %s")
                    params.append(month_filter)

            if modality_filter:
                where_clauses.append("s.modality = %s")
                params.append(modality_filter)

            where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

            cursor.execute(f"""
                SELECT s.id as study_id, s.study_date, s.modality, s.body_part, s.description, s.status,
                       p.full_name as patient_name, p.patient_id as patient_code
                FROM studies s
                JOIN patients p ON s.patient_id = p.id
                {where_sql}
                ORDER BY s.study_date DESC
                LIMIT %s
            """, params + [limit])

            studies = [_row_to_serializable(s) for s in cursor.fetchall()]

            if not studies:
                return {
                    "answer": "Không tìm thấy ca chụp nào phù hợp.",
                    "studies": [],
                }

            # Build answer
            parts = [f"Tìm thấy **{len(studies)}** ca chụp"]
            if month_filter:
                parts.append(f"trong tháng {month_filter}")
            if year_filter:
                parts.append(f"năm {year_filter}")
            if modality_filter:
                parts.append(f"({modality_filter})")
            parts.append(":")

            answer_lines = [" ".join(parts)]
            for i, s in enumerate(studies[:10], 1):
                answer_lines.append(
                    f"{i}. {s.get('patient_name', 'N/A')} - {s.get('modality', '')} "
                    f"- {s.get('study_date', 'N/A')}"
                )

            return {
                "answer": "\n".join(answer_lines),
                "studies": studies,
            }

    except Exception as e:
        logger.error("List studies failed: %s", e)
        return {
            "answer": f"Lỗi truy vấn: {str(e)}",
            "studies": [],
        }
