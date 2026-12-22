"""
chatbot/harness — Full 7-Pillar Agentic RAG Harness for PACS++ Mini.

Modules:
  - memory.py       : Working Memory & Session State (multi-turn context + anaphora resolution)
  - tools.py        : Sandboxed Read-Only Tool Registry with JSON Schemas
  - mcp_server.py   : Zero-dependency JSON-RPC 2.0 MCP Server (stdio + HTTP /mcp)
  - orchestrator.py : Multi-Stage Planner -> Parallel Tool Fan-Out -> Context Grader/Retry -> Verifier
"""
