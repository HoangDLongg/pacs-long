"""
graph/builder.py — Build medical knowledge graph từ PACS database.

Tạo NetworkX MultiDiGraph với:
- Patient nodes
- Study nodes  
- Report nodes
- Disease nodes (extract từ conclusion/findings)
- Edges: HAS_STUDY, HAS_REPORT, HAS_DISEASE
"""

import os
import re
import json
import logging
from typing import Dict, List, Optional

import psycopg2
from psycopg2.extras import RealDictCursor
try:
    from google import genai
except ImportError:
    genai = None

log = logging.getLogger(__name__)

# C1: Use env vars instead of hardcoded credentials
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "pacs_db")
DB_USER = os.getenv("DB_USER", "pacs_user")
DB_PASS = os.getenv("DB_PASS", "pacs_pass")


def _get_conn():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASS
    )


# ── Disease Extraction (simple keyword-based) ────────────

DISEASE_PATTERNS = [
    # (pattern, normalized_name, category)
    (r'ung\s*thư|u\s*ác|carcinoma|adenocarcinoma|malignant', 'Ung thư', 'Ung bướu'),  # C6: fixed u\s*ác
    (r'u\s*phổi|khối\s*u\s*phổi|lung\s*mass|pulmonary\s*nodule', 'U phổi', 'Ung bướu'),
    (r'viêm\s*phổi|pneumonia|thâm\s*nhiễm\s*phổi', 'Viêm phổi', 'Nhiễm trùng'),
    (r'lao\s*phổi|tuberculosis|TB', 'Lao phổi', 'Nhiễm trùng'),
    (r'gãy\s*xương|fracture|rạn\s*xương', 'Gãy xương', 'Chấn thương'),
    # H1: Tách Thoát vị / Thoái hóa thành 2 patterns riêng
    (r'thoái\s*hóa|degeneration', 'Thoái hóa', 'Cơ xương khớp'),
    (r'thoát\s*vị|hernia', 'Thoát vị', 'Cơ xương khớp'),
    (r'viêm\s*gan|hepatitis', 'Viêm gan', 'Nhiễm trùng'),
    (r'sỏi|calculus|stone', 'Sỏi', 'Tiết niệu'),
    (r'xơ\s*gan|cirrhosis', 'Xơ gan', 'Tiêu hóa'),
    (r'thiếu\s*máu|anemia', 'Thiếu máu', 'Huyết học'),
    (r'tiểu\s*đường|diabetes', 'Tiểu đường', 'Nội tiết'),
    (r'huyết\s*áp\s*cao|hypertension', 'Tăng huyết áp', 'Tim mạch'),
    (r'đột\s*quỵ|stroke', 'Đột quỵ', 'Thần kinh'),
    (r'nhồi\s*máu\s*cơ\s*tim|myocardial\s*infarction|heart\s*attack', 'Nhồi máu cơ tim', 'Tim mạch'),
    (r'suy\s*tim|heart\s*failure', 'Suy tim', 'Tim mạch'),
    (r'viêm\s*đại\s*tràng|colitis', 'Viêm đại tràng', 'Tiêu hóa'),
    (r'polyp', 'Polyp', 'Tiêu hóa'),
    (r'viêm\s*khớp|arthritis', 'Viêm khớp', 'Cơ xương khớp'),
    (r'loãng\s*xương|osteoporosis', 'Loãng xương', 'Cơ xương khớp'),
    (r'bướu\s*cổ|goiter|thyroid', 'Bướu cổ', 'Nội tiết'),
]


def extract_diseases_regex(text: str) -> List[Dict]:
    """Extract disease mentions từ text dựa trên Regex (Fallback)."""
    if not text:
        return []
    
    found = []
    text_lower = text.lower()
    
    for pattern, name, category in DISEASE_PATTERNS:
        if re.search(pattern, text_lower):
            found.append({'name': name, 'category': category})
    
    return found


def extract_diseases(text: str) -> List[Dict]:
    """
    Extract disease mentions từ text (findings/conclusion).
    Ưu tiên sử dụng Gemini LLM nếu có API_KEY, nếu không hoặc lỗi thì fallback sang Regex.
    """
    if not text:
        return []

    # Kiểm tra xem genai có được cài đặt và API_KEY có tồn tại không
    api_key = os.getenv("GEMINI_API_KEY")
    if not genai or not api_key:
        return extract_diseases_regex(text)

    try:
        client = genai.Client(api_key=api_key)
        prompt = f"""
Bạn là một chuyên gia y tế. Hãy trích xuất danh sách các bệnh lý (diseases/conditions) từ phần báo cáo y khoa dưới đây.
Định dạng bắt buộc trả về là một mảng JSON (JSON array) hợp lệ chứa các object có 2 trường:
- "name": Tên bệnh lý đã chuẩn hóa (ví dụ: "Ung thư phổi", "Viêm gan B", "Thoát vị đĩa đệm").
- "category": Phân nhóm bệnh lý (ví dụ: "Ung bướu", "Nhiễm trùng", "Cơ xương khớp", "Tiêu hóa", "Hô hấp", "Thần kinh", "Tim mạch").
        
Nếu không có bệnh lý nào, hãy trả về một mảng rỗng []. KHÔNG kèm theo bất kỳ văn bản giải thích nào khác ngoài JSON.

Văn bản báo cáo y khoa:
{text}
        """
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        
        result_text = response.text.strip()
        # Loại bỏ markdown syntax nếu LLM bọc JSON trong ```json ... ```
        if result_text.startswith("```json"):
            result_text = result_text[7:-3].strip()
        elif result_text.startswith("```"):
            result_text = result_text[3:-3].strip()
            
        diseases = json.loads(result_text)
        if isinstance(diseases, list):
            return diseases
        else:
            raise ValueError("Output LLM không phải là danh sách (list).")
            
    except Exception as e:
        log.warning(f"[Graph Extraction] Gemini API error: {e}. Fallback to Regex.")
        return extract_diseases_regex(text)


# ── Build Graph ──────────────────────────────────────────

def build_graph():
    """
    Build NetworkX graph từ PACS database.
    
    Returns:
        networkx.MultiDiGraph với nodes và edges
    """
    import networkx as nx
    
    G = nx.MultiDiGraph()
    
    # C2: try/finally to prevent connection leak
    conn = _get_conn()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # 1. Load patients
        cur.execute("SELECT id, patient_id, full_name, birth_date, gender FROM patients")
        patients = cur.fetchall()
        for p in patients:
            G.add_node(f"patient:{p['id']}", 
                       node_type='patient',
                       db_id=p['id'],
                       patient_id=p['patient_id'],
                       name=p['full_name'],
                       gender=p['gender'],
                       birth_date=str(p['birth_date']) if p['birth_date'] else None)
        
        log.info(f"[Graph] {len(patients)} patient nodes")
        
        # 2. Load studies
        cur.execute("""
            SELECT id, patient_id, study_date, modality, body_part, description, status 
            FROM studies
        """)
        studies = cur.fetchall()
        for s in studies:
            study_key = f"study:{s['id']}"
            G.add_node(study_key,
                       node_type='study',
                       db_id=s['id'],
                       modality=s['modality'],
                       study_date=str(s['study_date']) if s['study_date'] else None,
                       body_part=s['body_part'],
                       description=s['description'],
                       status=s['status'])
            
            # Edge: patient -> study
            patient_key = f"patient:{s['patient_id']}"
            if patient_key in G:
                G.add_edge(patient_key, study_key, relation='HAS_STUDY')
        
        log.info(f"[Graph] {len(studies)} study nodes")
        
        # 3. Load reports + extract diseases
        cur.execute("""
            SELECT dr.id, dr.study_id, dr.findings, dr.conclusion, dr.recommendation,
                   dr.report_date, s.patient_id
            FROM diagnostic_reports dr
            JOIN studies s ON dr.study_id = s.id
        """)
        reports = cur.fetchall()
        
        disease_count = 0
        for r in reports:
            report_key = f"report:{r['id']}"
            G.add_node(report_key,
                       node_type='report',
                       db_id=r['id'],
                       findings=r['findings'] or '',
                       conclusion=r['conclusion'] or '',
                       recommendation=r['recommendation'] or '',
                       report_date=str(r['report_date']) if r['report_date'] else None)
            
            # Edge: study -> report
            study_key = f"study:{r['study_id']}"
            if study_key in G:
                G.add_edge(study_key, report_key, relation='HAS_REPORT')
            
            # Extract diseases from findings + conclusion
            full_text = f"{r['findings'] or ''} {r['conclusion'] or ''}"
            diseases = extract_diseases(full_text)
            
            for d in diseases:
                disease_key = f"disease:{d['name']}"
                
                # Add disease node if not exists
                if not G.has_node(disease_key):
                    G.add_node(disease_key,
                               node_type='disease',
                               name=d['name'],
                               category=d['category'])
                
                # Edge: report -> disease
                G.add_edge(report_key, disease_key, relation='MENTIONS_DISEASE')
                
                # H2: Edge: patient -> disease (avoid duplicates)
                patient_key = f"patient:{r['patient_id']}"
                if patient_key in G:
                    existing = any(
                        edata.get('relation') == 'HAS_DISEASE'
                        for _, _, edata in G.edges(patient_key, disease_key, data=True)
                    ) if G.has_edge(patient_key, disease_key) else False
                    if not existing:
                        G.add_edge(patient_key, disease_key, relation='HAS_DISEASE')
                        disease_count += 1
        
        log.info(f"[Graph] {len(reports)} report nodes, {disease_count} disease edges")
        
        # 4. Add modality nodes
        cur.execute("SELECT DISTINCT modality FROM studies WHERE modality IS NOT NULL")
        modalities = [r['modality'] for r in cur.fetchall()]
        for mod in modalities:
            G.add_node(f"modality:{mod}", node_type='modality', name=mod)
        
        # Link studies to modality
        for s in studies:
            if s['modality']:
                G.add_edge(f"study:{s['id']}", f"modality:{s['modality']}", relation='USES_MODALITY')
        
        cur.close()
    finally:
        conn.close()
    
    log.info(f"[Graph] Built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    return G


def update_graph_incremental(G, last_cached_timestamp: str):
    """
    Update existing NetworkX graph with new reports since last_cached_timestamp.
    """
    conn = _get_conn()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Load new reports and their related studies/patients
        cur.execute("""
            SELECT dr.id as report_id, dr.study_id, dr.findings, dr.conclusion, dr.recommendation, dr.report_date,
                   s.patient_id as p_id, s.modality, s.body_part, s.study_date, s.description, s.status,
                   p.patient_id as patient_code, p.full_name, p.birth_date, p.gender
            FROM diagnostic_reports dr
            JOIN studies s ON dr.study_id = s.id
            JOIN patients p ON s.patient_id = p.id
            WHERE dr.report_date > %s
        """, (last_cached_timestamp,))
        new_reports = cur.fetchall()
        
        if not new_reports:
            log.info("[Graph Incremental] No new reports found.")
            return G
            
        log.info(f"[Graph Incremental] Found {len(new_reports)} new reports to process.")
        disease_count = 0
        
        for r in new_reports:
            # 1. Update/Add Patient Node
            patient_key = f"patient:{r['p_id']}"
            if not G.has_node(patient_key):
                G.add_node(patient_key,
                           node_type='patient',
                           db_id=r['p_id'],
                           patient_id=r['patient_code'],
                           name=r['full_name'],
                           gender=r['gender'],
                           birth_date=str(r['birth_date']) if r['birth_date'] else None)
                           
            # 2. Update/Add Study Node
            study_key = f"study:{r['study_id']}"
            if not G.has_node(study_key):
                G.add_node(study_key,
                           node_type='study',
                           db_id=r['study_id'],
                           modality=r['modality'],
                           study_date=str(r['study_date']) if r['study_date'] else None,
                           body_part=r['body_part'],
                           description=r['description'],
                           status=r['status'])
                G.add_edge(patient_key, study_key, relation='HAS_STUDY')
                
                # Modality Node
                if r['modality']:
                    mod_key = f"modality:{r['modality']}"
                    if not G.has_node(mod_key):
                        G.add_node(mod_key, node_type='modality', name=r['modality'])
                    G.add_edge(study_key, mod_key, relation='USES_MODALITY')
            
            # 3. Add Report Node
            report_key = f"report:{r['report_id']}"
            if not G.has_node(report_key):
                G.add_node(report_key,
                           node_type='report',
                           db_id=r['report_id'],
                           findings=r['findings'] or '',
                           conclusion=r['conclusion'] or '',
                           recommendation=r['recommendation'] or '',
                           report_date=str(r['report_date']) if r['report_date'] else None)
                G.add_edge(study_key, report_key, relation='HAS_REPORT')
                
                # Extract Diseases (using the new AI extractor or fallback)
                full_text = f"{r['findings'] or ''} {r['conclusion'] or ''}"
                diseases = extract_diseases(full_text)
                
                for d in diseases:
                    disease_key = f"disease:{d['name']}"
                    if not G.has_node(disease_key):
                        G.add_node(disease_key, node_type='disease', name=d['name'], category=d['category'])
                        
                    G.add_edge(report_key, disease_key, relation='MENTIONS_DISEASE')
                    
                    # Add shortcut HAS_DISEASE edge
                    existing = any(
                        edata.get('relation') == 'HAS_DISEASE'
                        for _, _, edata in G.edges(patient_key, disease_key, data=True)
                    ) if G.has_edge(patient_key, disease_key) else False
                    
                    if not existing:
                        G.add_edge(patient_key, disease_key, relation='HAS_DISEASE')
                        disease_count += 1
                        
        log.info(f"[Graph Incremental] Added {len(new_reports)} reports, {disease_count} new HAS_DISEASE links.")
        cur.close()
    finally:
        conn.close()
        
    log.info(f"[Graph] Updated: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    return G


# M5: Single-pass get_graph_stats
def get_graph_stats(G) -> Dict:
    """Get statistics about the graph."""
    stats = {
        'total_nodes': G.number_of_nodes(),
        'total_edges': G.number_of_edges(),
    }
    
    # Single-pass node counting
    node_counts = {}
    diseases = {}
    for _, d in G.nodes(data=True):
        ntype = d.get('node_type', 'unknown')
        node_counts[ntype] = node_counts.get(ntype, 0) + 1
        if ntype == 'disease':
            diseases[d['name']] = G.in_degree(f"disease:{d['name']}")
    
    for ntype in ['patient', 'study', 'report', 'disease', 'modality']:
        stats[f'{ntype}_nodes'] = node_counts.get(ntype, 0)
    
    stats['diseases'] = dict(sorted(diseases.items(), key=lambda x: x[1], reverse=True))
    return stats
