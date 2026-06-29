"""
graph/query_expansion.py — Expand user queries with synonyms and related terms.

Improves recall by expanding:
- Disease: "ung thư" → ["u ác", "carcinoma", "adenocarcinoma", "malignant"]
- Body part: "phổi" → ["chest", "lung", "ngực", "thorax"]
- Modality: "chụp CT" → ["CT", "chụp cắt lớp", "computed tomography"]
- General: "viêm" → ["inflammation", "sưng", "nhiễm"]
"""

import re
from typing import List, Set


# ── Synonym Maps ──────────────────────────────────────────

DISEASE_SYNONYMS = {
    'ung thư': ['u ác', 'carcinoma', 'adenocarcinoma', 'malignant', 'ung thư', 'ác tính'],
    'u phổi': ['khối u phổi', 'lung mass', 'pulmonary nodule', 'u phổi', 'nốt phổi'],
    'viêm phổi': ['pneumonia', 'thâm nhiễm phổi', 'nhiễm trùng phổi', 'viêm phổi'],
    'lao phổi': ['tuberculosis', 'TB', 'lao', 'viêm phổi do lao'],
    'gãy xương': ['fracture', 'rạn xương', 'gãy', 'broken bone'],
    'thoái hóa': ['degeneration', 'thoái hóa khớp', 'osteoarthritis'],
    'thoát vị': ['hernia', 'thoát vị đĩa đệm', 'disc herniation'],
    'sỏi': ['calculus', 'stone', 'sỏi thận', 'sỏi mật', 'sỏi niệu quản'],
    'viêm gan': ['hepatitis', 'viêm gan virus', 'viêm gan B', 'viêm gan C'],
    'xơ gan': ['cirrhosis', 'xơ gan cổ chướng'],
    'thiếu máu': ['anemia', 'thiếu máu não', 'thiếu máu cơ tim'],
    'tiểu đường': ['diabetes', 'đái tháo đường', 'tăng đường huyết'],
    'tăng huyết áp': ['hypertension', 'cao huyết áp', 'huyết áp cao'],
    'đột quỵ': ['stroke', 'tai biến mạch máu não', 'nhồi máu não'],
    'nhồi máu cơ tim': ['myocardial infarction', 'heart attack', 'nhồi máu'],
    'suy tim': ['heart failure', 'suy tim sung huyết'],
    'viêm khớp': ['arthritis', 'viêm khớp dạng thấp', 'rheumatoid'],
    'loãng xương': ['osteoporosis', 'xốp xương'],
    'viêm đại tràng': ['colitis', 'viêm ruột', 'IBD'],
    'polyp': ['polyp đại tràng', 'polyp mũi', 'u nhú'],
    'bướu cổ': ['goiter', 'basedow', 'cường giáp', 'suy giáp'],
}

BODY_PART_SYNONYMS = {
    'phổi': ['chest', 'lung', 'ngực', 'thorax', 'thoracic'],
    'não': ['brain', 'đầu', 'head', 'sọ não', 'cranial'],
    'gan': ['liver', 'hepatic', 'hepatobiliary'],
    'bụng': ['abdomen', 'abdominal', 'epigastric'],
    'thận': ['kidney', 'renal', 'nephro'],
    'cột sống': ['spine', 'spinal', 'lưng', 'back'],
    'tim': ['heart', 'cardiac', 'cardio'],
    'đại tràng': ['colon', 'colonic', 'ruột già'],
    'dạ dày': ['stomach', 'gastric'],
    'bàng quang': ['bladder', 'urinary'],
    'tử cung': ['uterus', 'uterine', 'cổ tử cung'],
    'vú': ['breast', 'mammary', 'nhũ'],
    'tuyến giáp': ['thyroid', 'giáp trạng'],
}

MODALITY_SYNONYMS = {
    'CT': ['chụp CT', 'chụp cắt lớp', 'computed tomography', 'CT scan'],
    'MR': ['MRI', 'chụp MRI', 'chụp cộng hưởng từ', 'magnetic resonance'],
    'CR': ['X-quang', 'X quang', 'chụp X-quang', 'radiography', 'chụp phim'],
    'US': ['siêu âm', 'ultrasound', 'sieu am', 'siêu âm doppler'],
    'MG': ['nhũ ảnh', 'mammography', 'chụp nhũ ảnh'],
    'DX': ['chụp DX', 'digital X-ray'],
}


# ── Expansion Functions ───────────────────────────────────

def expand_disease(query: str) -> List[str]:
    """Expand disease terms in query with synonyms."""
    expanded = set()
    query_lower = query.lower()
    
    for disease, synonyms in DISEASE_SYNONYMS.items():
        if disease in query_lower:
            for syn in synonyms:
                expanded.add(syn)
    
    return list(expanded)


def expand_body_part(query: str) -> List[str]:
    """Expand body part terms in query."""
    expanded = set()
    query_lower = query.lower()
    
    for part, synonyms in BODY_PART_SYNONYMS.items():
        if part in query_lower:
            for syn in synonyms:
                expanded.add(syn)
    
    return list(expanded)


def expand_modality(query: str) -> List[str]:
    """Expand modality terms in query."""
    expanded = set()
    query_lower = query.lower()
    
    for mod, synonyms in MODALITY_SYNONYMS.items():
        if mod.lower() in query_lower or any(s.lower() in query_lower for s in synonyms):
            for syn in synonyms:
                expanded.add(syn)
    
    return list(expanded)


def expand_query(query: str) -> str:
    """
    Expand query with Vietnamese synonyms only (limit noise).
    
    Example:
        "bệnh nhân ung thư phổi" → 
        "bệnh nhân ung thư phổi u ác ác tính"
    """
    expanded_terms = set()
    
    expanded_terms.update(expand_disease(query))
    expanded_terms.update(expand_body_part(query))
    expanded_terms.update(expand_modality(query))
    
    if not expanded_terms:
        return query
    
    # M4: Only keep Vietnamese terms (no English) to reduce noise
    query_lower = query.lower()
    new_terms = []
    for t in expanded_terms:
        if t.lower() in query_lower:
            continue
        # Skip pure English terms (no Vietnamese characters)
        if re.match(r'^[A-Za-z\s]+$', t) and not re.search(r'[àáảãạăắằẵặấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]', t.lower()):
            continue
        new_terms.append(t)
    
    if not new_terms:
        return query
    
    # Limit to 5 expanded terms max
    return f"{query} {' '.join(new_terms[:5])}"


def get_search_keywords(query: str) -> List[str]:
    """
    Get optimized search keywords from query.
    Returns original keywords + expanded terms for BM25/ILIKE search.
    """
    keywords = set()
    
    # Original meaningful words
    words = re.findall(r'[A-Za-zÀ-ỹ]{2,}', query)
    skip = {'tìm', 'bệnh', 'nhân', 'báo', 'cáo', 'thông', 'tin', 'của',
            'cho', 'xem', 'kiếm', 'có', 'bị', 'ca', 'chụp', 'và', 'hay',
            'hoặc', 'kết', 'luận', 'findings', 'là', 'gì', 'như', 'thế', 'nào',
            'thống', 'kê', 'bao', 'nhiêu', 'trong', 'tháng', 'năm', 'gần', 'đây'}
    
    for w in words:
        if w.lower() not in skip and len(w) >= 2:
            keywords.add(w)
    
    # Add expanded terms
    keywords.update(expand_disease(query))
    keywords.update(expand_body_part(query))
    
    return list(keywords)
