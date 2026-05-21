"""
02_kaggle_finetune.py — Fine-tune multilingual-e5-large cho PACS++

Task 1.G: Fine-tune embedding model production trên data y khoa VN.

QUAN TRỌNG: Production dùng intfloat/multilingual-e5-large (1024d).
  - e5 cần prefix "passage:" cho docs, "query:" cho queries.
  - Script cũ dùng BGE-M3 → SAI (lệch production). Script này đã sửa.

Setup:
  1. Kaggle → New Notebook → GPU T4 x2
  2. Upload data: embedding_finetuning/data/pacs_training_pairs.jsonl
  3. Cell đầu: !pip install -q sentence-transformers datasets
  4. Paste code → Run All (~30-45 phút)

Output:
  - Model: /kaggle/working/e5-large-medical-vn/
  - Results: /kaggle/working/finetune_results.json
  → Download cả 2 từ Output panel Kaggle
"""

# ============================================================
# !pip install -q sentence-transformers datasets
# ============================================================

import json
import time
import random
import os
import numpy as np
from pathlib import Path
import torch
from sentence_transformers import SentenceTransformer, InputExample, losses
from torch.utils.data import DataLoader

random.seed(42)
np.random.seed(42)

# ============================================================
# CONFIG — khớp production (intfloat/multilingual-e5-large)
# ============================================================
BASE_MODEL = "intfloat/multilingual-e5-large"   # ← production model
BATCH_SIZE = 4                                   # e5-large OOM ở 16 → dùng 4 + grad accum
GRAD_ACCUM = 4                                   # Effective batch = 4 * 4 = 16
EPOCHS = 3
WARMUP_RATIO = 0.1
LR = 2e-5
OUTPUT_PATH = "/kaggle/working/e5-large-medical-vn"

# ============================================================
# STEP 1: Load training data
# ============================================================
print("=" * 60)
print("  STEP 1: Load training data")
print("=" * 60)

# Ưu tiên: PACS training pairs (tự build từ báo cáo thực)
LOCAL_PACS = "/kaggle/input/pacs-training-data/pacs_training_pairs.jsonl"
LOCAL_MEDICAL = "/kaggle/input/pacs-training-data/training_pairs_medical.json"

raw_pairs = []

# Source 0: training_pairs_medical.json (đã tải trước — 7,506 pairs, format text1/text2)
if os.path.exists(LOCAL_MEDICAL):
    with open(LOCAL_MEDICAL, "r", encoding="utf-8") as f:
        data = json.load(f)
    for item in data:
        q = str(item.get("text1", "")).strip()
        p = str(item.get("text2", "")).strip()
        if 10 < len(q) < 500 and 20 < len(p) < 1000:
            raw_pairs.append((q, p[:500]))
    print(f"  training_pairs_medical.json: {len(raw_pairs)} pairs")

# Source 1: PACS custom data (50 pairs chuyên biệt X-quang)
if os.path.exists(LOCAL_PACS):
    count_before = len(raw_pairs)
    with open(LOCAL_PACS, "r", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line.strip())
            q = item.get("query", "").strip()
            p = item.get("positive", "").strip()
            if q and p:
                raw_pairs.append((q, p))
    print(f"  pacs_training_pairs.jsonl: {len(raw_pairs) - count_before} pairs")

# Source 2: HuggingFace medical QA (bổ sung)
try:
    from datasets import load_dataset
    ds1 = load_dataset("hungnm/vietnamese-medical-qa", split="train")
    print(f"  hungnm/vietnamese-medical-qa: {len(ds1)} rows")

    for item in ds1:
        q = str(item.get("question", "")).strip()
        a = str(item.get("answer", "")).strip()
        if 10 < len(q) < 500 and 20 < len(a) < 1000:
            raw_pairs.append((q, a[:500]))
except Exception as e:
    print(f"  HuggingFace data skip: {e}")

# Source 3: Combined dataset (nếu có)
try:
    ds2 = load_dataset("quannguyen204/combined_medical_qa_dataset", split="train")
    print(f"  combined_medical_qa: {len(ds2)} rows")
    for item in ds2:
        q = str(item.get("question", item.get("query", ""))).strip()
        a = str(item.get("answer", item.get("response", ""))).strip()
        if 10 < len(q) < 500 and 20 < len(a) < 1000:
            raw_pairs.append((q, a[:500]))
except Exception as e:
    print(f"  combined_medical_qa skip: {e}")

# Deduplicate
seen = set()
unique = []
for q, a in raw_pairs:
    key = q[:50]
    if key not in seen:
        seen.add(key)
        unique.append((q, a))
raw_pairs = unique
print(f"  Total unique pairs: {len(raw_pairs)}")

# ============================================================
# Build training examples
# e5 cần prefix: "query: ..." và "passage: ..."
# ============================================================
print(f"\n  Building training examples with e5 prefixes...")

train_examples = []

# MNR loss: (query, positive_passage) — NO negatives needed, loss handles in-batch negatives
for q, p in raw_pairs:
    train_examples.append(InputExample(texts=[f"query: {q}", f"passage: {p}"]))

random.shuffle(train_examples)

# 90/10 split
split_idx = int(len(train_examples) * 0.9)
train_data = train_examples[:split_idx]
eval_data = train_examples[split_idx:]
print(f"  Train: {len(train_data)}, Eval: {len(eval_data)}")

# ============================================================
# STEP 2: Load model + Benchmark BEFORE
# ============================================================
print(f"\n{'=' * 60}")
print(f"  STEP 2: Load {BASE_MODEL} + Benchmark BEFORE")
print("=" * 60)

model = SentenceTransformer(BASE_MODEL)
print(f"  Model: {BASE_MODEL}")
print(f"  Embedding dim: {model.get_sentence_embedding_dimension()}")

# Medical benchmark queries (PACS-specific)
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


def benchmark(m):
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
        "pos": round(np.mean(pos), 4),
        "neg": round(np.mean(neg), 4),
        "margin": round(np.mean(pos) - np.mean(neg), 4),
        "details": [round(s, 4) for s in pos],
    }


before = benchmark(model)
print(f"  Positive sim: {before['pos']}")
print(f"  Negative sim: {before['neg']}")
print(f"  Margin:       {before['margin']}")

# ============================================================
# STEP 3: Fine-tune with MultipleNegativesRankingLoss
# ============================================================
print(f"\n{'=' * 60}")
print(f"  STEP 3: Fine-tune ({len(train_data)} pairs, {EPOCHS} epochs)")
print(f"  Loss: MultipleNegativesRankingLoss (in-batch negatives)")
print(f"  LR={LR}, Batch={BATCH_SIZE}")
print("=" * 60)

total_params = sum(p.numel() for p in model.parameters())
print(f"  Total params: {total_params:,}")

loader = DataLoader(train_data, shuffle=True, batch_size=BATCH_SIZE)

# MNR loss: tốt hơn ContrastiveLoss cho embedding retrieval
loss_fn = losses.MultipleNegativesRankingLoss(model=model)
warmup = int(len(loader) * EPOCHS * WARMUP_RATIO)

print(f"  Batch size: {BATCH_SIZE} x {GRAD_ACCUM} accum = {BATCH_SIZE * GRAD_ACCUM} effective")
print(f"  Batches/epoch: {len(loader)}")
print(f"  Total steps: {len(loader) * EPOCHS // GRAD_ACCUM}")
print(f"  Warmup: {warmup}")

t0 = time.time()
model.fit(
    train_objectives=[(loader, loss_fn)],
    epochs=EPOCHS,
    warmup_steps=warmup,
    optimizer_params={"lr": LR},
    output_path=None,                    # Không save trong lúc train (hết disk)
    save_best_model=False,
    show_progress_bar=True,
    use_amp=torch.cuda.is_available(),
)
train_min = (time.time() - t0) / 60
print(f"\n  Training done in {train_min:.1f} minutes")

# Dọn disk + giải phóng RAM trước khi save
import gc, shutil
del loader, loss_fn
gc.collect()
model.to("cpu")
if torch.cuda.is_available():
    torch.cuda.empty_cache()
gc.collect()

# Dọn checkpoints cũ (nếu còn)
for d in ["/kaggle/working/checkpoints", OUTPUT_PATH]:
    if os.path.exists(d):
        shutil.rmtree(d)

# Save 1: torch.save — chỉ 1 file, nhẹ nhất
torch.save(model.state_dict(), "/kaggle/working/e5_finetuned_weights.pt")
print("  ✅ Weights saved: e5_finetuned_weights.pt")

# Save 2: full model (dùng pickle thay safetensors — nhỏ hơn)
try:
    model.save(OUTPUT_PATH, safe_serialization=False)
    print(f"  ✅ Full model saved: {OUTPUT_PATH}")
except Exception as e:
    print(f"  ⚠️ model.save() failed: {e}")
    print("  → Dùng e5_finetuned_weights.pt")

# ============================================================
# STEP 4: Benchmark AFTER
# ============================================================
print(f"\n{'=' * 60}")
print("  STEP 4: Benchmark AFTER fine-tune")
print("=" * 60)

# model.fit() với save_best_model=True đã lưu model vào OUTPUT_PATH
# Không cần model.save() lần nữa (gây crash RAM)

# Lưu count trước khi xóa
train_count = len(train_data)

# Giải phóng toàn bộ memory
del loader, loss_fn, train_data, train_examples
if torch.cuda.is_available():
    torch.cuda.empty_cache()
import gc; gc.collect()

print("  Loading fine-tuned model from disk (CPU)...")
model_ft = SentenceTransformer(OUTPUT_PATH, device="cpu")

after = benchmark(model_ft)
print(f"  Positive sim: {after['pos']}")
print(f"  Negative sim: {after['neg']}")
print(f"  Margin:       {after['margin']}")

# ============================================================
# STEP 5: Results
# ============================================================
print(f"\n{'=' * 60}")
print("  RESULTS: Before vs After Fine-tune")
print("=" * 60)
print(f"  Model: {BASE_MODEL}")
print(f"  Loss: MultipleNegativesRankingLoss")
print(f"  Data: {len(train_data)} medical QA pairs (Vietnamese)")
print(f"  Config: LR={LR}, Epochs={EPOCHS}, Batch={BATCH_SIZE}")
print()
print(f"{'Metric':<25} {'Before':>8} {'After':>8} {'Change':>8}")
print("-" * 50)
print(f"{'Positive Similarity':<25} {before['pos']:>8.4f} {after['pos']:>8.4f} {after['pos']-before['pos']:>+8.4f}")
print(f"{'Negative Similarity':<25} {before['neg']:>8.4f} {after['neg']:>8.4f} {after['neg']-before['neg']:>+8.4f}")
print(f"{'Margin':<25} {before['margin']:>8.4f} {after['margin']:>8.4f} {after['margin']-before['margin']:>+8.4f}")
print(f"{'Training Time':<25} {'':>8} {train_min:>7.1f}m")

print(f"\nPer-query positive similarity:")
print(f"{'Query':<40} {'Before':>8} {'After':>8} {'Δ':>8}")
print("-" * 65)
for i, (q, _) in enumerate(BENCH):
    b = before['details'][i]
    a = after['details'][i]
    marker = "↑" if a > b else ("↓" if a < b else "=")
    print(f"{q[:39]:<40} {b:>8.4f} {a:>8.4f} {a-b:>+7.4f} {marker}")

# Save results
results = {
    "base_model": BASE_MODEL,
    "method": "Full Fine-tune + MNR Loss",
    "train_pairs": train_count,
    "epochs": EPOCHS,
    "lr": LR,
    "batch_size": BATCH_SIZE,
    "train_min": round(train_min, 1),
    "before": before,
    "after": after,
    "improvement": {
        "pos": round(after['pos'] - before['pos'], 4),
        "neg": round(after['neg'] - before['neg'], 4),
        "margin": round(after['margin'] - before['margin'], 4),
    }
}

with open("/kaggle/working/finetune_results.json", "w") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print(f"\n{'=' * 60}")
print(f"  Model saved: {OUTPUT_PATH}/")
print("  Results: /kaggle/working/finetune_results.json")
print()
print("  NEXT STEPS (Task 1.H):")
print("  1. Download model folder từ Kaggle Output")
print("  2. Copy vào embedding_finetuning/models/e5-large-medical-vn/")
print("  3. Set EMBEDDING_MODEL=./embedding_finetuning/models/e5-large-medical-vn trong .env")
print("  4. Re-embed: python scripts/embed_existing.py")
print("  5. A/B benchmark: python -m tests.benchmark.run_rag_eval")
print("=" * 60)
