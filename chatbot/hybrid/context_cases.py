import logging
from typing import List, Dict

from utils.models import get_knowledge_graph
from utils.database import get_db, release_db
from psycopg2.extras import RealDictCursor

# Import extracted modules
from graph.query_processor import process_query, has_entities
from graph.queries import local_query, global_query, _studies_to_worklist
from hybrid.sql_stats import (
    get_unread_studies, get_studies_by_month, get_stats,
    get_recent_studies, search_patients, run_ai_analysis
)
from hybrid.pdf_search import search_uploaded_docs, append_pdf_chunks
from hybrid.retriever import hybrid_search
from graph.reasoning import reasoning_to_context

log = logging.getLogger(__name__)

def append_ai_analysis_context(context_parts: list, study_id: int) -> None:
    """Thêm block PHÂN TÍCH AI từ bảng ai_analysis vào context cho LLM."""
    if not study_id:
        return
    ai_result = run_ai_analysis(study_id)
    if not ai_result or not ai_result.get('results'):
        return

    ai_lines = []
    for ai_item in ai_result.get('results', [])[:3]:
        predictions = ai_item.get('predictions', {})
        if predictions:
            for disease, confidence in list(predictions.items())[:5]:
                if confidence > 0.3:
                    ai_lines.append(f"    - {disease}: {confidence:.1%}")
        findings = ai_item.get('findings', [])
        if findings:
            for finding in findings[:3]:
                if isinstance(finding, dict):
                    disease = finding.get('disease', 'N/A')
                    confidence = finding.get('confidence', 0)
                    ai_lines.append(f"    - {disease}: {confidence:.1%}")
                elif isinstance(finding, str):
                    ai_lines.append(f"    - {finding}")
    if ai_lines:
        context_parts.append("  PHÂN TÍCH AI:")
        context_parts.extend(ai_lines)


def build_context(question: str, history: str = "") -> tuple:
    """
    Build context using process_query → route to appropriate handler.
    """
    G = get_knowledge_graph()
    pq = process_query(question, history)
    context_parts = []
    studies = []
    patients_data = []
    
    log.info(f"Intent: {pq.intent} | Entities: [D:{pq.diseases}, P:{pq.patient_names}, B:{pq.body_parts}, M:{pq.modalities}]")
    
    def log_route(route_name, sources):
        log.info(f"Route: {route_name} | Sources: {', '.join(sources)}")
    
    # Graph Reasoning: suy luận đa bước nếu câu hỏi phù hợp
    if G:
        from graph.entities import QueryEntities
        reasoning_entities = QueryEntities(
            diseases=pq.diseases, body_parts=pq.body_parts,
            patient_names=pq.patient_names, modalities=pq.modalities,
        )
        reasoning_ctx = reasoning_to_context(G, question, reasoning_entities)
        if reasoning_ctx:
            context_parts.append(reasoning_ctx)
            log.info(f"Reasoning: Injected {len(reasoning_ctx)} chars of graph reasoning")
    
    # 1. UNREAD: ca chưa đọc/chưa có báo cáo
    if pq.intent == 'unread':
        log_route("UNREAD", ["SQL(studies WHERE no report)"])
        unread, total_count = get_unread_studies(limit=20)
        if unread:
            context_parts.append(f"TỔNG CỘNG CÓ {total_count} CA CHƯA ĐỌC. DƯỚI ĐÂY LÀ DANH SÁCH {len(unread)} CA MỚI NHẤT CẦN ƯU TIÊN:")
            for r in unread[:15]:
                line = f"- [{r.get('study_date', '')}] {r['patient_name']} ({r['patient_code']}) - {r['modality']} - {r.get('body_part', '')} - Status: {r.get('status', 'N/A')}"
                context_parts.append(line)
            for r in unread[:4]:
                studies.append({
                    'study_id': r.get('study_id'), 'report_id': r.get('report_id'),
                    'patient_name': r.get('patient_name', ''), 'patient_code': r.get('patient_code', ''),
                    'study_date': str(r.get('study_date', '')), 'modality': r.get('modality', ''),
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'N/A'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            return "\n".join(context_parts), [], studies
        else:
            return "Tất cả ca đã được đọc.", [], []

    # 2. STATISTICS + MONTH
    if pq.intent == 'statistics' and pq.month:
        log_route("STATS+MONTH", ["SQL(studies.study_date)"])
        month_studies = get_studies_by_month(pq.month, pq.year,
                                              pq.modalities[0] if pq.modalities else None)
        filter_desc = f"tháng {pq.month}" + (f"/{pq.year}" if pq.year else "")
        if pq.modalities:
            filter_desc += f" ({pq.modalities[0]})"

        if month_studies:
            for r in month_studies:
                studies.append({
                    'study_id': r['study_id'], 'report_id': r.get('report_id'),
                    'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                    'study_date': str(r['study_date']), 'modality': r['modality'],
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            mod_count = {}
            for r in month_studies:
                mod = r.get('modality', '?')
                mod_count[mod] = mod_count.get(mod, 0) + 1
            context_parts.append(f"THỐNG KÊ {filter_desc.upper()}: {len(month_studies)} ca")
            context_parts.append("Theo modality: " + ", ".join(f"{k}={v}" for k, v in mod_count.items()))
            context_parts.append(f"\nTop {min(10, len(month_studies))} ca:")
            for r in month_studies[:10]:
                line = f"- [{r['study_date']}] {r['patient_name']} - {r['modality']} - {r.get('body_part', '')}"
                if r.get('conclusion'):
                    line += f" → {r['conclusion'][:100]}"
                context_parts.append(line)
            return "\n".join(context_parts), [], studies[:4]
        else:
            return f"(Không có ca chụp trong {filter_desc})", [], []

    # 3. MONTH (no statistics)
    if pq.month:
        log_route("MONTH", ["SQL(studies.study_date)"])
        month_studies = get_studies_by_month(pq.month, pq.year,
                                              pq.modalities[0] if pq.modalities else None)
        filter_desc = f"tháng {pq.month}" + (f"/{pq.year}" if pq.year else "")
        if month_studies:
            context_parts.append(f"CA CHỤP {filter_desc.upper()} ({len(month_studies)} ca):")
            for r in month_studies[:15]:
                line = f"- [{r['study_date']}] {r['patient_name']} ({r['patient_code']}) - {r['modality']} - {r.get('body_part', '')}"
                if r.get('conclusion'):
                    line += f" → {r['conclusion'][:100]}"
                context_parts.append(line)
            for r in month_studies[:4]:
                studies.append({
                    'study_id': r['study_id'], 'report_id': r.get('report_id'),
                    'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                    'study_date': str(r['study_date']), 'modality': r['modality'],
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            return "\n".join(context_parts), [], studies
        else:
            return f"(Không có ca chụp trong {filter_desc})", [], []

    # 4. STATISTICS (no month)
    if pq.intent == 'statistics':
        log_route("GLOBAL", ["SQL(stats)", "Graph(disease_statistics)"])
        result = global_query(G, question, db_stats_fn=get_stats)
        return result['context'], [], []

    # 5. RECENT
    if pq.intent == 'recent':
        log_route("RECENT", ["SQL(studies.study_date DESC)"])
        limit = pq.limit or 10
        recent = get_recent_studies(limit)
        if recent:
            context_parts.append(f"{len(recent)} CA CHỤP GẦN NHẤT:")
            for r in recent:
                line = f"- [{r['study_date']}] {r['patient_name']} ({r['patient_code']}) - {r['modality']} - {r.get('body_part', '')}"
                if r.get('conclusion'):
                    line += f"\n  Kết luận: {r['conclusion'][:150]}"
                context_parts.append(line)
                studies.append({
                    'study_id': r['study_id'], 'report_id': r.get('report_id'),
                    'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                    'study_date': str(r['study_date']), 'modality': r['modality'],
                    'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                    'conclusion': (r.get('conclusion') or '')[:200],
                })
            return "\n".join(context_parts), [], studies[:4]

    # 6. COMPARE
    if pq.intent == 'compare' and len(pq.patient_names) >= 2:
        log_route("COMPARE", ["SQL(patients)"])
        for name in pq.patient_names[:2]:
            db_patients = search_patients(name)
            if db_patients:
                p = db_patients[0]
                context_parts.append(f"=== {p['full_name']} (ID: {p['patient_id']}, {p.get('gender', '')}) ===")
                for s in p.get('studies', [])[:5]:
                    line = f"  [{s.get('study_date', '')}] {s.get('modality', '')} - {s.get('body_part', '')}"
                    if s.get('conclusion'):
                        line += f"\n    Kết luận: {s['conclusion'][:200]}"
                    context_parts.append(line)
                    append_ai_analysis_context(context_parts, s.get('study_id'))
                    studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
                patients_data.extend(db_patients)
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # 7. TIMELINE
    if pq.intent == 'timeline' and pq.patient_names:
        log_route("TIMELINE", ["SQL(patients)"])
        for name in pq.patient_names:
            db_patients = search_patients(name)
            if db_patients:
                p = db_patients[0]
                patients_data.extend(db_patients)
                context_parts.append(f"LỊCH SỬ KHÁM: {p['full_name']} (ID: {p['patient_id']})")
                for i, s in enumerate(p.get('studies', [])[:10], 1):
                    line = f"  {i}. [{s.get('study_date', '')}] {s.get('modality', '')} - {s.get('body_part', '')}"
                    if s.get('conclusion'):
                        line += f"\n     Kết luận: {s['conclusion'][:200]}"
                    context_parts.append(line)
                    append_ai_analysis_context(context_parts, s.get('study_id'))
                    studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # 8. SIMILAR
    if pq.intent == 'similar' and (pq.diseases or pq.patient_names):
        log_route("SIMILAR", ["Graph", "SQL"])
        if pq.diseases:
            result = local_query(G, None, question, search_fn=None)
            if result.get('context'):
                context_parts.append(result['context'])
                studies.extend(result.get('studies', []))
        if pq.patient_names:
            for name in pq.patient_names:
                db_patients = search_patients(name)
                if db_patients:
                    patients_data.extend(db_patients)
                    for p in db_patients:
                        context_parts.append(f"BN: {p['full_name']} ({p['patient_id']})")
                        for s in p.get('studies', [])[:3]:
                            if s.get('conclusion'):
                                context_parts.append(f"  - [{s.get('study_date', '')}] {s['conclusion'][:150]}")
                            append_ai_analysis_context(context_parts, s.get('study_id'))
                            studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # 9. EXPLAIN
    if pq.intent == 'explain' and pq.patient_names:
        explain_sources = ["Vector(PDF)", "SQL"]
        for name in pq.patient_names:
            uploaded = search_uploaded_docs(name, limit=5, patient_name=name)
            append_pdf_chunks(context_parts, uploaded, f"BÁO CÁO CỦA {name}:")
            db_patients = search_patients(name)
            if db_patients:
                patients_data.extend(db_patients)
                for p in db_patients:
                    for s in p.get('studies', [])[:5]:
                        if s.get('conclusion'):
                            context_parts.append(f"Kết luận [{s.get('study_date', '')}]: {s['conclusion'][:300]}")
                        append_ai_analysis_context(context_parts, s.get('study_id'))
                        studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
        if context_parts:
            context_parts.append("\nHãy giải thích kết luận trên bằng ngôn ngữ dễ hiểu cho bệnh nhân.")
            log_route("HYBRID", explain_sources)
            return "\n".join(context_parts), patients_data, studies

    # 10. SEARCH with entities
    if has_entities(pq):
        sources = []
        pdf_results = []

        if pq.patient_names:
            for name in pq.patient_names:
                uploaded = search_uploaded_docs(name, limit=8, patient_name=name)
                if uploaded:
                    pdf_results.extend(uploaded)
            if pdf_results:
                sources.append("Vector(PDF)")

        if pq.patient_names:
            for name in pq.patient_names:
                db_patients = search_patients(name)
                if db_patients:
                    patients_data.extend(db_patients)
                    for p in db_patients:
                        context_parts.append(f"BN: {p['full_name']} (ID: {p['patient_id']}, {p.get('gender', '')})")
                        for s in p.get('studies', [])[:5]:
                            line = f"  - [{s.get('study_date', '')}] {s.get('modality', '')}"
                            if s.get('conclusion'):
                                line += f" → {s['conclusion'][:150]}"
                            context_parts.append(line)
                            append_ai_analysis_context(context_parts, s.get('study_id'))
                            studies.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
                    sources.append("SQL(patients)")

        # Graph RAG
        if pq.diseases or pq.body_parts:
            from graph.entities import QueryEntities
            entities = QueryEntities(diseases=pq.diseases, body_parts=pq.body_parts,
                                      patient_names=pq.patient_names, modalities=pq.modalities,
                                      month=pq.month, year=pq.year)
            result = local_query(G, entities, question, search_fn=None)
            if result.get('context') and result['context'] != "Không tìm thấy thông tin phù hợp trong hệ thống.":
                context_parts.append(result['context'])
                studies.extend(result.get('studies', []))
            sources.append("Graph")

        # SQL body_part + abnormal
        if pq.body_parts:
            body_part = pq.body_parts[0]
            try:
                conn = get_db()
                cur = conn.cursor(cursor_factory=RealDictCursor)
                if pq.is_abnormal:
                    cur.execute("""
                        SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                               p.full_name AS patient_name, p.patient_id AS patient_code,
                               dr.id AS report_id, dr.conclusion, dr.findings
                        FROM studies s
                        JOIN patients p ON s.patient_id = p.id
                        LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
                        WHERE s.body_part ILIKE %s
                          AND (dr.conclusion ILIKE '%%bất thường%%' OR dr.conclusion ILIKE '%%abnormal%%'
                               OR dr.findings ILIKE '%%bất thường%%' OR dr.conclusion ILIKE '%%mờ%%'
                               OR dr.conclusion ILIKE '%%không bình thường%%')
                        ORDER BY s.study_date DESC LIMIT 10
                    """, (f'%{body_part}%',))
                else:
                    cur.execute("""
                        SELECT s.id AS study_id, s.modality, s.study_date, s.body_part,
                               p.full_name AS patient_name, p.patient_id AS patient_code,
                               dr.id AS report_id, dr.conclusion
                        FROM studies s
                        JOIN patients p ON s.patient_id = p.id
                        LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
                        WHERE s.body_part ILIKE %s
                        ORDER BY s.study_date DESC LIMIT 10
                    """, (f'%{body_part}%',))
                sql_results = [dict(r) for r in cur.fetchall()]
                cur.close()
                release_db(conn)
                if sql_results:
                    sources.append("SQL(body_part)")
                    context_parts.append(f"\nCA CHỤP {body_part.upper()} ({len(sql_results)} ca):")
                    for r in sql_results[:8]:
                        line = f"- [{r.get('study_date', '')}] {r['patient_name']} ({r['patient_code']}) - {r['modality']}"
                        if r.get('conclusion'):
                            line += f"\n  Kết luận: {r['conclusion'][:200]}"
                        context_parts.append(line)
                    for r in sql_results[:4]:
                        studies.append({
                            'study_id': r.get('study_id'), 'report_id': r.get('report_id'),
                            'patient_name': r.get('patient_name', ''), 'patient_code': r.get('patient_code', ''),
                            'study_date': str(r.get('study_date', '')), 'modality': r.get('modality', ''),
                            'body_part': r.get('body_part', ''), 'status': 'REPORTED',
                            'conclusion': (r.get('conclusion') or '')[:200],
                        })
            except Exception as e:
                log.error(f"Body part search error: {e}")

        if pdf_results:
            append_pdf_chunks(
                context_parts,
                pdf_results,
                f"\n=== BÁO CÁO PDF ({len(pdf_results)} kết quả) ===",
            )

        log_route("HYBRID", sources or ["Graph"])
        if context_parts:
            return "\n".join(context_parts), patients_data, studies

    # DEFAULT: Hybrid Vector PDF + Graph + diagnostic_reports
    search_query = question
    route_sources = []

    if G and (pq.diseases or pq.body_parts):
        from graph.entities import QueryEntities
        entities = QueryEntities(
            diseases=pq.diseases, body_parts=pq.body_parts,
            patient_names=pq.patient_names, modalities=pq.modalities,
            month=pq.month, year=pq.year,
        )
        graph_result = local_query(G, entities, question, search_fn=None)
        if graph_result.get('context') and graph_result['context'] != "Không tìm thấy thông tin phù hợp trong hệ thống.":
            context_parts.append(graph_result['context'])
            studies.extend(graph_result.get('studies', []))
            route_sources.append("Graph")

    patient_filter = pq.patient_names[0] if pq.patient_names else None
    pdf_results = search_uploaded_docs(search_query, limit=8, patient_name=patient_filter)
    if pdf_results:
        route_sources.append("Vector(PDF)")
        append_pdf_chunks(
            context_parts,
            pdf_results,
            f"KẾT QUẢ TỪ BÁO CÁO PDF ({len(pdf_results)} kết quả):",
        )

    rag_results = hybrid_search(search_query, top_k=15)
    if rag_results:
        route_sources.append("Vector+BM25(reports)")
        context_parts.append(f"\nKẾT QUẢ BÁO CÁO PACS ({len(rag_results)} báo cáo):")
        for r in rag_results[:15]:
            line = f"- {r['patient_name']} ({r['patient_code']}) - {r['study_date']} - {r['modality']}"
            if r.get('findings'):
                line += f"\n  Findings: {r['findings'][:300]}"
            if r.get('conclusion'):
                line += f"\n  Kết luận: {r['conclusion'][:200]}"
            context_parts.append(line)
            studies.append({
                'study_id': r['study_id'], 'report_id': r['report_id'],
                'patient_name': r['patient_name'], 'patient_code': r['patient_code'],
                'study_date': str(r['study_date']), 'modality': r['modality'],
                'body_part': r.get('body_part', ''), 'status': r.get('status', 'REPORTED'),
                'conclusion': (r.get('conclusion') or '')[:200],
                'score': r['score'],
            })

    if route_sources:
        log_route("HYBRID", route_sources)
    elif not context_parts:
        log_route("HYBRID", ["Vector+BM25(reports)"])

    if not context_parts:
        context_parts.append("(Không có dữ liệu PACS cho câu hỏi này)")

    return "\n".join(context_parts), patients_data, studies
