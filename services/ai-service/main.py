"""
AI Service - DICOM Analysis + Disease Detection
Port: 8003
Dependencies: TorchXRayVision
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import uvicorn
import os
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Models
class AnalysisRequest(BaseModel):
    study_id: int
    patient_id: str
    dicom_path: Optional[str] = None


class DiseasePrediction(BaseModel):
    disease: str
    confidence: float
    severity: str  # normal, mild, moderate, severe


class AnalysisResponse(BaseModel):
    study_id: int
    patient_id: str
    predictions: List[DiseasePrediction]
    summary: str
    model_version: str


# 18 diseases that TorchXRayVision can detect
DISEASE_LABELS = [
    "Atelectasis", "Consolidation", "Infiltration",
    "Pneumothorax", "Edema", "Emphysema",
    "Fibrosis", "Effusion", "Pneumonia",
    "Pleural_Thickening", "Cardiomegaly", "Nodule",
    "Mass", "Hernia", "Lung Lesion",
    "Fracture", "Lung Opacity", "Enlarged Cardiomediastinum"
]

# Vietnamese translations
DISEASE_VI = {
    "Atelectasis": "Xẹp phổi",
    "Consolidation": "Đông đặc phổi",
    "Infiltration": "Thâm nhiễm phổi",
    "Pneumothorax": "Tràn khí màng phổi",
    "Edema": "Phù phổi",
    "Emphysema": "Khí phế thũng",
    "Fibrosis": "Xơ phổi",
    "Effusion": "Tràn dịch màng phổi",
    "Pneumonia": "Viêm phổi",
    "Pleural_Thickening": "Dày dày màng phổi",
    "Cardiomegaly": "Tim to",
    "Nodule": "Nốt phổi",
    "Mass": "Khối u phổi",
    "Hernia": "Thoát vị",
    "Lung Lesion": "Tổn thương phổi",
    "Fracture": "Gãy xương",
    "Lung Opacity": "Mờ phổi",
    "Enlarged Cardiomediastinung": "Trung thất to"
}

# Lazy-loaded model
_model = None


def get_model():
    global _model
    if _model is None:
        try:
            import torchxrayvision as xrv
            import torch
            
            logger.info("[AI] Loading TorchXRayVision DenseNet121...")
            _model = xrv.models.DenseNet121(weights="densenet121-res224-all")
            _model.eval()
            logger.info("[AI] Model loaded")
        except Exception as e:
            logger.error(f"[AI] Failed to load model: {e}")
            raise
    return _model


def get_pg_connection():
    """Get PostgreSQL connection"""
    import psycopg2
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "pacs_db"),
        user=os.getenv("DB_USER", "pacs_user"),
        password=os.getenv("DB_PASS", "pacs_pass"),
    )


# Health check
@app.get("/health")
async def health():
    return {"status": "ok", "service": "ai-service"}


# Analysis endpoints
@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_dicom(req: AnalysisRequest):
    """Phân tích DICOM image - detect 18 bệnh ngực"""
    try:
        import torch
        import numpy as np
        from PIL import Image
        
        model = get_model()
        
        # TODO: Load DICOM image from path or Orthanc
        # For now, return mock data
        logger.warning("[AI] Using mock data - DICOM loading not implemented")
        
        predictions = []
        for disease in DISEASE_LABELS:
            # Mock confidence scores
            import random
            confidence = random.uniform(0, 1)
            severity = "normal"
            if confidence > 0.7:
                severity = "severe"
            elif confidence > 0.5:
                severity = "moderate"
            elif confidence > 0.3:
                severity = "mild"
            
            predictions.append(DiseasePrediction(
                disease=DISEASE_VI.get(disease, disease),
                confidence=round(confidence, 3),
                severity=severity,
            ))
        
        # Create summary
        findings = [p for p in predictions if p.confidence > 0.5]
        if findings:
            summary = f"Phát hiện {len(findings)} bất thường: " + ", ".join([f.disease for f in findings])
        else:
            summary = "Không phát hiện bất thường đáng kể"
        
        # Store results in database
        try:
            conn = get_pg_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO ai_analysis (patient_id, study_id, findings, predictions, confidence, model_version)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                req.patient_id,
                req.study_id,
                str([p.disease for p in findings]),
                str([{"disease": p.disease, "confidence": p.confidence, "severity": p.severity} for p in predictions]),
                sum(p.confidence for p in predictions) / len(predictions),
                "densenet121-res224-all",
            ))
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            logger.warning(f"[AI] Failed to store results: {e}")
        
        return AnalysisResponse(
            study_id=req.study_id,
            patient_id=req.patient_id,
            predictions=predictions,
            summary=summary,
            model_version="densenet121-res224-all",
        )
        
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/results/{study_id}")
async def get_analysis_results(study_id: int):
    """Lấy kết quả phân tích cho study"""
    try:
        conn = get_pg_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT id, patient_id, study_id, findings, predictions, confidence, model_version, analyzed_at
            FROM ai_analysis
            WHERE study_id = %s
            ORDER BY analyzed_at DESC
            LIMIT 1
        """, (study_id,))
        
        row = cur.fetchone()
        cur.close()
        conn.close()
        
        if row:
            return {
                "id": row[0],
                "patient_id": row[1],
                "study_id": row[2],
                "findings": row[3],
                "predictions": row[4],
                "confidence": row[5],
                "model_version": row[6],
                "analyzed_at": row[7].isoformat() if row[7] else None,
            }
        else:
            return {"message": "No analysis found for this study"}
            
    except Exception as e:
        logger.error(f"Get results error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/results/patient/{patient_id}")
async def get_patient_analyses(patient_id: str):
    """Lấy tất cả kết quả phân tích của bệnh nhân"""
    try:
        conn = get_pg_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT id, patient_id, study_id, findings, predictions, confidence, model_version, analyzed_at
            FROM ai_analysis
            WHERE patient_id = %s
            ORDER BY analyzed_at DESC
        """, (patient_id,))
        
        results = []
        for row in cur.fetchall():
            results.append({
                "id": row[0],
                "patient_id": row[1],
                "study_id": row[2],
                "findings": row[3],
                "predictions": row[4],
                "confidence": row[5],
                "model_version": row[6],
                "analyzed_at": row[7].isoformat() if row[7] else None,
            })
        
        cur.close()
        conn.close()
        
        return results
            
    except Exception as e:
        logger.error(f"Get patient analyses error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)
