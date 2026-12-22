"""
chatbot/harness/tools.py — Sandboxed Read-Only Clinical Tool Registry (Harness Pillar 3 & 4).

Wraps every PACS data/AI capability as a formal tool with:
  - Name, description, and JSON Schema (`input_schema`) for Agent / MCP discovery
  - Strict read-only sandbox guarantees (no raw SQL generation, bounded limits, safe errors)
  - Standardized `ToolResult` with per-tool latency (`duration_ms`) and hit strength
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger(__name__)


@dataclass
class ToolResult:
    """Standardized output returned by every clinical harness tool."""

    tool: str
    ok: bool = True
    duration_ms: int = 0
    context_block: str = ""
    studies: List[Dict[str, Any]] = field(default_factory=list)
    patients: List[Dict[str, Any]] = field(default_factory=list)
    hit_count: int = 0
    strong_hit: bool = False
    error: Optional[str] = None
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolSpec:
    """Declarative specification for a read-only clinical tool (MCP-compatible)."""

    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: Callable[[Dict[str, Any]], ToolResult]
    read_only: bool = True
    category: str = "retrieval"

    def to_mcp_schema(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }


class ToolRegistry:
    """Registry & sandboxed executor for PACS++ read-only clinical tools."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self._tools[spec.name] = spec

    def get(self, name: str) -> Optional[ToolSpec]:
        return self._tools.get(name)

    def list_specs(self) -> List[ToolSpec]:
        return list(self._tools.values())

    def list_mcp_tools(self) -> List[Dict[str, Any]]:
        return [spec.to_mcp_schema() for spec in self._tools.values()]

    def execute(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> ToolResult:
        spec = self._tools.get(name)
        if spec is None:
            return ToolResult(tool=name, ok=False, error=f"Unknown tool: {name}")

        args = arguments if isinstance(arguments, dict) else {}
        t0 = time.perf_counter()
        try:
            res = spec.handler(args)
            res.tool = name
            res.duration_ms = max(0, int(round((time.perf_counter() - t0) * 1000)))
            return res
        except Exception as e:
            ms = max(0, int(round((time.perf_counter() - t0) * 1000)))
            log.error(f"[Tool:{name}] Execution failed ({ms}ms): {e}")
            return ToolResult(tool=name, ok=False, duration_ms=ms, error=str(e)[:250])


# ── Tool Implementations (all strictly read-only) ────────────────────


def _tool_lookup_patient(args: Dict[str, Any]) -> ToolResult:
    from hybrid.sql_stats import search_patients
    from hybrid.context_cases import append_ai_analysis_context

    query = str(args.get("query") or args.get("patient") or "").strip()
    if not query:
        return ToolResult(tool="lookup_patient", ok=False, error="Missing query")

    patients = search_patients(query)
    if not patients:
        return ToolResult(tool="lookup_patient", ok=True, hit_count=0, strong_hit=False)

    parts: List[str] = []
    studies_out: List[Dict[str, Any]] = []
    for p in patients[:3]:
        parts.append(
            f"BỆNH NHÂN: {p['full_name']} (Mã: {p['patient_id']}, "
            f"Ngày sinh: {p.get('birth_date', 'N/A')}, Giới: {p.get('gender', 'N/A')})"
        )
        for st in (p.get("studies") or [])[:6]:
            sid = st.get("study_id") or st.get("id")
            parts.append(
                f"  - [{st.get('study_date', '')}] {st.get('modality', '')} "
                f"{st.get('body_part', '')} | Kết luận: {(st.get('conclusion') or 'Chưa có')[:240]}"
            )
            if st.get("findings"):
                parts.append(f"    Mô tả: {st['findings'][:240]}")
            if sid:
                append_ai_analysis_context(parts, sid)
            studies_out.append({
                "study_id": sid,
                "report_id": st.get("report_id"),
                "patient_name": p["full_name"],
                "patient_code": p["patient_id"],
                "study_date": str(st.get("study_date", "")),
                "modality": st.get("modality", ""),
                "body_part": st.get("body_part", ""),
                "status": st.get("status", "REPORTED"),
                "conclusion": (st.get("conclusion") or "")[:200],
            })

    return ToolResult(
        tool="lookup_patient",
        ok=True,
        context_block="\n".join(parts),
        studies=studies_out,
        patients=patients[:3],
        hit_count=len(patients),
        strong_hit=True,
        meta={"study_count": len(studies_out)},
    )


def _tool_query_medical_graph(args: Dict[str, Any]) -> ToolResult:
    from utils.models import get_knowledge_graph
    from graph.entities import QueryEntities
    from graph.queries import local_query

    G = get_knowledge_graph()
    if not G:
        return ToolResult(tool="query_medical_graph", ok=False, error="Knowledge Graph unavailable")

    question = str(args.get("query") or "")
    diseases = list(args.get("diseases") or [])
    body_parts = list(args.get("body_parts") or [])
    modalities = list(args.get("modalities") or [])
    patient_names = list(args.get("patient_names") or [])

    entities = QueryEntities(
        diseases=diseases,
        body_parts=body_parts,
        modalities=modalities,
        patient_names=patient_names,
    )
    res = local_query(G, entities, question, search_fn=None)
    ctx = (res.get("context") or "").strip()
    studies = res.get("studies") or []
    empty_msg = "Không tìm thấy thông tin phù hợp trong hệ thống."
    has_hits = bool(ctx and ctx != empty_msg)
    return ToolResult(
        tool="query_medical_graph",
        ok=True,
        context_block=ctx if has_hits else "",
        studies=studies,
        hit_count=len(studies) if studies else (1 if has_hits else 0),
        strong_hit=has_hits,
        meta={"diseases": diseases, "body_parts": body_parts},
    )


def _tool_get_pacs_stats(args: Dict[str, Any]) -> ToolResult:
    from hybrid.sql_stats import get_stats, get_studies_by_month

    month = args.get("month")
    year = args.get("year")
    modality = args.get("modality")

    if month:
        rows = get_studies_by_month(int(month), int(year) if year else None, modality)
        parts = [f"CA CHỤP THÁNG {month}" + (f"/{year}" if year else "") + f" ({len(rows)} ca):"]
        studies = []
        for r in rows[:15]:
            parts.append(
                f"- [{r.get('study_date', '')}] {r.get('patient_name', '')} ({r.get('patient_code', '')}) "
                f"- {r.get('modality', '')} - {(r.get('conclusion') or '')[:140]}"
            )
            studies.append({
                "study_id": r.get("study_id"),
                "report_id": r.get("report_id"),
                "patient_name": r.get("patient_name", ""),
                "patient_code": r.get("patient_code", ""),
                "study_date": str(r.get("study_date", "")),
                "modality": r.get("modality", ""),
                "body_part": r.get("body_part", ""),
                "status": r.get("status", "REPORTED"),
                "conclusion": (r.get("conclusion") or "")[:200],
            })
        return ToolResult(
            tool="get_pacs_stats",
            ok=True,
            context_block="\n".join(parts),
            studies=studies,
            hit_count=len(rows),
            strong_hit=True,
        )

    stats = get_stats()
    if not stats:
        return ToolResult(tool="get_pacs_stats", ok=False, error="Could not query stats")

    lines = [
        "THỐNG KÊ HỆ THỐNG PACS:",
        f"- Tổng bệnh nhân: {stats.get('patients', 0)}",
        f"- Tổng ca chụp: {stats.get('studies', 0)}",
        f"- Tổng báo cáo chẩn đoán: {stats.get('reports', 0)}",
    ]
    by_mod = stats.get("by_modality") or {}
    if isinstance(by_mod, dict) and by_mod:
        lines.append("- Phân bố theo modality: " + ", ".join(f"{k}: {v}" for k, v in by_mod.items()))
    elif isinstance(by_mod, list) and by_mod:
        lines.append("- Phân bố theo modality: " + ", ".join(f"{m['modality']}: {m['count']}" for m in by_mod))
    by_status = stats.get("by_status") or {}
    if isinstance(by_status, dict) and by_status:
        lines.append("- Phân bố theo trạng thái: " + ", ".join(f"{k}: {v}" for k, v in by_status.items()))
    elif isinstance(by_status, list) and by_status:
        lines.append("- Phân bố theo trạng thái: " + ", ".join(f"{s['status']}: {s['count']}" for s in by_status))

    return ToolResult(
        tool="get_pacs_stats",
        ok=True,
        context_block="\n".join(lines),
        hit_count=int(stats.get("studies", 0)),
        strong_hit=True,
    )


def _tool_get_studies_list(args: Dict[str, Any]) -> ToolResult:
    from hybrid.sql_stats import get_recent_studies, get_unread_studies

    mode = str(args.get("mode") or "recent").lower()
    limit = max(1, min(int(args.get("limit") or 10), 25))

    rows = get_unread_studies(limit=limit) if mode == "unread" else get_recent_studies(limit=limit)
    header = f"CA CHƯA ĐỌC ({len(rows)} ca):" if mode == "unread" else f"CA CHỤP GẦN ĐÂY ({len(rows)} ca):"
    parts = [header]
    studies = []
    for r in rows[:limit]:
        parts.append(
            f"- [{r.get('study_date', '')}] {r.get('patient_name', '')} ({r.get('patient_code', '')}) "
            f"- {r.get('modality', '')} - {r.get('body_part', '')} - {r.get('status', 'N/A')} "
            f"| {(r.get('conclusion') or '')[:140]}"
        )
        studies.append({
            "study_id": r.get("study_id"),
            "report_id": r.get("report_id"),
            "patient_name": r.get("patient_name", ""),
            "patient_code": r.get("patient_code", ""),
            "study_date": str(r.get("study_date", "")),
            "modality": r.get("modality", ""),
            "body_part": r.get("body_part", ""),
            "status": r.get("status", "REPORTED"),
            "conclusion": (r.get("conclusion") or "")[:200],
        })
    return ToolResult(
        tool="get_studies_list",
        ok=True,
        context_block="\n".join(parts) if rows else "Không có ca chụp phù hợp.",
        studies=studies,
        hit_count=len(rows),
        strong_hit=bool(rows),
        meta={"mode": mode},
    )


def _tool_search_reports_hybrid(args: Dict[str, Any]) -> ToolResult:
    from hybrid.retriever import hybrid_search

    query = str(args.get("query") or "").strip()
    top_k = max(1, min(int(args.get("top_k") or 10), 20))
    if not query:
        return ToolResult(tool="search_reports_hybrid", ok=False, error="Missing query")

    results = hybrid_search(query, top_k=top_k)
    if not results:
        return ToolResult(tool="search_reports_hybrid", ok=True, hit_count=0, strong_hit=False)

    parts = [f"KẾT QUẢ BÁO CÁO PACS ({len(results)} báo cáo):"]
    studies = []
    for r in results[:top_k]:
        line = f"- {r['patient_name']} ({r['patient_code']}) - {r['study_date']} - {r['modality']}"
        if r.get("findings"):
            line += f"\n  Findings: {r['findings'][:260]}"
        if r.get("conclusion"):
            line += f"\n  Kết luận: {r['conclusion'][:180]}"
        parts.append(line)
        studies.append({
            "study_id": r.get("study_id"),
            "report_id": r.get("report_id"),
            "patient_name": r.get("patient_name", ""),
            "patient_code": r.get("patient_code", ""),
            "study_date": str(r.get("study_date", "")),
            "modality": r.get("modality", ""),
            "body_part": r.get("body_part", ""),
            "status": r.get("status", "REPORTED"),
            "conclusion": (r.get("conclusion") or "")[:200],
            "score": r.get("score", 0),
        })

    top_score = float(results[0].get("score", 0) or 0)
    return ToolResult(
        tool="search_reports_hybrid",
        ok=True,
        context_block="\n".join(parts),
        studies=studies,
        hit_count=len(results),
        strong_hit=top_score >= 0.015,
        meta={"top_score": round(top_score, 4)},
    )


def _tool_search_medical_kb(args: Dict[str, Any]) -> ToolResult:
    from hybrid.pdf_search import search_uploaded_docs, append_pdf_chunks, PDFHybridRetriever

    query = str(args.get("query") or "").strip()
    limit = max(1, min(int(args.get("limit") or 6), 10))
    if not query:
        return ToolResult(tool="search_medical_kb", ok=False, error="Missing query")

    docs = search_uploaded_docs(query, limit=limit)
    if not docs:
        return ToolResult(tool="search_medical_kb", ok=True, hit_count=0, strong_hit=False)

    parts: List[str] = []
    append_pdf_chunks(
        parts,
        docs,
        header=f"TÀI LIỆU Y KHOA THAM KHẢO ({len(docs)} kết quả):",
        query=query,
    )
    has_strong_article = any(
        not PDFHybridRetriever._doc_filename(d).startswith("vixray_")
        and float(d.get("sparse_score", 0) or 0) >= 6.0
        for d in docs
    )
    sources = [PDFHybridRetriever._doc_filename(d) for d in docs]
    return ToolResult(
        tool="search_medical_kb",
        ok=True,
        context_block="\n".join(parts),
        hit_count=len(docs),
        strong_hit=has_strong_article,
        meta={"sources": sources[:6], "has_strong_article": has_strong_article},
    )


# ── Singleton Registry Factory ───────────────────────────────────────

_REGISTRY: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """Return the singleton PACS++ clinical ToolRegistry."""
    global _REGISTRY
    if _REGISTRY is not None:
        return _REGISTRY

    reg = ToolRegistry()
    reg.register(ToolSpec(
        name="lookup_patient",
        description="Tra cứu hồ sơ bệnh nhân, lịch sử ca chụp, báo cáo chẩn đoán và kết quả AI TorchXRayVision theo họ tên hoặc mã bệnh nhân (VD: A000801, AP-95DK, Nguyễn Văn Tuấn).",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Họ tên hoặc mã bệnh nhân cần tra cứu"}
            },
            "required": ["query"],
        },
        handler=_tool_lookup_patient,
        category="patient",
    ))
    reg.register(ToolSpec(
        name="query_medical_graph",
        description="Truy vấn đồ thị tri thức y khoa PACS (NetworkX MultiDiGraph) để tìm bệnh nhân theo bệnh lý, bộ phận chụp, modality và quan hệ đa chặng.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Câu hỏi gốc"},
                "diseases": {"type": "array", "items": {"type": "string"}},
                "body_parts": {"type": "array", "items": {"type": "string"}},
                "modalities": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["query"],
        },
        handler=_tool_query_medical_graph,
        category="graph",
    ))
    reg.register(ToolSpec(
        name="get_pacs_stats",
        description="Lấy số liệu thống kê tổng hợp PACS (tổng số bệnh nhân, ca chụp, báo cáo, phân bố modality/trạng thái hoặc thống kê theo tháng).",
        input_schema={
            "type": "object",
            "properties": {
                "month": {"type": "integer", "description": "Tháng (1-12), tùy chọn"},
                "year": {"type": "integer", "description": "Năm, tùy chọn"},
                "modality": {"type": "string", "description": "Modality (CR, CT, MR, US), tùy chọn"},
            },
        },
        handler=_tool_get_pacs_stats,
        category="sql",
    ))
    reg.register(ToolSpec(
        name="get_studies_list",
        description="Liệt kê danh sách ca chụp gần đây hoặc ca chưa đọc/chưa có báo cáo trong PACS.",
        input_schema={
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["recent", "unread"], "default": "recent"},
                "limit": {"type": "integer", "default": 10, "minimum": 1, "maximum": 25},
            },
        },
        handler=_tool_get_studies_list,
        category="sql",
    ))
    reg.register(ToolSpec(
        name="search_reports_hybrid",
        description="Tìm kiếm Hybrid (pgvector Dense + BM25 + RRF) trên các báo cáo chẩn đoán hình ảnh PACS.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Mô tả tổn thương / chẩn đoán cần tìm"},
                "top_k": {"type": "integer", "default": 10, "minimum": 1, "maximum": 20},
            },
            "required": ["query"],
        },
        handler=_tool_search_reports_hybrid,
        category="retrieval",
    ))
    reg.register(ToolSpec(
        name="search_medical_kb",
        description="Tìm kiếm Hybrid (HNSW pgvector + BM25 không dấu + trích đoạn theo câu hỏi) trên kho kiến thức bệnh học và tài liệu PDF đã nạp.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Câu hỏi kiến thức bệnh học hoặc nội dung tài liệu"},
                "limit": {"type": "integer", "default": 6, "minimum": 1, "maximum": 10},
            },
            "required": ["query"],
        },
        handler=_tool_search_medical_kb,
        category="knowledge",
    ))

    _REGISTRY = reg
    return _REGISTRY
