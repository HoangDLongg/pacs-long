"""
ai-worker/engine.py — Single shared AI inference runtime for PACS++ Mini.

Optimizations:
- Single copy of multilingual-e5-large (FP32 for exact pgvector parity) + MiniLM-L-6 reranker
- In-memory thread-safe LRU cache (1024 entries) for EmbedText queries (<1ms cache hits)
- torch.set_num_threads(AI_NUM_THREADS) & torch.inference_mode() tuned for 2 vCPU VPS
- Lazy-load + idle-unload (default 600s) for TorchXRayVision densenet121-res224-all
"""

from __future__ import annotations

import gc
import logging
import os
import tempfile
import threading
import time
from collections import OrderedDict
from typing import Dict, List, Optional, Tuple

import numpy as np
import requests
import torch

log = logging.getLogger("ai-worker.engine")

NUM_THREADS = int(os.getenv("AI_NUM_THREADS", "2"))
torch.set_num_threads(NUM_THREADS)

EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-large")
RERANKER_MODEL_NAME = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
RERANKER_MAX_LEN = int(os.getenv("RERANKER_MAX_LEN", "256"))
XRV_MODEL_NAME = os.getenv("XRV_MODEL_NAME", "densenet121-res224-all")
XRV_IDLE_UNLOAD_S = int(os.getenv("XRV_IDLE_UNLOAD_S", "600"))
EMBED_CACHE_SIZE = int(os.getenv("EMBED_CACHE_SIZE", "1024"))
ORTHANC_URL = os.getenv("ORTHANC_URL", "http://127.0.0.1:8042").rstrip("/")
ORTHANC_USER = os.getenv("ORTHANC_USER", "")
ORTHANC_PASS = os.getenv("ORTHANC_PASS", "")


class AIEngine:
    def __init__(self) -> None:
        self._embed_lock = threading.Lock()
        self._rerank_lock = threading.Lock()
        self._xrv_lock = threading.Lock()
        self._cache_lock = threading.Lock()

        self._embed_model = None
        self._rerank_model = None
        self._xrv_model = None
        self._xrv_last_used: float = 0.0
        self._embed_cache: OrderedDict[Tuple[str, str], List[float]] = OrderedDict()

        # Background sweeper to unload TorchXRayVision after idle timeout
        if XRV_IDLE_UNLOAD_S > 0:
            t = threading.Thread(target=self._xrv_idle_sweeper, daemon=True)
            t.start()

    # ── Preload hot models ─────────────────────────────────────────
    def preload_hot_models(self) -> None:
        self._get_embed_model()
        self._get_rerank_model()
        # Warmup 1 tiny encode so PyTorch CPU kernels & allocator are ready before first user
        self.embed_text("viêm phổi", prefix="query")
        log.info("[Engine] Hot models preloaded & warmed up (threads=%d)", NUM_THREADS)

    def _get_embed_model(self):
        if self._embed_model is not None:
            return self._embed_model
        with self._embed_lock:
            if self._embed_model is None:
                from sentence_transformers import SentenceTransformer
                t0 = time.perf_counter()
                log.info("[Engine] Loading embedding model: %s", EMBEDDING_MODEL_NAME)
                self._embed_model = SentenceTransformer(EMBEDDING_MODEL_NAME, device="cpu")
                log.info("[Engine] Embedding loaded in %.2fs", time.perf_counter() - t0)
        return self._embed_model

    def _get_rerank_model(self):
        if self._rerank_model is not None:
            return self._rerank_model
        with self._rerank_lock:
            if self._rerank_model is None:
                from sentence_transformers import CrossEncoder
                t0 = time.perf_counter()
                log.info("[Engine] Loading reranker model: %s", RERANKER_MODEL_NAME)
                self._rerank_model = CrossEncoder(
                    RERANKER_MODEL_NAME, max_length=RERANKER_MAX_LEN, device="cpu"
                )
                log.info("[Engine] Reranker loaded in %.2fs", time.perf_counter() - t0)
        return self._rerank_model

    def _get_xrv_model(self):
        with self._xrv_lock:
            if self._xrv_model is None:
                import torchxrayvision as xrv
                t0 = time.perf_counter()
                log.info("[Engine] Lazy-loading TorchXRayVision: %s", XRV_MODEL_NAME)
                model = xrv.models.DenseNet(weights=XRV_MODEL_NAME)
                model.eval()
                self._xrv_model = model
                log.info("[Engine] TorchXRayVision loaded in %.2fs", time.perf_counter() - t0)
            self._xrv_last_used = time.time()
            return self._xrv_model

    def _xrv_idle_sweeper(self) -> None:
        while True:
            time.sleep(60)
            with self._xrv_lock:
                if self._xrv_model is not None and (time.time() - self._xrv_last_used) > XRV_IDLE_UNLOAD_S:
                    log.info("[Engine] Unloading idle TorchXRayVision model to free RAM")
                    self._xrv_model = None
                    gc.collect()

    # ── Embeddings ─────────────────────────────────────────────────
    def embed_text(self, text: str, prefix: str = "query") -> Tuple[List[float], bool, float]:
        t0 = time.perf_counter()
        prefix = (prefix or "query").strip().lower()
        clean = (text or "").strip()
        if not clean:
            return [], False, 0.0

        cache_key = (prefix, clean)
        if EMBED_CACHE_SIZE > 0:
            with self._cache_lock:
                cached = self._embed_cache.get(cache_key)
                if cached is not None:
                    self._embed_cache.move_to_end(cache_key)
                    return cached, True, (time.perf_counter() - t0) * 1000.0

        model = self._get_embed_model()
        prefixed = f"{prefix}: {clean}"
        with torch.inference_mode():
            vec = model.encode([prefixed], normalize_embeddings=True, show_progress_bar=False)[0].tolist()

        if EMBED_CACHE_SIZE > 0:
            with self._cache_lock:
                self._embed_cache[cache_key] = vec
                self._embed_cache.move_to_end(cache_key)
                while len(self._embed_cache) > EMBED_CACHE_SIZE:
                    self._embed_cache.popitem(last=False)

        return vec, False, (time.perf_counter() - t0) * 1000.0

    def embed_batch(self, texts: List[str], prefix: str = "passage") -> Tuple[List[List[float]], float]:
        t0 = time.perf_counter()
        if not texts:
            return [], 0.0
        prefix = (prefix or "passage").strip().lower()
        model = self._get_embed_model()
        prefixed = [f"{prefix}: {(t or '').strip()}" for t in texts]
        with torch.inference_mode():
            vecs = model.encode(prefixed, batch_size=8, normalize_embeddings=True, show_progress_bar=False)
        return [v.tolist() for v in vecs], (time.perf_counter() - t0) * 1000.0

    # ── Reranking ──────────────────────────────────────────────────
    def rerank(self, query: str, candidates: List[Tuple[str, str]], top_k: int = 5) -> Tuple[List[Tuple[str, float]], float]:
        t0 = time.perf_counter()
        if not candidates:
            return [], 0.0
        model = self._get_rerank_model()
        pairs = [(query, txt) for _, txt in candidates]
        with torch.inference_mode():
            scores = model.predict(pairs, show_progress_bar=False)
        scored = [(cid, float(sc)) for (cid, _), sc in zip(candidates, scores)]
        scored.sort(key=lambda kv: kv[1], reverse=True)
        k = top_k if top_k > 0 else len(scored)
        return scored[:k], (time.perf_counter() - t0) * 1000.0

    # ── TorchXRayVision Chest X-Ray Screening ──────────────────────
    def _orthanc_auth(self):
        return (ORTHANC_USER, ORTHANC_PASS) if (ORTHANC_USER and ORTHANC_PASS) else None

    def _preprocess_dicom(self, dicom_path: str) -> Optional[np.ndarray]:
        import pydicom
        from PIL import Image

        ds = pydicom.dcmread(dicom_path)
        pixel_array = ds.pixel_array.astype(np.float32)
        if getattr(ds, "PhotometricInterpretation", "MONOCHROME2") == "MONOCHROME1":
            pixel_array = pixel_array.max() - pixel_array
        if pixel_array.ndim > 2:
            pixel_array = pixel_array[0] if pixel_array.shape[0] < pixel_array.shape[-1] else pixel_array[:, :, 0]
        img = Image.fromarray(pixel_array)
        img = img.resize((224, 224), Image.BICUBIC)
        arr = np.array(img).astype(np.float32)
        if arr.max() > arr.min():
            arr = (arr - arr.min()) / (arr.max() - arr.min())
            arr = arr * 2048.0 - 1024.0
        return np.expand_dims(np.expand_dims(arr, axis=0), axis=0)

    def analyze_study(self, study_id: int, orthanc_id: str, max_slices: int = 5) -> Dict:
        t0 = time.perf_counter()
        max_slices = max(1, min(int(max_slices or 5), 10))
        auth = self._orthanc_auth()

        try:
            resp = requests.get(f"{ORTHANC_URL}/studies/{orthanc_id}/instances", auth=auth, timeout=15)
            resp.raise_for_status()
            instances = resp.json()
        except Exception as e:
            return {"error": f"Orthanc fetch failed: {e}"}

        if not instances:
            return {"error": f"No DICOM instances for study {study_id}"}

        n_slices = min(len(instances), max_slices)
        indices = np.linspace(0, len(instances) - 1, n_slices, dtype=int)

        model = self._get_xrv_model()
        all_preds: Dict[str, List[float]] = {}
        finding_map: Dict[str, float] = {}
        analyzed = 0

        with tempfile.TemporaryDirectory() as tmpdir:
            for i, idx in enumerate(indices):
                inst_id = instances[int(idx)].get("ID")
                if not inst_id:
                    continue
                try:
                    r_file = requests.get(f"{ORTHANC_URL}/instances/{inst_id}/file", auth=auth, timeout=20)
                    r_file.raise_for_status()
                    dcm_path = os.path.join(tmpdir, f"slice_{i:03d}.dcm")
                    with open(dcm_path, "wb") as f:
                        f.write(r_file.content)

                    tensor_np = self._preprocess_dicom(dcm_path)
                    if tensor_np is None:
                        continue

                    with torch.inference_mode():
                        out = model(torch.from_numpy(tensor_np)).cpu().numpy()[0]

                    analyzed += 1
                    for j, disease in enumerate(model.pathologies):
                        score = float(out[j])
                        all_preds.setdefault(disease, []).append(score)
                        if score > 0.5 and score > finding_map.get(disease, 0.0):
                            finding_map[disease] = score
                except Exception as slice_err:
                    log.warning("[Engine] Slice %s failed: %s", inst_id, slice_err)

        if analyzed == 0:
            return {"error": "Failed to analyze any DICOM slice"}

        avg_preds = {d: float(np.mean(vals)) for d, vals in all_preds.items()}
        findings = [
            {"disease": d, "confidence": float(c)}
            for d, c in sorted(finding_map.items(), key=lambda kv: kv[1], reverse=True)
        ]
        max_conf = float(findings[0]["confidence"]) if findings else 0.0

        return {
            "findings": findings,
            "predictions": avg_preds,
            "max_confidence": max_conf,
            "model_version": XRV_MODEL_NAME,
            "analyzed_slices": analyzed,
            "latency_ms": (time.perf_counter() - t0) * 1000.0,
            "error": "",
        }
