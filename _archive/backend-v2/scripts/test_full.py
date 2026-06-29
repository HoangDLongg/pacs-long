"""Full test: co dau + khong dau + latency"""
import sys, os, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
logging.basicConfig(level=logging.WARNING)

from core.embeddings import EmbeddingModel
EmbeddingModel.get_model()
from core.reranker import get_reranker, RERANK_ENABLED
if RERANK_ENABLED:
    get_reranker()

print("Models warm.\n")

from core.rag_engine import hybrid_search, dense_search, sparse_search

def test_query(label, q):
    t0 = time.perf_counter()
    dr = dense_search(q, top_k=3)
    t_d = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    sr = sparse_search(q, top_k=3)
    t_s = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    hr = hybrid_search(q, top_k=5)
    t_h = (time.perf_counter() - t0) * 1000

    print(f"[{label}] \"{q}\"")
    print(f"  Dense:  {len(dr)} results ({t_d:.0f}ms)" + (f" top={dr[0]['score']:.4f}" if dr else ""))
    print(f"  Sparse: {len(sr)} results ({t_s:.0f}ms)" + (f" top={sr[0]['score']:.4f}" if sr else ""))
    print(f"  Hybrid: {len(hr)} results ({t_h:.0f}ms)" + (f" top={hr[0]['score']:.4f}" if hr else ""))
    if hr:
        top = hr[0]
        print(f"    -> #{top['report_id']} | {(top.get('conclusion') or '')[:80]}")
    print()

pairs = [
    ("ton thuong phoi dang mo kinh", "CO DAU", "KHONG DAU"),
    ("bong tim to kem dich mang phoi", "CO DAU", "KHONG DAU"),
    ("thoat vi dia dem cot song", "CO DAU", "KHONG DAU"),
    ("viem phoi thuy phai", "CO DAU", "KHONG DAU"),
    ("gay xuong suon ben trai", "CO DAU", "KHONG DAU"),
]

vn_pairs = [
    ("tổn thương phổi dạng mờ kính", "CO DAU", "KHONG DAU"),
    ("bóng tim to kèm dịch màng phổi", "CO DAU", "KHONG DAU"),
    ("thoát vị đĩa đệm cột sống", "CO DAU", "KHONG DAU"),
    ("viêm phổi thùy phải", "CO DAU", "KHONG DAU"),
    ("gãy xương sườn bên trái", "CO DAU", "KHONG DAU"),
]

print("=" * 60)
print("  TEST 1: QUERIES CO DAU (Vietnamese diacritics)")
print("=" * 60)
for q, _, _ in vn_pairs:
    test_query("CO DAU", q)

print("=" * 60)
print("  TEST 2: QUERIES KHONG DAU (no diacritics)")
print("=" * 60)
for q, _, _ in pairs:
    test_query("KHONG DAU", q)

print("[DONE]")
