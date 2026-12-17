"""Handler cho intent STATISTICAL — câu hỏi thống kê qua NL2SQL."""

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


async def handle_statistical(message: str, user_id: int, **kwargs) -> Dict[str, Any]:
    """Xử lý câu hỏi thống kê bằng NL2SQL engine.

    Chuyển câu hỏi tiếng Việt thành SQL, chạy query, trả kết quả.
    """
    from core.nl2sql_chat import get_nl2sql_engine

    engine = get_nl2sql_engine()
    result = await engine.process_question(message)

    return {
        "answer": result["answer"],
        "sql": result.get("sql"),
        "data": result.get("data"),
        "studies": [],
    }
