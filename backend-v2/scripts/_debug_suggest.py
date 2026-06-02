import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from api.report_suggest import _get_study_info, _build_search_query
from core.rag_engine import hybrid_search, dense_search

# Test study 37674 (CT, CHEST)
sid = 37674
s = _get_study_info(sid)
q = _build_search_query(s)
print(f"Study {sid}: query={q!r}")

results = hybrid_search(q, top_k=5, use_reranker=False)
print(f"Hybrid results: {len(results)}")

if not results:
    bp = s.get("body_part", "")
    body_simple = {"CHEST": "phổi ngực", "HEAD": "sọ não", "ABDOMEN": "bụng"}
    fq = body_simple.get(bp.strip().upper(), "chẩn đoán hình ảnh")
    print(f"Fallback dense query: {fq!r}")
    results = dense_search(fq, top_k=5)
    print(f"Dense results: {len(results)}")

for r in results[:3]:
    print(f"  #{r['report_id']} score={r.get('score',0):.3f} mod={r.get('modality')} conclusion={r.get('conclusion','')[:60]}")
