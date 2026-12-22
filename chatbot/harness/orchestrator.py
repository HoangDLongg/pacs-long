"""
chatbot/harness/orchestrator.py — Multi-Stage Agentic RAG Orchestrator (Pillar 5 & 6).

Pipeline:
  1. Memory Stage     : Load session state (recent turns + active patient/topic),
                        resolve anaphoric follow-ups ("bệnh nhân đó", "triệu chứng thì sao?").
  2. Planner Stage    : Choose minimal sufficient set of read-only tools from ToolRegistry.
  3. Parallel Fan-Out : Execute independent tools concurrently via ThreadPoolExecutor.
  4. Grader & Retry   : Grade retrieved context ("strong" | "partial" | "empty").
                        If weak/empty on non-missing-patient queries, auto-expand query
                        (diacritics + VN medical synonyms) and run self-correction round 2.
  5. Context Assembly : Merge deduplicated studies, patients, tool outputs, and memory block
                        into a compact synthesis context + structured execution trace.
"""

from __future__ import annotations

import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from graph.query_processor import process_query
from hybrid.context_cases import _is_patient_or_case_query
from hybrid.pdf_search import PDFHybridRetriever
from harness.memory import SessionState, load_session_state, resolve_followup_query
from harness.tools import ToolRegistry, ToolResult, get_tool_registry

log = logging.getLogger(__name__)

_PATIENT_CODE_RE = re.compile(r"\b(?!(?:COVID|SARS|HIV|HPV|HBV|HCV)-)(?:A\d{3,}|P\d{3,}|[A-Z]{2,4}-[A-Z0-9]*\d[A-Z0-9]+)\b")
_EXPLICIT_PATIENT_RE = re.compile(
    r"(?:hồ\s*sơ|ho\s*so|bệnh\s*nhân|benh\s*nhan|\bbn)\s+(?:bệnh\s*nhân\s+|benh\s*nhan\s+)?([A-Za-zÀ-ỹ][A-Za-zÀ-ỹ0-9_\-\s]{2,45})",
    re.IGNORECASE,
)
_NON_NAME_FIRST_TOKENS = frozenset({
    "nào", "nao", "bị", "bi", "có", "co", "nữ", "nu", "nam",
    "chưa", "chua", "đã", "da", "đang", "dang", "cần", "can",
    "mắc", "mac", "không", "khong", "này", "nay", "đó", "do",
    "ấy", "ay", "tuổi", "tuoi", "mới", "moi", "cũ", "cu",
    "những", "nhung", "các", "cac", "tất", "tat",
})


@dataclass
class OrchestrationResult:
    """Output of the Agentic Orchestrator before LLM synthesis."""

    context: str
    patients: List[Dict[str, Any]] = field(default_factory=list)
    studies: List[Dict[str, Any]] = field(default_factory=list)
    route: str = "agent_hybrid"
    resolved_query: str = ""
    memory_used: bool = False
    tools_called: List[str] = field(default_factory=list)
    tool_timings_ms: Dict[str, int] = field(default_factory=dict)
    retries: int = 0
    context_grade: str = "empty"
    stage_timings_ms: Dict[str, int] = field(default_factory=dict)


def _extract_patient_target(question: str, pq) -> Optional[str]:
    """Extract an explicit patient ID or proper name target if this is a patient lookup."""
    code_m = _PATIENT_CODE_RE.search(question)
    if code_m:
        return code_m.group(0)

    if pq.patient_names:
        return pq.patient_names[0]

    # Catch explicit non-standard/unknown patient lookups like "Hồ sơ bệnh nhân ZZZ_KHONG_TON_TAI_999"
    m = _EXPLICIT_PATIENT_RE.search(question)
    if m:
        cand = m.group(1).strip()
        # Trim trailing question verbs ("bị bệnh gì", "chụp ngày nào", "là ai")
        cand = re.split(
            r"\b(?:bị|bi|chụp|chup|có|co|là|la|và|va|kết\s*quả|ket\s*qua|mắc|mac)\b",
            cand,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].strip(" ?,.:;()-")
        if cand:
            first_tok = cand.split()[0].lower()
            if first_tok not in _NON_NAME_FIRST_TOKENS and len(cand) >= 2:
                return cand
    return None


def _plan_tools(query: str, pq) -> Tuple[str, List[Tuple[str, Dict[str, Any]]]]:
    """Planner stage: map parsed query into an ordered list of read-only tool calls."""
    # 1. Unread studies
    if pq.intent == "unread":
        return "agent_unread", [("get_studies_list", {"mode": "unread", "limit": pq.limit or 20})]

    # 2. Statistics (overall or monthly)
    if pq.intent == "statistics":
        return "agent_stats", [(
            "get_pacs_stats",
            {
                "month": pq.month,
                "year": pq.year,
                "modality": pq.modalities[0] if pq.modalities else None,
            },
        )]

    # 3. Recent studies
    if pq.intent == "recent" and not pq.diseases and not pq.patient_names:
        return "agent_recent", [("get_studies_list", {"mode": "recent", "limit": pq.limit or 10})]

    # 4. Explicit patient lookup (ID or name)
    patient_target = _extract_patient_target(query, pq)
    if patient_target:
        return "agent_patient_lookup", [("lookup_patient", {"query": patient_target})]

    is_case_q = _is_patient_or_case_query(query)
    q_ascii = PDFHybridRetriever._strip_accents(query)
    is_imaging_q = bool(PDFHybridRetriever._IMAGING_QUERY_RE.search(q_ascii))

    # 5. Disease / body_part entities -> Parallel Fan-Out
    if pq.diseases or pq.body_parts or pq.modalities:
        graph_call = (
            "query_medical_graph",
            {
                "query": query,
                "diseases": pq.diseases,
                "body_parts": pq.body_parts,
                "modalities": pq.modalities,
            },
        )
        if is_case_q or is_imaging_q:
            return "agent_graph_fanout", [
                graph_call,
                ("search_reports_hybrid", {"query": query, "top_k": 10}),
            ]
        # General medical question mentioning a disease in DISEASE_DICT (e.g. "viêm phổi do đâu")
        return "agent_knowledge_fanout", [
            ("search_medical_kb", {"query": query, "limit": 6}),
            graph_call,
        ]

    # 6. Case/imaging search without structured entities -> Parallel Hybrid + KB Fan-Out
    if is_case_q or is_imaging_q:
        return "agent_hybrid_fanout", [
            ("search_reports_hybrid", {"query": query, "top_k": 10}),
            ("search_medical_kb", {"query": query, "limit": 4}),
        ]

    # 7. Pure medical knowledge query -> fast single KB tool (~30ms)
    return "agent_knowledge", [("search_medical_kb", {"query": query, "limit": 6})]


def _grade_results(results: List[ToolResult]) -> str:
    """Pre-Generation Context Grader: evaluate whether retrieved evidence is sufficient."""
    if any(r.ok and r.strong_hit for r in results):
        return "strong"
    if any(r.ok and r.hit_count > 0 and r.context_block.strip() for r in results):
        return "partial"
    return "empty"


def _expand_query_for_retry(query: str) -> str:
    """Generate a broadened Vietnamese query for self-correction retry round 2."""
    q = (query or "").strip()
    try:
        from core.embeddings import restore_diacritics
        q = restore_diacritics(q)
    except Exception:
        pass
    try:
        from core.query_rewriter import rewrite
        variants = rewrite(q, use_llm=False, max_variants=2)
        if len(variants) > 1:
            return variants[1]
    except Exception:
        pass
    return q


class AgenticOrchestrator:
    """Coordinates Memory -> Planner -> Parallel Tools -> Grader/Retry -> Context."""

    def __init__(self, registry: Optional[ToolRegistry] = None) -> None:
        self.registry = registry or get_tool_registry()

    def _run_plan(self, plan: List[Tuple[str, Dict[str, Any]]]) -> List[ToolResult]:
        if len(plan) <= 1:
            return [self.registry.execute(name, args) for name, args in plan]

        ordered: List[Optional[ToolResult]] = [None] * len(plan)
        with ThreadPoolExecutor(max_workers=min(3, len(plan))) as pool:
            fut_to_idx = {
                pool.submit(self.registry.execute, name, args): idx
                for idx, (name, args) in enumerate(plan)
            }
            for fut in as_completed(fut_to_idx):
                idx = fut_to_idx[fut]
                try:
                    ordered[idx] = fut.result()
                except Exception as e:
                    ordered[idx] = ToolResult(tool=plan[idx][0], ok=False, error=str(e))
        return [r for r in ordered if r is not None]

    def run(
        self,
        question: str,
        session_id: Optional[str] = None,
        get_db_fn=None,
        release_db_fn=None,
    ) -> OrchestrationResult:
        stage_ms: Dict[str, int] = {}

        # Stage 1: Working Memory & Follow-up Resolution
        t_mem = time.perf_counter()
        state = (
            load_session_state(session_id, get_db_fn, release_db_fn)
            if session_id and get_db_fn
            else SessionState(session_id=session_id or "")
        )
        effective_query, memory_used = resolve_followup_query(question, state)
        stage_ms["memory_ms"] = max(0, int(round((time.perf_counter() - t_mem) * 1000)))

        # Stage 2: Parse & Plan
        t_plan = time.perf_counter()
        pq = process_query(effective_query)
        route, plan = _plan_tools(effective_query, pq)
        stage_ms["plan_ms"] = max(0, int(round((time.perf_counter() - t_plan) * 1000)))

        # Stage 3: Parallel Tool Fan-Out
        t_exec = time.perf_counter()
        results = self._run_plan(plan)
        grade = _grade_results(results)
        retries = 0

        # Stage 4: Pre-Generation Context Grader & Verification Retry Loop
        # Never fabricate fallback hits when user explicitly looked up a non-existent patient!
        if route != "agent_patient_lookup" and (
            grade == "empty" or (route == "agent_knowledge" and grade != "strong")
        ):
            retries = 1
            expanded_q = _expand_query_for_retry(effective_query)
            already_called = {r.tool for r in results}
            retry_plan: List[Tuple[str, Dict[str, Any]]] = []

            if "search_reports_hybrid" not in already_called:
                retry_plan.append(("search_reports_hybrid", {"query": expanded_q, "top_k": 8}))
            if expanded_q.lower() != effective_query.lower() or "search_medical_kb" not in already_called:
                retry_plan.append(("search_medical_kb", {"query": expanded_q, "limit": 6}))

            if retry_plan:
                log.info(
                    f"[Orchestrator] Context grade={grade} on route={route} -> "
                    f"retry #1 tools={[t for t, _ in retry_plan]} q={expanded_q[:60]!r}"
                )
                retry_results = self._run_plan(retry_plan)
                results.extend(retry_results)
                grade = _grade_results(results)

        stage_ms["retrieval_ms"] = max(0, int(round((time.perf_counter() - t_exec) * 1000)))

        # Stage 5: Assemble Context, Deduplicated Studies & Patients
        context_blocks: List[str] = []
        if memory_used:
            hist_block = state.format_history_block(max_turns=2)
            if hist_block:
                context_blocks.append(hist_block)

        patients: List[Dict[str, Any]] = []
        seen_patients = set()
        studies: List[Dict[str, Any]] = []
        seen_studies = set()
        tools_called: List[str] = []
        tool_timings: Dict[str, int] = {}

        for r in results:
            tools_called.append(r.tool)
            tool_timings[r.tool] = tool_timings.get(r.tool, 0) + r.duration_ms
            if r.ok and r.context_block.strip():
                context_blocks.append(r.context_block.strip())
            for p in r.patients:
                pid = p.get("patient_id") or p.get("id")
                if pid not in seen_patients:
                    seen_patients.add(pid)
                    patients.append(p)
            for s in r.studies:
                sid = s.get("study_id") or s.get("id") or s.get("report_id")
                if sid not in seen_studies:
                    seen_studies.add(sid)
                    studies.append(s)

        if not context_blocks:
            if route == "agent_patient_lookup":
                target = plan[0][1].get("query", question) if plan else question
                context_blocks.append(
                    f"Không tìm thấy bệnh nhân '{target}' trong hệ thống PACS."
                )
            else:
                context_blocks.append("(Không có dữ liệu PACS cho câu hỏi này)")

        return OrchestrationResult(
            context="\n\n".join(context_blocks),
            patients=patients,
            studies=studies,
            route=route,
            resolved_query=effective_query,
            memory_used=memory_used,
            tools_called=tools_called,
            tool_timings_ms=tool_timings,
            retries=retries,
            context_grade=grade,
            stage_timings_ms=stage_ms,
        )


_ORCHESTRATOR: Optional[AgenticOrchestrator] = None


def get_orchestrator() -> AgenticOrchestrator:
    global _ORCHESTRATOR
    if _ORCHESTRATOR is None:
        _ORCHESTRATOR = AgenticOrchestrator()
    return _ORCHESTRATOR
