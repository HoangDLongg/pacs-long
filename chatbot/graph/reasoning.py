"""
graph/reasoning.py — Multi-hop reasoning trên Knowledge Graph y tế.

Các chức năng suy luận nâng cao:
1. detect_disease_progression  — Phát hiện diễn biến bệnh theo thời gian
2. find_comorbidities          — Tìm bệnh đồng mắc (hay xuất hiện cùng nhau)
3. predict_risk                — Dự đoán nguy cơ bệnh cho 1 bệnh nhân
4. detect_temporal_trends      — Phát hiện xu hướng bệnh tăng/giảm theo tháng
5. find_infection_cluster      — Tìm nhóm bệnh nhân cùng bệnh nhiễm trùng trong khoảng thời gian gần
"""

import logging
from typing import Dict, List, Optional, Tuple
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import unicodedata

log = logging.getLogger(__name__)

def remove_accents(input_str):
    if not input_str:
        return ""
    nfkd_form = unicodedata.normalize('NFKD', input_str)
    return u"".join([c for c in nfkd_form if not unicodedata.combining(c)])



# ── 1. Disease Progression (Diễn biến bệnh theo thời gian) ──

def detect_disease_progression(G, patient_id: int = None) -> List[Dict]:
    """
    Phát hiện bệnh nhân có diễn biến bệnh lý qua nhiều lần chụp.
    
    Ví dụ: Lần 1 chụp thấy "Nốt mờ phổi" → Lần 2 thấy "U phổi" → Lần 3 thấy "Ung thư phổi"
    → Hệ thống nhận ra đây là chuỗi tiến triển bệnh.
    
    Returns:
        List of {patient_name, patient_id, progression: [{date, disease}]}
    """
    # Định nghĩa các chuỗi tiến triển bệnh đã biết
    PROGRESSION_CHAINS = [
        ['Nốt mờ phổi', 'U phổi', 'Ung thư phổi', 'Ung thư'],
        ['Viêm gan', 'Xơ gan', 'Ung thư gan'],
        ['Thoái hóa', 'Thoát vị'],
        ['Viêm phổi', 'Lao phổi'],
        ['Sỏi', 'Sỏi thận'],
        ['Thiếu máu', 'Suy thận'],
    ]

    results = []

    # Lấy danh sách bệnh nhân cần phân tích
    patient_nodes = []
    for node, data in G.nodes(data=True):
        if data.get('node_type') != 'patient':
            continue
        if patient_id and data.get('db_id') != patient_id:
            continue
        patient_nodes.append((node, data))

    for pnode, pdata in patient_nodes:
        # Thu thập tất cả bệnh + ngày phát hiện của bệnh nhân này
        disease_timeline = []

        for _, study_node, edata in G.out_edges(pnode, data=True):
            if edata.get('relation') != 'HAS_STUDY':
                continue
            sdata = G.nodes[study_node]
            study_date = sdata.get('study_date', '')

            for _, report_node, r_edata in G.out_edges(study_node, data=True):
                if r_edata.get('relation') != 'HAS_REPORT':
                    continue
                for _, disease_node, d_edata in G.out_edges(report_node, data=True):
                    if d_edata.get('relation') != 'MENTIONS_DISEASE':
                        continue
                    ddata = G.nodes[disease_node]
                    disease_timeline.append({
                        'date': str(study_date),
                        'disease': ddata.get('name', ''),
                    })

        if len(disease_timeline) < 2:
            continue

        # Sắp xếp theo ngày
        disease_timeline.sort(key=lambda x: x['date'])
        disease_names = [d['disease'] for d in disease_timeline]

        # Kiểm tra xem có khớp với chuỗi tiến triển nào không
        for chain in PROGRESSION_CHAINS:
            matched_steps = []
            for step in chain:
                for entry in disease_timeline:
                    if step.lower() in entry['disease'].lower() and entry not in matched_steps:
                        matched_steps.append(entry)
                        break

            if len(matched_steps) >= 2:
                results.append({
                    'patient_name': pdata.get('name'),
                    'patient_id': pdata.get('patient_id'),
                    'progression': matched_steps,
                    'chain_matched': ' → '.join(e['disease'] for e in matched_steps),
                })
                break  # Mỗi bệnh nhân chỉ lấy 1 chuỗi rõ nhất

    log.info(f"Reasoning: detect_disease_progression → {len(results)} patients with progression")
    return results


# ── 2. Comorbidity Analysis (Bệnh đồng mắc) ──

def find_comorbidities(G, disease_name: str = None, top_k: int = 10) -> List[Dict]:
    """
    Tìm các cặp bệnh hay xuất hiện đồng thời trên cùng 1 bệnh nhân.
    
    Ví dụ: "Tiểu đường" thường đi kèm "Tăng huyết áp" (72% bệnh nhân)
    
    Args:
        disease_name: Nếu chỉ định, chỉ tìm bệnh đồng mắc với bệnh này.
        top_k: Số cặp bệnh trả về.
        
    Returns:
        List of {disease_a, disease_b, co_occurrence_count, patients: [name...]}
    """
    # Bước 1: Gom tất cả bệnh của từng bệnh nhân
    patient_diseases = defaultdict(set)
    patient_names = {}

    for node, data in G.nodes(data=True):
        if data.get('node_type') != 'patient':
            continue
        pkey = node
        patient_names[pkey] = data.get('name', '?')

        for _, target, edata in G.out_edges(pkey, data=True):
            if edata.get('relation') == 'HAS_DISEASE':
                ddata = G.nodes[target]
                patient_diseases[pkey].add(ddata.get('name', ''))

    # Bước 2: Đếm cặp bệnh đồng mắc
    pair_count = Counter()
    pair_patients = defaultdict(list)

    for pkey, diseases in patient_diseases.items():
        disease_list = sorted(diseases)
        for i in range(len(disease_list)):
            for j in range(i + 1, len(disease_list)):
                pair = (disease_list[i], disease_list[j])
                pair_count[pair] += 1
                pair_patients[pair].append(patient_names[pkey])

    # Bước 3: Lọc theo disease_name nếu có
    results = []
    for (d_a, d_b), count in pair_count.most_common(top_k * 3):
        if disease_name:
            if disease_name.lower() not in d_a.lower() and disease_name.lower() not in d_b.lower():
                continue
        if count >= 2:  # Chỉ lấy cặp xuất hiện >= 2 lần
            results.append({
                'disease_a': d_a,
                'disease_b': d_b,
                'co_occurrence_count': count,
                'patients': pair_patients[(d_a, d_b)][:5],
            })
        if len(results) >= top_k:
            break

    log.info(f"Reasoning: find_comorbidities('{disease_name}') → {len(results)} pairs")
    return results


# ── 3. Risk Prediction (Dự đoán nguy cơ) ──

def predict_risk(G, patient_id: int) -> Dict:
    """
    Dự đoán nguy cơ bệnh cho 1 bệnh nhân dựa trên suy luận đa bước:
    
    Bước 1: Lấy danh sách bệnh hiện tại của bệnh nhân A
    Bước 2: Tìm tất cả bệnh nhân khác cũng mắc các bệnh giống A
    Bước 3: Xem những bệnh nhân đó còn mắc thêm bệnh gì mà A chưa có
    Bước 4: Đếm tần suất → Xếp hạng nguy cơ
    
    Returns:
        {patient_name, current_diseases, risk_diseases: [{disease, probability, evidence_patients}]}
    """
    patient_key = f"patient:{patient_id}"
    if not G.has_node(patient_key):
        return {}

    pdata = G.nodes[patient_key]

    # Bước 1: Bệnh hiện tại của bệnh nhân
    current_diseases = set()
    for _, target, edata in G.out_edges(patient_key, data=True):
        if edata.get('relation') == 'HAS_DISEASE':
            current_diseases.add(G.nodes[target].get('name', ''))

    if not current_diseases:
        return {
            'patient_name': pdata.get('name'),
            'current_diseases': [],
            'risk_diseases': [],
            'reasoning_steps': 'Không tìm thấy bệnh lý nào trong hồ sơ.'
        }

    # Bước 2: Tìm bệnh nhân tương tự (cùng ít nhất 1 bệnh)
    similar_patients = set()
    for disease_name in current_diseases:
        disease_key = f"disease:{disease_name}"
        if not G.has_node(disease_key):
            continue
        for pred in G.predecessors(disease_key):
            pred_data = G.nodes[pred]
            if pred_data.get('node_type') == 'patient' and pred != patient_key:
                similar_patients.add(pred)

    # Bước 3: Gom bệnh của những bệnh nhân tương tự mà bệnh nhân hiện tại CHƯA có
    risk_counter = Counter()
    risk_evidence = defaultdict(list)

    for sp in similar_patients:
        sp_name = G.nodes[sp].get('name', '?')
        for _, target, edata in G.out_edges(sp, data=True):
            if edata.get('relation') == 'HAS_DISEASE':
                other_disease = G.nodes[target].get('name', '')
                if other_disease not in current_diseases:
                    risk_counter[other_disease] += 1
                    risk_evidence[other_disease].append(sp_name)

    # Bước 4: Tính xác suất và xếp hạng
    total_similar = len(similar_patients) if similar_patients else 1
    risk_diseases = []
    for disease, count in risk_counter.most_common(5):
        probability = count / total_similar
        if probability >= 0.1:  # Chỉ lấy nguy cơ >= 10%
            risk_diseases.append({
                'disease': disease,
                'probability': round(probability, 2),
                'evidence_count': count,
                'evidence_patients': risk_evidence[disease][:3],
            })

    log.info(f"Reasoning: predict_risk(patient:{patient_id}) → {len(risk_diseases)} risks from {len(similar_patients)} similar patients")

    return {
        'patient_name': pdata.get('name'),
        'patient_id': pdata.get('patient_id'),
        'current_diseases': list(current_diseases),
        'similar_patients_count': len(similar_patients),
        'risk_diseases': risk_diseases,
    }


# ── 4. Temporal Trend Detection (Xu hướng bệnh theo thời gian) ──

def detect_temporal_trends(G, months: int = 6) -> List[Dict]:
    """
    Phát hiện xu hướng tăng/giảm của từng loại bệnh theo tháng.
    
    Returns:
        List of {disease, trend: 'increasing'|'decreasing'|'stable', monthly_counts: {month: count}}
    """
    disease_monthly = defaultdict(lambda: defaultdict(int))

    for node, data in G.nodes(data=True):
        if data.get('node_type') != 'report':
            continue

        report_date = data.get('report_date') or data.get('created_at')
        if not report_date:
            continue

        # Parse month key
        try:
            if isinstance(report_date, str):
                month_key = report_date[:7]  # "2025-06"
            else:
                month_key = report_date.strftime('%Y-%m')
        except Exception:
            continue

        # Tìm bệnh của report này
        for _, target, edata in G.out_edges(node, data=True):
            if edata.get('relation') == 'MENTIONS_DISEASE':
                disease_name = G.nodes[target].get('name', '')
                disease_monthly[disease_name][month_key] += 1

    # Phân tích trend
    results = []
    for disease, monthly in disease_monthly.items():
        if len(monthly) < 2:
            continue

        sorted_months = sorted(monthly.items())
        counts = [c for _, c in sorted_months]

        # Trend đơn giản: so sánh nửa đầu vs nửa cuối
        mid = len(counts) // 2
        avg_first = sum(counts[:mid]) / max(mid, 1)
        avg_second = sum(counts[mid:]) / max(len(counts) - mid, 1)

        if avg_second > avg_first * 1.3:
            trend = 'increasing'
        elif avg_second < avg_first * 0.7:
            trend = 'decreasing'
        else:
            trend = 'stable'

        results.append({
            'disease': disease,
            'trend': trend,
            'monthly_counts': dict(sorted_months[-months:]),
            'total': sum(counts),
        })

    # Sắp xếp: tăng trước, rồi giảm, rồi ổn định
    trend_order = {'increasing': 0, 'decreasing': 1, 'stable': 2}
    results.sort(key=lambda x: (trend_order.get(x['trend'], 3), -x['total']))

    log.info(f"Reasoning: detect_temporal_trends → {len(results)} diseases analyzed")
    return results


# ── 5. Infection Cluster (Cụm lây nhiễm) ──

def find_infection_cluster(G, disease_name: str = None, days: int = 30) -> List[Dict]:
    """
    Tìm nhóm bệnh nhân cùng mắc bệnh NHIỄM TRÙNG trong khoảng thời gian gần nhau.
    Gợi ý khả năng lây nhiễm hoặc ổ dịch.
    
    Returns:
        List of {disease, cluster_size, date_range, patients: [{name, date, body_part}]}
    """
    INFECTIOUS_KEYWORDS = ['viêm phổi', 'lao phổi', 'nhiễm trùng', 'viêm gan', 'covid', 'cúm']

    # Gom các ca bệnh nhiễm trùng
    infection_cases = defaultdict(list)

    for node, data in G.nodes(data=True):
        if data.get('node_type') != 'disease':
            continue

        dname = data.get('name', '')

        # Lọc: chỉ lấy bệnh nhiễm trùng
        if disease_name:
            if disease_name.lower() not in dname.lower():
                continue
        else:
            is_infectious = any(kw in dname.lower() for kw in INFECTIOUS_KEYWORDS)
            cat = data.get('category', '').lower()
            if not is_infectious and 'nhiễm' not in cat:
                continue

        # Tìm tất cả bệnh nhân mắc bệnh này
        for pred in G.predecessors(node):
            pdata = G.nodes[pred]
            if pdata.get('node_type') != 'patient':
                continue

            # Lấy ngày chụp sớm nhất
            for _, study_node, edata in G.out_edges(pred, data=True):
                if edata.get('relation') != 'HAS_STUDY':
                    continue
                sdata = G.nodes[study_node]
                study_date = sdata.get('study_date', '')
                infection_cases[dname].append({
                    'patient_name': pdata.get('name'),
                    'patient_id': pdata.get('patient_id'),
                    'date': str(study_date),
                    'body_part': sdata.get('body_part', ''),
                })

    # Phân tích cluster: nhóm các ca gần nhau về thời gian
    results = []
    for dname, cases in infection_cases.items():
        if len(cases) < 2:
            continue

        cases.sort(key=lambda x: x['date'])

        # Tìm cluster: các ca trong vòng N ngày
        clusters = []
        current_cluster = [cases[0]]

        for i in range(1, len(cases)):
            try:
                d1 = datetime.strptime(cases[i - 1]['date'][:10], '%Y-%m-%d')
                d2 = datetime.strptime(cases[i]['date'][:10], '%Y-%m-%d')
                if (d2 - d1).days <= days:
                    current_cluster.append(cases[i])
                else:
                    if len(current_cluster) >= 2:
                        clusters.append(current_cluster)
                    current_cluster = [cases[i]]
            except (ValueError, TypeError):
                current_cluster.append(cases[i])

        if len(current_cluster) >= 2:
            clusters.append(current_cluster)

        for cluster in clusters:
            results.append({
                'disease': dname,
                'cluster_size': len(cluster),
                'date_range': f"{cluster[0]['date'][:10]} → {cluster[-1]['date'][:10]}",
                'patients': cluster[:10],
            })

    results.sort(key=lambda x: x['cluster_size'], reverse=True)
    log.info(f"Reasoning: find_infection_cluster → {len(results)} clusters found")
    return results


# ── Format kết quả reasoning thành context cho LLM ──

def reasoning_to_context(G, question: str, entities) -> str:
    """
    Chạy tất cả reasoning phù hợp và format thành context text cho LLM.
    """
    context_parts = []
    q_lower = question.lower()

    # Nếu hỏi về tiến triển/diễn biến bệnh
    if any(kw in q_lower for kw in ['tiến triển', 'diễn biến', 'progression', 'nặng lên', 'chuyển biến']):
        patient_id = None
        if entities and entities.patient_names:
            # Tìm patient_id từ tên
            for node, data in G.nodes(data=True):
                if data.get('node_type') == 'patient':
                    for name in entities.patient_names:
                        graph_name = remove_accents(data.get('name', '').lower())
                        search_name = remove_accents(name.lower())
                        if search_name in graph_name or graph_name in search_name:
                            patient_id = data.get('db_id')
                            break

        progressions = detect_disease_progression(G, patient_id)
        if progressions:
            context_parts.append("PHÂN TÍCH DIỄN BIẾN BỆNH (Graph Reasoning):")
            for p in progressions[:5]:
                context_parts.append(f"  - {p['patient_name']} ({p['patient_id']}): {p['chain_matched']}")

    # Nếu hỏi về bệnh đồng mắc
    if any(kw in q_lower for kw in ['đồng mắc', 'kèm theo', 'comorbid', 'đi kèm', 'liên quan']):
        disease = entities.diseases[0] if entities and entities.diseases else None
        combos = find_comorbidities(G, disease)
        if combos:
            context_parts.append("BỆNH ĐỒNG MẮC (Graph Reasoning):")
            for c in combos[:5]:
                patients_str = ', '.join(c['patients'][:3])
                context_parts.append(f"  - {c['disease_a']} + {c['disease_b']}: {c['co_occurrence_count']} BN ({patients_str})")

    # Nếu hỏi về nguy cơ/dự đoán
    if any(kw in q_lower for kw in ['nguy cơ', 'rủi ro', 'risk', 'dự đoán', 'predict', 'khả năng bị']):
        if entities and entities.patient_names:
            for node, data in G.nodes(data=True):
                if data.get('node_type') == 'patient':
                    for name in entities.patient_names:
                        graph_name = remove_accents(data.get('name', '').lower())
                        search_name = remove_accents(name.lower())
                        if search_name in graph_name or graph_name in search_name:
                            risk = predict_risk(G, data.get('db_id'))
                            if risk and risk.get('risk_diseases'):
                                context_parts.append(f"DỰ ĐOÁN NGUY CƠ CHO {risk['patient_name']} (Graph Multi-hop Reasoning):")
                                context_parts.append(f"  Bệnh hiện tại: {', '.join(risk['current_diseases'])}")
                                context_parts.append(f"  Phân tích từ {risk['similar_patients_count']} BN tương tự:")
                                for rd in risk['risk_diseases']:
                                    evidence = ', '.join(rd['evidence_patients'])
                                    context_parts.append(f"  - Nguy cơ {rd['disease']}: {rd['probability']:.0%} ({rd['evidence_count']} BN tương tự: {evidence})")
                            break

    # Nếu hỏi về xu hướng/trend
    if any(kw in q_lower for kw in ['xu hướng', 'trend', 'tăng', 'giảm', 'biến động']):
        trends = detect_temporal_trends(G)
        if trends:
            context_parts.append("XU HƯỚNG BỆNH THEO THỜI GIAN (Graph Reasoning):")
            trend_labels = {'increasing': '📈 Tăng', 'decreasing': '📉 Giảm', 'stable': '➡️ Ổn định'}
            for t in trends[:8]:
                label = trend_labels.get(t['trend'], t['trend'])
                months_str = ', '.join(f"{m}:{c}" for m, c in t['monthly_counts'].items())
                context_parts.append(f"  - {t['disease']}: {label} (Tổng: {t['total']} ca | {months_str})")

    # Nếu hỏi về ổ dịch/lây nhiễm/cluster
    if any(kw in q_lower for kw in ['lây nhiễm', 'ổ dịch', 'cluster', 'bùng phát', 'dịch']):
        disease = entities.diseases[0] if entities and entities.diseases else None
        clusters = find_infection_cluster(G, disease)
        if clusters:
            context_parts.append("PHÂN TÍCH Ổ DỊCH (Graph Reasoning):")
            for cl in clusters[:3]:
                context_parts.append(f"  - {cl['disease']}: {cl['cluster_size']} ca trong {cl['date_range']}")
                for pt in cl['patients'][:5]:
                    context_parts.append(f"    • {pt['patient_name']} ({pt['date'][:10]})")

    return "\n".join(context_parts)
