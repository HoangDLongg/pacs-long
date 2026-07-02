import re
import logging
from typing import List, Dict, Optional
from psycopg2.extras import RealDictCursor
from utils.database import get_db, release_db

log = logging.getLogger(__name__)

def run_ai_analysis(study_id: int) -> Optional[Dict]:
    """Get AI analysis results for a specific study from database"""
    try:
        conn = get_db()
        if not conn:
            return None
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT id, patient_id, study_id, findings, predictions, 
                   confidence, model_version, analyzed_at
            FROM ai_analysis 
            WHERE study_id = %s
            ORDER BY analyzed_at DESC LIMIT 1
        """, (study_id,))
        row = cur.fetchone()
        cur.close()
        release_db(conn)
        
        if row:
            return {
                "source": "database",
                "results": [{
                    "id": row['id'],
                    "study_id": row['study_id'],
                    "predictions": row.get('predictions', {}),
                    "findings": row.get('findings', []),
                    "confidence": float(row.get('confidence', 0))
                }]
            }
        return None
    except Exception as e:
        log.error(f"[AI] Error getting analysis: {e}")
        return None

import unicodedata

def remove_diacritics(text: str) -> str:
    """Xóa dấu tiếng Việt."""
    if not text: return ""
    text = unicodedata.normalize('NFD', text)
    text = re.sub(r'[\u0300-\u036f]', '', text)
    text = text.replace('đ', 'd').replace('Đ', 'D')
    return text

def search_patients(query: str) -> List[Dict]:
    """Search patients by name/ID and return their studies."""
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        words = re.findall(r'[A-Za-zÀ-ỹ]{2,}', query)
        skip = {'tìm', 'bệnh', 'nhân', 'báo', 'cáo', 'thông', 'tin', 'của',
                'cho', 'xem', 'kiếm', 'có', 'bị', 'ca', 'chụp', 'và', 'hay', 'hoặc',
                'tiến', 'trình', 'lịch', 'sử', 'nguy', 'cơ', 'tương', 'tự', 'so', 'sánh',
                'giải', 'thích', 'kết', 'luận', 'bất', 'thường', 'chưa', 'đọc'}
        name_parts = [w for w in words if w.lower() not in skip]
        
        if not name_parts:
            return []
            
        log.info(f"SQL: Searching patient '{query}'")
        
        patients = []
        full_name_query = ' '.join(name_parts)
        full_name_unaccented = remove_diacritics(full_name_query)
        
        cur.execute("""
            SELECT DISTINCT p.id, p.patient_id, p.full_name, p.birth_date, p.gender, p.phone
            FROM patients p
            WHERE p.full_name ILIKE %s OR p.full_name ILIKE %s OR p.patient_id ILIKE %s
            LIMIT 5
        """, (f'%{full_name_query}%', f'%{full_name_unaccented}%', f'%{full_name_query}%'))
        patients = [dict(r) for r in cur.fetchall()]
        
        if not patients and len(name_parts) > 1:
            conditions = []
            params = []
            for kw in name_parts[:5]:
                kw_unaccent = remove_diacritics(kw)
                conditions.append("(p.full_name ILIKE %s OR p.full_name ILIKE %s)")
                params.extend([f'%{kw}%', f'%{kw_unaccent}%'])
            where = " AND ".join(conditions)
            cur.execute(f"""
                SELECT DISTINCT p.id, p.patient_id, p.full_name, p.birth_date, p.gender, p.phone
                FROM patients p
                WHERE {where}
                LIMIT 5
            """, params)
            patients = [dict(r) for r in cur.fetchall()]
        
        if not patients:
            conditions = []
            params = []
            for kw in name_parts[:5]:
                kw_unaccent = remove_diacritics(kw)
                conditions.append("(p.full_name ILIKE %s OR p.full_name ILIKE %s OR p.patient_id ILIKE %s)")
                params.extend([f'%{kw}%', f'%{kw_unaccent}%', f'%{kw}%'])
            where = " OR ".join(conditions)
            cur.execute(f"""
                SELECT DISTINCT p.id, p.patient_id, p.full_name, p.birth_date, p.gender, p.phone
                FROM patients p
                WHERE {where}
                LIMIT 5
            """, params)
            patients = [dict(r) for r in cur.fetchall()]
        
        for patient in patients:
            cur.execute("""
                SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                       s.description, s.status,
                       dr.id AS report_id, dr.findings, dr.conclusion, dr.recommendation
                FROM studies s
                LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
                WHERE s.patient_id = %s
                ORDER BY s.study_date DESC
                LIMIT 20
            """, (patient['id'],))
            patient['studies'] = [dict(r) for r in cur.fetchall()]
        
        cur.close()
        release_db(conn)
        log.info(f"SQL: Found {len(patients)} patients")
        return patients
    except Exception as e:
        log.error(f"Patient search error: {e}")
        return []

def get_stats(query: str = '') -> Dict:
    stats = {}
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT COUNT(*) as c FROM patients")
        stats['patients'] = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM studies")
        stats['studies'] = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM diagnostic_reports")
        stats['reports'] = cur.fetchone()['c']
        cur.execute("SELECT modality, COUNT(*) as c FROM studies GROUP BY modality ORDER BY c DESC")
        stats['by_modality'] = {r['modality']: r['c'] for r in cur.fetchall() if r['modality']}
        
        q_lower = query.lower()
        month_match = re.search(r'tháng\s*(\d{1,2})', q_lower)
        year_match = re.search(r'(\d{4})', query)
        
        if month_match:
            month = int(month_match.group(1))
            year = int(year_match.group(1)) if year_match else None
            if year:
                cur.execute("""
                    SELECT COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s AND EXTRACT(YEAR FROM study_date) = %s
                """, (month, year))
            else:
                cur.execute("""
                    SELECT COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s
                """, (month,))
            stats['filtered_count'] = cur.fetchone()['c']
            stats['filter'] = f"tháng {month}" + (f"/{year}" if year else "")
            
            if year:
                cur.execute("""
                    SELECT modality, COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s AND EXTRACT(YEAR FROM study_date) = %s
                    GROUP BY modality ORDER BY c DESC
                """, (month, year))
            else:
                cur.execute("""
                    SELECT modality, COUNT(*) as c FROM studies
                    WHERE EXTRACT(MONTH FROM study_date) = %s
                    GROUP BY modality ORDER BY c DESC
                """, (month,))
            stats['filtered_by_modality'] = {r['modality']: r['c'] for r in cur.fetchall() if r['modality']}
        
        modality_match = re.search(r'\b(CT|MRI|X-?quang|CR|DR|US|siêu\s*âm|nhũ\s*ảnh)', q_lower, re.IGNORECASE)
        if modality_match and not month_match:
            mod = modality_match.group(1).upper()
            if mod in ['SIÊU ÂM', 'SIÊU']: mod = 'US'
            if mod in ['NHŨ ẢNH']: mod = 'MG'
            cur.execute("SELECT COUNT(*) as c FROM studies WHERE UPPER(modality) = %s", (mod,))
            stats['filtered_count'] = cur.fetchone()['c']
            stats['filter'] = mod
        
        cur.execute("""
            SELECT TO_CHAR(study_date, 'YYYY-MM') as month, COUNT(*) as c
            FROM studies WHERE study_date IS NOT NULL
            GROUP BY TO_CHAR(study_date, 'YYYY-MM') ORDER BY month DESC LIMIT 6
        """)
        stats['by_month'] = {r['month']: r['c'] for r in cur.fetchall()}
        cur.close()
        release_db(conn)
    except Exception as e:
        log.error(f"Stats error: {e}")
    return stats

def get_recent_studies(limit: int = 10) -> List[Dict]:
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                   s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   dr.id AS report_id, dr.conclusion
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE s.study_date IS NOT NULL
            ORDER BY s.study_date DESC
            LIMIT %s
        """, (limit,))
        results = [dict(r) for r in cur.fetchall()]
        cur.close()
        release_db(conn)
        log.info(f"SQL: Fetched {len(results)} recent studies")
        return results
    except Exception as e:
        log.error(f"Recent studies error: {e}")
        return []

def get_unread_studies(limit: int = 20) -> tuple[List[Dict], int]:
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get total count first
        cur.execute("""
            SELECT COUNT(*) AS total
            FROM studies s
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE dr.id IS NULL OR s.status != 'REPORTED'
        """)
        total_count = cur.fetchone()['total']
        
        cur.execute("""
            SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                   s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   dr.id AS report_id, dr.conclusion
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE dr.id IS NULL OR s.status != 'REPORTED'
            ORDER BY s.study_date DESC NULLS LAST
            LIMIT %s
        """, (limit,))
        results = [dict(r) for r in cur.fetchall()]
        cur.close()
        release_db(conn)
        log.info(f"SQL: Fetched {len(results)} unread studies (out of {total_count} total)")
        return results, total_count
    except Exception as e:
        log.error(f"Unread studies error: {e}")
        return [], 0

def get_studies_by_month(month: int, year: int = None, modality: str = None) -> List[Dict]:
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        conditions = ["EXTRACT(MONTH FROM s.study_date) = %s"]
        params = [month]
        
        if year:
            conditions.append("EXTRACT(YEAR FROM s.study_date) = %s")
            params.append(year)
        
        if modality:
            conditions.append("UPPER(s.modality) = %s")
            params.append(modality.upper())
        
        where = " AND ".join(conditions)
        
        cur.execute(f"""
            SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                   s.description, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   dr.id AS report_id, dr.conclusion
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE {where} AND s.study_date IS NOT NULL
            ORDER BY s.study_date DESC
            LIMIT 50
        """, params)
        
        results = [dict(r) for r in cur.fetchall()]
        cur.close()
        release_db(conn)
        log.info(f"SQL: Fetched {len(results)} studies for month {month}/{year or '?'} {modality or ''}")
        return results
    except Exception as e:
        log.error(f"Month search error: {e}")
        return []
