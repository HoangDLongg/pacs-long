"""
ab_benchmark.py — So sánh Vanilla vs Fine-tuned e5-large

Tách từ: embedding_finetuning/scripts/02_kaggle_finetune.py (STEP 4)
Chạy local: python scripts/ab_benchmark.py

Output: bảng so sánh + file JSON
"""

import json
import time
import numpy as np
from sentence_transformers import SentenceTransformer

# ============================================================
# BENCH queries (12 câu PACS-specific, copy từ 02_kaggle_finetune.py)
# ============================================================
BENCH = [
    ("tổn thương phổi kẽ", "Phổi hai bên kém sáng mờ kính rải rác. Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ."),
    ("bóng tim to trên phim ngực", "Bóng mờ tim to các cung tim rộng. Hình ảnh bóng tim to."),
    ("vôi hóa động mạch chủ", "Vôi hóa thành quai động mạch chủ. Phổi hai bên sáng đều."),
    ("ung thư gan HCC xơ gan", "Nốt giảm tỉ trọng thùy phải 35x30mm bắt thuốc mạnh. Nốt gan phải nghi HCC."),
    ("sỏi thận ứ nước", "Sỏi bể thận 18mm giãn đài bể thận. Sỏi bể thận phải kèm ứ nước độ II."),
    ("thoát vị đĩa đệm chèn ép rễ", "Thoát vị đĩa đệm L5-S1 chèn ép rễ S1 trái."),
    ("gãy lún đốt sống", "Giảm chiều cao thân đốt sống L1 gãy lún 40%."),
    ("u vú BI-RADS 5 ác tính", "Khối đặc bờ không đều 25x18mm. BI-RADS 5 rất nghi ngờ ác tính."),
    ("vi vôi hóa vú nghi ngờ", "Vi vôi hóa dạng đa hình. BI-RADS 4B nghi ngờ ác tính."),
    ("nang thận lành tính", "Nang đơn thuần thận trái 22mm. Bosniak I."),
    ("tràn dịch màng phổi", "Mờ tù góc sườn hoành phải. Tràn dịch màng phổi phải."),
    ("sỏi túi mật viêm mạn", "Sỏi túi mật 12mm thành dày. Sỏi túi mật kèm viêm mạn."),
]

NEGS = [
    "Gan bình thường nhu mô đồng nhất không bất thường.",
    "Phổi hai bên sáng đều bóng tim không to.",
    "Cong vẹo cột sống gai xương đa tầng.",
]


def benchmark(m, label=""):
    """Tính cosine similarity: positive vs negative (dùng e5 prefix)"""
    pos, neg = [], []
    for q, p in BENCH:
        qe = m.encode([f"query: {q}"], normalize_embeddings=True)[0]
        pe = m.encode([f"passage: {p}"], normalize_embeddings=True)[0]
        pos.append(float(np.dot(qe, pe)))
        for n in NEGS:
            ne = m.encode([f"passage: {n}"], normalize_embeddings=True)[0]
            neg.append(float(np.dot(qe, ne)))
    return {
        "label": label,
        "pos": round(np.mean(pos), 4),
        "neg": round(np.mean(neg), 4),
        "margin": round(np.mean(pos) - np.mean(neg), 4),
        "details": [round(s, 4) for s in pos],
    }


# ============================================================
# Retrieval benchmark (P@5, MRR, nDCG@10 trên 75 reports thật)
# ============================================================
def retrieval_benchmark(m, reports, label=""):
    """Chạy retrieval trên 75 reports thật, 12 queries."""
    # Build ground truth
    def find_ids(keyword):
        ids = []
        for r in reports:
            text = f"{r.get('findings','')} {r.get('conclusion','')}"
            if keyword.lower() in text.lower():
                ids.append(r["id"])
        return ids

    queries = []
    for kw, q, cat in [
        ("phổi kẽ", "tổn thương phổi dạng mờ kính rải rác", "chest"),
        ("tim to", "bóng tim to trên X-quang ngực", "chest"),
        ("vôi hóa", "vôi hóa thành quai động mạch chủ", "chest"),
        ("BI-RADS 5", "khối u vú nghi ngờ ác tính", "breast"),
        ("BI-RADS 3", "nốt đặc vú lành tính cần theo dõi", "breast"),
        ("HCC", "nốt gan nghi ung thư biểu mô", "abdomen"),
        ("sỏi", "sỏi thận gây giãn đài bể thận", "abdomen"),
        ("thoát vị", "thoát vị đĩa đệm cột sống", "spine"),
        ("thoái hóa", "thoái hóa cột sống đa tầng", "spine"),
        ("dịch màng phổi", "tràn dịch màng phổi", "chest"),
        ("BI-RADS 4", "vi vôi hóa nghi ác tính mammography", "breast"),
    ]:
        ids = find_ids(kw)
        if ids:
            queries.append({"query": q, "expected_ids": ids[:10], "category": cat})

    # Encode reports
    report_texts = [f"passage: {r['findings']} {r['conclusion']}" for r in reports]
    t0 = time.time()
    report_vecs = m.encode(report_texts, normalize_embeddings=True, show_progress_bar=False)
    encode_ms = (time.time() - t0) / len(report_texts) * 1000

    # Run queries
    all_p5, all_mrr, all_ndcg = [], [], []
    for q in queries:
        q_vec = m.encode([f"query: {q['query']}"], normalize_embeddings=True)[0]
        scores = [(r["id"], float(np.dot(q_vec, rv)))
                   for r, rv in zip(reports, report_vecs)]
        scores.sort(key=lambda x: x[1], reverse=True)
        rankings = [s[0] for s in scores]
        eid = q["expected_ids"]

        p5 = len([r for r in rankings[:5] if r in eid]) / min(5, len(eid))
        all_p5.append(p5)

        mrr = 0.0
        for i, rid in enumerate(rankings):
            if rid in eid:
                mrr = 1.0 / (i + 1)
                break
        all_mrr.append(mrr)

        dcg = sum(1.0/np.log2(i+2) for i, rid in enumerate(rankings[:10]) if rid in eid)
        idcg = sum(1.0/np.log2(i+2) for i in range(min(10, len(eid))))
        all_ndcg.append(dcg/idcg if idcg > 0 else 0)

    return {
        "label": label,
        "P@5": round(np.mean(all_p5), 3),
        "MRR": round(np.mean(all_mrr), 3),
        "nDCG@10": round(np.mean(all_ndcg), 3),
        "encode_ms": round(encode_ms, 1),
        "n_queries": len(queries),
    }


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    import os

    VANILLA = "intfloat/multilingual-e5-large"
    FINETUNED = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "embedding_finetuning", "models", "e5-large-medical-vn")

    # Load reports
    reports_path = os.path.join(os.path.dirname(__file__), "reports_data.json")
    with open(reports_path, "r", encoding="utf-8") as f:
        REPORTS = json.load(f)
    print(f"Loaded {len(REPORTS)} reports\n")

    # ── Model A: Vanilla ──
    print("=" * 65)
    print("  [A] Loading: multilingual-e5-large (vanilla)")
    print("=" * 65)
    t0 = time.time()
    m1 = SentenceTransformer(VANILLA)
    print(f"  Load time: {time.time()-t0:.1f}s")
    b1 = benchmark(m1, "vanilla")
    r1 = retrieval_benchmark(m1, REPORTS, "vanilla")

    # ── Model B: Fine-tuned ──
    print(f"\n{'=' * 65}")
    print(f"  [B] Loading: e5-large-medical-vn (fine-tuned)")
    print(f"  Path: {FINETUNED}")
    print("=" * 65)
    t0 = time.time()
    m2 = SentenceTransformer(FINETUNED)
    print(f"  Load time: {time.time()-t0:.1f}s")
    b2 = benchmark(m2, "fine-tuned")
    r2 = retrieval_benchmark(m2, REPORTS, "fine-tuned")

    # ── Results ──
    print(f"\n{'=' * 65}")
    print("  A/B BENCHMARK RESULTS")
    print(f"  Data: {len(REPORTS)} reports, 12 similarity + 11 retrieval queries")
    print("=" * 65)

    print(f"\n  1. Similarity Benchmark (12 PACS queries)")
    print(f"  {'Metric':<25} {'Vanilla':>10} {'Fine-tuned':>10} {'Delta':>10}")
    print(f"  {'-'*55}")
    print(f"  {'Positive Similarity':<25} {b1['pos']:>10.4f} {b2['pos']:>10.4f} {b2['pos']-b1['pos']:>+10.4f}")
    print(f"  {'Negative Similarity':<25} {b1['neg']:>10.4f} {b2['neg']:>10.4f} {b2['neg']-b1['neg']:>+10.4f}")
    print(f"  {'Margin':<25} {b1['margin']:>10.4f} {b2['margin']:>10.4f} {b2['margin']-b1['margin']:>+10.4f}")

    print(f"\n  2. Retrieval Benchmark ({r1['n_queries']} queries on {len(REPORTS)} reports)")
    print(f"  {'Metric':<25} {'Vanilla':>10} {'Fine-tuned':>10} {'Delta':>10}")
    print(f"  {'-'*55}")
    for k in ["P@5", "MRR", "nDCG@10"]:
        d = r2[k] - r1[k]
        pct = d / r1[k] * 100 if r1[k] > 0 else 0
        print(f"  {k:<25} {r1[k]:>10.3f} {r2[k]:>10.3f} {d:>+10.3f} ({pct:>+.1f}%)")
    print(f"  {'Encode (ms/doc)':<25} {r1['encode_ms']:>10.1f} {r2['encode_ms']:>10.1f}")

    print(f"\n  3. Per-query similarity")
    print(f"  {'Query':<42} {'Vanilla':>8} {'FT':>8} {'Diff':>8}")
    print(f"  {'-'*66}")
    for i, (q, _) in enumerate(BENCH):
        v = b1['details'][i]
        ft = b2['details'][i]
        marker = "↑" if ft > v else ("↓" if ft < v else "=")
        print(f"  {q[:41]:<42} {v:>8.4f} {ft:>8.4f} {ft-v:>+7.4f} {marker}")

    # Ship decision
    ndcg_delta_pct = (r2["nDCG@10"] - r1["nDCG@10"]) / r1["nDCG@10"] * 100 if r1["nDCG@10"] > 0 else 0
    print(f"\n  {'=' * 55}")
    if ndcg_delta_pct >= 5:
        print(f"  ✅ SHIP: nDCG@10 cải thiện {ndcg_delta_pct:+.1f}% (>= 5%)")
    elif ndcg_delta_pct >= 0:
        print(f"  ⚠️  MARGINAL: nDCG@10 {ndcg_delta_pct:+.1f}% (< 5%, cần thêm data)")
    else:
        print(f"  ❌ NO SHIP: nDCG@10 giảm {ndcg_delta_pct:.1f}%")
    print(f"  {'=' * 55}")

    # Save
    results = {
        "vanilla": {"similarity": b1, "retrieval": r1},
        "finetuned": {"similarity": b2, "retrieval": r2},
        "delta": {
            "margin": round(b2["margin"] - b1["margin"], 4),
            "nDCG@10": round(r2["nDCG@10"] - r1["nDCG@10"], 3),
            "P@5": round(r2["P@5"] - r1["P@5"], 3),
            "ship": ndcg_delta_pct >= 5,
        }
    }
    out_path = os.path.join(os.path.dirname(__file__), "ab_benchmark_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n  [SAVED] {out_path}")
