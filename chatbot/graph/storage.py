"""
graph/storage.py — Save/load graph using pickle.

Avoid rebuilding graph on every restart.
C5: Add SHA256 integrity check.
H5: Auto-invalidate cache when DB changes.
"""

import os
import pickle
import hashlib
import logging
import time
from typing import Optional

import psycopg2

log = logging.getLogger(__name__)

GRAPH_DIR = os.path.join(os.path.dirname(__file__), "cache")
GRAPH_FILE = os.path.join(GRAPH_DIR, "medical_graph.pkl")
HASH_FILE = GRAPH_FILE + '.sha256'
TIMESTAMP_FILE = GRAPH_FILE + '.ts'


def _get_db_timestamp():
    """Get latest report_date from DB to detect changes."""
    try:
        from .builder import _get_conn
        conn = _get_conn()
        cur = conn.cursor()
        cur.execute("SELECT MAX(report_date) FROM diagnostic_reports")
        result = cur.fetchone()
        cur.close()
        conn.close()
        return str(result[0]) if result and result[0] else None
    except Exception:
        return None


def save_graph(G, filepath: str = None):
    """Save graph to pickle file with SHA256 integrity check."""
    filepath = filepath or GRAPH_FILE
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    data = pickle.dumps(G, protocol=pickle.HIGHEST_PROTOCOL)
    with open(filepath, 'wb') as f:
        f.write(data)

    # C5: Save SHA256 hash
    h = hashlib.sha256(data).hexdigest()
    with open(HASH_FILE, 'w') as f:
        f.write(h)

    # H5: Save DB timestamp for cache invalidation
    ts = _get_db_timestamp()
    if ts:
        with open(TIMESTAMP_FILE, 'w') as f:
            f.write(ts)

    size_mb = len(data) / (1024 * 1024)
    log.info(f"[Graph] Saved to {filepath} ({size_mb:.2f} MB)")


def load_graph(filepath: str = None, ignore_stale: bool = False) -> Optional['nx.MultiDiGraph']:
    """Load graph from pickle file with integrity check. Returns None if file doesn't exist or corrupted."""
    filepath = filepath or GRAPH_FILE

    if not os.path.exists(filepath):
        log.info(f"[Graph] No cached graph at {filepath}")
        return None

    # H5: Check if DB has changed since cache was saved
    if os.path.exists(TIMESTAMP_FILE) and not ignore_stale:
        try:
            cached_ts = open(TIMESTAMP_FILE).read().strip()
            current_ts = _get_db_timestamp()
            if current_ts and cached_ts != current_ts:
                log.info(f"[Graph] Cache stale (DB changed from {cached_ts} to {current_ts}), will rebuild")
                return None
        except Exception:
            pass

    start = time.time()
    with open(filepath, 'rb') as f:
        data = f.read()

    # C5: Verify SHA256 integrity
    if os.path.exists(HASH_FILE):
        expected = open(HASH_FILE).read().strip()
        actual = hashlib.sha256(data).hexdigest()
        if actual != expected:
            log.error(f"[Graph] Cache corrupted! SHA256 mismatch. Rebuilding...")
            return None

    G = pickle.loads(data)
    elapsed = time.time() - start
    log.info(f"[Graph] Loaded from cache in {elapsed:.2f}s ({G.number_of_nodes()} nodes, {G.number_of_edges()} edges)")
    return G


def get_or_build_graph(force_rebuild: bool = False):
    """
    Get graph from cache, update incrementally if stale, or build fresh.
    """
    if force_rebuild:
        from .builder import build_graph
        log.info("[Graph] Building fresh graph from DB (forced)...")
        start = time.time()
        G = build_graph()
        elapsed = time.time() - start
        log.info(f"[Graph] Built in {elapsed:.2f}s")
        save_graph(G)
        return G
        
    # Load cache but ignore stale check to get the old graph
    G = load_graph(ignore_stale=True)
    
    if G is None:
        from .builder import build_graph
        log.info("[Graph] No valid cache found. Building fresh graph from DB...")
        start = time.time()
        G = build_graph()
        elapsed = time.time() - start
        log.info(f"[Graph] Built in {elapsed:.2f}s")
        save_graph(G)
        return G

    # Cache exists, check if we need an incremental update
    cached_ts = None
    if os.path.exists(TIMESTAMP_FILE):
        try:
            cached_ts = open(TIMESTAMP_FILE).read().strip()
        except Exception:
            pass
            
    current_ts = _get_db_timestamp()
    if cached_ts and current_ts and cached_ts != current_ts:
        from .builder import update_graph_incremental
        log.info(f"[Graph] Cache stale (DB changed from {cached_ts} to {current_ts}). Applying incremental update...")
        start = time.time()
        G = update_graph_incremental(G, cached_ts)
        elapsed = time.time() - start
        log.info(f"[Graph] Incremental update finished in {elapsed:.2f}s")
        save_graph(G)
        
    return G
