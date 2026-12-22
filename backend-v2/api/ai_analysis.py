"""
API endpoints for AI DICOM Analysis.
Integrates TorchXRayVision for automated chest X-ray analysis.
"""

import os
import sys
import json
import logging
import tempfile
from typing import Optional

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from core.orthanc_client import OrthancClient
from core.auth_utils import AuthUtils
from models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ai", tags=["AI Analysis"])


class AIAnalyzeRequest(BaseModel):
    study_id: int


class AIBatchRequest(BaseModel):
    limit: int = 50
    force: bool = False  # Re-analyze even if results exist


# ── Background Task: Run AI Analysis ──────────────────────

def run_ai_analysis_task(study_id: int, force: bool = False):
    """Background task to run AI analysis on a study (via gRPC ai-worker if configured)."""
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Get study info
        cur.execute("""
            SELECT s.id, s.orthanc_id, s.modality,
                   p.patient_id, p.full_name
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            WHERE s.id = %s
        """, (study_id,))

        row = cur.fetchone()
        if not row:
            logger.error(f"Study {study_id} not found")
            cur.close()
            return

        study_id_val, orthanc_id, modality, patient_id, patient_name = row
        logger.info(f"[AI] Processing study {study_id}: {patient_name} ({modality})")

        # Check existing results
        if not force:
            cur.execute("SELECT id FROM ai_analysis WHERE study_id = %s", (study_id,))
            if cur.fetchone():
                logger.info(f"[AI] Study {study_id} already analyzed, skipping")
                cur.close()
                return

        if not orthanc_id:
            logger.warning(f"[AI] Study {study_id} has no Orthanc ID")
            cur.close()
            return

        if os.getenv("AI_GRPC_TARGET", "").strip():
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            if repo_root not in sys.path:
                sys.path.insert(0, repo_root)
            from shared import ai_grpc_client

            res = ai_grpc_client.analyze_study(study_id, orthanc_id, max_slices=5)
            if res.get("error"):
                logger.error(f"[AI-gRPC] Study {study_id} failed: {res['error']}")
                cur.close()
                return

            findings = res.get("findings", [])
            predictions = res.get("predictions", {})
            confidence = float(res.get("confidence", 0.0))
            model_version = res.get("model_version") or "densenet121-res224-all"

            if force:
                cur.execute("DELETE FROM ai_analysis WHERE study_id = %s", (study_id,))
            cur.execute("""
                INSERT INTO ai_analysis
                (patient_id, study_id, findings, predictions, confidence, model_version, analyzed_at)
                VALUES (%s, %s, %s, %s, %s, %s, NOW())
            """, (
                patient_id, study_id,
                json.dumps(findings), json.dumps(predictions),
                confidence, model_version,
            ))
            conn.commit()
            logger.info(f"[AI-gRPC] Study {study_id}: {len(findings)} findings, max={confidence:.1%}, {res.get('latency_ms', 0):.0f}ms")
            cur.close()
            return

        from core.ai_analysis import analyze_dicom_series, store_ai_results

        # Get DICOM instances from Orthanc
        try:
            instances = OrthancClient.get_study_instances(orthanc_id)
        except Exception as e:
            logger.error(f"[AI] Error getting instances for study {study_id}: {e}")
            cur.close()
            return

        if not instances:
            logger.warning(f"[AI] No instances found for study {study_id}")
            cur.close()
            return

        # Download DICOM files
        tmpdir = tempfile.mkdtemp()
        dicom_paths = []

        for i, instance in enumerate(instances[:10]):
            instance_id = instance.get('ID')
            try:
                file_bytes = OrthancClient.get_instance_file(instance_id)
                dicom_path = os.path.join(tmpdir, f"slice_{i:03d}.dcm")
                with open(dicom_path, 'wb') as f:
                    f.write(file_bytes)
                dicom_paths.append(dicom_path)
            except Exception as e:
                logger.warning(f"[AI] Error downloading instance: {e}")

        if not dicom_paths:
            logger.error(f"[AI] No DICOM files downloaded for study {study_id}")
            cur.close()
            return

        # Run AI analysis
        logger.info(f"[AI] Analyzing {len(dicom_paths)} images for study {study_id}")
        result = analyze_dicom_series(dicom_paths, max_slices=5)

        # Store results
        findings = result.get('findings', [])
        predictions = result.get('predictions', {})
        confidence = max([f['confidence'] for f in findings], default=0)

        # Delete existing results if force
        if force:
            cur.execute("DELETE FROM ai_analysis WHERE study_id = %s", (study_id,))

        store_ai_results(
            patient_id=patient_id,
            study_id=study_id,
            findings=findings,
            predictions=predictions,
            confidence=confidence,
            db_cursor=cur
        )
        conn.commit()

        logger.info(f"[AI] Study {study_id}: {len(findings)} findings, max confidence: {confidence:.1%}")

        # Cleanup
        for path in dicom_paths:
            try:
                os.remove(path)
            except:
                pass
        try:
            os.rmdir(tmpdir)
        except:
            pass

        cur.close()

    except Exception as e:
        logger.error(f"[AI] Error processing study {study_id}: {e}")
    finally:
        if conn is not None:
            release_connection(conn)


# ── API Endpoints ─────────────────────────────────────────

@router.get("/status")
async def ai_status(current_user: User = Depends(AuthUtils.get_current_user)):
    """Check AI model status and database statistics"""
    try:
        if os.getenv("AI_GRPC_TARGET", "").strip():
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            if repo_root not in sys.path:
                sys.path.insert(0, repo_root)
            from shared import ai_grpc_client
            model_loaded = ai_grpc_client.health_check(timeout=3.0)
        else:
            from core.ai_analysis import get_model
            model = get_model()
            model_loaded = model is not None
        
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("SELECT COUNT(*) FROM studies WHERE orthanc_id IS NOT NULL AND orthanc_id != ''")
        total_studies = cur.fetchone()[0]
        
        try:
            cur.execute("SELECT COUNT(DISTINCT study_id) FROM ai_analysis")
            analyzed_studies = cur.fetchone()[0]
        except:
            analyzed_studies = 0
        
        cur.execute("""
            SELECT COUNT(*) FROM studies s
            WHERE s.orthanc_id IS NOT NULL AND s.orthanc_id != ''
            AND NOT EXISTS (SELECT 1 FROM ai_analysis a WHERE a.study_id = s.id)
        """)
        pending_studies = cur.fetchone()[0]
        
        cur.close()
        release_connection(conn)
        
        return {
            "model_loaded": model_loaded,
            "model_name": "densenet121-res224-all",
            "total_studies": total_studies,
            "analyzed_studies": analyzed_studies,
            "pending_studies": pending_studies,
            "status": "ready" if model_loaded else "model_not_loaded"
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


@router.post("/analyze")
async def analyze_study(
    req: AIAnalyzeRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(AuthUtils.require_roles("admin", "doctor", "technician")),
):
    """Trigger AI analysis for a single study"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM studies WHERE id = %s", (req.study_id,))
        if not cur.fetchone():
            cur.close()
            release_connection(conn)
            raise HTTPException(404, f"Study {req.study_id} not found")
        cur.close()
        release_connection(conn)
        
        background_tasks.add_task(run_ai_analysis_task, req.study_id)
        return {"message": f"AI analysis queued for study {req.study_id}", "study_id": req.study_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/analyze-batch")
async def analyze_batch(
    req: AIBatchRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(AuthUtils.require_roles("admin")),
):
    """Trigger AI analysis for all pending studies"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        if req.force:
            cur.execute("""
                SELECT s.id FROM studies s
                WHERE s.orthanc_id IS NOT NULL AND s.orthanc_id != ''
                ORDER BY s.study_date DESC LIMIT %s
            """, (req.limit,))
        else:
            cur.execute("""
                SELECT s.id FROM studies s
                WHERE s.orthanc_id IS NOT NULL AND s.orthanc_id != ''
                AND NOT EXISTS (SELECT 1 FROM ai_analysis a WHERE a.study_id = s.id)
                ORDER BY s.study_date DESC LIMIT %s
            """, (req.limit,))
        
        study_ids = [row[0] for row in cur.fetchall()]
        cur.close()
        release_connection(conn)
        
        for sid in study_ids:
            background_tasks.add_task(run_ai_analysis_task, sid, req.force)
        
        return {
            "message": f"AI analysis queued for {len(study_ids)} studies",
            "study_ids": study_ids
        }
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/results/{study_id}")
async def get_ai_results(study_id: int, current_user: User = Depends(AuthUtils.get_current_user)):
    """Get AI analysis results for a study"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT id, patient_id, study_id, findings, predictions, 
                   confidence, model_version, analyzed_at
            FROM ai_analysis 
            WHERE study_id = %s
            ORDER BY analyzed_at DESC LIMIT 1
        """, (study_id,))
        
        row = cur.fetchone()
        cur.close()
        release_connection(conn)
        
        if not row:
            raise HTTPException(404, f"No AI results for study {study_id}")
        
        return {
            "id": row[0],
            "patient_id": row[1],
            "study_id": row[2],
            "findings": row[3],
            "predictions": row[4],
            "confidence": row[5],
            "model_version": row[6],
            "analyzed_at": str(row[7])
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/results-patient/{patient_id}")
async def get_ai_results_patient(patient_id: str, current_user: User = Depends(AuthUtils.get_current_user)):
    """Get all AI analysis results for a patient"""
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT a.id, a.study_id, a.findings, a.predictions, 
                   a.confidence, a.model_version, a.analyzed_at,
                   s.modality, s.description, s.study_date
            FROM ai_analysis a
            JOIN studies s ON a.study_id = s.id
            WHERE a.patient_id = %s
            ORDER BY a.analyzed_at DESC
        """, (patient_id,))
        
        results = []
        for row in cur.fetchall():
            results.append({
                "id": row[0],
                "study_id": row[1],
                "findings": row[2],
                "predictions": row[3],
                "confidence": row[4],
                "model_version": row[5],
                "analyzed_at": str(row[6]),
                "modality": row[7],
                "description": row[8],
                "study_date": str(row[9]) if row[9] else None
            })
        
        cur.close()
        release_connection(conn)
        
        return {"patient_id": patient_id, "results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(500, str(e))
