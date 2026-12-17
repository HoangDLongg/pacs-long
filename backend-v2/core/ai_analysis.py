"""
core/ai_analysis.py - AI Chest X-ray Analysis Module

Uses pretrained TorchXRayVision model to detect diseases from DICOM images.
No training required - uses pretrained DenseNet.

Usage:
    from core.ai_analysis import analyze_dicom, get_ai_results_for_patient
"""

import os
import logging
import numpy as np
from typing import Dict, List, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)

# Singleton model instance
_model = None
_model_name = "densenet121-res224-all"


def get_model():
    """Get or initialize the TorchXRayVision model (singleton)"""
    global _model
    
    if _model is not None:
        return _model
    
    try:
        import torchxrayvision as xrv
        import torch
        
        print(f"[AI] Loading AI model: {_model_name}")
        
        # Load pretrained model
        _model = xrv.models.DenseNet(weights=_model_name)
        _model.eval()  # Set to evaluation mode
        
        print(f"[AI] AI model loaded successfully: {_model_name}")
        return _model
        
    except ImportError as e:
        logger.error(f"TorchXRayVision not installed: {e}")
        return None
    except Exception as e:
        import traceback
        logger.error(f"Error loading AI model: {e}\n{traceback.format_exc()}")
        return None


def preprocess_dicom(dicom_path: str) -> Optional[np.ndarray]:
    """
    Preprocess DICOM image for AI analysis.
    
    Steps:
    1. Read DICOM file
    2. Extract pixel array
    3. Resize to 224x224
    4. Normalize to [-1024, 1024] range
    5. Add channel dimension
    
    Returns:
        numpy array of shape (1, 1, 224, 224) or None if error
    """
    try:
        import pydicom
        from PIL import Image
        
        # Read DICOM
        ds = pydicom.dcmread(dicom_path)
        pixel_array = ds.pixel_array.astype(np.float32)
        
        # Handle different photometric interpretations
        photometric = getattr(ds, 'PhotometricInterpretation', 'MONOCHROME2')
        if photometric == 'MONOCHROME1':
            pixel_array = pixel_array.max() - pixel_array
        
        # Resize to 224x224
        img = Image.fromarray(pixel_array)
        img = img.resize((224, 224), Image.BICUBIC)
        pixel_array = np.array(img).astype(np.float32)
        
        # Normalize to [-1024, 1024] range (standard for chest X-ray)
        # TorchXRayVision expects this range
        if pixel_array.max() > 0:
            pixel_array = (pixel_array - pixel_array.min()) / (pixel_array.max() - pixel_array.min())
            pixel_array = pixel_array * 2048 - 1024  # Scale to [-1024, 1024]
        
        # Add batch and channel dimensions: (1, 1, 224, 224)
        pixel_array = np.expand_dims(np.expand_dims(pixel_array, axis=0), axis=0)
        
        return pixel_array
        
    except Exception as e:
        logger.error(f"Error preprocessing DICOM {dicom_path}: {e}")
        return None


def analyze_single_image(dicom_path: str) -> Dict:
    """
    Analyze a single DICOM image for disease detection.
    
    Returns:
        dict with 'predictions', 'findings', 'confidence', 'error'
    """
    result = {
        'file': dicom_path,
        'predictions': {},
        'findings': [],
        'confidence': 0.0,
        'error': None
    }
    
    try:
        # Get model
        model = get_model()
        if model is None:
            result['error'] = "AI model not available"
            return result
        
        # Preprocess
        pixel_array = preprocess_dicom(dicom_path)
        if pixel_array is None:
            result['error'] = "Failed to preprocess DICOM"
            return result
        
        # Predict
        import torch
        
        with torch.no_grad():
            input_tensor = torch.from_numpy(pixel_array)
            output = model(input_tensor)
            predictions = output.cpu().numpy()[0]
        
        # Map predictions to disease names
        diseases = model.pathologies
        
        # Store predictions
        for i, disease in enumerate(diseases):
            score = float(predictions[i])
            result['predictions'][disease] = score
            
            # Find significant findings (threshold > 0.5)
            if score > 0.5:
                result['findings'].append({
                    'disease': disease,
                    'confidence': score
                })
        
        # Calculate overall confidence
        if result['findings']:
            result['confidence'] = max(f['confidence'] for f in result['findings'])
        
        # Sort findings by confidence
        result['findings'].sort(key=lambda x: x['confidence'], reverse=True)
        
        return result
        
    except Exception as e:
        logger.error(f"Error analyzing {dicom_path}: {e}")
        result['error'] = str(e)
        return result


def analyze_dicom_bytes(file_bytes: bytes, filename: str = "upload.dcm") -> Dict:
    """
    Analyze DICOM directly from file bytes (no Orthanc needed).
    
    Args:
        file_bytes: Raw DICOM file bytes
        filename: Original filename for logging
        
    Returns:
        Dict with analysis results
    """
    import tempfile
    import os
    
    result = {
        'findings': [],
        'predictions': {},
        'confidence': 0.0,
        'model_version': _model_name,
        'success': False,
    }
    
    try:
        # Write bytes to temp file
        with tempfile.NamedTemporaryFile(suffix='.dcm', delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name
        
        try:
            # Use existing analyze_single_image function
            analysis = analyze_single_image(tmp_path)
            if analysis.get('error'):
                result['error'] = analysis['error']
            else:
                result['findings'] = analysis.get('findings', [])
                result['predictions'] = analysis.get('predictions', {})
                result['confidence'] = analysis.get('confidence', 0.0)
                result['success'] = True
        finally:
            # Clean up temp file
            try:
                os.unlink(tmp_path)
            except:
                pass
        
        return result
    except Exception as e:
        logger.error(f"Error analyzing bytes ({filename}): {e}")
        result['error'] = str(e)
        return result


def analyze_dicom_series(dicom_paths: List[str], max_slices: int = 5) -> Dict:
    """
    Analyze multiple DICOM images from a series.
    
    For CT/MR: analyzes representative slices.
    For CR/DX: analyzes the single image.
    
    Args:
        dicom_paths: List of DICOM file paths
        max_slices: Maximum number of slices to analyze for CT/MR
    
    Returns:
        dict with aggregated results
    """
    result = {
        'total_files': len(dicom_paths),
        'analyzed_files': 0,
        'findings': [],
        'predictions': {},
        'error': None
    }
    
    try:
        if not dicom_paths:
            result['error'] = "No DICOM files provided"
            return result
        
        # For single image (CR/DX), analyze directly
        if len(dicom_paths) == 1:
            single_result = analyze_single_image(dicom_paths[0])
            return {
                'total_files': 1,
                'analyzed_files': 1,
                'findings': single_result['findings'],
                'predictions': single_result['predictions'],
                'error': single_result['error']
            }
        
        # For multiple images (CT/MR), select representative slices
        # Select evenly spaced slices
        n_slices = min(len(dicom_paths), max_slices)
        indices = np.linspace(0, len(dicom_paths) - 1, n_slices, dtype=int)
        
        all_predictions = {}
        all_findings = []
        
        for idx in indices:
            dicom_path = dicom_paths[idx]
            slice_result = analyze_single_image(dicom_path)
            
            if slice_result['error']:
                continue
            
            result['analyzed_files'] += 1
            
            # Aggregate predictions (average)
            for disease, score in slice_result['predictions'].items():
                if disease not in all_predictions:
                    all_predictions[disease] = []
                all_predictions[disease].append(score)
            
            # Collect findings
            all_findings.extend(slice_result['findings'])
        
        # Average predictions
        for disease, scores in all_predictions.items():
            result['predictions'][disease] = np.mean(scores)
        
        # Deduplicate findings (keep highest confidence)
        finding_map = {}
        for finding in all_findings:
            disease = finding['disease']
            if disease not in finding_map or finding['confidence'] > finding_map[disease]['confidence']:
                finding_map[disease] = finding
        
        result['findings'] = sorted(finding_map.values(), key=lambda x: x['confidence'], reverse=True)
        
        return result
        
    except Exception as e:
        logger.error(f"Error analyzing series: {e}")
        result['error'] = str(e)
        return result


def get_ai_results_for_patient(patient_id: str, db_cursor) -> List[Dict]:
    """
    Get stored AI analysis results for a patient from database.
    
    Args:
        patient_id: Patient ID
        db_cursor: Database cursor
    
    Returns:
        List of AI analysis results
    """
    try:
        db_cursor.execute("""
            SELECT id, study_id, findings, predictions, confidence, 
                   analyzed_at, model_version
            FROM ai_analysis 
            WHERE patient_id = %s 
            ORDER BY analyzed_at DESC
        """, (patient_id,))
        
        results = []
        for row in db_cursor.fetchall():
            results.append({
                'id': row['id'],
                'study_id': row['study_id'],
                'findings': row['findings'],
                'predictions': row['predictions'],
                'confidence': row['confidence'],
                'analyzed_at': row['analyzed_at'],
                'model_version': row['model_version']
            })
        
        return results
        
    except Exception as e:
        logger.error(f"Error getting AI results for patient {patient_id}: {e}")
        return []


def store_ai_results(patient_id: str, study_id: int, findings: List[Dict], 
                     predictions: Dict, confidence: float, db_cursor) -> bool:
    """
    Store AI analysis results in database.
    
    Args:
        patient_id: Patient ID
        study_id: Study ID
        findings: List of findings
        predictions: Dict of predictions
        confidence: Overall confidence
        db_cursor: Database cursor
    
    Returns:
        True if successful
    """
    try:
        import json
        
        db_cursor.execute("""
            INSERT INTO ai_analysis 
            (patient_id, study_id, findings, predictions, confidence, model_version, analyzed_at)
            VALUES (%s, %s, %s, %s, %s, %s, NOW())
        """, (
            patient_id,
            study_id,
            json.dumps(findings),
            json.dumps(predictions),
            confidence,
            _model_name
        ))
        
        return True
        
    except Exception as e:
        logger.error(f"Error storing AI results: {e}")
        return False


def format_ai_response(findings: List[Dict]) -> str:
    """
    Format AI findings into a readable response string.
    
    Args:
        findings: List of findings from analyze_dicom_series
    
    Returns:
        Formatted string for display
    """
    if not findings:
        return "Không phát hiện bất thường"
    
    lines = []
    lines.append("🔍 **Kết quả phân tích AI:**")
    lines.append("")
    
    for i, finding in enumerate(findings[:5], 1):  # Top 5 findings
        disease = finding['disease']
        confidence = finding['confidence']
        confidence_pct = int(confidence * 100)
        
        # Translate common diseases to Vietnamese
        disease_vi = translate_disease(disease)
        
        if confidence > 0.7:
            emoji = "🔴"
        elif confidence > 0.5:
            emoji = "🟡"
        else:
            emoji = "🟢"
        
        lines.append(f"{emoji} {disease_vi}: {confidence_pct}%")
    
    lines.append("")
    lines.append("*Lưu ý: Kết quả này chỉ mang tính tham khảo, không thay thế chẩn đoán của bác sĩ.*")
    
    return "\n".join(lines)


def translate_disease(disease_en: str) -> str:
    """Translate common disease names to Vietnamese"""
    translations = {
        'Atelectasis': 'Xẹp phổi',
        'Cardiomegaly': 'Tim to',
        'Consolidation': 'Đông đặc phổi',
        'Edema': 'Phù phổi',
        'Effusion': 'Tràn dịch màng phổi',
        'Emphysema': 'Khí phế thũng',
        'Fibrosis': 'Xơ phổi',
        'Hernia': 'Thoát vị',
        'Infiltration': 'Thâm nhiễm',
        'Mass': 'Khối u',
        'Nodule': 'Nốt phổi',
        'Pleural_Thickening': 'Dày màng phổi',
        'Pneumonia': 'Viêm phổi',
        'Pneumothorax': 'Tràn khí màng phổi',
        'Lung Opacity': 'Mờ phổi',
        'Lung Lesion': 'Tổn thương phổi',
        'Enlarged Cardiomediastinum': 'Trung thất to',
        'Fracture': 'Gãy xương',
        'Support Devices': 'Thiết bị hỗ trợ',
        'No Finding': 'Không phát hiện bất thường',
    }
    
    return translations.get(disease_en, disease_en)
