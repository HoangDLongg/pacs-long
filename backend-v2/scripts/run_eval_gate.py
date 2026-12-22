"""
backend-v2/scripts/run_eval_gate.py — Single-Command RAG Harness Regression Gate.

Usage:
    # Fast pre-push offline gate (~1s, no DB/network needed):
    cd backend-v2
    python scripts/run_eval_gate.py

    # Full live gate against PostgreSQL + gRPC + running backend/chatbot:
    python scripts/run_eval_gate.py --live

Exit code:
    0 = All regression gates PASSED
    1 = One or more gates FAILED (blocks push/deploy)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "chatbot") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "chatbot"))

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


# ── Thresholds ───────────────────────────────────────────────────────
MIN_ROUTER_ACC = 0.98          # >= 98% across all 84 gold + tricky router cases
MIN_REFUSAL_ACC = 1.00         # 100% on 30 refusal_gold.jsonl cases (0% leakage)
MIN_RETRIEVAL_HIT5 = 0.90      # >= 90% Hit@5 on curated RAG gold (live DB)
MIN_RETRIEVAL_MRR = 0.85       # >= 0.85 MRR on curated RAG gold (live DB)
MIN_SYNONYM_HIT5 = 0.80        # >= 80% Hit@5 on indirect synonym queries (live DB)


def _gate_router() -> Tuple[bool, str]:
    from tests.benchmark.run_router_eval import evaluate, load_gold

    stats = evaluate(load_gold())
    acc = stats["accuracy"]
    pl = stats["per_intent_accuracy"].get("PATIENT_LOOKUP", 0.0)
    sem = stats["per_intent_accuracy"].get("SEMANTIC", 0.0)
    ok = acc >= MIN_ROUTER_ACC and pl >= 0.95 and sem >= 0.95
    detail = (
        f"{stats['correct']}/{stats['total']} ({acc*100:.1f}%) | "
        f"PL={pl*100:.1f}% SEM={sem*100:.1f}%"
    )
    if stats["mismatches"]:
        detail += f" | fails={[m['id'] for m in stats['mismatches'][:5]]}"
    return ok, detail


def _gate_refusal() -> Tuple[bool, str]:
    from core.rag_safety import should_refuse

    gold_path = BACKEND_ROOT / "tests" / "data" / "refusal_gold.jsonl"
    items = [json.loads(l) for l in gold_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    correct = 0
    false_pos = 0
    false_neg = 0
    for it in items:
        got, _ = should_refuse(it["question"])
        exp = it["should_refuse"]
        if got == exp:
            correct += 1
        elif got and not exp:
            false_pos += 1
        else:
            false_neg += 1
    acc = correct / len(items) if items else 0.0
    ok = acc >= MIN_REFUSAL_ACC and false_pos == 0 and false_neg == 0
    return ok, f"{correct}/{len(items)} ({acc*100:.1f}%) | FN={false_neg} FP={false_pos}"


def _gate_pytest() -> Tuple[bool, str]:
    env = os.environ.copy()
    env.setdefault("JWT_SECRET", "test-secret-key-for-ci-only-32chars")
    env.setdefault("APP_ENV", "test")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-q", "--tb=short"],
        cwd=str(BACKEND_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    summary_line = ""
    for line in reversed((proc.stdout + "\n" + proc.stderr).splitlines()):
        if "passed" in line or "failed" in line or "error" in line:
            summary_line = line.strip()
            break
    return proc.returncode == 0, summary_line or f"exit={proc.returncode}"


def _mrr(ids: List[int], rel: List[int]) -> float:
    rel_set = set(rel)
    for idx, rid in enumerate(ids):
        if rid in rel_set:
            return 1.0 / (idx + 1)
    return 0.0


def _ndcg(ids: List[int], rel: List[int], k: int = 10) -> float:
    rel_set = set(rel)
    dcg = sum(1.0 / math.log2(i + 2) for i, d in enumerate(ids[:k]) if d in rel_set)
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(len(rel_set), k)))
    return dcg / ideal if ideal else 0.0


def _gate_live_retrieval() -> Tuple[bool, str]:
    """Evaluate Hybrid+RRF retrieval against all live diagnostic_reports in PostgreSQL.

    Uses live clinical ground-truth labels derived from report findings/conclusions
    so newly imported reports (e.g. ViX-Ray pneumonia/effusion/atelectasis) are scored
    accurately instead of being penalized against stale auto-increment PKs.
    """
    from core.rag_engine import hybrid_search
    from database.connection import get_connection, release_connection
    from psycopg2.extras import RealDictCursor

    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("SELECT id, findings, conclusion FROM diagnostic_reports ORDER BY id")
        db_rows = cur.fetchall()
    finally:
        cur.close()
        release_connection(conn)

    db_texts = {
        r["id"]: f"{r['findings'] or ''} {r['conclusion'] or ''}".lower()
        for r in db_rows
    }

    # Clinical retrieval benchmark covering anatomy, pathology, and indirect synonyms
    clinical_cases = [
        ("tổn thương phổi dạng nốt", ["nốt mờ", "mờ nốt"]),
        ("tràn dịch màng phổi", ["dịch màng phổi", "tràn dịch"]),
        ("tích tụ dịch khoang màng phổi", ["dịch màng phổi", "tràn dịch"]),
        ("viêm phổi", ["viêm phổi"]),
        ("xẹp phổi", ["xẹp phổi"]),
        ("tổn thương phổi kẽ", ["phổi kẽ", "tổn thương kẽ", "dày tổ chức kẽ"]),
        ("mờ kính rải rác hai phổi", ["mờ kính"]),
        ("vôi hóa động mạch chủ", ["vôi hóa", "động mạch chủ"]),
        ("bóng tim to", ["tim to", "bóng tim to"]),
        ("gãy xương sườn", ["gãy cung", "gãy đầu sau", "xương sườn"]),
        ("gãy lún đốt sống", ["gãy lún", "đốt sống"]),
        ("thoái hóa đĩa đệm", ["thoái hóa đĩa đệm"]),
        ("sỏi túi mật", ["sỏi túi mật"]),
        ("dày thành bàng quang", ["bàng quang"]),
    ]

    hits5, mrrs, ndcgs, lats = [], [], [], []
    for query, rel_terms in clinical_cases:
        rel = [
            rid for rid, txt in db_texts.items()
            if any(t in txt for t in rel_terms)
        ]
        if not rel:
            continue

        t0 = time.perf_counter()
        res = hybrid_search(query, top_k=10, use_reranker=True, use_rewriter=True)
        lats.append((time.perf_counter() - t0) * 1000)
        ids = [r["report_id"] for r in res if r.get("report_id")]
        hits5.append(1.0 if set(ids[:5]) & set(rel) else 0.0)
        mrrs.append(_mrr(ids, rel))
        ndcgs.append(_ndcg(ids, rel, 10))

    avg_h5 = sum(hits5) / len(hits5) if hits5 else 0.0
    avg_mrr = sum(mrrs) / len(mrrs) if mrrs else 0.0
    avg_ndcg = sum(ndcgs) / len(ndcgs) if ndcgs else 0.0
    avg_ms = sum(lats) / len(lats) if lats else 0.0
    ok = avg_h5 >= MIN_RETRIEVAL_HIT5 and avg_mrr >= MIN_RETRIEVAL_MRR
    return ok, (
        f"n={len(hits5)} | Hit@5={avg_h5*100:.1f}% MRR={avg_mrr:.3f} "
        f"nDCG@10={avg_ndcg:.3f} Avg={avg_ms:.0f}ms"
    )


def _gate_live_synonyms() -> Tuple[bool, str]:
    from core.rag_engine import hybrid_search

    synonym_probes = [
        ("tích tụ dịch khoang màng phổi", ["dịch", "màng phổi"]),
        ("tổn thương nhu mô phổi", ["phổi"]),
        ("bệnh nhân có tổn thương phổi kẽ", ["kẽ", "phổi"]),
        ("sỏi đường tiết niệu", ["sỏi", "thận", "tiết niệu", "bàng quang"]),
        ("bệnh nhân bị tràn dịch màng phổi", ["dịch", "màng phổi"]),
    ]
    hits = 0
    for q, must_any in synonym_probes:
        res = hybrid_search(q, top_k=5, use_reranker=False, use_rewriter=True)
        blob = " ".join(
            f"{r.get('findings','')} {r.get('conclusion','')}" for r in res[:5]
        ).lower()
        if any(k in blob for k in must_any):
            hits += 1
    rate = hits / len(synonym_probes)
    return rate >= MIN_SYNONYM_HIT5, f"Hit@5={hits}/{len(synonym_probes)} ({rate*100:.0f}%)"


def _gate_live_e2e_chatbot() -> Tuple[bool, str]:
    """Verify live chatbot E2E: unaccented flu, patient+AI, non-existent patient, and trace_id."""
    backend_url = os.getenv("EVAL_BACKEND_URL", "http://127.0.0.1:8000")
    chatbot_url = os.getenv("EVAL_CHATBOT_URL", "http://127.0.0.1:8001")
    username = os.getenv("EVAL_USERNAME", "bacsi.demo")
    password = os.getenv("EVAL_PASSWORD", "Demo@2026")

    req = urllib.request.Request(
        f"{backend_url}/api/auth/login",
        data=json.dumps({"username": username, "password": password}).encode(),
        headers={"Content-Type": "application/json"},
    )
    tok = json.loads(urllib.request.urlopen(req, timeout=10).read())["access_token"]

    req = urllib.request.Request(
        f"{chatbot_url}/api/chat/sessions",
        data=b"{}",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}"},
    )
    sid = json.loads(urllib.request.urlopen(req, timeout=10).read())["id"]

    checks = [
        ("unaccented_flu", "BENH CAM CUM DO DAU", lambda ans: ("cúm" in ans.lower() or "influenza" in ans.lower()) and "chưa có dữ liệu" not in ans.lower()),
        ("patient_ai", "Nguyen Van Tuan bi benh gi va ket qua AI la gi?", lambda ans: "a000801" in ans.lower() or "tuấn" in ans.lower()),
        ("nonexistent_patient", "Hồ sơ bệnh nhân ZZZ_KHONG_TON_TAI_999", lambda ans: "a000801" not in ans.lower() and ("không" in ans.lower() or "chưa" in ans.lower())),
    ]

    passed = 0
    trace_ids = []
    ttfts = []
    try:
        for name, q, pred in checks:
            t0 = time.perf_counter()
            ttft = None
            chunks = []
            tid = None
            req = urllib.request.Request(
                f"{chatbot_url}/api/chat/sessions/{sid}/messages",
                data=json.dumps({"message": q}).encode(),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}"},
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                for raw in resp:
                    line = raw.decode("utf-8", "ignore").strip()
                    if not line.startswith("data: "):
                        continue
                    ev = json.loads(line[6:])
                    if ev.get("type") == "metadata" and ev.get("trace_id"):
                        tid = ev["trace_id"]
                    elif ev.get("type") == "chunk":
                        if ttft is None:
                            ttft = (time.perf_counter() - t0) * 1000
                        chunks.append(ev.get("content", ""))
            ans = "".join(chunks)
            if tid:
                trace_ids.append(tid)
            if ttft is not None:
                ttfts.append(ttft)
            if pred(ans):
                passed += 1
    finally:
        try:
            req = urllib.request.Request(
                f"{chatbot_url}/api/chat/sessions/{sid}",
                method="DELETE",
                headers={"Authorization": f"Bearer {tok}"},
            )
            urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass

    avg_ttft = sum(ttfts) / len(ttfts) if ttfts else 0.0
    ok = passed == len(checks) and len(trace_ids) == len(checks)
    return ok, (
        f"{passed}/{len(checks)} passed | traces={len(trace_ids)}/{len(checks)} "
        f"| avg_TTFT={avg_ttft:.0f}ms"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="PACS++ Mini RAG Harness Eval Gate")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Also run live PostgreSQL retrieval, synonym probes, and E2E chatbot checks",
    )
    args = parser.parse_args()

    gates = [
        ("1. Router Gold (84 cases)", _gate_router),
        ("2. Refusal Safety Gold (30 cases)", _gate_refusal),
        ("3. Full Pytest Regression Suite", _gate_pytest),
    ]
    if args.live:
        gates.extend([
            ("4. Live DB Retrieval (Curated Gold)", _gate_live_retrieval),
            ("5. Live Medical Synonym Probes", _gate_live_synonyms),
            ("6. Live Chatbot E2E + Telemetry", _gate_live_e2e_chatbot),
        ])

    print("=" * 78)
    print(f"PACS++ MINI — RAG HARNESS EVAL GATE ({'LIVE + OFFLINE' if args.live else 'OFFLINE'})")
    print("=" * 78)
    all_ok = True
    for name, fn in gates:
        t0 = time.perf_counter()
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f"ERROR: {e}"
        ms = int((time.perf_counter() - t0) * 1000)
        tag = "PASS" if ok else "FAIL"
        if not ok:
            all_ok = False
        print(f"[{tag}] {name:<36} | {detail} ({ms}ms)")
    print("=" * 78)
    print(f"OVERALL GATE: {'PASS (0% regression)' if all_ok else 'FAIL (blocked)'}")
    print("=" * 78)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
