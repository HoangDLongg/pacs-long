# PLAN: Tích hợp AI phân tích X-quang vào PACS RAG

## Mục tiêu

```
DICOM → AI Model (pretrained) → Phát hiện bệnh → Lưu DB → Chat RAG query
```

## Tổng quan

- **Không cần train model** - dùng TorchXRayVision pretrained
- **Không cần download data mới** - dùng DICOM có sẵn trong PACS
- **Xử lý được mọi loại DICOM** - CR, CT, MR, DX... (model chỉ cần pixel array)
- **Preprocessing tự động** - DICOM → pixel array → resize 224x224 → normalize → predict

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        PACS System                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐     ┌──────────────┐     ┌─────────────────┐ │
│  │ Upload DICOM │────▶│ AI Analysis  │────▶│ Store Results   │ │
│  │ (từ Orthanc) │     │ (TorchXRay)  │     │ (Database)      │ │
│  └──────────────┘     └──────────────┘     └────────┬────────┘ │
│                                                     │          │
│                                                     ▼          │
│  ┌──────────────┐     ┌──────────────┐     ┌─────────────────┐ │
│  │ User Chat    │────▶│ RAG Search   │────▶│ AI Results +    │ │
│  │ "A bị gì?"  │     │              │     │ Reports + DICOM │ │ │
│  └──────────────┘     └──────────────┘     └─────────────────┘ │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Xử lý nhiều loại DICOM

| Loại DICOM | Modality | Model xử lý được? | Ghi chú |
|---|---|---|---|
| X-quang ngực | CR, DX | ✅ Tốt nhất | Model được train cho CXR |
| CT ngực | CT | ✅ Được | Cần chọn slice phù hợp |
| MRI | MR | ⚠️ Hạn chế | Model không train cho MRI |
| Nhũ ảnh | MG | ⚠️ Hạn chế | Khác cấu trúc X-quang |
| Siêu âm | US | ❌ Không | Không phải X-ray |
| Nhãn khoa | XA | ❌ Không | Khác domain |

**Strategy:**
- CR/DX (X-quang): Auto analyze
- CT: Chọn 1 slice đại diện, analyze
- MR/US/MG: Skip AI analysis (không phù hợp)

---

## Phase 1: Foundation (1-2 ngày)

### 1.1 Cài dependencies

```txt
# requirements.txt (thêm)
torch>=2.0.0
torchxrayvision>=0.0.37
scikit-image>=0.21.0
```

```bash
cd backend-v2
pip install torch torchvision torchxrayvision scikit-image
```

### 1.2 Tạo DB table

```sql
-- migrations/create_ai_analysis.sql
CREATE TABLE IF NOT EXISTS ai_analysis (
    id SERIAL PRIMARY KEY,
    study_id INTEGER REFERENCES studies(id) ON DELETE CASCADE,
    dicom_instance_id VARCHAR(255),
    patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,

    -- AI Results
    findings JSONB NOT NULL,       -- [{"disease":"Pneumonia","disease_vn":"Viêm phổi","confidence":87.0,"severity":"high"}]
    all_scores JSONB,              -- {"Pneumonia":0.87,"Effusion":0.23,...}
    summary TEXT,                   -- "Kết quả phân tích AI: Viêm phổi: 87%..."

    -- Metadata
    model_name VARCHAR(100) DEFAULT 'densenet121-res224-all',
    modality VARCHAR(10),           -- CR, CT, MR...
    analyzed_by INTEGER REFERENCES users(id),
    analyzed_at TIMESTAMP DEFAULT NOW(),

    -- Status
    status VARCHAR(20) DEFAULT 'completed',  -- completed, error, skipped
    error_message TEXT,
    duration_ms INTEGER,

    UNIQUE(study_id, model_name)
);

CREATE INDEX IF NOT EXISTS idx_ai_study ON ai_analysis(study_id);
CREATE INDEX IF NOT EXISTS idx_ai_patient ON ai_analysis(patient_id);
CREATE INDEX IF NOT EXISTS idx_ai_date ON ai_analysis(analyzed_at DESC);
CREATE INDEX IF NOT EXISTS idx_ai_status ON ai_analysis(status);
```

### 1.3 Auto-migration trong main.py

```python
# Thêm vào run_auto_migrations()
("ai_analysis", """
    CREATE TABLE IF NOT EXISTS ai_analysis (
        id SERIAL PRIMARY KEY,
        study_id INTEGER REFERENCES studies(id) ON DELETE CASCADE,
        dicom_instance_id VARCHAR(255),
        patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
        findings JSONB NOT NULL,
        all_scores JSONB,
        summary TEXT,
        model_name VARCHAR(100) DEFAULT 'densenet121-res224-all',
        modality VARCHAR(10),
        analyzed_by INTEGER REFERENCES users(id),
        analyzed_at TIMESTAMP DEFAULT NOW(),
        status VARCHAR(20) DEFAULT 'completed',
        error_message TEXT,
        duration_ms INTEGER,
        UNIQUE(study_id, model_name)
    );
""")
```

### 1.4 Core AI module

**File: `core/ai_analysis.py`**

```python
"""
Chest X-ray analysis using TorchXRayVision pretrained model.
No training needed - use directly on DICOM images.
"""

import logging
import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass
from io import BytesIO

logger = logging.getLogger(__name__)

# Supported modalities for AI analysis
SUPPORTED_MODALITIES = {"CR", "DX"}  # X-quang
CT_MODALITIES = {"CT"}  # CT - analyze with caution
SKIP_MODALITIES = {"MR", "US", "MG", "XA", "PT", "NM"}  # Skip

# Vietnamese disease names
DISEASE_VN = {
    "Atelectasis": "Xẹp phổi",
    "Cardiomegaly": "Tim to",
    "Consolidation": "Đông đặc phổi",
    "Edema": "Phù phổi",
    "Effusion": "Tràn dịch màng phổi",
    "Emphysema": "Khí phế thũng",
    "Fibrosis": "Xơ phổi",
    "Hernia": "Thoát vị",
    "Infiltration": "Thâm nhiễm phổi",
    "Mass": "Khối u phổi",
    "Nodule": "Nốt phổi",
    "Pleural_Thickening": "Dày màng phổi",
    "Pneumonia": "Viêm phổi",
    "Pneumothorax": "Tràn khí màng phổi",
}

# Confidence thresholds per disease
THRESHOLDS = {
    "Pneumonia": 0.5,
    "Infiltration": 0.5,
    "Consolidation": 0.5,
    "Effusion": 0.5,
    "Atelectasis": 0.5,
    "Cardiomegaly": 0.5,
    "Nodule": 0.4,
    "Mass": 0.4,
    "Pneumothorax": 0.5,
    "Edema": 0.5,
    "Emphysema": 0.4,
    "Fibrosis": 0.4,
    "Pleural_Thickening": 0.4,
    "Hernia": 0.4,
}


@dataclass
class Finding:
    disease: str
    disease_vn: str
    confidence: float
    severity: str  # low, medium, high


@dataclass
class AnalysisResult:
    findings: List[Finding]
    all_scores: Dict[str, float]
    summary_vn: str
    model_name: str = "densenet121-res224-all"
    skipped: bool = False
    skip_reason: str = ""


class ChestXRayAnalyzer:
    """Singleton analyzer for chest X-ray images"""

    _instance: Optional["ChestXRayAnalyzer"] = None
    _model = None

    @classmethod
    def get_instance(cls) -> "ChestXRayAnalyzer":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        if ChestXRayAnalyzer._model is None:
            self._load_model()

    def _load_model(self):
        try:
            import torchxrayvision as xrv
            ChestXRayAnalyzer._model = xrv.models.DenseNet(
                weights="densenet121-res224-all"
            )
            ChestXRayAnalyzer._model.eval()
            logger.info("Loaded ChestXRay model: densenet121-res224-all")
        except ImportError:
            logger.error("torchxrayvision not installed")
            ChestXRayAnalyzer._model = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def should_analyze(self, modality: str) -> tuple[bool, str]:
        """Check if modality should be analyzed"""
        modality = modality.upper() if modality else ""
        if modality in SUPPORTED_MODALITIES:
            return True, ""
        if modality in CT_MODALITIES:
            return True, "CT - results may vary"
        if modality in SKIP_MODALITIES:
            return False, f"Modality {modality} not suitable for X-ray analysis"
        return True, "Unknown modality - analyzing anyway"

    def analyze_dicom(self, dicom_bytes: bytes) -> AnalysisResult:
        """Analyze DICOM image bytes"""
        if not self.is_loaded:
            raise RuntimeError("AI model not loaded")

        import pydicom
        import torch
        import torchxrayvision as xrv
        from skimage.transform import resize

        # Read DICOM
        ds = pydicom.dcmread(BytesIO(dicom_bytes))

        # Check modality
        modality = getattr(ds, 'Modality', '')
        should, reason = self.should_analyze(modality)
        if not should:
            return AnalysisResult(
                findings=[], all_scores={}, summary_vn="",
                skipped=True, skip_reason=reason
            )

        # Extract pixel array
        img = ds.pixel_array.astype(float)

        # Handle MONOCHROME1 (inverted)
        if hasattr(ds, 'PhotometricInterpretation'):
            if ds.PhotometricInterpretation == "MONOCHROME1":
                img = img.max() - img

        # Handle RGB (convert to grayscale)
        if len(img.shape) == 3:
            img = np.mean(img, axis=2)

        # Normalize to 0-255
        img = (img - img.min()) / (img.max() - img.min() + 1e-8) * 255

        # Resize to 224x224
        img = resize(img, (224, 224), anti_aliasing=True)
        img = xrv.utils.normalize(img, 255)

        # Predict
        with torch.no_grad():
            tensor = torch.tensor(img).unsqueeze(0).unsqueeze(0)
            preds = self._model(tensor)

        return self._parse_predictions(preds[0].tolist())

    def analyze_pixel_array(self, pixel_array: np.ndarray) -> AnalysisResult:
        """Analyze raw pixel array"""
        if not self.is_loaded:
            raise RuntimeError("AI model not loaded")

        import torch
        import torchxrayvision as xrv
        from skimage.transform import resize

        # Handle RGB
        if len(pixel_array.shape) == 3:
            pixel_array = np.mean(pixel_array, axis=2)

        img = resize(pixel_array, (224, 224), anti_aliasing=True)
        img = xrv.utils.normalize(img, 255)

        with torch.no_grad():
            tensor = torch.tensor(img).unsqueeze(0).unsqueeze(0)
            preds = self._model(tensor)

        return self._parse_predictions(preds[0].tolist())

    def _parse_predictions(self, scores_list: List[float]) -> AnalysisResult:
        if self._model is None:
            raise RuntimeError("Model not loaded")

        scores = {}
        findings = []

        for pathology, score in zip(self._model.pathologies, scores_list):
            scores[pathology] = round(score, 4)

            threshold = THRESHOLDS.get(pathology, 0.5)
            if score >= threshold:
                severity = "high" if score > 0.7 else "medium" if score > 0.5 else "low"
                findings.append(Finding(
                    disease=pathology,
                    disease_vn=DISEASE_VN.get(pathology, pathology),
                    confidence=round(score * 100, 1),
                    severity=severity,
                ))

        findings.sort(key=lambda x: x.confidence, reverse=True)
        summary = self._generate_summary_vn(findings)

        return AnalysisResult(
            findings=findings,
            all_scores=scores,
            summary_vn=summary,
        )

    def _generate_summary_vn(self, findings: List[Finding]) -> str:
        if not findings:
            return "Không phát hiện bất thường trên ảnh X-quang ngực."

        lines = ["Kết quả phân tích AI:"]
        for f in findings[:5]:
            lines.append(f"- {f.disease_vn}: {f.confidence}% ({f.severity})")

        if len(findings) > 5:
            lines.append(f"... và {len(findings) - 5} phát hiện khác")

        lines.append("\n⚠️ Kết quả tham khảo, cần bác sĩ xác nhận.")
        return "\n".join(lines)


def get_analyzer() -> ChestXRayAnalyzer:
    return ChestXRayAnalyzer.get_instance()
```

---

## Phase 2: API Layer (1 ngày)

### 2.1 API endpoints

**File: `api/ai_analysis.py`**

| Endpoint | Method | Mô tả |
|---|---|---|
| `/api/ai/analyze/{study_id}` | POST | Phân tích DICOM trong study |
| `/api/ai/results/{patient_id}` | GET | Lấy kết quả AI cho bệnh nhân |
| `/api/ai/stats` | GET | Thống kê AI analysis (admin) |
| `/api/ai/batch-analyze` | POST | Batch analyze nhiều study (admin) |

### 2.2 Register router

```python
# main.py
from api.ai_analysis import router as ai_router
app.include_router(ai_router)
```

---

## Phase 3: RAG Integration (1 ngày)

### 3.1 Patient handler

```python
# Thêm vào handlers/patient_handler.py

def _get_ai_summary(patient_id: int) -> Optional[str]:
    """Get latest AI analysis summary for patient"""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT summary FROM ai_analysis
            WHERE patient_id = %s AND status = 'completed'
            ORDER BY analyzed_at DESC LIMIT 1
        """, (patient_id,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        cur.close()
        release_connection(conn)

# Trong handle_patient_lookup, thêm:
# ai_summary = _get_ai_summary(patient_id)
# if ai_summary:
#     response_text += f"\n\n📊 **Kết quả AI phân tích:**\n{ai_summary}"
```

### 3.2 Semantic handler

```python
# Thêm AI results vào search context
# Khi search tìm thấy study → check có AI analysis không
# Nếu có → thêm vào context cho LLM summarize
```

### 3.3 New intent (optional)

```python
# intent_classifier.py - thêm intent mới
INTENT_AI_ANALYSIS = "AI_ANALYSIS"

# Patterns:
# "phân tích ảnh X-quang"
# "AI phát hiện bệnh gì"
# "kiểm tra ảnh CT"
```

---

## Phase 4: Frontend (1-2 ngày)

### 4.1 Nút AI trong Viewer

```jsx
// pages/Viewer/index.jsx - thêm nút "Phân tích AI"

<button onClick={handleAnalyzeAI} disabled={aiLoading}>
  {aiLoading ? 'Đang phân tích...' : '🤖 Phân tích AI'}
</button>

// Hiển thị kết quả
{aiResult && (
  <div className="ai-result-card">
    <h4>Kết quả AI</h4>
    {aiResult.findings?.map((f, i) => (
      <div key={i} className={`finding finding--${f.severity}`}>
        <span>{f.disease_vn}</span>
        <span>{f.confidence}%</span>
        <span className={`badge badge--${f.severity}`}>{f.severity}</span>
      </div>
    ))}
  </div>
)}
```

### 4.2 Admin AI tab

```jsx
// pages/Admin/index.jsx - thêm tab "AI Analysis"

// Stats: total analyses, disease distribution
// Table: recent analyses with results
```

### 4.3 Chat integration

```jsx
// Khi chat trả lời về bệnh nhân → hiển thị AI findings nếu có
// Format: 📊 Kết quả AI: Viêm phổi 87%, Thâm nhiễm 65%
```

---

## Phase 5: Testing (1 ngày)

### 5.1 Unit tests

```python
# tests/test_ai_analysis.py

def test_analyze_dicom():
    """Test analyze DICOM image"""
    analyzer = get_analyzer()
    with open("test_data/chest_xray.dcm", "rb") as f:
        result = analyzer.analyze_dicom(f.read())
    assert len(result.findings) > 0
    assert result.findings[0].confidence > 0

def test_modality_filter():
    """Test skip non-X-ray modalities"""
    analyzer = get_analyzer()
    should, reason = analyzer.should_analyze("MR")
    assert should == False

    should, reason = analyzer.should_analyze("CR")
    assert should == True

def test_api_analyze():
    """Test API endpoint"""
    response = client.post("/api/ai/analyze/1", headers=auth_headers)
    assert response.status_code == 200
    assert "findings" in response.json()
```

---

## Files cần tạo/sửa

```
backend-v2/
├── migrations/
│   └── create_ai_analysis.sql        ← NEW
├── core/
│   └── ai_analysis.py                ← NEW
├── api/
│   └── ai_analysis.py                ← NEW
├── handlers/
│   └── patient_handler.py            ← MODIFY (thêm AI summary)
├── main.py                           ← MODIFY (register router + migration)
├── requirements.txt                  ← MODIFY (thêm dependencies)
└── tests/
    └── test_ai_analysis.py           ← NEW

frontend-react/src/
├── pages/Viewer/
│   └── index.jsx                     ← MODIFY (thêm nút AI + kết quả)
├── pages/Admin/
│   └── index.jsx                     ← MODIFY (thêm AI stats tab)
└── styles/
    └── components.css                ← MODIFY (AI result styles)
```

---

## Dependencies mới

```bash
pip install torch torchvision torchxrayvision scikit-image
```

---

## Timeline

| Ngày | Phase | Tasks |
|---|---|---|
| Day 1 | Phase 1 | DB table, core AI module, auto-migration |
| Day 2 | Phase 2 | API endpoints (analyze, results, stats) |
| Day 3 | Phase 3 | RAG integration (patient handler, semantic handler) |
| Day 4-5 | Phase 4 | Frontend (Viewer nút AI, Admin tab, Chat) |
| Day 5 | Phase 5 | Testing, bug fixes |

---

## Risk & Mitigation

| Risk | Mitigation |
|---|---|
| Model quá lớn (>100MB) | Load 1 lần (singleton), cache trong memory |
| DICOM không có pixel array | Skip, log error |
| Modality không phải X-quang | Filter theo modality, skip MR/US/MG |
| Accuracy chỉ ~75-80% | Hiển thị disclaimer "tham khảo, cần bác sĩ xác nhận" |
| Slow inference (~1-2s) | Background task, cache kết quả |

---

## Ưu tiên hiển thị trong Chat

```
┌─────────────────────────────────────────────────────────┐
│  Ưu tiên 1: AI ANALYSIS (hiển thị trước trong Chat)     │
│  ├── "AI phát hiện: Viêm phổi 87%"                      │
│  ├── Nhanh, tự động, luôn có nếu DICOM tồn tại         │
│  └── Hiển thị kèm disclaimer                            │
│                                                         │
│  Ưu tiên 2: BÁO CÁO BÁC SĨ (nếu có)                    │
│  ├── Findings, Impression, Conclusion                   │
│  ├── Chẩn đoán chính thức                               │
│  └── Chi tiết mô tả tổn thương                         │
│                                                         │
│  Ưu tiên 3: DICOM METADATA                              │
│  ├── Modality, Body Part, Study Date                    │
│  └── Thông tin kỹ thuật                                 │
└─────────────────────────────────────────────────────────┘
```

### Response format mẫu

```
User: "Bệnh nhân Nguyễn Văn A bị bệnh gì?"

AI Response:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 Kết quả AI phân tích:
   - Viêm phổi: 87% (cao)
   - Thâm nhiễm: 65% (trung bình)
   - Tràn dịch: 23% (thấp)
   
   ⚠️ Kết quả AI chỉ mang tính tham khảo

📋 Báo cáo bác sĩ (nếu có):
   Kết luận: Viêm phổi thùy dưới phải. Thâm nhiễm lan tỏa.
   [BC #42 - BS. Trần Văn B - 15/05/2026]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### Logic ưu tiên trong code

```python
async def handle_patient_lookup(message, user_id, **kwargs):
    # Ưu tiên 1: AI Analysis (hiển thị trước)
    ai_summary = get_ai_summary(patient_id)
    
    # Ưu tiên 2: Báo cáo bác sĩ (nếu có)
    reports = find_reports(patient_id)
    
    # Build response
    response = ""
    
    if ai_summary:
        response += f"📊 Kết quả AI phân tích:\n{ai_summary}\n"
        response += "\n⚠️ Kết quả AI chỉ mang tính tham khảo\n"
    
    if reports:
        response += f"\n📋 Báo cáo bác sĩ:\n"
        for r in reports:
            response += f"- {r.findings} [BC #{r.id}]\n"
    
    if not ai_summary and not reports:
        response = "Chưa có dữ liệu phân tích cho bệnh nhân này."
    
    return response
```

### Khi nào dùng AI vs Báo cáo

| Tình huống | Hiển thị |
|---|---|
| Có cả AI + Báo cáo | AI trước, Báo cáo sau |
| Chỉ có AI | AI + disclaimer "chưa có báo cáo" |
| Chỉ có Báo cáo | Báo cáo bình thường |
| Không có gì | "Chưa có dữ liệu" |

---

## Notes

- Model TorchXRayVision đã train trên 100K+ ảnh X-quang từ nhiều nguồn
- Không cần fine-tune cho data VN vì features X-quang là universal
- Preprocessing tự động xử lý mọi loại DICOM (16-bit, 8-bit, RGB, grayscale)
- Kết quả lưu trong DB, query được từ Chat RAG
- **AI phân tích hiển thị trước trong Chat** (nhanh, tự động)
- Báo cáo bác sĩ hiển thị sau (nếu có, chi tiết hơn)
- Bác sĩ vẫn là người quyết định cuối cùng

---

## Implementation Status

### ✅ Completed
- [x] Plan document created
- [x] Database migration (`migrations/create_ai_analysis.sql`)
- [x] Auto-migration in `main.py`
- [x] AI Analysis module (`core/ai_analysis.py`)
  - Singleton model loading (DenseNet121)
  - DICOM preprocessing (resize, normalize)
  - Single image analysis
  - Series analysis (select representative slices)
  - Store/retrieve results from DB
  - Vietnamese disease name translation
  - Response formatting

### 📋 Next Steps
- [ ] Install dependencies: `pip install torch torchxrayvision scikit-image opencv-python`
- [ ] Create API endpoint (`api/ai_analysis.py`)
- [ ] Integrate into Chat handlers (`handlers/patient_handler.py`)
- [ ] Frontend: Show AI results in Chat (before doctor's report)
- [ ] Test with real DICOM data

### Quick Test
```python
# Test AI analysis
from core.ai_analysis import analyze_single_image, format_ai_response

result = analyze_single_image("path/to/xray.dcm")
print(format_ai_response(result['findings']))
```
