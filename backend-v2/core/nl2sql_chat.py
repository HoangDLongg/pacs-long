"""
core/nl2sql_chat.py — NL2SQL engine cho chat statistics queries.

Chuyển câu hỏi thống kê tự nhiên thành SQL và trả kết quả.

Ví dụ:
- "Tháng 5 có bao nhiêu ca bệnh phổi?" → SELECT COUNT(*) ...
- "Thống kê số ca CT trong năm 2024" → SELECT modality, COUNT(*) ...
- "Bệnh nhân Nguyễn Văn A có bao nhiêu ca chụp?" → SELECT COUNT(*) ...

Dependencies:
    - Ollama (qwen2.5-coder:7b) cho SQL generation
    - psycopg2 cho database access
"""

import os
import re
import json
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, date

logger = logging.getLogger(__name__)

# ── Database Schema Description ─────────────────────────────────────────────
DB_SCHEMA = """
Database: PostgreSQL với các bảng sau:

1. patients (bệnh nhân)
   - id: INT (PK)
   - patient_id: VARCHAR(50) - Mã bệnh nhân (duy nhất)
   - full_name: VARCHAR(100) - Họ tên
   - birth_date: DATE - Ngày sinh
   - gender: CHAR(1) - Giới tính (M/F)
   - phone: VARCHAR(20)
   - address: TEXT

2. studies (ca chụp)
   - id: INT (PK)
   - study_uid: VARCHAR(200) - DICOM Study UID
   - patient_id: INT (FK → patients.id)
   - study_date: DATE - Ngày chụp
   - modality: VARCHAR(10) - Loại chụp (CR, CT, MR, US, DX, MG)
   - body_part: VARCHAR(50) - Bộ phận chụp
   - description: TEXT - Mô tả ca chụp
   - status: VARCHAR(20) - Trạng thái (PENDING, REPORTED, VERIFIED)
   - technician_id: INT (FK → users.id)
   - num_instances: INT - Số lượng ảnh

3. diagnostic_reports (báo cáo chẩn đoán)
   - id: INT (PK)
   - study_id: INT (FK → studies.id, UNIQUE)
   - doctor_id: INT (FK → users.id)
   - findings: TEXT - Kết quả tìm thấy
   - conclusion: TEXT - Kết luận
   - recommendation: TEXT - Đề nghị
   - report_date: TIMESTAMP - Ngày báo cáo

4. users (tài khoản)
   - id: INT (PK)
   - username: VARCHAR(50)
   - full_name: VARCHAR(100)
   - role: VARCHAR(20) - admin, doctor, technician, patient

Relationships:
- studies.patient_id → patients.id
- diagnostic_reports.study_id → studies.id
- diagnostic_reports.doctor_id → users.id
- studies.technician_id → users.id
"""

# ── SQL Generation Prompt ───────────────────────────────────────────────────
SQL_PROMPT_TEMPLATE = """Bạn là chuyên gia SQL cho hệ thống PACS y tế.

## Schema Database

{schema}

## Câu hỏi

{question}

## Yêu cầu

1. Tạo SQL query để trả lời câu hỏi
2. CHỈ dùng các bảng và cột trong schema
3. Dùng PostgreSQL syntax
4. Nếu cần JOIN, dùng đúng khóa ngoại
5. Nếu câu hỏi về thời gian, dùng date functions phù hợp
6. Trả về JSON với format:

```json
{{
  "sql": "SELECT ...",
  "explanation": "Giải thích ngắn gọn câu SQL này làm gì",
  "confidence": 0.9
}}
```

## Lưu ý quan trọng

- Nếu câu hỏi mơ hồ hoặc không thể tạo SQL an toàn, trả confidence thấp (< 0.5)
- KHÔNG bao giờ tạo DROP, DELETE, UPDATE, INSERT - chỉ SELECT
- Dùng ILIKE cho tìm kiếm text (hỗ trợ tiếng Việt)
- Mặc định LIMIT 100 nếu không có aggregate

## Ví dụ (FEW-SHOT EXAMPLES)

Câu hỏi: "Tháng 5 có bao nhiêu ca chụp?"
```json
{
  "sql": "SELECT COUNT(*) as total_studies FROM studies WHERE EXTRACT(MONTH FROM study_date) = 5",
  "explanation": "Đếm số lượng ca chụp trong tháng 5",
  "confidence": 0.95
}
```

Câu hỏi: "các ca chụp trong tháng 5"
```json
{
  "sql": "SELECT p.full_name, s.study_date, s.modality, dr.findings FROM studies s JOIN patients p ON s.patient_id = p.id LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id WHERE EXTRACT(MONTH FROM s.study_date) = 5 LIMIT 50",
  "explanation": "Lấy danh sách ca chụp tháng 5 kèm thông tin bệnh nhân và kết quả chẩn đoán",
  "confidence": 0.95
}
```

## Output (CHỈ JSON, không giải thích thêm)
"""

# ── Result Formatting Prompt ────────────────────────────────────────────────
FORMAT_PROMPT_TEMPLATE = """Bạn là trợ lý y tế. Hãy trình bày kết quả truy vấn database một cách dễ hiểu.

## Câu hỏi gốc

{question}

## Kết quả SQL

{sql_result}

## Yêu cầu

- Trình bày kết quả bằng tiếng Việt, dễ hiểu cho bác sĩ
- Nếu là số liệu thống kê, nêu rõ con số
- Nếu là danh sách, liệt kê tối đa 10 mục
- Nếu không có kết quả, nói rõ "Không tìm thấy dữ liệu"

## Trả lời ngắn gọn (2-3 câu):
"""


class NL2SQLEngine:
    """Engine chuyển câu hỏi tự nhiên thành SQL queries."""
    
    def __init__(self):
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
        self.enabled = os.getenv("NL2SQL_ENABLED", "true").lower() == "true"
    
    async def process_question(self, question: str) -> Dict[str, Any]:
        """
        Xử lý câu hỏi thống kê.
        
        Returns:
            Dict với keys:
            - answer: str - Câu trả lời
            - sql: str - SQL đã tạo (nếu có)
            - data: list - Kết quả raw (nếu có)
            - confidence: float - Độ tin cậy
        """
        if not self.enabled:
            return {
                "answer": "Tính năng thống kê hiện đang tắt.",
                "sql": None,
                "data": None,
                "confidence": 0.0,
            }
        
        # Bước 1: Generate SQL
        sql_result = await self._generate_sql(question)
        
        if not sql_result or not sql_result.get("sql"):
            return {
                "answer": "Không thể tạo câu truy vấn cho câu hỏi này.",
                "sql": None,
                "data": None,
                "confidence": 0.0,
            }
        
        sql = sql_result["sql"]
        confidence = sql_result.get("confidence", 0.5)
        
        # Bước 2: Validate SQL (an toàn)
        if not self._validate_sql(sql):
            return {
                "answer": "Câu truy vấn không an toàn để thực thi.",
                "sql": sql,
                "data": None,
                "confidence": 0.0,
            }
        
        # Bước 3: Execute SQL
        try:
            data = await self._execute_sql(sql)
        except Exception as e:
            logger.error("SQL execution failed: %s", e)
            return {
                "answer": f"Lỗi thực thi truy vấn: {str(e)}",
                "sql": sql,
                "data": None,
                "confidence": 0.0,
            }
        
        # Bước 4: Format kết quả
        answer = await self._format_result(question, data, sql)
        
        return {
            "answer": answer,
            "sql": sql,
            "data": data,
            "confidence": confidence,
        }
    
    async def _generate_sql(self, question: str) -> Optional[Dict[str, Any]]:
        """Generate SQL từ câu hỏi bằng LLM."""
        try:
            import httpx
            
            prompt = SQL_PROMPT_TEMPLATE.format(
                schema=DB_SCHEMA,
                question=question,
            )
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.1,
                            "num_predict": 500,
                        },
                    },
                )
                response.raise_for_status()
                result = response.json()
            
            # Parse JSON từ response
            text = result.get("response", "")
            return self._parse_json_response(text)
            
        except Exception as e:
            logger.error("SQL generation failed: %s", e)
            return None
    
    def _parse_json_response(self, text: str) -> Optional[Dict[str, Any]]:
        """Parse JSON từ LLM response."""
        # Tìm JSON block
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # Thử parse trực tiếp
        try:
            # Tìm { ... } trong text
            brace_match = re.search(r'\{[^{}]*"sql"[^{}]*\}', text, re.DOTALL)
            if brace_match:
                return json.loads(brace_match.group())
        except json.JSONDecodeError:
            pass
        
        logger.warning("Failed to parse JSON from LLM response: %s", text[:200])
        return None
    
    def _validate_sql(self, sql: str) -> bool:
        """Validate SQL chỉ chứa SELECT (an toàn)."""
        sql_upper = sql.strip().upper()
        
        # Chỉ cho phép SELECT
        if not sql_upper.startswith("SELECT"):
            logger.warning("Non-SELECT SQL rejected: %s", sql[:100])
            return False
        
        # Chặn các keywords nguy hiểm
        dangerous_keywords = [
            "DROP", "DELETE", "UPDATE", "INSERT", "ALTER", 
            "TRUNCATE", "EXEC", "EXECUTE", "GRANT", "REVOKE"
        ]
        
        for keyword in dangerous_keywords:
            if re.search(rf'\b{keyword}\b', sql_upper):
                logger.warning("Dangerous keyword '%s' found in SQL", keyword)
                return False
        
        return True
    
    async def _execute_sql(self, sql: str) -> List[Dict[str, Any]]:
        """Execute SQL query và trả kết quả."""
        import psycopg2
        import psycopg2.extras
        
        conn = None
        try:
            # Get connection từ pool
            from database.connection import get_connection, release_connection
            conn = get_connection()
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            
            cursor.execute(sql)
            rows = cursor.fetchall()
            
            # Convert sang list of dicts
            result = []
            for row in rows:
                row_dict = dict(row)
                # Convert non-serializable types
                for key, value in row_dict.items():
                    if isinstance(value, (datetime, date)):
                        row_dict[key] = value.isoformat()
                    elif isinstance(value, (int, float, str, bool, list)):
                        pass  # OK
                    else:
                        row_dict[key] = str(value)
                result.append(row_dict)
            
            return result
            
        finally:
            if conn:
                release_connection(conn)
    
    async def _format_result(self, question: str, data: List[Dict], sql: str) -> str:
        """Format kết quả SQL thành câu trả lời tự nhiên."""
        if not data:
            return "Không tìm thấy dữ liệu phù hợp."
        
        # Nếu chỉ có 1 giá trị (COUNT, SUM, etc.)
        if len(data) == 1 and len(data[0]) == 1:
            value = list(data[0].values())[0]
            return f"Kết quả: **{value}**"
        
        # Nếu có nhiều rows
        try:
            import httpx
            
            # Giới hạn data cho prompt
            data_sample = data[:20]
            data_str = json.dumps(data_sample, ensure_ascii=False, indent=2)
            
            prompt = FORMAT_PROMPT_TEMPLATE.format(
                question=question,
                sql_result=data_str,
            )
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.3,
                            "num_predict": 300,
                        },
                    },
                )
                response.raise_for_status()
                result = response.json()
            
            return result.get("response", "").strip()
            
        except Exception as e:
            logger.error("Result formatting failed: %s", e)
            # Fallback: format đơn giản
            return self._simple_format(data)
    
    def _simple_format(self, data: List[Dict]) -> str:
        """Format đơn giản khi LLM không khả dụng."""
        if not data:
            return "Không có dữ liệu."
        
        lines = [f"Tìm thấy {len(data)} kết quả:"]
        for i, row in enumerate(data[:10], 1):
            parts = [f"{k}: {v}" for k, v in row.items()]
            lines.append(f"{i}. {', '.join(parts)}")
        
        if len(data) > 10:
            lines.append(f"... và {len(data) - 10} kết quả khác")
        
        return "\n".join(lines)


# Singleton instance
_nl2sql_engine: Optional[NL2SQLEngine] = None


def get_nl2sql_engine() -> NL2SQLEngine:
    """Get singleton NL2SQL engine instance."""
    global _nl2sql_engine
    if _nl2sql_engine is None:
        _nl2sql_engine = NL2SQLEngine()
    return _nl2sql_engine
