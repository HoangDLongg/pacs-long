"""
shared/harness.py — Shared AI Harness Reliability & Observability primitives.

Used by both `chatbot` (port 8001) and `backend-v2` (port 8000):
  1. CircuitBreaker: protects multi-model / multi-provider LLM fallback chains.
     Trips OPEN after N consecutive failures, skips dead models in 0ms during
     cooldown, and auto-recovers via HALF_OPEN probe after cooldown.
  2. HarnessTrace: generates short `trace_id`, records per-stage latencies
     (router_ms, retrieval_ms, rerank_ms, llm_ttft_ms, llm_total_ms,
     guardrail_ms), route/model/validation/refusal metadata, and persists
     telemetry rows to PostgreSQL `rag_pipeline_logs`.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

log = logging.getLogger(__name__)


class CircuitBreaker:
    """Thread-safe per-key Circuit Breaker (CLOSED -> OPEN -> HALF_OPEN)."""

    def __init__(
        self,
        failure_threshold: int = 3,
        cooldown_seconds: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.failure_threshold = max(1, int(failure_threshold))
        self.cooldown_seconds = max(1.0, float(cooldown_seconds))
        self._clock = clock
        self._lock = threading.Lock()
        self._state: Dict[str, Dict[str, Any]] = {}

    def _entry(self, key: str) -> Dict[str, Any]:
        e = self._state.get(key)
        if e is None:
            e = {
                "failures": 0,
                "opened_at": None,
                "last_error": "",
                "total_failures": 0,
                "total_successes": 0,
                "total_skipped": 0,
            }
            self._state[key] = e
        return e

    def is_open(self, key: str) -> bool:
        """Return True if circuit is currently OPEN and request should skip this key."""
        with self._lock:
            e = self._state.get(key)
            if not e or e["opened_at"] is None:
                return False
            elapsed = self._clock() - e["opened_at"]
            if elapsed >= self.cooldown_seconds:
                # Cooldown elapsed -> allow HALF_OPEN probe
                e["opened_at"] = None
                e["failures"] = max(0, self.failure_threshold - 1)
                log.info(f"[CircuitBreaker] HALF_OPEN probe for {key} after {elapsed:.1f}s")
                return False
            e["total_skipped"] += 1
            return True

    def record_success(self, key: str) -> None:
        with self._lock:
            e = self._entry(key)
            was_degraded = e["failures"] > 0 or e["opened_at"] is not None
            e["failures"] = 0
            e["opened_at"] = None
            e["last_error"] = ""
            e["total_successes"] += 1
            if was_degraded:
                log.info(f"[CircuitBreaker] CLOSED (recovered) for {key}")

    def record_failure(self, key: str, error: str = "") -> bool:
        """Record a failure; returns True if this failure tripped the circuit OPEN."""
        with self._lock:
            e = self._entry(key)
            e["failures"] += 1
            e["total_failures"] += 1
            e["last_error"] = str(error)[:200]
            if e["failures"] >= self.failure_threshold:
                e["opened_at"] = self._clock()
                log.warning(
                    f"[CircuitBreaker] OPEN {key} for {self.cooldown_seconds:.0f}s "
                    f"(failures={e['failures']}, err={e['last_error'][:100]})"
                )
                return True
            return False

    def reset(self, key: Optional[str] = None) -> None:
        with self._lock:
            if key is None:
                self._state.clear()
            else:
                self._state.pop(key, None)

    def snapshot(self) -> Dict[str, Dict[str, Any]]:
        """Return JSON-serializable state snapshot for /health and telemetry."""
        now = self._clock()
        out: Dict[str, Dict[str, Any]] = {}
        with self._lock:
            for key, e in self._state.items():
                if e["opened_at"] is not None:
                    rem = max(0.0, self.cooldown_seconds - (now - e["opened_at"]))
                    state = "open" if rem > 0 else "half_open"
                else:
                    rem = 0.0
                    state = "closed"
                out[key] = {
                    "state": state,
                    "consecutive_failures": e["failures"],
                    "cooldown_remaining_s": round(rem, 1),
                    "total_successes": e["total_successes"],
                    "total_failures": e["total_failures"],
                    "total_skipped": e["total_skipped"],
                    "last_error": e["last_error"],
                }
        return out


@dataclass
class HarnessTrace:
    """Structured per-request trace for RAG Harness observability."""

    action: str
    query: str
    user_id: Optional[int] = None
    trace_id: str = field(default_factory=lambda: f"tr_{uuid.uuid4().hex[:10]}")
    started_at: float = field(default_factory=time.perf_counter)
    stages_ms: Dict[str, int] = field(default_factory=dict)
    meta: Dict[str, Any] = field(default_factory=dict)
    status: str = "success"
    error_message: Optional[str] = None

    def mark_stage(self, name: str, start_perf: float) -> int:
        ms = max(0, int(round((time.perf_counter() - start_perf) * 1000)))
        self.stages_ms[name] = ms
        return ms

    def set_stage_ms(self, name: str, ms: int) -> None:
        self.stages_ms[name] = max(0, int(ms))

    def total_ms(self) -> int:
        return max(0, int(round((time.perf_counter() - self.started_at) * 1000)))

    def to_details(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "query_preview": (self.query or "")[:160],
            "timings_ms": dict(self.stages_ms),
            "total_ms": self.total_ms(),
            **self.meta,
        }

    def persist(self, get_conn_fn=None, release_conn_fn=None) -> None:
        """Persist trace row to PostgreSQL `rag_pipeline_logs` (best-effort, never raises)."""
        conn = None
        should_close = False
        try:
            if get_conn_fn is not None:
                conn = get_conn_fn()
            else:
                import psycopg2
                conn = psycopg2.connect(
                    host=os.getenv("DB_HOST", "localhost"),
                    port=os.getenv("DB_PORT", "5432"),
                    database=os.getenv("DB_NAME", "pacs_db"),
                    user=os.getenv("DB_USER", "pacs_user"),
                    password=os.getenv("DB_PASSWORD", ""),
                )
                should_close = True

            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO rag_pipeline_logs
                    (action, filename, file_type, status, user_id, details, error_message, duration_ms)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    self.action,
                    (self.query or "")[:200],
                    self.meta.get("route") or self.meta.get("intent") or "rag",
                    self.status,
                    self.user_id,
                    json.dumps(self.to_details(), ensure_ascii=False, default=str),
                    self.error_message,
                    self.total_ms(),
                ),
            )
            conn.commit()
            cur.close()
        except Exception as e:
            log.debug(f"[HarnessTrace] Persist skipped ({self.trace_id}): {e}")
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
        finally:
            if conn is not None:
                try:
                    if should_close:
                        conn.close()
                    elif release_conn_fn is not None:
                        release_conn_fn(conn)
                except Exception:
                    pass
