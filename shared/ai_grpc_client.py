"""
shared/ai_grpc_client.py — Singleton gRPC client for PacsAIService.

Supports Unix Domain Socket (unix:///tmp/pacs-ai.sock on Linux VPS)
and TCP loopback (127.0.0.1:50051 on Windows/dev).
"""

from __future__ import annotations

import logging
import os
import sys
import threading
from typing import Dict, List, Optional, Tuple

log = logging.getLogger(__name__)

_GEN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grpc_gen")
if _GEN_DIR not in sys.path:
    sys.path.insert(0, _GEN_DIR)

_lock = threading.Lock()
_channel = None
_stub = None
_health_stub = None


def get_grpc_target() -> str:
    return os.getenv("AI_GRPC_TARGET", "").strip()


def is_grpc_enabled() -> bool:
    return bool(get_grpc_target())


def _get_stubs():
    global _channel, _stub, _health_stub
    if _stub is not None:
        return _stub, _health_stub

    with _lock:
        if _stub is not None:
            return _stub, _health_stub

        import grpc
        import pacs_ai_pb2_grpc
        from grpc_health.v1 import health_pb2_grpc

        target = get_grpc_target()
        if not target:
            raise RuntimeError("AI_GRPC_TARGET is not configured")

        options = [
            ("grpc.keepalive_time_ms", 30_000),
            ("grpc.keepalive_timeout_ms", 10_000),
            ("grpc.keepalive_permit_without_calls", 1),
            ("grpc.max_send_message_length", 16 * 1024 * 1024),
            ("grpc.max_receive_message_length", 16 * 1024 * 1024),
        ]
        _channel = grpc.insecure_channel(target, options=options)
        _stub = pacs_ai_pb2_grpc.PacsAIServiceStub(_channel)
        _health_stub = health_pb2_grpc.HealthStub(_channel)
        log.info("[AI-gRPC] Connected client channel -> %s", target)
        return _stub, _health_stub


def health_check(timeout: float = 3.0) -> bool:
    try:
        from grpc_health.v1 import health_pb2
        _, hstub = _get_stubs()
        resp = hstub.Check(health_pb2.HealthCheckRequest(service=""), timeout=timeout)
        return resp.status == health_pb2.HealthCheckResponse.SERVING
    except Exception:
        return False


def embed_text(text: str, prefix: str = "query", timeout: float = 30.0) -> Optional[List[float]]:
    if not text or not text.strip():
        return None
    import pacs_ai_pb2
    stub, _ = _get_stubs()
    resp = stub.EmbedText(
        pacs_ai_pb2.EmbedRequest(text=text, prefix=prefix),
        timeout=timeout,
    )
    return list(resp.vector) if resp.vector else None


def embed_batch(texts: List[str], prefix: str = "passage", timeout: float = 60.0) -> List[List[float]]:
    if not texts:
        return []
    import pacs_ai_pb2
    stub, _ = _get_stubs()
    resp = stub.EmbedBatch(
        pacs_ai_pb2.EmbedBatchRequest(texts=list(texts), prefix=prefix),
        timeout=timeout,
    )
    return [list(item.values) for item in resp.items]


def rerank(
    query: str,
    candidates: List[Tuple[str, str]],
    top_k: int = 5,
    timeout: float = 30.0,
) -> List[Tuple[str, float]]:
    if not candidates:
        return []
    import pacs_ai_pb2
    stub, _ = _get_stubs()
    proto_cands = [pacs_ai_pb2.RerankCandidate(id=str(cid), text=txt) for cid, txt in candidates]
    resp = stub.Rerank(
        pacs_ai_pb2.RerankRequest(query=query, candidates=proto_cands, top_k=top_k),
        timeout=timeout,
    )
    return [(item.id, float(item.score)) for item in resp.results]


def analyze_study(
    study_id: int,
    orthanc_id: str,
    max_slices: int = 5,
    timeout: float = 120.0,
) -> Dict:
    import pacs_ai_pb2
    stub, _ = _get_stubs()
    resp = stub.AnalyzeStudy(
        pacs_ai_pb2.AnalyzeStudyRequest(
            study_id=int(study_id),
            orthanc_id=orthanc_id,
            max_slices=int(max_slices),
        ),
        timeout=timeout,
    )
    if resp.error:
        return {"error": resp.error, "findings": [], "predictions": {}, "confidence": 0.0}
    return {
        "findings": [{"disease": f.disease, "confidence": float(f.confidence)} for f in resp.findings],
        "predictions": {k: float(v) for k, v in resp.predictions.items()},
        "confidence": float(resp.max_confidence),
        "model_version": resp.model_version,
        "analyzed_files": int(resp.analyzed_slices),
        "latency_ms": float(resp.latency_ms),
        "error": None,
    }
