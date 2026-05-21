# Embedding Fine-tuning for PACS++

Fine-tune `intfloat/multilingual-e5-large` (1024d) trên dữ liệu y tế tiếng Việt.

> **Production model**: `intfloat/multilingual-e5-large`
> **Fine-tuned model**: `e5-large-medical-vn` (output sau training)

## Structure

```
embedding_finetuning/
├── scripts/
│   ├── 01_download_data.py           # Tải data từ HuggingFace
│   ├── 02_kaggle_finetune.py         # Fine-tune trên Kaggle GPU T4
│   └── finetune_notebook.py          # Backup notebook format
├── data/
│   ├── training_pairs_medical.json   # HuggingFace medical QA (6.4MB)
│   └── pacs_training_pairs.jsonl     # PACS-specific pairs (50 pairs)
├── models/                           # Fine-tuned models (gitignored)
└── README.md
```

## Quick Start

### 1. Chuẩn bị data

**PACS custom data** (`data/pacs_training_pairs.jsonl`):
- 50 cặp query → positive passage từ báo cáo X-quang thực tế
- Format: `{"query": "...", "positive": "..."}`
- Cover: phổi, gan, não, thận, xương, tim, vú, ổ bụng

**HuggingFace data** (auto-download trong script):
- `hungnm/vietnamese-medical-qa`: 9,335 QA pairs y tế tiếng Việt
- `quannguyen204/combined_medical_qa_dataset`: bổ sung

### 2. Fine-tune trên Kaggle

1. Vào [kaggle.com](https://kaggle.com) → New Notebook
2. Bật GPU **T4 x2** (16GB VRAM)
3. Upload `data/pacs_training_pairs.jsonl` vào Dataset
4. Cell đầu:
   ```python
   !pip install -q sentence-transformers datasets
   ```
5. Paste nội dung `scripts/02_kaggle_finetune.py` → Run All

**Config:**

| Param | Value | Lý do |
|-------|-------|-------|
| Base model | `intfloat/multilingual-e5-large` | Khớp production |
| Loss | `MultipleNegativesRankingLoss` | Tốt hơn ContrastiveLoss cho retrieval |
| Batch size | 16 | Max cho T4 16GB |
| Epochs | 3 | Overfitting > 3 trên small dataset |
| LR | 2e-5 | Standard cho full fine-tune |
| Warmup | 10% | Tránh catastrophic forgetting |

**Lưu ý e5**: Cần prefix `query:` và `passage:` cho training pairs. Script đã xử lý tự động.

### 3. Download + Tích hợp (Task 1.H)

```bash
# 1. Download model từ Kaggle Output panel
#    → Copy vào embedding_finetuning/models/e5-large-medical-vn/

# 2. Set .env
echo "EMBEDDING_MODEL=./embedding_finetuning/models/e5-large-medical-vn" >> backend-v2/.env

# 3. Verify model loads OK
cd backend-v2
python scripts/integrate_finetuned_model.py --model-path ../embedding_finetuning/models/e5-large-medical-vn

# 4. Re-embed reports (CẨN THẬN: drop index trước!)
python scripts/integrate_finetuned_model.py --re-embed

# 5. A/B benchmark
python -m tests.benchmark.run_rag_eval
```

### 4. A/B Benchmark

| Model | P@5 | nDCG@10 | Latency |
|-------|-----|---------|---------|
| e5-large vanilla | _baseline_ | _baseline_ | _baseline_ |
| e5-large-medical-vn | ? | ? | ? |

**Ship nếu**: delta ≥ 5% relative trên nDCG@10.

## Data Format

### PACS training pairs (`pacs_training_pairs.jsonl`)

```jsonl
{"query": "tổn thương phổi dạng nốt", "positive": "Nốt mờ nhỏ thùy trên phổi phải..."}
{"query": "viêm phổi cộng đồng", "positive": "Đám mờ đông đặc thùy dưới phổi phải..."}
```

**Cách thêm data mới:**
1. Lấy `findings + conclusion` từ báo cáo thực
2. Sinh query tự nhiên (bác sĩ sẽ hỏi gì?)
3. Thêm vào file JSONL
4. Re-run fine-tune

### Medical QA pairs (HuggingFace)

```json
{"question": "Viêm phổi có triệu chứng gì?", "answer": "Triệu chứng viêm phổi bao gồm..."}
```

- Source: Vinmec + eDoctor
- License: Apache-2.0

## Benchmark Metrics

Script `02_kaggle_finetune.py` tự động benchmark **12 PACS-specific queries** trước/sau:

- **Positive similarity**: cosine(query, relevant passage)
- **Negative similarity**: cosine(query, irrelevant passage)
- **Margin**: positive - negative (càng lớn càng tốt)

## Risk & Mitigation

| Risk | Mitigation |
|------|------------|
| Không cải thiện | Chỉ ship khi A/B ≥ 5% |
| Catastrophic forgetting | Warmup 10%, LR thấp |
| OOM trên T4 | Batch=16, use_amp=True |
| Stale data | Re-fine-tune khi corpus tăng > 2x |

## License

- Model base: MIT (intfloat/multilingual-e5-large)
- Training data: Apache-2.0 (HuggingFace datasets)
