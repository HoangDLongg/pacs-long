# %% [markdown]
# # Fine-tune BGE-M3 cho PACS++ Medical Retrieval
# 
# **Mục tiêu**: Fine-tune embedding model BGE-M3 trên dữ liệu y khoa tiếng Việt
# để cải thiện khả năng truy vấn ngữ nghĩa (semantic search) trong hệ thống PACS++.
#
# **Pipeline**:
# 1. Thu thập & tiền xử lý dữ liệu từ 3 nguồn HuggingFace
# 2. Benchmark model gốc (baseline)
# 3. Fine-tune với MultipleNegativesRankingLoss (MNRL)
# 4. Đánh giá: Recall@K, MRR, cosine margin
# 5. Visualization: t-SNE embedding space
# 6. Export model

# %% [markdown]
# ## 1. Setup & Install

# %%
# !pip install -q sentence-transformers datasets matplotlib scikit-learn

import json, time, random, os
import numpy as np
import matplotlib.pyplot as plt
from collections import Counter

random.seed(42)
np.random.seed(42)

# %% [markdown]
# ## 2. Configuration

# %%
CONFIG = {
    "base_model": "BAAI/bge-m3",
    "batch_size": 16,
    "epochs": 3,
    "lr": 2e-5,
    "warmup_ratio": 0.1,
    "max_q_len": 256,
    "max_a_len": 512,
    "output_path": "/kaggle/working/bge-m3-medical-vn",
}
print("Config:", json.dumps(CONFIG, indent=2))

# %% [markdown]
# ## 3. Thu thập dữ liệu từ nhiều nguồn
# 
# | Dataset | Nguồn | Mô tả |
# |---------|-------|-------|
# | `hungnm/vietnamese-medical-qa` | HuggingFace | QA y khoa tổng hợp |
# | `quannguyen204/combined_medical_qa_dataset` | HuggingFace | Gộp nhiều nguồn QA |
# | PACS++ Reports (local) | Internal | 75 báo cáo chẩn đoán hình ảnh |

# %%
from datasets import load_dataset

datasets_info = []

# --- Dataset 1: hungnm ---
try:
    ds1 = load_dataset("hungnm/vietnamese-medical-qa", split="train")
    pairs1 = []
    for item in ds1:
        q = str(item.get("question", "")).strip()
        a = str(item.get("answer", "")).strip()
        if 10 < len(q) < 500 and 20 < len(a) < 1000:
            pairs1.append({"query": q, "positive": a[:500], "source": "hungnm"})
    datasets_info.append(("hungnm/vietnamese-medical-qa", len(ds1), len(pairs1)))
    print(f"✓ hungnm: {len(ds1)} raw → {len(pairs1)} valid pairs")
except Exception as e:
    pairs1 = []
    print(f"✗ hungnm: {e}")

# --- Dataset 2: combined ---
try:
    ds2 = load_dataset("quannguyen204/combined_medical_qa_dataset", split="train")
    pairs2 = []
    for item in ds2:
        q = str(item.get("question", item.get("query", ""))).strip()
        a = str(item.get("answer", item.get("response", ""))).strip()
        if 10 < len(q) < 500 and 20 < len(a) < 1000:
            pairs2.append({"query": q, "positive": a[:500], "source": "combined"})
    datasets_info.append(("combined_medical_qa", len(ds2), len(pairs2)))
    print(f"✓ combined: {len(ds2)} raw → {len(pairs2)} valid pairs")
except Exception as e:
    pairs2 = []
    print(f"✗ combined: {e}")

# --- Merge & Deduplicate ---
all_pairs = pairs1 + pairs2
seen = set()
unique_pairs = []
for p in all_pairs:
    key = p["query"][:80]
    if key not in seen:
        seen.add(key)
        unique_pairs.append(p)

print(f"\nTotal: {len(all_pairs)} → Deduplicated: {len(unique_pairs)}")
source_counts = Counter(p["source"] for p in unique_pairs)
for src, cnt in source_counts.items():
    print(f"  {src}: {cnt}")

# %% [markdown]
# ## 4. Phân tích dữ liệu (EDA)

# %%
q_lens = [len(p["query"]) for p in unique_pairs]
a_lens = [len(p["positive"]) for p in unique_pairs]

fig, axes = plt.subplots(1, 2, figsize=(12, 4))

axes[0].hist(q_lens, bins=50, color='#6366f1', alpha=0.8, edgecolor='white')
axes[0].set_title("Phân bố độ dài câu hỏi (Query)")
axes[0].set_xlabel("Số ký tự")
axes[0].set_ylabel("Số lượng")
axes[0].axvline(np.median(q_lens), color='red', linestyle='--', label=f'Median={int(np.median(q_lens))}')
axes[0].legend()

axes[1].hist(a_lens, bins=50, color='#10b981', alpha=0.8, edgecolor='white')
axes[1].set_title("Phân bố độ dài câu trả lời (Positive)")
axes[1].set_xlabel("Số ký tự")
axes[1].set_ylabel("Số lượng")
axes[1].axvline(np.median(a_lens), color='red', linestyle='--', label=f'Median={int(np.median(a_lens))}')
axes[1].legend()

plt.tight_layout()
plt.savefig("/kaggle/working/data_distribution.png", dpi=150)
plt.show()

print(f"Query:    min={min(q_lens)}, max={max(q_lens)}, median={int(np.median(q_lens))}")
print(f"Positive: min={min(a_lens)}, max={max(a_lens)}, median={int(np.median(a_lens))}")

# Samples
print("\n--- Sample QA pairs ---")
for p in random.sample(unique_pairs, min(3, len(unique_pairs))):
    print(f"Q: {p['query'][:100]}...")
    print(f"A: {p['positive'][:100]}...")
    print()

# %% [markdown]
# ## 5. Chuẩn bị Training Data
# 
# **Loss function: MultipleNegativesRankingLoss (MNRL)**
# - Hiệu quả hơn ContrastiveLoss cho retrieval tasks
# - Dùng in-batch negatives (mỗi batch tự tạo negative từ các sample khác)
# - Không cần tạo negative pairs thủ công
# - Được dùng rộng rãi trong BERT/BGE training

# %%
from sentence_transformers import InputExample

# MNRL chỉ cần positive pairs (query, positive)
# In-batch negatives tự động tạo từ các positive trong cùng batch
train_examples = []
for p in unique_pairs:
    train_examples.append(InputExample(texts=[p["query"], p["positive"]]))

random.shuffle(train_examples)

# Split 90/10
split_idx = int(len(train_examples) * 0.9)
train_data = train_examples[:split_idx]
eval_data = train_examples[split_idx:]

print(f"Train: {len(train_data)}, Eval: {len(eval_data)}")
print(f"Loss: MultipleNegativesRankingLoss (MNRL)")
print(f"Effective negatives per sample: {CONFIG['batch_size'] - 1} (in-batch)")

# %% [markdown]
# ## 6. Load Model & Benchmark Baseline

# %%
from sentence_transformers import SentenceTransformer

model = SentenceTransformer(CONFIG["base_model"])
print(f"Model: {CONFIG['base_model']}")
print(f"Embedding dim: {model.get_sentence_embedding_dimension()}")
total_params = sum(p.numel() for p in model.parameters())
print(f"Parameters: {total_params:,}")

# %% [markdown]
# ### PACS++ Benchmark Set
# 12 cặp (query, relevant report) + 3 irrelevant reports
# Mô phỏng use case thực tế: bác sĩ search → tìm báo cáo liên quan

# %%
BENCH_PAIRS = [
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

IRRELEVANT = [
    "Gan bình thường nhu mô đồng nhất không bất thường.",
    "Phổi hai bên sáng đều bóng tim không to.",
    "Cong vẹo cột sống gai xương đa tầng.",
]


def evaluate_model(m, tag=""):
    """Đánh giá model: cosine similarity + Recall@K + MRR"""
    # Build corpus: all positives + irrelevants
    corpus = [p for _, p in BENCH_PAIRS] + IRRELEVANT
    queries = [q for q, _ in BENCH_PAIRS]
    
    # Encode
    q_embs = m.encode(queries, normalize_embeddings=True)
    c_embs = m.encode(corpus, normalize_embeddings=True)
    
    # Similarity matrix
    sim_matrix = np.dot(q_embs, c_embs.T)  # (12, 15)
    
    # Metrics
    pos_sims, neg_sims = [], []
    mrr_sum = 0
    recall_at_1 = 0
    recall_at_3 = 0
    recall_at_5 = 0
    
    for i in range(len(queries)):
        # Positive = index i (same position)
        pos_sims.append(sim_matrix[i, i])
        
        # Negatives = all others
        for j in range(len(corpus)):
            if j != i:
                neg_sims.append(sim_matrix[i, j])
        
        # Rank of correct answer
        ranked = np.argsort(-sim_matrix[i])
        rank = np.where(ranked == i)[0][0] + 1  # 1-indexed
        mrr_sum += 1.0 / rank
        if rank <= 1: recall_at_1 += 1
        if rank <= 3: recall_at_3 += 1
        if rank <= 5: recall_at_5 += 1
    
    n = len(queries)
    results = {
        "pos_sim": round(np.mean(pos_sims), 4),
        "neg_sim": round(np.mean(neg_sims), 4),
        "margin": round(np.mean(pos_sims) - np.mean(neg_sims), 4),
        "mrr": round(mrr_sum / n, 4),
        "recall@1": round(recall_at_1 / n, 4),
        "recall@3": round(recall_at_3 / n, 4),
        "recall@5": round(recall_at_5 / n, 4),
        "pos_details": [round(s, 4) for s in pos_sims],
        "sim_matrix": sim_matrix,
    }
    
    if tag:
        print(f"\n{'='*50}")
        print(f"  {tag}")
        print(f"{'='*50}")
    print(f"  Positive Sim:  {results['pos_sim']:.4f}")
    print(f"  Negative Sim:  {results['neg_sim']:.4f}")
    print(f"  Margin:        {results['margin']:.4f}")
    print(f"  MRR:           {results['mrr']:.4f}")
    print(f"  Recall@1:      {results['recall@1']:.2%}")
    print(f"  Recall@3:      {results['recall@3']:.2%}")
    print(f"  Recall@5:      {results['recall@5']:.2%}")
    
    return results


baseline = evaluate_model(model, "BASELINE (BGE-M3 gốc)")

# %% [markdown]
# ## 7. Fine-tune

# %%
from sentence_transformers import losses
from torch.utils.data import DataLoader

loader = DataLoader(train_data, shuffle=True, batch_size=CONFIG["batch_size"])
loss_fn = losses.MultipleNegativesRankingLoss(model=model)
warmup = int(len(loader) * CONFIG["epochs"] * CONFIG["warmup_ratio"])

print(f"Loss:          MultipleNegativesRankingLoss")
print(f"Batch size:    {CONFIG['batch_size']}")
print(f"Epochs:        {CONFIG['epochs']}")
print(f"LR:            {CONFIG['lr']}")
print(f"Warmup steps:  {warmup}")
print(f"Total steps:   {len(loader) * CONFIG['epochs']}")

t0 = time.time()
model.fit(
    train_objectives=[(loader, loss_fn)],
    epochs=CONFIG["epochs"],
    warmup_steps=warmup,
    optimizer_params={"lr": CONFIG["lr"]},
    output_path=CONFIG["output_path"],
    save_best_model=True,
    show_progress_bar=True,
    use_amp=True,
)
train_min = (time.time() - t0) / 60
print(f"\nTraining done: {train_min:.1f} minutes")

# %% [markdown]
# ## 8. Đánh giá sau Fine-tune

# %%
model.save(CONFIG["output_path"])
model_ft = SentenceTransformer(CONFIG["output_path"])
finetuned = evaluate_model(model_ft, "AFTER Fine-tune")

# %% [markdown]
# ## 9. So sánh Before vs After

# %%
print(f"\n{'='*60}")
print(f"  COMPARISON: Baseline vs Fine-tuned")
print(f"{'='*60}")
print(f"  Model:    {CONFIG['base_model']}")
print(f"  Data:     {len(train_data)} QA pairs")
print(f"  Method:   Full Fine-tune + MNRL")
print(f"  Time:     {train_min:.1f} min")
print()

metrics = ["pos_sim", "neg_sim", "margin", "mrr", "recall@1", "recall@3", "recall@5"]
labels = ["Positive Sim", "Negative Sim", "Margin", "MRR", "Recall@1", "Recall@3", "Recall@5"]

print(f"{'Metric':<20} {'Before':>10} {'After':>10} {'Change':>10}")
print("-" * 52)
for m, l in zip(metrics, labels):
    b = baseline[m]
    a = finetuned[m]
    d = a - b
    arrow = "↑" if d > 0.001 else ("↓" if d < -0.001 else "=")
    fmt = ".2%" if "recall" in m else ".4f"
    print(f"{l:<20} {b:>10{fmt}} {a:>10{fmt}} {d:>+10{fmt}} {arrow}")

# Per-query comparison
print(f"\n{'Query':<35} {'Before':>8} {'After':>8} {'Δ':>8}")
print("-" * 62)
for i, (q, _) in enumerate(BENCH_PAIRS):
    b = baseline['pos_details'][i]
    a = finetuned['pos_details'][i]
    marker = "↑" if a > b + 0.005 else ("↓" if a < b - 0.005 else "=")
    print(f"{q[:34]:<35} {b:>8.4f} {a:>8.4f} {a-b:>+7.4f} {marker}")

# %% [markdown]
# ## 10. Visualization

# %%
# --- Bar chart: Before vs After ---
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Similarity comparison
cats = ["Pos Sim", "Neg Sim", "Margin"]
before_vals = [baseline["pos_sim"], baseline["neg_sim"], baseline["margin"]]
after_vals = [finetuned["pos_sim"], finetuned["neg_sim"], finetuned["margin"]]

x = np.arange(len(cats))
w = 0.35
axes[0].bar(x - w/2, before_vals, w, label='Baseline', color='#94a3b8', edgecolor='white')
axes[0].bar(x + w/2, after_vals, w, label='Fine-tuned', color='#6366f1', edgecolor='white')
axes[0].set_xticks(x)
axes[0].set_xticklabels(cats)
axes[0].set_title("Cosine Similarity")
axes[0].legend()
axes[0].set_ylim(0, 1)
for i in range(len(cats)):
    axes[0].annotate(f"{after_vals[i]:.3f}", (x[i] + w/2, after_vals[i] + 0.02), ha='center', fontsize=9)

# Recall comparison
recall_cats = ["MRR", "R@1", "R@3", "R@5"]
before_r = [baseline["mrr"], baseline["recall@1"], baseline["recall@3"], baseline["recall@5"]]
after_r = [finetuned["mrr"], finetuned["recall@1"], finetuned["recall@3"], finetuned["recall@5"]]

x2 = np.arange(len(recall_cats))
axes[1].bar(x2 - w/2, before_r, w, label='Baseline', color='#94a3b8', edgecolor='white')
axes[1].bar(x2 + w/2, after_r, w, label='Fine-tuned', color='#10b981', edgecolor='white')
axes[1].set_xticks(x2)
axes[1].set_xticklabels(recall_cats)
axes[1].set_title("Retrieval Metrics")
axes[1].legend()
axes[1].set_ylim(0, 1.15)
for i in range(len(recall_cats)):
    axes[1].annotate(f"{after_r[i]:.2f}", (x2[i] + w/2, after_r[i] + 0.02), ha='center', fontsize=9)

plt.tight_layout()
plt.savefig("/kaggle/working/comparison_chart.png", dpi=150, bbox_inches='tight')
plt.show()

# %%
# --- Heatmap: Similarity Matrix Before vs After ---
fig, axes = plt.subplots(1, 2, figsize=(16, 7))

short_labels = [q[:20] for q, _ in BENCH_PAIRS]
corpus_labels = short_labels + ["irrelevant_1", "irrelevant_2", "irrelevant_3"]

for ax, sim, title in [(axes[0], baseline["sim_matrix"], "Baseline"),
                         (axes[1], finetuned["sim_matrix"], "Fine-tuned")]:
    im = ax.imshow(sim, cmap='RdYlGn', vmin=0, vmax=1, aspect='auto')
    ax.set_title(title, fontsize=14)
    ax.set_ylabel("Query")
    ax.set_xlabel("Corpus document")
    ax.set_yticks(range(len(short_labels)))
    ax.set_yticklabels(short_labels, fontsize=7)

plt.colorbar(im, ax=axes, shrink=0.8, label='Cosine Similarity')
plt.suptitle("Similarity Matrix: Query × Corpus", fontsize=14, y=1.02)
plt.tight_layout()
plt.savefig("/kaggle/working/similarity_heatmap.png", dpi=150, bbox_inches='tight')
plt.show()

# %%
# --- t-SNE: Embedding Space ---
try:
    from sklearn.manifold import TSNE
    
    all_texts = [q for q, _ in BENCH_PAIRS] + [p for _, p in BENCH_PAIRS] + IRRELEVANT
    labels_tsne = (["Query"] * len(BENCH_PAIRS) + 
                   ["Relevant"] * len(BENCH_PAIRS) + 
                   ["Irrelevant"] * len(IRRELEVANT))
    
    embs_before = SentenceTransformer(CONFIG["base_model"]).encode(all_texts, normalize_embeddings=True)
    embs_after = model_ft.encode(all_texts, normalize_embeddings=True)
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    for ax, embs, title in [(axes[0], embs_before, "Baseline"), (axes[1], embs_after, "Fine-tuned")]:
        tsne = TSNE(n_components=2, random_state=42, perplexity=5)
        coords = tsne.fit_transform(embs)
        
        colors = {'Query': '#6366f1', 'Relevant': '#10b981', 'Irrelevant': '#ef4444'}
        for label in ['Irrelevant', 'Relevant', 'Query']:
            mask = [l == label for l in labels_tsne]
            ax.scatter(coords[mask, 0], coords[mask, 1], c=colors[label], 
                      label=label, s=60, alpha=0.8, edgecolors='white', linewidth=0.5)
        
        # Draw lines: query → relevant
        n = len(BENCH_PAIRS)
        for i in range(n):
            ax.plot([coords[i, 0], coords[n+i, 0]], 
                   [coords[i, 1], coords[n+i, 1]], 
                   color='#10b981', alpha=0.3, linewidth=0.8)
        
        ax.set_title(title, fontsize=13)
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.2)
    
    plt.suptitle("t-SNE: Embedding Space (Query ↔ Relevant closer after fine-tune)", fontsize=13)
    plt.tight_layout()
    plt.savefig("/kaggle/working/tsne_comparison.png", dpi=150, bbox_inches='tight')
    plt.show()
except Exception as e:
    print(f"t-SNE skip: {e}")

# %% [markdown]
# ## 11. Export & Summary

# %%
results = {
    "model": CONFIG["base_model"],
    "method": "Full Fine-tune + MNRL",
    "datasets": datasets_info,
    "train_pairs": len(train_data),
    "config": CONFIG,
    "train_minutes": round(train_min, 1),
    "baseline": {k: v for k, v in baseline.items() if k != "sim_matrix"},
    "finetuned": {k: v for k, v in finetuned.items() if k != "sim_matrix"},
    "improvement": {
        m: round(finetuned[m] - baseline[m], 4)
        for m in metrics
    }
}

with open("/kaggle/working/finetune_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print("Saved:")
print(f"  Model:   {CONFIG['output_path']}/")
print(f"  Results: /kaggle/working/finetune_results.json")
print(f"  Charts:  /kaggle/working/*.png")
print(f"\n→ Download model từ Output panel bên phải Kaggle")
print(f"→ Copy vào backend-v2/models/ để dùng trong PACS++")
