"""
ai-worker/server.py — Async gRPC Server for PACS++ Mini AI Inference.

Listens on Unix Domain Socket (unix:///tmp/pacs-ai.sock) on Linux VPS
or TCP loopback (127.0.0.1:50051) on Windows/dev via AI_GRPC_BIND.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging
import os
import signal
import sys

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc
from dotenv import load_dotenv

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GEN_DIR = os.path.join(ROOT_DIR, "shared", "grpc_gen")
for p in (os.path.dirname(__file__), ROOT_DIR, GEN_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

load_dotenv(os.path.join(ROOT_DIR, "backend-v2", ".env"))
load_dotenv(os.path.join(ROOT_DIR, "chatbot", ".env"), override=False)

import pacs_ai_pb2
import pacs_ai_pb2_grpc
from engine import AIEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
log = logging.getLogger("ai-worker.server")

DEFAULT_BIND = "unix:///tmp/pacs-ai.sock" if os.name != "nt" else "127.0.0.1:50051"
BIND_ADDR = os.getenv("AI_GRPC_BIND", DEFAULT_BIND).strip()
MAX_WORKERS = int(os.getenv("AI_GRPC_WORKERS", "2"))
PRELOAD = os.getenv("AI_PRELOAD_MODELS", "true").lower() == "true"


class PacsAIServicer(pacs_ai_pb2_grpc.PacsAIServiceServicer):
    def __init__(self, engine: AIEngine, pool: ThreadPoolExecutor) -> None:
        self.engine = engine
        self.pool = pool

    async def EmbedText(self, request, context):
        loop = asyncio.get_running_loop()
        vec, cache_hit, latency_ms = await loop.run_in_executor(
            self.pool, self.engine.embed_text, request.text, request.prefix or "query"
        )
        return pacs_ai_pb2.EmbedResponse(
            vector=vec,
            dim=len(vec),
            cache_hit=cache_hit,
            latency_ms=latency_ms,
        )

    async def EmbedBatch(self, request, context):
        loop = asyncio.get_running_loop()
        vecs, latency_ms = await loop.run_in_executor(
            self.pool, self.engine.embed_batch, list(request.texts), request.prefix or "passage"
        )
        items = [pacs_ai_pb2.FloatVector(values=v) for v in vecs]
        dim = len(vecs[0]) if vecs else 0
        return pacs_ai_pb2.EmbedBatchResponse(items=items, dim=dim, latency_ms=latency_ms)

    async def Rerank(self, request, context):
        loop = asyncio.get_running_loop()
        cands = [(c.id, c.text) for c in request.candidates]
        scored, latency_ms = await loop.run_in_executor(
            self.pool, self.engine.rerank, request.query, cands, request.top_k or 5
        )
        results = [pacs_ai_pb2.RerankItem(id=cid, score=sc) for cid, sc in scored]
        return pacs_ai_pb2.RerankResponse(results=results, latency_ms=latency_ms)

    async def AnalyzeStudy(self, request, context):
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(
            self.pool,
            self.engine.analyze_study,
            request.study_id,
            request.orthanc_id,
            request.max_slices or 5,
        )
        if res.get("error"):
            return pacs_ai_pb2.AnalyzeStudyResponse(error=res["error"])
        findings = [
            pacs_ai_pb2.PathologyFinding(disease=f["disease"], confidence=f["confidence"])
            for f in res.get("findings", [])
        ]
        return pacs_ai_pb2.AnalyzeStudyResponse(
            findings=findings,
            predictions=res.get("predictions", {}),
            max_confidence=res.get("max_confidence", 0.0),
            model_version=res.get("model_version", ""),
            analyzed_slices=res.get("analyzed_slices", 0),
            latency_ms=res.get("latency_ms", 0.0),
            error="",
        )


async def serve() -> None:
    # Clean stale unix socket if present
    sock_path = None
    if BIND_ADDR.startswith("unix://"):
        sock_path = BIND_ADDR[len("unix://"):]
        if os.path.exists(sock_path):
            try:
                os.unlink(sock_path)
            except OSError:
                pass

    engine = AIEngine()
    pool = ThreadPoolExecutor(max_workers=MAX_WORKERS)

    server = grpc.aio.server(
        options=[
            ("grpc.keepalive_time_ms", 30_000),
            ("grpc.keepalive_timeout_ms", 10_000),
            ("grpc.keepalive_permit_without_calls", 1),
            ("grpc.max_send_message_length", 16 * 1024 * 1024),
            ("grpc.max_receive_message_length", 16 * 1024 * 1024),
        ]
    )

    pacs_ai_pb2_grpc.add_PacsAIServiceServicer_to_server(PacsAIServicer(engine, pool), server)

    health_servicer = health.aio.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    await health_servicer.set("", health_pb2.HealthCheckResponse.NOT_SERVING)
    await health_servicer.set("pacs.ai.v1.PacsAIService", health_pb2.HealthCheckResponse.NOT_SERVING)

    server.add_insecure_port(BIND_ADDR)
    await server.start()
    if sock_path and os.path.exists(sock_path):
        os.chmod(sock_path, 0o660)
    log.info("[AI-gRPC] Listening on %s (workers=%d)", BIND_ADDR, MAX_WORKERS)

    if PRELOAD:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(pool, engine.preload_hot_models)

    await health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)
    await health_servicer.set("pacs.ai.v1.PacsAIService", health_pb2.HealthCheckResponse.SERVING)
    log.info("[AI-gRPC] Status = SERVING")

    stop_event = asyncio.Event()
    if os.name != "nt":
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, stop_event.set)

    try:
        await stop_event.wait()
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        log.info("[AI-gRPC] Shutting down gracefully...")
        await health_servicer.enter_graceful_shutdown()
        await server.stop(grace=5)
        pool.shutdown(wait=False)
        if sock_path and os.path.exists(sock_path):
            try:
                os.unlink(sock_path)
            except OSError:
                pass


if __name__ == "__main__":
    asyncio.run(serve())
