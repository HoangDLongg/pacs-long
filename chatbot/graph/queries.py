"""
graph/queries.py — Graph query functions cho PACS Chatbot.

Functions:
- find_patients_by_disease: Tìm BN theo bệnh
- find_similar_cases: Tìm ca tương tự
- get_patient_timeline: Timeline bệnh nhân
- disease_statistics: Thống kê bệnh
- find_patients_by_body_part: Tìm BN theo vùng chụp
- local_query: Query cụ thể (entity-based) — bệnh nhân, bệnh, vùng chụp
- global_query: Query tổng quan — thống kê, xu hướng, so sánh
"""

import logging
from typing import Dict, List, Optional

from .prompts import (
    LOCAL_QUERY_RESPONSE,
    GLOBAL_QUERY_RESPONSE,
    MAP_QUERY_POINTS,
    REDUCE_RESPONSE,
    FAIL_RESPONSE,
)

log = logging.getLogger(__name__)


def find_patients_by_disease(G, disease_name: str) -> List[Dict]:
    """
    Tìm tất cả bệnh nhân mắc bệnh cụ thể.
    
    Returns:
        List of {patient_id, name, gender, studies: [{study_date, modality, body_part, conclusion}]}
    """
    results = []
    
    # Find disease node
    disease_key = f"disease:{disease_name}"
    if not G.has_node(disease_key):
        # Try partial match
        for node, data in G.nodes(data=True):
            if data.get('node_type') == 'disease' and disease_name.lower() in data['name'].lower():
                disease_key = node
                break
        else:
            log.info(f"[Graph] Disease not found: {disease_name}")
            return []
    
    # Find patients connected to this disease
    # C4: Iterate all edges instead of hardcoding key=0
    for node in G.predecessors(disease_key):
        is_has_disease = any(
            edata.get('relation') == 'HAS_DISEASE'
            for _, _, edata in G.edges(node, data=True)
        )
        if is_has_disease:
            pdata = G.nodes[node]
            if pdata.get('node_type') != 'patient':
                continue
            
            # Get studies for this patient
            studies = _get_patient_studies(G, node)
            
            results.append({
                'patient_id': pdata.get('patient_id'),
                'patient_name': pdata.get('name'),
                'gender': pdata.get('gender'),
                'study_count': len(studies),
                'studies': studies,
            })
    
    log.info(f"[Graph] find_patients_by_disease('{disease_name}') → {len(results)} patients")
    return results


def find_similar_cases(G, patient_id: int = None, study_id: int = None, 
                       disease_name: str = None) -> List[Dict]:
    """
    Tìm ca tương tự dựa trên bệnh hoặc study.
    
    Returns:
        List of {study_id, patient_name, study_date, modality, body_part, conclusion, similarity}
    """
    target_diseases = set()
    
    if patient_id:
        # Find diseases of this patient
        patient_key = f"patient:{patient_id}"
        if G.has_node(patient_key):
            for _, target, edata in G.out_edges(patient_key, data=True):
                if edata.get('relation') == 'HAS_DISEASE':
                    target_diseases.add(target)
    
    elif study_id:
        # Find diseases mentioned in this study's report
        study_key = f"study:{study_id}"
        if G.has_node(study_key):
            for _, target, edata in G.out_edges(study_key, data=True):
                if edata.get('relation') == 'HAS_REPORT':
                    report_key = target
                    for _, d_target, d_edata in G.out_edges(report_key, data=True):
                        if d_edata.get('relation') == 'MENTIONS_DISEASE':
                            target_diseases.add(d_target)
    
    elif disease_name:
        disease_key = f"disease:{disease_name}"
        if G.has_node(disease_key):
            target_diseases.add(disease_key)
    
    if not target_diseases:
        return []
    
    # Find all patients with same diseases
    similar = []
    seen_patients = set()
    
    for disease_key in target_diseases:
        for patient_node in G.predecessors(disease_key):
            pdata = G.nodes[patient_node]
            if pdata.get('node_type') != 'patient':
                continue
            
            p_key = pdata.get('patient_id')
            if p_key == patient_id:  # Skip original patient
                continue
            if p_key in seen_patients:
                continue
            seen_patients.add(p_key)
            
            studies = _get_patient_studies(G, patient_node)
            disease_data = G.nodes[disease_key]
            
            similar.append({
                'patient_id': pdata.get('patient_id'),
                'patient_name': pdata.get('name'),
                'disease': disease_data.get('name'),
                'study_count': len(studies),
                'studies': studies[:3],  # Top 3 studies
            })
    
    log.info(f"[Graph] find_similar_cases → {len(similar)} similar patients")
    return similar


def get_patient_timeline(G, patient_id: int) -> List[Dict]:
    """
    Lấy timeline tất cả ca chụp của bệnh nhân theo thời gian.
    
    Returns:
        List of {study_date, modality, body_part, status, findings, conclusion} sorted by date
    """
    patient_key = f"patient:{patient_id}"
    if not G.has_node(patient_key):
        return []
    
    studies = _get_patient_studies(G, patient_key)
    # Sort by date descending
    studies.sort(key=lambda x: x.get('study_date', ''), reverse=True)
    
    return studies


def disease_statistics(G) -> Dict:
    """
    Thống kê số bệnh nhân theo từng loại bệnh.
    
    Returns:
        {disease_name: {category, patient_count, patients: [name, ...]}}
    """
    stats = {}
    
    for node, data in G.nodes(data=True):
        if data.get('node_type') != 'disease':
            continue
        
        name = data['name']
        category = data.get('category', 'Unknown')
        
        # Count unique patients
        # C4: Iterate all edges instead of hardcoding key=0
        patients = []
        for pred in G.predecessors(node):
            is_has_disease = any(
                edata.get('relation') == 'HAS_DISEASE'
                for _, _, edata in G.edges(pred, data=True)
            )
            if is_has_disease:
                pdata = G.nodes[pred]
                if pdata.get('node_type') == 'patient':
                    patients.append(pdata.get('name', '?'))
        
        stats[name] = {
            'category': category,
            'patient_count': len(patients),
            'patients': patients,
        }
    
    # Sort by count descending
    stats = dict(sorted(stats.items(), key=lambda x: x[1]['patient_count'], reverse=True))
    return stats


def find_patients_by_body_part(G, body_part: str) -> List[Dict]:
    """
    Tìm bệnh nhân chụp vùng cơ thể cụ thể.
    
    Returns:
        List of {patient_id, patient_name, studies: [...]}
    """
    results = []
    seen = set()
    
    for node, data in G.nodes(data=True):
        if data.get('node_type') != 'study':
            continue
        
        bp = (data.get('body_part') or '').upper()
        if body_part.upper() not in bp:
            continue
        
        # Find patient of this study
        for pred in G.predecessors(node):
            pdata = G.nodes[pred]
            if pdata.get('node_type') == 'patient':
                p_id = pdata.get('patient_id')
                if p_id in seen:
                    continue
                seen.add(p_id)
                
                studies = _get_patient_studies(G, pred)
                results.append({
                    'patient_id': p_id,
                    'patient_name': pdata.get('name'),
                    'study_count': len(studies),
                    'studies': studies,
                })
    
    log.info(f"[Graph] find_patients_by_body_part('{body_part}') → {len(results)} patients")
    return results


# ── Helper ────────────────────────────────────────────────

def _get_patient_studies(G, patient_node: str) -> List[Dict]:
    """Get all studies for a patient node."""
    studies = []
    
    for _, study_node, edata in G.out_edges(patient_node, data=True):
        if edata.get('relation') != 'HAS_STUDY':
            continue
        
        sdata = G.nodes[study_node]
        study = {
            'study_id': sdata.get('db_id'),
            'study_date': sdata.get('study_date'),
            'modality': sdata.get('modality'),
            'body_part': sdata.get('body_part'),
            'description': sdata.get('description'),
            'status': sdata.get('status'),
        }
        
        # Get report for this study
        for _, report_node, r_edata in G.out_edges(study_node, data=True):
            if r_edata.get('relation') == 'HAS_REPORT':
                rdata = G.nodes[report_node]
                study['findings'] = rdata.get('findings', '')
                study['conclusion'] = rdata.get('conclusion', '')
                study['recommendation'] = rdata.get('recommendation', '')
                break
        
        studies.append(study)
    
    return studies


# ── Local Query (Entity-based) ────────────────────────────

def _studies_to_worklist(studies_list, patient_name, patient_code):
    """Convert studies list to worklist format."""
    result = []
    for s in studies_list:
        result.append({
            'study_id': s.get('study_id'),
            'report_id': s.get('report_id'),
            'patient_name': patient_name,
            'patient_code': patient_code,
            'study_date': str(s.get('study_date', '')),
            'modality': s.get('modality', ''),
            'body_part': s.get('body_part', ''),
            'status': s.get('status', 'REPORTED'),
            'conclusion': (s.get('conclusion') or '')[:200],
        })
    return result


def local_query(G, entities, question: str, search_fn=None) -> Dict:
    """
    Local query: trả lời câu hỏi cụ thể dựa trên entities đã extract.
    
    Dùng cho:
    - "kết luận của bệnh nhân X"
    - "ai bị ung thư phổi?"
    - "ca chụp CT não gần đây"
    
    Returns:
        {
            'context': str,         # Context text cho LLM
            'patients': list,       # Patient data cho worklist
            'studies': list,        # Study data cho worklist
            'mode': 'local'
        }
    """
    context_parts = []
    all_studies = []
    all_patients = []
    
    if not G:
        return {'context': '', 'patients': [], 'studies': [], 'mode': 'local'}
    
    # ── Disease entities → find patients + similar cases ──
    if entities.diseases:
        for disease in entities.diseases:
            log.info(f"Graph: Searching disease '{disease}'")
            patients = find_patients_by_disease(G, disease)
            if patients:
                log.info(f"Graph: Found {len(patients)} patients with '{disease}'")
                context_parts.append(f"BỆNH NHÂN BỊ {disease.upper()} ({len(patients)} BN):")
                for p in patients:
                    line = f"- {p['patient_name']} ({p['patient_id']}): {p['study_count']} ca chụp"
                    for s in p['studies'][:3]:
                        line += f"\n  • [{s['study_date']}] {s['modality']} {s.get('body_part', '')}"
                        if s.get('conclusion'):
                            line += f" → {s['conclusion'][:150]}"
                    context_parts.append(line)
                    all_studies.extend(_studies_to_worklist(p['studies'], p['patient_name'], p['patient_id']))
    
    # ── Patient name entities → timeline + reports ──
    if entities.patient_names:
        for name in entities.patient_names:
            log.info(f"Graph: Searching patient '{name}'")
            matched_patients = _find_patient_by_name(G, name)
            if matched_patients:
                log.info(f"Graph: Found {len(matched_patients)} matching patients")
            for pkey, pdata in matched_patients:
                p_id = pdata.get('db_id')
                timeline = get_patient_timeline(G, p_id)
                if timeline:
                    log.info(f"Graph: Retrieved timeline ({len(timeline)} studies) for '{pdata['name']}'")
                    context_parts.append(f"BỆNH NHÂN: {pdata['name']} ({pdata.get('patient_id', '')})")
                    context_parts.append(f"  Timeline ({len(timeline)} ca chụp):")
                    for s in timeline[:10]:
                        line = f"  - [{s['study_date']}] {s['modality']} {s.get('body_part', '')}"
                        if s.get('findings'):
                            line += f"\n    Findings: {s['findings'][:300]}"
                        if s.get('conclusion'):
                            line += f"\n    Kết luận: {s['conclusion'][:200]}"
                        context_parts.append(line)
                        all_studies.extend(_studies_to_worklist([s], pdata['name'], pdata.get('patient_id', '')))
                        all_patients.append({
                            'id': p_id,
                            'patient_id': pdata.get('patient_id'),
                            'full_name': pdata['name'],
                            'gender': pdata.get('gender'),
                        })
    
    # ── Body part entities ──
    if entities.body_parts:
        for bp in entities.body_parts:
            bp_patients = find_patients_by_body_part(G, bp)
            if bp_patients:
                context_parts.append(f"BỆNH NHÂN CHỤP {bp} ({len(bp_patients)} BN):")
                for p in bp_patients[:5]:
                    context_parts.append(f"- {p['patient_name']} ({p['patient_id']}): {p['study_count']} ca")
                    all_studies.extend(_studies_to_worklist(p['studies'][:2], p['patient_name'], p['patient_id']))
    
    # ── Search PDF docs if available ──
    if search_fn and (entities.diseases or entities.patient_names):
        query_text = ' '.join(entities.diseases + entities.patient_names)
        docs = search_fn(query_text, limit=3)
        if docs:
            context_parts.append("\nBÁO CÁO PDF LIÊN QUAN:")
            for doc in docs:
                context_parts.append(doc['content'][:500])
    
    context = "\n".join(context_parts)
    if not context:
        context = FAIL_RESPONSE
    
    return {
        'context': context,
        'patients': all_patients,
        'studies': all_studies[:20],
        'mode': 'local',
    }


# ── Global Query (Broad/Statistical) ─────────────────────

def global_query(G, question: str, db_stats_fn=None) -> Dict:
    """
    Global query: trả lời câu hỏi tổng quan dựa trên toàn bộ graph.
    
    Dùng cho:
    - "thống kê bệnh trong hệ thống"
    - "xu hướng chụp CT năm nay"
    - "so sánh số ca MRI vs CT"
    
    Returns:
        {
            'context': str,
            'patients': [],
            'studies': [],
            'mode': 'global'
        }
    """
    context_parts = []
    
    if not G:
        return {'context': '', 'patients': [], 'studies': [], 'mode': 'global'}
    
    # ── Disease statistics from graph ──
    d_stats = disease_statistics(G)
    if d_stats:
        context_parts.append("THỐNG KÊ BỆNH TỪ BÁO CÁO:")
        for name, info in list(d_stats.items())[:10]:
            patients_str = ', '.join(info['patients'][:5])
            if len(info['patients']) > 5:
                patients_str += f" (+{len(info['patients'])-5} BN khác)"
            context_parts.append(
                f"  - {name} ({info['category']}): {info['patient_count']} BN — {patients_str}"
            )
    
    # ── Modality statistics from graph ──
    modality_stats = _get_modality_stats(G)
    if modality_stats:
        context_parts.append("\nTHỐNG KÊ THEO MODALITY:")
        for mod, count in sorted(modality_stats.items(), key=lambda x: x[1], reverse=True):
            context_parts.append(f"  - {mod}: {count} ca chụp")
    
    # ── Body part statistics ──
    bp_stats = _get_body_part_stats(G)
    if bp_stats:
        context_parts.append("\nTHỐNG KÊ THEO VÙNG CHỤP:")
        for bp, count in sorted(bp_stats.items(), key=lambda x: x[1], reverse=True)[:8]:
            context_parts.append(f"  - {bp}: {count} ca")
    
    # ── DB stats if available ──
    if db_stats_fn:
        stats = db_stats_fn(question)
        if stats:
            context_parts.append(f"\nTỔNG QUAN HỆ THỐNG:")
            context_parts.append(f"  - {stats.get('patients', 0)} bệnh nhân")
            context_parts.append(f"  - {stats.get('studies', 0)} ca chụp")
            context_parts.append(f"  - {stats.get('reports', 0)} báo cáo")
            if stats.get('by_modality'):
                context_parts.append("  - Theo modality: " + ", ".join(
                    f"{k}={v}" for k, v in stats['by_modality'].items()
                ))
    
    context = "\n".join(context_parts)
    if not context:
        context = FAIL_RESPONSE
    
    return {
        'context': context,
        'patients': [],
        'studies': [],
        'mode': 'global',
    }


# ── Helpers ───────────────────────────────────────────────

import unicodedata
import re

def _remove_diacritics(text: str) -> str:
    if not text: return ""
    text = unicodedata.normalize('NFD', text)
    text = re.sub(r'[\u0300-\u036f]', '', text)
    text = text.replace('đ', 'd').replace('Đ', 'D')
    return text

def _find_patient_by_name(G, name: str) -> List[tuple]:
    """Find patient nodes by partial name match. Returns [(node_key, node_data), ...]."""
    results = []
    name_lower = name.lower()
    name_unaccented = _remove_diacritics(name_lower)
    for node, data in G.nodes(data=True):
        if data.get('node_type') == 'patient':
            node_name = data.get('name', '').lower()
            node_unaccented = _remove_diacritics(node_name)
            if name_lower in node_name or name_unaccented in node_unaccented:
                results.append((node, data))
    return results


def _get_modality_stats(G) -> Dict[str, int]:
    """Count studies per modality from graph."""
    stats = {}
    for _, data in G.nodes(data=True):
        if data.get('node_type') == 'study':
            mod = data.get('modality', 'Unknown')
            stats[mod] = stats.get(mod, 0) + 1
    return stats


def _get_body_part_stats(G) -> Dict[str, int]:
    """Count studies per body part from graph."""
    stats = {}
    for _, data in G.nodes(data=True):
        if data.get('node_type') == 'study':
            bp = data.get('body_part') or 'Unknown'
            stats[bp] = stats.get(bp, 0) + 1
    return stats
