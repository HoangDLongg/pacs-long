"""
core/nl2sql_engine.py — NL2SQL Engine cho PACS++ [DEPRECATED]

DEPRECATED since v2 (security): LLM sinh SQL trên DB y tế = rủi ro.
Thay bằng UI filter + dashboard (Task 1.C).
Sẽ xóa sau 2026-08.

Gate: config.NL2SQL_ENABLED (default false).
"""

import warnings
warnings.warn(
    "nl2sql_engine is deprecated (security). Use UI filters instead. "
    "Will be removed after 2026-08.",
    DeprecationWarning,
    stacklevel=2,
)

import re
import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime, date

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)

# Schema cache — đọc từ DB thật, cache lại
_schema_cache = {"schema": None, "samples": None, "timestamp": None}


def _read_db_schema() -> str:
    """Đọc schema thật từ database (tables, columns, types, foreign keys).
    Cache 5 phút để không query liên tục."""
    import time
    now = time.time()

    # Cache 5 phút
    if _schema_cache["schema"] and _schema_cache["timestamp"] and (now - _schema_cache["timestamp"]) < 300:
        return _schema_cache["schema"], _schema_cache["samples"]

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # 1. Đọc tất cả tables + columns từ information_schema
        # CHỈ cho LLM thấy các bảng AN TOÀN — KHÔNG bao gồm users, refresh_tokens
        cursor.execute("""
            SELECT table_name, column_name, data_type, is_nullable,
                   column_default
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name IN ('patients', 'studies', 'diagnostic_reports')
              AND column_name NOT IN ('embedding', 'password_hash', 'token_hash')
            ORDER BY table_name, ordinal_position
        """)
        columns = cursor.fetchall()

        # 2. Đọc foreign keys
        cursor.execute("""
            SELECT tc.table_name, kcu.column_name,
                   ccu.table_name AS foreign_table, ccu.column_name AS foreign_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage ccu
              ON tc.constraint_name = ccu.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.table_schema = 'public'
        """)
        fks = cursor.fetchall()

        # 3. Build schema text
        schema_lines = ["DATABASE SCHEMA (PostgreSQL):"]
        current_table = None
        for col in columns:
            if col["table_name"] != current_table:
                current_table = col["table_name"]
                schema_lines.append(f"\nTABLE {current_table}:")
            nullable = "NULL" if col["is_nullable"] == "YES" else "NOT NULL"
            default = f" DEFAULT {col['column_default']}" if col["column_default"] else ""
            schema_lines.append(f"  - {col['column_name']} {col['data_type']} {nullable}{default}")

        if fks:
            schema_lines.append("\nFOREIGN KEYS:")
            for fk in fks:
                schema_lines.append(f"  - {fk['table_name']}.{fk['column_name']} → {fk['foreign_table']}.{fk['foreign_column']}")

        schema_text = "\n".join(schema_lines)

        # 4. Đọc sample data (giúp LLM hiểu values thực tế)
        samples = {}
        try:
            cursor.execute("SELECT DISTINCT modality FROM studies WHERE modality IS NOT NULL LIMIT 10")
            samples["modalities"] = [r["modality"] for r in cursor.fetchall()]

            cursor.execute("SELECT DISTINCT status FROM studies WHERE status IS NOT NULL LIMIT 10")
            samples["statuses"] = [r["status"] for r in cursor.fetchall()]


            cursor.execute("SELECT COUNT(*) as total FROM patients")
            samples["total_patients"] = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) as total FROM studies")
            samples["total_studies"] = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) as total FROM diagnostic_reports")
            samples["total_reports"] = cursor.fetchone()["total"]
        except Exception:
            pass

        sample_text = f"""
SAMPLE DATA (giá trị thực tế trong DB):
  - Modality values: {', '.join(samples.get('modalities', []))}
  - Status values: {', '.join(samples.get('statuses', []))}
  - User roles: {', '.join(samples.get('roles', []))}
  - Total patients: {samples.get('total_patients', '?')}
  - Total studies: {samples.get('total_studies', '?')}
  - Total reports: {samples.get('total_reports', '?')}"""

        # Cache
        _schema_cache["schema"] = schema_text
        _schema_cache["samples"] = sample_text
        _schema_cache["timestamp"] = now

        logger.info(f"[NL2SQL] DB schema loaded: {len(columns)} columns, {len(fks)} FKs")
        return schema_text, sample_text

    except Exception as e:
        logger.error(f"[NL2SQL] Failed to read DB schema: {e}")
        # Fallback tĩnh
        fallback = """DATABASE SCHEMA:
TABLE patients: id, patient_id VARCHAR, full_name VARCHAR, birth_date DATE, gender CHAR(1)
TABLE studies: id, patient_id INT FK→patients.id, modality VARCHAR, study_date DATE, description TEXT, status VARCHAR, orthanc_id VARCHAR
TABLE diagnostic_reports: id, study_id INT FK→studies.id, doctor_id INT FK→users.id, findings TEXT, conclusion TEXT, recommendation TEXT, report_date TIMESTAMP
TABLE users: id, username VARCHAR, full_name VARCHAR, role VARCHAR"""
        return fallback, ""
    finally:
        cursor.close()
        release_connection(conn)


# ============================================================
# 3. LLM-based NL2SQL — Ollama / Gemini (đọc schema DB thật)
# ============================================================

# Bảng + cột nhạy cảm — KHÔNG cho phép truy cập qua NL2SQL
_BLOCKED_TABLES = {'users', 'refresh_tokens', 'pg_catalog', 'information_schema'}
_BLOCKED_COLUMNS = {'password_hash', 'token_hash', 'embedding', 'is_active'}


def llm_nl2sql(question: str) -> Optional[Dict]:
    """Dùng LLM để sinh SQL từ câu hỏi tự nhiên.
    LLM chỉ thấy schema an toàn (patients, studies, diagnostic_reports).
    SQL được validate: chặn truy cập bảng users, refresh_tokens, cột password."""

    # Đọc schema an toàn từ database (đã filter bảng nhạy cảm)
    schema_text, sample_text = _read_db_schema()

    prompt = f"""Bạn là chuyên gia SQL cho hệ thống PACS y tế.
Chuyển đổi câu hỏi thành SQL PostgreSQL.

{schema_text}
{sample_text}

JOINS:
  studies JOIN patients ON studies.patient_id = patients.id
  diagnostic_reports JOIN studies ON diagnostic_reports.study_id = studies.id

QUY TẮC:
1. Chỉ SELECT — KHÔNG INSERT/UPDATE/DELETE/DROP
2. LIMIT 20 nếu trả về danh sách
3. Dùng ILIKE cho tìm kiếm text tiếng Việt
4. CHỈ truy vấn 3 bảng: patients, studies, diagnostic_reports
5. KHÔNG truy cập bảng users hay refresh_tokens
6. Trả về CHỈ SQL thuần — không giải thích

VÍ DỤ:
Q: bao nhiêu ca CT hôm nay?
SQL: SELECT COUNT(*) as total FROM studies WHERE modality='CT' AND study_date=CURRENT_DATE

Q: danh sách ca chưa đọc
SQL: SELECT p.full_name, p.patient_id, s.modality, s.study_date, s.body_part FROM studies s JOIN patients p ON s.patient_id=p.id WHERE s.status='PENDING' ORDER BY s.study_date DESC LIMIT 20

Q: tìm ca chụp ngực
SQL: SELECT p.full_name, s.modality, s.study_date, s.body_part, s.status FROM studies s JOIN patients p ON s.patient_id=p.id WHERE s.body_part ILIKE '%CHEST%' OR s.description ILIKE '%ngực%' LIMIT 20

Câu hỏi: {question}

SQL:"""

    # Try Ollama first (local)
    try:
        import requests
        import config as _cfg
        resp = requests.post(
            f"{_cfg.OLLAMA_URL}/api/generate",
            json={"model": _cfg.OLLAMA_SUMMARIZE_MODEL, "prompt": prompt, "stream": False},
            timeout=_cfg.OLLAMA_TIMEOUT
        )
        if resp.status_code == 200:
            raw_response = resp.json().get("response", "").strip()
            logger.debug(f"[NL2SQL] Ollama raw: {raw_response[:200]}")
            sql = _extract_sql(raw_response)
            if sql and _validate_sql(sql):
                logger.info(f"[NL2SQL] Ollama generated SQL: {sql[:100]}")
                return {'sql': sql, 'source': 'ollama'}
            else:
                logger.warning(f"[NL2SQL] Ollama SQL rejected by validator: {sql[:100]}")
    except Exception as e:
        logger.warning(f"[NL2SQL] Ollama failed: {e}")

    # Fallback: Gemini (cloud)
    try:
        import google.generativeai as genai
        import os
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.0-flash")
            resp = model.generate_content(prompt)
            raw_response = resp.text
            logger.debug(f"[NL2SQL] Gemini raw: {raw_response[:200]}")
            sql = _extract_sql(raw_response)
            if sql and _validate_sql(sql):
                logger.info(f"[NL2SQL] Gemini generated SQL: {sql[:100]}")
                return {'sql': sql, 'source': 'gemini'}
            else:
                logger.warning(f"[NL2SQL] Gemini SQL rejected by validator: {sql[:100]}")
    except Exception as e:
        logger.warning(f"[NL2SQL] Gemini failed: {e}")

    return None


def _extract_sql(text: str) -> str:
    """Trích xuất SQL từ output LLM (có thể có markdown ```sql ... ```)"""
    # Remove markdown code blocks
    match = re.search(r'```(?:sql)?\s*\n?(.*?)```', text, re.DOTALL)
    if match:
        return match.group(1).strip()
    # Remove leading/trailing whitespace and semicolons
    text = text.strip().rstrip(';')
    # Take first statement only
    if ';' in text:
        text = text.split(';')[0]
    return text.strip()


def _validate_sql(sql: str) -> bool:
    """Validate SQL nghiêm ngặt:
    - Chỉ cho phép SELECT
    - Chặn DML/DDL
    - Chặn truy cập bảng nhạy cảm (users, refresh_tokens)
    - Chặn truy cập cột nhạy cảm (password_hash, token_hash, embedding)
    """
    sql_upper = sql.upper().strip()

    # 1. Chỉ cho SELECT
    if not sql_upper.startswith('SELECT'):
        logger.warning(f"[NL2SQL] SQL rejected: not SELECT")
        return False

    # 2. Block DML/DDL
    dangerous = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'TRUNCATE', 'CREATE', 'EXEC', 'GRANT', 'REVOKE']
    for kw in dangerous:
        # Kiểm tra keyword riêng biệt (không match substring)
        if re.search(rf'\b{kw}\b', sql_upper):
            logger.warning(f"[NL2SQL] SQL rejected: contains {kw}")
            return False

    # 3. Block bảng nhạy cảm
    sql_lower = sql.lower()
    for table in _BLOCKED_TABLES:
        if re.search(rf'\b{table}\b', sql_lower):
            logger.warning(f"[NL2SQL] SQL rejected: accesses blocked table '{table}'")
            return False

    # 4. Block cột nhạy cảm
    for col in _BLOCKED_COLUMNS:
        if re.search(rf'\b{col}\b', sql_lower):
            logger.warning(f"[NL2SQL] SQL rejected: accesses blocked column '{col}'")
            return False

    # 5. Block subquery vào information_schema (chống schema leak)
    if 'information_schema' in sql_lower or 'pg_' in sql_lower:
        logger.warning(f"[NL2SQL] SQL rejected: accesses system catalog")
        return False

    return True


# ============================================================
# 4. Execute SQL + Format Answer
# ============================================================

def execute_sql(sql: str, params: tuple = None) -> Dict:
    """Execute validated SQL trong sandbox an toàn:
    - Statement timeout 5 giây (chống DoS)
    - Read-only transaction (chống ghi dữ liệu)
    - Giới hạn 100 rows
    """
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Sandbox: timeout 5s + read-only
        cursor.execute("SET statement_timeout = '5s'")
        cursor.execute("SET TRANSACTION READ ONLY")

        if params:
            cursor.execute(sql, params)
        else:
            cursor.execute(sql)
        rows = cursor.fetchall()

        # Giới hạn 100 rows để tránh trả về quá nhiều data
        rows = rows[:100]

        # Convert to serializable format
        results = []
        for row in rows:
            d = {}
            for k, v in dict(row).items():
                # Loại bỏ cột nhạy cảm khỏi kết quả (defense in depth)
                if k in ('password_hash', 'token_hash', 'embedding', 'is_active'):
                    continue
                if isinstance(v, (date, datetime)):
                    d[k] = v.isoformat()
                else:
                    d[k] = v
            results.append(d)

        return {'data': results, 'count': len(results)}
    except Exception as e:
        logger.error(f"[NL2SQL] SQL execution error: {e}")
        return {'error': 'Truy vấn không hợp lệ hoặc quá thời gian.', 'data': [], 'count': 0}
    finally:
        # Reset timeout
        try:
            cursor.execute("RESET statement_timeout")
        except Exception:
            pass
        cursor.close()
        release_connection(conn)


def generate_answer(question: str, intent: str, sql_result: Dict = None, rag_results: list = None) -> str:
    """Tạo câu trả lời text từ kết quả"""
    if intent == "STRUCTURED" and sql_result:
        if sql_result.get('error'):
            return f"Không thể truy vấn: {sql_result['error']}"

        data = sql_result.get('data', [])
        if not data:
            return "Không tìm thấy dữ liệu phù hợp."

        # Single count result
        if len(data) == 1 and 'total' in data[0]:
            return f"Kết quả: **{data[0]['total']}** ca."

        # List result
        return f"Tìm thấy **{len(data)}** kết quả."

    elif intent == "SEMANTIC" and rag_results:
        if not rag_results:
            return "Không tìm thấy báo cáo liên quan."
        return f"Tìm thấy **{len(rag_results)}** báo cáo liên quan."

    return "Không hiểu câu hỏi. Vui lòng thử lại."


# ============================================================
# 5. Main ask() function
# ============================================================

def ask(question: str) -> Dict[str, Any]:
    """
    Main entry point cho UC15.
    Input: câu hỏi tự nhiên
    Output: { intent, sql, source, data, answer, rag_results }
    """
    if not question or not question.strip():
        return {'intent': None, 'answer': 'Vui lòng nhập câu hỏi.'}

    question = question.strip()
    logger.info(f"[NL2SQL] Question: {question}")

    # Step 1: Classify bằng query_router (pattern 6805)
    from core.query_router import classify
    intent, confidence, debug_info = classify(question)
    logger.info(f"[NL2SQL] Intent: {intent} (conf={confidence:.2f})")

    result = {
        'intent': intent,
        'confidence': round(confidence, 4),
        'question': question,
        'sql': None,
        'source': None,
        'data': [],
        'answer': '',
        'rag_results': [],
        'router_debug': debug_info,
    }

    if intent == "PATIENT_LOOKUP":
        # Tìm kiếm theo tên bệnh nhân (chỉ match full_name + patient_id)
        from core.rag_engine import patient_search
        # Trích xuất tên (bỏ prefix "tìm", "bệnh nhân"...)
        name_query = re.sub(
            r'^(?:tìm|tim|benh nhan|bệnh nhân|tên|ten|hồ sơ|ho so)\s+',
            '', question.strip(), flags=re.IGNORECASE
        ).strip()
        patient_results = patient_search(name_query, limit=20)
        result['rag_results'] = patient_results
        result['source'] = 'patient_lookup'
        if patient_results:
            result['answer'] = f"Tìm thấy **{len(patient_results)}** kết quả cho bệnh nhân \"{name_query}\"."
        else:
            result['answer'] = f"Không tìm thấy bệnh nhân có tên \"{name_query}\"."

    elif intent == "STRUCTURED":
        # LLM đọc schema DB thật → sinh SQL
        nl2sql_result = llm_nl2sql(question)

        if nl2sql_result:
            result['sql'] = nl2sql_result['sql']
            result['source'] = nl2sql_result.get('source', 'unknown')

            # Execute SQL
            sql_result = execute_sql(nl2sql_result['sql'], nl2sql_result.get('params'))
            result['data'] = sql_result.get('data', [])
            result['answer'] = generate_answer(question, intent, sql_result=sql_result)
        else:
            result['answer'] = 'Không thể tạo truy vấn từ câu hỏi này. Hãy thử hỏi cách khác.'

    elif intent == "SEMANTIC":
        # RAG search
        from core.rag_engine import hybrid_search
        rag_results = hybrid_search(question, top_k=5)
        result['rag_results'] = rag_results
        result['answer'] = generate_answer(question, intent, rag_results=rag_results)

    elif intent == "HYBRID":
        # Cả SQL + RAG
        nl2sql_result = llm_nl2sql(question)

        sql_result = None
        if nl2sql_result:
            result['sql'] = nl2sql_result['sql']
            result['source'] = nl2sql_result.get('source', 'unknown')
            sql_result = execute_sql(nl2sql_result['sql'], nl2sql_result.get('params'))
            result['data'] = sql_result.get('data', [])

        from core.rag_engine import hybrid_search
        rag_results = hybrid_search(question, top_k=5)
        result['rag_results'] = rag_results
        result['answer'] = generate_answer(question, intent, sql_result=sql_result, rag_results=rag_results)

    return result

