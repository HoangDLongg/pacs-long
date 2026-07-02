import logging
import re
from typing import List, Dict

from utils.models import get_knowledge_graph
from utils.database import get_db, release_db
from psycopg2.extras import RealDictCursor

# Import extracted modules
from graph.query_processor import process_query, has_entities, is_clinical_knowledge_query
from graph.queries import local_query, global_query, _studies_to_worklist, _remove_diacritics
from hybrid.sql_stats import (
    get_unread_studies, get_studies_by_month, get_stats,
    get_recent_studies, search_patients, run_ai_analysis
)
from hybrid.pdf_search import search_uploaded_docs, append_pdf_chunks, search_pdf_for_patient, pdf_results_to_ui_docs, pdf_results_to_studies
from hybrid.retriever import hybrid_search
from graph.reasoning import reasoning_to_context
from graph.query_expansion import expand_query

log = logging.getLogger(__name__)


def _study_text(study: dict) -> str:
    return f"{study.get('conclusion') or ''} {study.get('findings') or ''}".lower()


def _bm25_query_hint(query: str) -> str:
    """Bổ sung từ có dấu cho BM25 khi user gõ không dấu."""
    folded = _remove_diacritics(query.lower())
    hints = []
    if any(k in folded for k in ('phoi', 'nguc', 'chest', 'lung')):
        hints.append('viêm phổi phổi chest')
    if 'lao' in folded:
        hints.append('lao phổi tuberculosis')
    if 'gan' in folded:
        hints.append('viêm gan')
    if any(k in folded for k in ('nao', 'dau')):
        hints.append('não brain')
    return f"{query} {' '.join(hints)}" if hints else query


_BODY_PART_MATCH = {
    'CHEST': ['chest', 'phoi', 'pho', 'lung', 'nguc', 'ngực', 'phổi', 'tim', 'màng phổi'],
    'HEAD': ['brain', 'nao', 'não', 'đầu', 'dau'],
    'ABDOMEN': ['gan', 'liver', 'bụng', 'bung', 'thận', 'than'],
}


def _append_hybrid_rag_results(
    context_parts: list, studies: list, question: str,
    diseases: list = None, label: str = "PACS",
) -> bool:
    """BM25 + vector trên diagnostic_reports → context + pool cards."""
    base = expand_query(question)
    if diseases:
        base += ' ' + ' '.join(diseases)
    rag_query = _bm25_query_hint(base)
    rag_results = hybrid_search(rag_query, top_k=15)
    if not rag_results:
        return False
    context_parts.append(f"\nKẾT QUẢ BÁO CÁO {label} ({len(rag_results)} báo cáo):")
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
            'score': r.get('score', 0),
        })
    return True


def finalize_studies_for_ui(studies: List[Dict], pq, min_score: float = 0.35, max_items: int = 6) -> List[Dict]:
    """Dedupe + sort pool retrieval — chọn cards cuối qua select_studies_for_ui."""
    if not studies:
        return []

    by_id: Dict = {}
    for s in studies:
        sid = s.get('study_id') or s.get('id') or s.get('pdf_filename')
        if not sid:
            continue
        score = float(s.get('score') or 0)
        prev = by_id.get(sid)
        if not prev or score > float(prev.get('score') or 0):
            by_id[sid] = s

    result = list(by_id.values())

    scored = [s for s in result if s.get('score')]
    if scored:
        max_sc = max(float(s.get('score') or 0) for s in scored)
        # RRF hybrid ~0.01–0.05; dense/BM25 chuẩn hóa ~0.3–1.0
        threshold = min_score if max_sc >= 0.3 else 0.0
        result = [
            s for s in result
            if not s.get('score') or float(s.get('score') or 0) >= threshold
        ]

    result.sort(key=lambda x: float(x.get('score') or 0), reverse=True)
    return result[:max_items]


_CITED_NAME_SKIP = {
    'Bệnh Nhân', 'Kết Luận', 'Theo Ngày', 'Ngày Chụp', 'Tháng Năm',
    'Ca Chụp', 'Báo Cáo', 'Thông Tin', 'Hình Ảnh', 'Đánh Giá',
    'Dưới Đây', 'Có Thể', 'Không Có', 'Như Sau', 'Theo Dõi',
    'Khám Bệnh', 'Xét Nghiệm', 'Chụp CT', 'Chụp MRI', 'Kết Quả',
    'Mô Tả', 'Lâm Sàng', 'Chẩn Đoán', 'Hệ Thống', 'Trong Hệ',
}


def extract_cited_patient_names(answer: str) -> List[str]:
    """Parse tên BN mà LLM trích dẫn trong câu trả lời."""
    if not answer:
        return []
    answer = re.sub(r'\*+', '', answer)
    cap_vi = r'[A-ZÂĂÊÔƠƯÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]'
    low_vi = r'[a-zâăêôơưàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]'
    pattern = rf'({cap_vi}{low_vi}+\s+{cap_vi}{low_vi}+(?:\s+{cap_vi}{low_vi}+){{0,2}})'
    found = []
    for name in re.findall(pattern, answer):
        if name in _CITED_NAME_SKIP:
            continue
        words = name.split()
        if len(words) < 2:
            continue
        if name not in found:
            found.append(name)
    return found


def extract_cited_patient_codes(answer: str) -> List[str]:
    """Parse mã BN trong answer, vd (A000801) hoặc IDC0008."""
    if not answer:
        return []
    found = []
    for code in re.findall(r'\(([A-Z]{1,4}\d{3,8})\)', answer):
        if code not in found:
            found.append(code)
    for code in re.findall(r'\b([A-Z]{1,3}\d{4,8})\b', answer):
        if code not in found:
            found.append(code)
    return found


def extract_cited_patients_with_codes(answer: str) -> List[Dict]:
    """Parse cặp Tên BN (MÃ) — ưu tiên hơn tên rời trong đoạn 'các BN khác'."""
    if not answer:
        return []
    clean = re.sub(r'\*+', '', answer)
    cap_vi = r'[A-ZÂĂÊÔƠƯÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]'
    low_vi = r'[a-zâăêôơưàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]'
    pattern = rf'({cap_vi}{low_vi}+(?:\s+{cap_vi}{low_vi}+){{1,3}})\s*\(([A-Z]{{1,4}}\d{{3,8}})\)'
    results = []
    for name, code in re.findall(pattern, clean):
        name = name.strip()
        if name in _CITED_NAME_SKIP:
            continue
        entry = {'name': name, 'code': code}
        if not any(e['code'] == code for e in results):
            results.append(entry)
    return results


def _cited_from_answer(answer: str, pool: List[Dict]) -> tuple:
    """Tên + mã BN mà LLM nhắc trong câu trả lời."""
    if not answer:
        return [], []
    clean = re.sub(r'\*+', '', answer)

    structured = extract_cited_patients_with_codes(clean)
    if structured:
        return [e['name'] for e in structured], [e['code'] for e in structured]

    codes = extract_cited_patient_codes(clean)
    if codes:
        return [], codes

    names = extract_cited_patient_names(clean)
    if not names:
        seen = []
        for s in pool:
            pname = s.get('patient_name') or ''
            if pname and _patient_name_in_answer(pname, clean) and pname not in seen:
                seen.append(pname)
        names = seen
    return names, []


def _study_matches_cited(study: dict, cited_names: List[str], cited_codes: List[str]) -> bool:
    pcode = (study.get('patient_code') or '').upper()
    code_set = {c.upper() for c in cited_codes}
    if cited_codes:
        return bool(pcode and pcode in code_set)
    pname = study.get('patient_name') or ''
    return bool(cited_names and any(_patient_name_matches(pname, cn) for cn in cited_names))


def _patient_name_matches(db_name: str, cited_name: str) -> bool:
    a = _remove_diacritics((db_name or '').lower())
    b = _remove_diacritics((cited_name or '').lower())
    if not a or not b:
        return False
    if b in a or a in b:
        return True
    a_tokens = set(a.split())
    b_tokens = set(b.split())
    return len(a_tokens & b_tokens) >= 2


def _patient_name_in_answer(name: str, answer: str) -> bool:
    """Tên BN (không phân biệt dấu/hoa) có xuất hiện trong answer không."""
    name_tokens = [t for t in _remove_diacritics(name.lower()).split() if len(t) > 1]
    if len(name_tokens) < 2:
        return False
    answer_fold = _remove_diacritics(answer.lower())
    return sum(1 for t in name_tokens if t in answer_fold) >= 2


def _study_mentioned_in_answer(study: dict, answer: str) -> bool:
    """Kiểm tra conclusion/findings hoặc filename có được LLM nhắc tới không."""
    answer_lower = answer.lower()
    
    filename = (study.get('pdf_filename') or '').lower()
    if filename and filename in answer_lower:
        return True

    text = _study_text(study)
    if not text.strip():
        return True
    answer_fold = _remove_diacritics(answer_lower)
    skip = {'hình', 'ảnh', 'theo', 'dõi', 'nghĩ', 'nhiều', 'đến', 'của', 'bệnh', 'nhân'}
    words = [
        w for w in re.findall(r'[a-zà-ỹđ]{4,}', _remove_diacritics(text))
        if w not in skip
    ]
    if not words:
        return True
    return sum(1 for w in words[:10] if w in answer_fold) >= 2


def enrich_studies_for_cited_patients(
    studies: List[Dict], cited: List[str], studies_per_patient: int = 4
) -> List[Dict]:
    """Bổ sung ca từ DB cho BN được LLM nhắc nhưng chưa có trong retrieval pool."""
    pool = list(studies)
    seen_ids = {
        s.get('study_id') or s.get('id')
        for s in pool
        if s.get('study_id') or s.get('id')
    }

    for cn in cited:
        db_patients = search_patients(cn)
        for p in db_patients[:1]:
            if not _patient_name_matches(p.get('full_name', ''), cn):
                continue
            for s in (p.get('studies') or [])[:studies_per_patient]:
                sid = s.get('study_id')
                if sid and sid in seen_ids:
                    continue
                if sid:
                    seen_ids.add(sid)
                pool.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
            break
    return pool


def enrich_studies_for_patient_codes(
    studies: List[Dict], codes: List[str], studies_per_patient: int = 3
) -> List[Dict]:
    """Bổ sung ca từ DB theo mã BN (A000801, IDC0008...)."""
    pool = list(studies)
    seen_ids = {
        s.get('study_id') or s.get('id')
        for s in pool
        if s.get('study_id') or s.get('id')
    }

    for code in codes:
        if any((s.get('patient_code') or '').upper() == code.upper() for s in pool):
            continue
        db_patients = search_patients(code)
        for p in db_patients[:1]:
            pid = (p.get('patient_id') or '').upper()
            if code.upper() not in pid and pid != code.upper():
                continue
            for s in (p.get('studies') or [])[:studies_per_patient]:
                sid = s.get('study_id')
                if sid and sid in seen_ids:
                    continue
                if sid:
                    seen_ids.add(sid)
                pool.extend(_studies_to_worklist([s], p['full_name'], p['patient_id']))
            break
    return pool


def _diversify_by_patient(
    studies: List[Dict], max_per_patient: int = 2, max_total: int = 6
) -> List[Dict]:
    """Round-robin ca theo BN — tránh 14 card cùng một người."""
    by_patient: Dict[str, List[Dict]] = {}
    for s in studies:
        pname = s.get('patient_name') or ''
        by_patient.setdefault(pname, []).append(s)
    for pname in by_patient:
        by_patient[pname].sort(key=lambda x: float(x.get('score') or 0), reverse=True)

    patient_order = sorted(
        by_patient.keys(),
        key=lambda p: float(by_patient[p][0].get('score') or 0),
        reverse=True,
    )

    result: List[Dict] = []
    round_idx = 0
    while len(result) < max_total:
        added = False
        for pname in patient_order:
            items = by_patient[pname]
            if round_idx < len(items) and round_idx < max_per_patient:
                result.append(items[round_idx])
                added = True
                if len(result) >= max_total:
                    break
        if not added:
            break
        round_idx += 1
    return result


def filter_studies_by_cited_patients(studies: List[Dict], answer: str, max_items: int = 6) -> List[Dict]:
    """Chỉ giữ ca của BN mà LLM thực sự trích dẫn trong câu trả lời."""
    if not studies or not answer:
        return []

    cited = extract_cited_patient_names(answer)
    if not cited:
        # Fallback: tên trong pool xuất hiện trong answer (LLM viết thường / không dấu)
        seen_names = []
        for s in studies:
            pname = s.get('patient_name') or ''
            if pname and _patient_name_in_answer(pname, answer) and pname not in seen_names:
                seen_names.append(pname)
        cited = seen_names

    studies = enrich_studies_for_cited_patients(studies, cited)

    by_patient: List[Dict] = []
    seen_ids = set()
    for s in studies:
        pname = s.get('patient_name') or ''
        
        if not pname and s.get('pdf_filename'):
            m = re.search(r'\d+([A-Za-z]+)\d+\.pdf', s['pdf_filename'])
            if m:
                pname = re.sub(r'([A-Z])', r' \1', m.group(1)).strip()
                s['patient_name'] = pname

        is_mentioned = _study_mentioned_in_answer(s, answer)
        
        if not is_mentioned:
            if not cited:
                continue
            if not pname or not any(_patient_name_matches(pname, cn) for cn in cited):
                continue
                
        sid = s.get('study_id') or s.get('id') or s.get('pdf_filename')
        if not sid:
            continue
        if sid in seen_ids:
            continue
        seen_ids.add(sid)
        by_patient.append(s)

    if not by_patient:
        log.info("[UI] LLM did not cite any studies or patient names — hiding cards")
        return []

    if len(cited) > 1:
        result = _diversify_by_patient(by_patient, max_per_patient=2, max_total=max_items)
        log.info(f"[UI] Cited patients {cited} → {len(result)} studies (diversified)")
        return result

    mentioned = [s for s in by_patient if _study_mentioned_in_answer(s, answer)]
    result = mentioned if mentioned else by_patient

    result.sort(key=lambda x: float(x.get('score') or 0), reverse=True)
    log.info(f"[UI] Retained {len(result)} studies for cards")
    return result[:max_items]


def _dedupe_studies(studies: List[Dict]) -> List[Dict]:
    by_id: Dict = {}
    for s in studies:
        sid = s.get('study_id') or s.get('id') or s.get('pdf_filename')
        if not sid:
            continue
        score = float(s.get('score') or 0)
        prev = by_id.get(sid)
        if not prev or score > float(prev.get('score') or 0):
            by_id[sid] = s
    result = list(by_id.values())
    result.sort(key=lambda x: float(x.get('score') or 0), reverse=True)
    return result


def _study_matches_terms(study: dict, terms: List[str]) -> bool:
    if not terms:
        return True
    text = _remove_diacritics(_study_text(study))
    expanded = list(terms)
    for term in terms:
        if term in _BODY_PART_MATCH:
            expanded.extend(_BODY_PART_MATCH[term])
    for term in expanded:
        term_fold = _remove_diacritics(term.lower())
        if term_fold in text:
            return True
        primary = term_fold.split()[0] if term_fold.split() else ''
        if len(primary) > 2 and primary in text:
            return True
        if primary == 'lao' and ('tb' in text or 'tuberculosis' in text):
            return True
    return False


def select_studies_for_ui(
    studies: List[Dict],
    question: str,
    history: str = "",
    answer: str = "",
    max_items: int = 6,
) -> List[Dict]:
    """
    Chọn cards theo loại câu hỏi:
    - Tìm bệnh → các ca liên quan bệnh (lọc conclusion/findings)
    - Tìm BN → ca của BN + ca tương tự (BN khác trong pool)
    """
    if not studies:
        return []

    pq = process_query(question, history)
    if is_clinical_knowledge_query(question, pq):
        return []

    pool = _dedupe_studies(studies)

    if pq.patient_names:
        pool = enrich_studies_for_cited_patients(pool, pq.patient_names, studies_per_patient=4)
        pool = _dedupe_studies(pool)

        primary, similar = [], []
        for s in pool:
            pname = s.get('patient_name') or ''
            if any(_patient_name_matches(pname, qn) for qn in pq.patient_names):
                primary.append(s)
            else:
                similar.append(s)

        max_primary = min(4, max_items)
        primary = primary[:max_primary]
        slots = max_items - len(primary)
        if slots > 0 and similar:
            similar = _diversify_by_patient(similar, max_per_patient=2, max_total=slots)
        result = primary + similar
        log.info(f"[UI] Patient query {pq.patient_names} → {len(primary)} own + {len(similar)} similar")
        return result[:max_items]

    search_terms = list(pq.diseases or []) + list(pq.body_parts or [])
    is_disease_search = bool(search_terms) or pq.intent in ('search', 'similar')

    if is_disease_search:
        if search_terms:
            matched = [s for s in pool if _study_matches_terms(s, search_terms)]
            if not matched:
                matched = pool
        else:
            matched = pool

        cited_names, cited_codes = _cited_from_answer(answer, pool)
        if cited_names or cited_codes:
            work_pool = list(pool)
            if cited_codes:
                work_pool = enrich_studies_for_patient_codes(work_pool, cited_codes)
            if cited_names:
                work_pool = enrich_studies_for_cited_patients(work_pool, cited_names)
            work_pool = _dedupe_studies(work_pool)

            primary = [
                s for s in work_pool
                if _study_matches_cited(s, cited_names, cited_codes)
            ]
            if primary:
                result = _diversify_by_patient(primary, max_per_patient=2, max_total=max_items)
                log.info(
                    f"[UI] Disease + LLM cited codes={cited_codes} names={cited_names} "
                    f"→ {len(result)} cards"
                )
                return result[:max_items]

        result = _diversify_by_patient(matched, max_per_patient=2, max_total=max_items)
        log.info(f"[UI] Disease search {search_terms or pq.intent} → {len(result)} cards")
        return result

    if pq.intent in ('statistics', 'unread', 'recent', 'compare', 'timeline', 'explain') or pq.month:
        return finalize_studies_for_ui(pool, pq, max_items=max_items)

    return _diversify_by_patient(pool, max_per_patient=2, max_total=max_items)[:max_items]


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
    pdf_documents = []

    def _finish(context, patients, study_list):
        if isinstance(context, list):
            context = "\n".join(context)
        return context, patients, _dedupe_studies(study_list), pdf_documents

    def _add_patient_pdf(name: str, pdf_results: list) -> None:
        pdfs = search_pdf_for_patient(name)
        if not pdfs:
            return
        pdf_results.extend(pdfs)
        append_pdf_chunks(
            context_parts, pdfs,
            f"\n=== BÁO CÁO PDF/TXT BỆNH NHÂN {name.upper()} ({len(pdfs)} đoạn) ===",
        )
        pdf_documents.extend(pdf_results_to_ui_docs(pdfs, name))
    
    log.info(f"Intent: {pq.intent} | Entities: [D:{pq.diseases}, P:{pq.patient_names}, B:{pq.body_parts}, M:{pq.modalities}]")
    
    def log_route(route_name, sources):
        log.info(f"Route: {route_name} | Sources: {', '.join(sources)}")

    if is_clinical_knowledge_query(question, pq):
        log_route("CLINICAL", ["LLM-only", "Vector(PDF)"])
        pdf_results = search_uploaded_docs(expand_query(question), limit=8)
        if pdf_results:
            append_pdf_chunks(
                context_parts,
                pdf_results,
                f"TÀI LIỆU Y KHOA ĐÍNH KÈM ({len(pdf_results)} đoạn):",
            )
            pdf_documents.extend(pdf_results_to_ui_docs(pdf_results, None))
            studies.extend(pdf_results_to_studies(pdf_results))
            return _finish(context_parts, [], studies)
            
        return _finish(
            "(Câu hỏi kiến thức lâm sàng — trả lời từ kiến thức y khoa, không tra cứu ca PACS.)",
            [], [],
        )
    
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
            return _finish(context_parts, [], studies)
        else:
            return _finish("Tất cả ca đã được đọc.", [], [])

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
            return _finish(context_parts, [], studies)
        else:
            return _finish(f"(Không có ca chụp trong {filter_desc})", [], [])


    # 4. STATISTICS (no month)
    if pq.intent == 'statistics':
        log_route("GLOBAL", ["SQL(stats)", "Graph(disease_statistics)"])
        result = global_query(G, question, db_stats_fn=get_stats)
        return _finish(result['context'], [], [])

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
            return _finish(context_parts, [], studies)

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
            return _finish(context_parts, patients_data, studies)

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
            return _finish(context_parts, patients_data, studies)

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
            return _finish(context_parts, patients_data, studies)

    # 9. EXPLAIN
    if pq.intent == 'explain' and pq.patient_names:
        explain_sources = ["Vector(PDF/TXT)", "SQL"]
        for name in pq.patient_names:
            patient_pdfs = search_pdf_for_patient(name)
            if patient_pdfs:
                append_pdf_chunks(context_parts, patient_pdfs, f"BÁO CÁO PDF/TXT BỆNH NHÂN {name.upper()}:")
                pdf_documents.extend(pdf_results_to_ui_docs(patient_pdfs, name))
            else:
                uploaded = search_uploaded_docs(name, limit=5, patient_name=name)
                append_pdf_chunks(context_parts, uploaded, f"BÁO CÁO CỦA {name}:")
                pdf_documents.extend(pdf_results_to_ui_docs(uploaded, name))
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
            return _finish(context_parts, patients_data, studies)

    # 10. SEARCH with entities
    if has_entities(pq):
        sources = []
        pdf_results = []

        if pq.patient_names:
            for name in pq.patient_names:
                _add_patient_pdf(name, pdf_results)
            patient_filter = pq.patient_names[0]
            if pdf_results:
                sources.append("Vector(PDF/TXT-patient)")
        else:
            patient_filter = None

        if not pdf_results:
            uploaded = search_uploaded_docs(question, limit=8, patient_name=patient_filter)
            if uploaded:
                pdf_results.extend(uploaded)
                append_pdf_chunks(
                    context_parts, uploaded,
                    f"\n=== TÀI LIỆU PDF/TXT ({len(uploaded)} kết quả) ===",
                )
                pdf_documents.extend(pdf_results_to_ui_docs(uploaded))
                sources.append("Vector(PDF/TXT)")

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
        if pq.diseases or pq.body_parts or pq.patient_names:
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

        # BM25 báo cáo PACS khi tìm theo bệnh/vùng (không có tên BN cụ thể)
        if (pq.diseases or pq.body_parts) and not pq.patient_names:
            if _append_hybrid_rag_results(context_parts, studies, question, diseases=pq.diseases):
                sources.append("Vector+BM25(reports)")

        log_route("HYBRID", sources or ["Graph"])
        if context_parts:
            return _finish(context_parts, patients_data, studies)

    # 11. MONTH (no statistics)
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
            return _finish(context_parts, [], studies)
        else:
            return _finish(f"(Không có ca chụp trong {filter_desc})", [], [])

    # DEFAULT: Graph + diagnostic_reports (BM25)
    search_query = _bm25_query_hint(expand_query(question))
    route_sources = []

    if G and (pq.diseases or pq.body_parts or pq.patient_names):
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
    uploaded = search_uploaded_docs(search_query, limit=8, patient_name=patient_filter)
    if uploaded:
        route_sources.append("Vector(PDF/TXT)")
        append_pdf_chunks(
            context_parts,
            uploaded,
            f"KẾT QUẢ TỪ TÀI LIỆU PDF/TXT ({len(uploaded)} kết quả):",
        )
        pdf_documents.extend(pdf_results_to_ui_docs(uploaded))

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

    return _finish(context_parts, patients_data, studies)
