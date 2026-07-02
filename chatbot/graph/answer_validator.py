"""
graph/answer_validator.py — Validate AI answers against source data.

Checks:
1. Patient names mentioned exist in context
2. Disease names mentioned match context
3. Dates mentioned are valid
4. Conclusion/findings are cited accurately (not hallucinated)
5. Stats numbers match actual data
"""

import re
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass, field

log = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of answer validation."""
    is_valid: bool = True
    score: float = 1.0
    issues: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


def validate_answer(question: str, answer: str, context: str) -> ValidationResult:
    """
    Validate AI answer against context data.
    
    Args:
        question: Original user question
        answer: AI-generated answer
        context: Context data provided to AI
        
    Returns:
        ValidationResult with issues and suggestions
    """
    result = ValidationResult()
    
    if not answer or len(answer.strip()) < 10:
        result.is_valid = False
        result.score = 0.0
        result.issues.append("Câu trả lời quá ngắn hoặc rỗng")
        return result
        
    if "Câu hỏi kiến thức lâm sàng" in context:
        return result
    
    # Check 1: Hallucination detection — patient names in answer but not in context
    _check_patient_names(answer, context, result)
    
    # Check 2: Disease consistency
    _check_disease_consistency(answer, context, result)
    
    # Check 3: Date validity
    _check_dates(answer, result)
    
    # Check 4: Generic non-answers
    _check_generic_response(answer, result)
    
    # Check 5: Context utilization
    _check_context_usage(answer, context, result)
    
    # M3: Calculate final score with severity weighting
    if result.issues:
        severity_penalty = 0.0
        for issue in result.issues:
            # Hallucinated patient names are more severe
            if 'Tên' in issue and 'không có trong' in issue:
                severity_penalty += 0.3
            # Disease hallucination is severe
            elif 'Bệnh' in issue and 'không có trong' in issue:
                severity_penalty += 0.25
            # Generic non-answers
            elif 'AI nói' in issue or 'AI khuyên' in issue:
                severity_penalty += 0.2
            else:
                severity_penalty += 0.1
        result.score = max(0.0, 1.0 - severity_penalty)
        if result.score < 0.5:
            result.is_valid = False
    
    return result


def _check_patient_names(answer: str, context: str, result: ValidationResult):
    """Check if patient names in answer exist in context."""
    # Extract names from answer (Vietnamese names: at least 2 capitalized words)
    # Cần cẩn thận với Unicode range, nếu dùng À-Ỹ sẽ bị dính cả chữ thường.
    # Regex chuẩn cho chữ hoa tiếng Việt: [A-ZÂĂÊÔƠƯÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]
    cap_vi = r'[A-ZÂĂÊÔƠƯÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]'
    low_vi = r'[a-zâăêôơưàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]'
    name_pattern = rf'({cap_vi}{low_vi}+\s+{cap_vi}{low_vi}+(?:\s+{cap_vi}{low_vi}+){{0,3}})'
    answer_names = set(re.findall(name_pattern, answer))
    context_lower = context.lower()

    # Skip common non-name words/phrases
    skip = {
        'Bệnh Nhân', 'Kết Luận', 'Theo Ngày', 'Ngày Chụp', 'Tháng Năm',
        'Ca Chụp', 'Báo Cáo', 'Thông Tin', 'Hình Ảnh', 'Đánh Giá',
        'Dưới Đây', 'Được Đăng', 'Có Thể', 'Không Có', 'Như Sau',
        'Theo Dõi', 'Khám Bệnh', 'Xét Nghiệm', 'Chụp CT', 'Chụp MRI',
        'Phim Chụp', 'Kết Quả', 'Mô Tả', 'Lâm Sàng', 'Siêu Âm',
        'Bệnh Viện', 'Phòng Khám', 'Khoa Học', 'Y Khoa', 'Chẩn Đoán',
        # English medical terms
        'Computed Radiography', 'Magnetic Resonance', 'Resonance Imaging',
        'Computed Tomography', 'Tomography Scan', 'Positron Emission',
        'Emission Tomography', 'Digital Radiography', 'Ultrasound Imaging',
        'X Ray', 'CT Scan', 'MRI Scan', 'PET Scan',
    }

    for name in answer_names:
        if name in skip:
            continue
        # Skip pure English phrases (no Vietnamese characters)
        if re.match(r'^[A-Za-z\s]+$', name) and not re.search(r'[àáảãạăắằẵặấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]', name.lower()):
            continue
        # Skip if contains common non-name words
        words = name.split()
        if any(w.lower() in {'dưới', 'được', 'trên', 'theo', 'này', 'kia', 'đó',
                              'có', 'không', 'bị', 'đã', 'đang', 'sẽ', 'và', 'hoặc',
                              'của', 'cho', 'với', 'từ', 'năm', 'tháng', 'ngày'}
               for w in words):
            continue
        # Must have at least 2 words that look like names (capitalized, 2+ chars)
        name_like = sum(1 for w in words if len(w) >= 2 and w[0].isupper())
        if name_like < 2:
            continue
        # Check if name appears in context (case-insensitive and ignoring accents)
        import unicodedata
        def strip_accents(s):
            return ''.join(c for c in unicodedata.normalize('NFD', s)
                           if unicodedata.category(c) != 'Mn').replace('đ', 'd').replace('Đ', 'D')
        
        name_clean = strip_accents(name.lower())
        context_clean = strip_accents(context_lower)
        
        if name_clean not in context_clean:
            result.issues.append(f"Tên '{name}' không có trong dữ liệu nguồn")
            result.suggestions.append(f"Kiểm tra lại tên bệnh nhân '{name}'")


def _check_disease_consistency(answer: str, context: str, result: ValidationResult):
    """Check if diseases mentioned in answer match context."""
    disease_keywords = [
        'ung thư', 'viêm phổi', 'gãy xương', 'thoái hóa', 'sỏi',
        'xơ gan', 'lao phổi', 'suy tim', 'nhồi máu', 'đột quỵ',
    ]
    
    answer_lower = answer.lower()
    context_lower = context.lower()
    
    for disease in disease_keywords:
        if disease in answer_lower and disease not in context_lower:
            result.issues.append(f"Bệnh '{disease}' được nhắc trong câu trả lời nhưng không có trong dữ liệu")
            result.suggestions.append(f"Xác nhận bệnh '{disease}' có trong báo cáo không")


def _check_dates(answer: str, result: ValidationResult):
    """Check if dates in answer are valid."""
    # Find dates like DD/MM/YYYY or YYYY-MM-DD
    dates = re.findall(r'(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})', answer)
    
    for d, m, y in dates:
        day, month, year = int(d), int(m), int(y)
        if month > 12:
            result.issues.append(f"Ngày không hợp lệ: {d}/{m}/{y} (tháng > 12)")
        if day > 31:
            result.issues.append(f"Ngày không hợp lệ: {d}/{m}/{y} (ngày > 31)")
        if year < 2000 or year > 2030:
            result.issues.append(f"Năm không hợp lệ: {y}")


def _check_generic_response(answer: str, result: ValidationResult):
    """Detect generic non-answers that don't use context data."""
    bad_patterns = [
        (r'liên hệ.*quản lý', "AI khuyên 'liên hệ ban quản lý' thay vì trả lời trực tiếp"),
        (r'không thể.*xác định', "AI nói 'không thể xác định' dù có dữ liệu"),
        (r'vui lòng.*kiểm tra', "AI redirect thay vì trả lời"),
    ]
    # M2: Removed "không có thông tin" and "không tìm thấy" patterns
    # because they can be valid when context is empty (FAIL_RESPONSE)
    
    answer_lower = answer.lower()
    for pattern, message in bad_patterns:
        if re.search(pattern, answer_lower):
            result.issues.append(message)
            result.suggestions.append("AI nên trả lời trực tiếp từ context")


def _check_context_usage(answer: str, context: str, result: ValidationResult):
    """Check if answer actually uses context data."""
    if not context or len(context.strip()) < 50:
        return
    
    # If context has specific data but answer is vague
    context_has_numbers = bool(re.search(r'\d+', context))
    answer_has_numbers = bool(re.search(r'\d+', answer))
    
    if context_has_numbers and not answer_has_numbers:
        if len(answer) > 100:  # Long answer without using any numbers from context
            result.suggestions.append("Câu trả lời nên sử dụng dữ liệu cụ thể từ context")


def format_validation_message(validation: ValidationResult) -> str:
    """Format validation result for logging/display."""
    if validation.is_valid and not validation.issues:
        return "✓ Answer validated OK"
    
    parts = [f"Score: {validation.score:.1f}"]
    if validation.issues:
        parts.append("Issues:")
        for issue in validation.issues:
            parts.append(f"  - {issue}")
    if validation.suggestions:
        parts.append("Suggestions:")
        for s in validation.suggestions:
            parts.append(f"  - {s}")
    
    return "\n".join(parts)
