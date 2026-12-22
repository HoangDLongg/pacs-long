"""
chatbot/harness/mcp_server.py — Zero-Dependency MCP Server (JSON-RPC 2.0) for PACS++ Mini.

Supports Model Context Protocol (`protocolVersion: "2024-11-05"`) methods:
  - `initialize`
  - `notifications/initialized`
  - `tools/list`
  - `tools/call`
  - `resources/list`
  - `resources/read`

Can be used in 2 modes:
  1. Embedded HTTP endpoint inside `chatbot/main.py` (`POST /mcp`)
  2. Standalone stdio MCP server for Claude Desktop / Cursor / Antigravity:
       python chatbot/harness/mcp_server.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

_CHATBOT_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _CHATBOT_ROOT.parent
for p in (str(_CHATBOT_ROOT), str(_REPO_ROOT), str(_REPO_ROOT / "backend-v2")):
    if p not in sys.path:
        sys.path.insert(0, p)

from harness.tools import get_tool_registry

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "pacs-mini-harness", "version": "2.0.0"}

RESOURCES = [
    {
        "uri": "pacs://policy/harness",
        "name": "PACS++ Medical AI Harness Policy",
        "description": "Quy tắc an toàn y khoa, guardrail, kiến trúc 7 trụ cột và quy trình eval gate.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "pacs://health/circuit-breaker",
        "name": "LLM Circuit Breaker Live Status",
        "description": "Trạng thái thời gian thực của Circuit Breaker các model LLM fallback.",
        "mimeType": "application/json",
    },
]


def handle_mcp_request(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Handle one JSON-RPC 2.0 MCP request dict and return response dict (or None for notifications)."""
    if not isinstance(payload, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request"},
        }

    req_id = payload.get("id")
    method = payload.get("method", "")
    params = payload.get("params") or {}

    if method == "notifications/initialized":
        return None

    def _ok(result: Any) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def _err(code: int, msg: str) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": msg}}

    if method == "initialize":
        return _ok({
            "protocolVersion": PROTOCOL_VERSION,
            "serverInfo": SERVER_INFO,
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"subscribe": False, "listChanged": False},
            },
        })

    if method == "ping":
        return _ok({})

    if method == "tools/list":
        reg = get_tool_registry()
        return _ok({"tools": reg.list_mcp_tools()})

    if method == "tools/call":
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        reg = get_tool_registry()
        if reg.get(name) is None:
            return _err(-32602, f"Unknown tool: {name}")
        res = reg.execute(name, arguments)
        text = res.context_block if res.ok else f"Tool error: {res.error}"
        if not text:
            text = "Không có dữ liệu phù hợp."
        return _ok({
            "content": [{"type": "text", "text": text}],
            "isError": not res.ok,
            "_meta": {
                "tool": res.tool,
                "duration_ms": res.duration_ms,
                "hit_count": res.hit_count,
                "strong_hit": res.strong_hit,
            },
        })

    if method == "resources/list":
        return _ok({"resources": RESOURCES})

    if method == "resources/read":
        uri = params.get("uri", "")
        if uri == "pacs://policy/harness":
            policy_path = _REPO_ROOT / "AGENTS.md"
            text = (
                policy_path.read_text(encoding="utf-8")
                if policy_path.exists()
                else "PACS++ Medical AI Harness Policy: Read-only clinical retrieval only."
            )
            return _ok({"contents": [{"uri": uri, "mimeType": "text/markdown", "text": text}]})
        if uri == "pacs://health/circuit-breaker":
            try:
                from hybrid.llm_stream import get_circuit_status
                snap = get_circuit_status()
            except Exception:
                snap = {}
            return _ok({
                "contents": [{
                    "uri": uri,
                    "mimeType": "application/json",
                    "text": json.dumps(snap, ensure_ascii=False, indent=2),
                }]
            })
        return _err(-32002, f"Resource not found: {uri}")

    return _err(-32601, f"Method not found: {method}")


def run_stdio_server() -> None:
    """Run MCP server over stdin/stdout (newline-delimited JSON-RPC 2.0)."""
    from dotenv import load_dotenv
    load_dotenv(_CHATBOT_ROOT / ".env")
    from utils.database import init_db
    init_db()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
        else:
            resp = handle_mcp_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    run_stdio_server()
