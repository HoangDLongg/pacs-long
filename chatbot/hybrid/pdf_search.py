import re
import math
import logging
from typing import List, Dict, Optional
import numpy as np

# Giả định có rank_bm25 cài sẵn
try:
    from rank_bm25 import BM25Plus as BM25Okapi
except ImportError:
    BM25Okapi = None

from psycopg2.extras import RealDictCursor
from utils.database import get_db, release_db
from utils.models import get_embedding_model

log = logging.getLogger(__name__)

class PDFHybridRetriever:
    """
    Hybrid Retriever dành riêng cho kho PDF Upload (chatbot_embeddings):
    - Dense Search: Dùng pgvector
    - Sparse Search: BM25Plus (fix lỗi điểm âm của Okapi)
    - RRF: Hợp nhất và lọc
    """

    def __init__(self):
        self.bm25_index = None
        self.corpus = []
        self.stopwords = {'là', 'của', 'và', 'có', 'được', 'trong', 'những',
                          'gì', 'bao', 'gồm', 'như', 'thế', 'nào', 'cho', 'này',
                          'đó', 'với', 'các', 'một', 'để', 'theo', 'khi', 'từ',
                          'bệnh', 'nhân', 'bác', 'sĩ', 'chẩn', 'đoán', 'điều', 'trị'}

    def _tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        text = text.lower()
        text = re.sub(r'[^\w\sàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]', ' ', text)
        tokens = text.split()
        return [t for t in tokens if t not in self.stopwords and len(t) > 1]

    def build_index(self):
        """Khởi tạo hoặc cập nhật BM25 Index từ chatbot_embeddings."""
        log.info("[PDFHybrid] Bắt đầu build BM25 Index từ chatbot_embeddings...")
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        try:
            cur.execute("""
                SELECT id, content, metadata, chunk_index, source
                FROM chatbot_embeddings
                WHERE source IN ('upload', 'report')
            """)
            rows = cur.fetchall()
            self.corpus = []
            tokenized_corpus = []
            for row in rows:
                doc = dict(row)
                self.corpus.append(doc)
                tokenized_corpus.append(self._tokenize(doc.get('content', '')))
            
            if BM25Okapi and tokenized_corpus:
                self.bm25_index = BM25Okapi(tokenized_corpus)
                log.info(f"[PDFHybrid] Đã build xong BM25 Index cho {len(self.corpus)} chunks PDF.")
            else:
                log.warning("[PDFHybrid] Không có dữ liệu PDF hoặc thiếu thư viện BM25.")
        except Exception as e:
            log.error(f"[PDFHybrid] Lỗi khi build index: {e}")
        finally:
            cur.close()
            release_db(conn)

    def dense_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Tìm kiếm ngữ nghĩa dùng pgvector trên PDF chunks."""
        model = get_embedding_model()
        if not model:
            return []
        
        try:
            query_vec = model.encode_query(query)
            if query_vec is None:
                return []
            
            conn = get_db()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("""
                SELECT id, content, metadata, chunk_index, source,
                       1 - (embedding <=> %s::vector) AS dense_score
                FROM chatbot_embeddings
                WHERE source IN ('upload', 'report') AND embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, (str(query_vec), str(query_vec), top_k))
            
            results = []
            for row in cur.fetchall():
                d = dict(row)
                d["dense_score"] = round(float(d.get("dense_score", 0)), 4)
                results.append(d)
                
            cur.close()
            release_db(conn)
            return results
        except Exception as e:
            log.error(f"[PDFHybrid] Dense search error: {e}")
            return []

    def sparse_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Tìm kiếm từ khóa bằng BM25 trên PDF chunks."""
        if not self.bm25_index or not self.corpus:
            return []
            
        tokens = self._tokenize(query)
        if not tokens:
            return []
            
        scores = self.bm25_index.get_scores(tokens)
        top_indices = np.argsort(scores)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            score = scores[idx]
            if score > 0:
                doc = dict(self.corpus[idx])
                doc["sparse_score"] = float(score)
                results.append(doc)
                
        return results

    def search(self, query: str, top_k: int = 8) -> List[Dict]:
        if not self.bm25_index and getattr(self, '_build_attempted', False) is False:
            self._build_attempted = True
            self.build_index()
            
        if not self.bm25_index:
            # Nếu vẫn không có (do không có data PDF nào), fallback về dense
            return self.dense_search(query, top_k)
            
        dense_results = self.dense_search(query, top_k)
        sparse_results = self.sparse_search(query, top_k)
        
        # Trọng số
        tokens = self._tokenize(query)
        if len(tokens) <= 3:
            w_dense = 0.5
            w_sparse = 0.5
        else:
            w_dense = 0.6
            w_sparse = 0.4
            
        # RRF k=60
        k_rrf = 60
        rrf_scores = {}
        doc_map = {}
        
        dense_filtered = [d for d in dense_results if d.get('dense_score', 0) >= 0.20]
        
        for rank, doc in enumerate(dense_filtered):
            did = doc["id"]
            rrf_scores[did] = rrf_scores.get(did, 0) + 1.0 / (k_rrf + rank + 1)
            doc_map[did] = doc
            
        for rank, doc in enumerate(sparse_results):
            did = doc["id"]
            rrf_scores[did] = rrf_scores.get(did, 0) + 1.0 / (k_rrf + rank + 1)
            if did not in doc_map:
                doc_map[did] = doc
                doc_map[did]['dense_score'] = 0.0
                
        # Hợp nhất
        final_list = []
        for did, score in rrf_scores.items():
            doc = doc_map[did]
            d_score = doc.get("dense_score", 0)
            s_score = doc.get("sparse_score", 0)
            
            if d_score < 0.20 and s_score < 0.15:
                continue
                
            doc["score"] = score
            doc["method"] = "pdf_hybrid"
            final_list.append(doc)
            
        final_list.sort(key=lambda x: x["score"], reverse=True)
        result = final_list[:top_k]
        log.info(f"PDF_RRF: {len(result)} results for '{query[:30]}'")
        for idx, doc in enumerate(result[:3]):
            d_score = doc.get('dense_score', 0)
            s_score = doc.get('sparse_score', 0)
            meta = doc.get('metadata', {})
            section = "General"
            if isinstance(meta, str):
                import json
                try:
                    section = json.loads(meta).get('section', 'General')
                except:
                    pass
            elif isinstance(meta, dict):
                section = meta.get('section', 'General')
                
            log.info(f"  [{idx+1}] Score:{doc['score']:.4f} (D:{d_score:.4f}, S:{s_score:.4f}) | Sec: {section}")
            
        return result

# Singleton instance
_pdf_retriever = PDFHybridRetriever()

def search_uploaded_docs(query: str, limit: int = 8, patient_name: str = None) -> List[Dict]:
    """Hàm interface gọi từ bên ngoài để search kho PDF. Lọc theo tên BN nếu có."""
    from hybrid.sql_stats import remove_diacritics

    results = _pdf_retriever.search(query, top_k=limit * 3 if patient_name else limit)

    if patient_name and results:
        name_fold = remove_diacritics(patient_name.lower())
        name_parts = [remove_diacritics(p) for p in patient_name.split() if len(p) > 1]

        filtered = []
        for r in results:
            content_fold = remove_diacritics((r.get('content', '') or '').lower())
            meta = r.get('metadata', {})
            if isinstance(meta, str):
                import json
                try:
                    meta = json.loads(meta)
                except Exception:
                    meta = {}
            filename_fold = remove_diacritics(
                (meta.get('filename') or meta.get('file_name') or '').lower()
            )
            if name_fold in content_fold or name_fold in filename_fold:
                filtered.append(r)
            elif len(name_parts) >= 2 and sum(
                1 for p in name_parts if p in content_fold or p in filename_fold
            ) >= 2:
                filtered.append(r)

        if filtered:
            log.info(f"PDF_Filter: {len(results)} → {len(filtered)} chunks (filtered by '{patient_name}')")
            return filtered[:limit]
        log.info(f"PDF_Filter: No chunks matched '{patient_name}', returning unfiltered")

    return results[:limit]


def search_pdf_for_patient(patient_name: str, limit: int = 12) -> List[Dict]:
    """Tìm chunk PDF gắn với bệnh nhân (ưu tiên tên file + header báo cáo)."""
    from hybrid.sql_stats import remove_diacritics

    if not patient_name or not patient_name.strip():
        return []

    parts = [p for p in re.findall(r'[A-Za-zÀ-ỹ]{2,}', patient_name) if len(p) > 1]
    if len(parts) < 2:
        return []

    unaccent_full = remove_diacritics(patient_name)
    part_folds = [remove_diacritics(p.lower()) for p in parts]

    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        # Filename: cần khớp ít nhất 2 phần tên (tránh nhầm file y khoa chung)
        fname_conds = []
        fname_params = []
        for p, pf in zip(parts[:4], part_folds[:4]):
            fname_conds.append("(metadata::text ILIKE %s OR metadata::text ILIKE %s)")
            fname_params.extend([f'%{p}%', f'%{pf}%'])

        fname_where = " AND ".join(fname_conds[:2]) if len(fname_conds) >= 2 else fname_conds[0]

        cur.execute(f"""
            SELECT id, content, metadata, chunk_index, source
            FROM chatbot_embeddings
            WHERE source IN ('upload', 'report')
              AND (
                ({fname_where})
                OR content ILIKE %s OR content ILIKE %s
              )
            ORDER BY chunk_index
            LIMIT %s
        """, (
            *fname_params[:4],
            f'%{patient_name}%', f'%{unaccent_full}%',
            limit * 6,
        ))
        rows = [dict(r) for r in cur.fetchall()]
    except Exception as e:
        log.error(f"[PDF] search_pdf_for_patient error: {e}")
        rows = []
    finally:
        cur.close()
        release_db(conn)

    name_fold = remove_diacritics(patient_name.lower())
    matched = []
    seen_ids = set()

    for row in rows:
        if row['id'] in seen_ids:
            continue
        meta = _parse_meta(row.get('metadata'))
        filename = (meta.get('filename') or meta.get('file_name') or '')
        content = row.get('content') or ''
        fname_fold = remove_diacritics(filename.lower())
        content_fold = remove_diacritics(content.lower())
        header_fold = content_fold[:800]

        fname_hits = sum(1 for p in part_folds if p in fname_fold)
        is_patient_file = fname_hits >= 2

        is_patient_report = False
        if name_fold in header_fold:
            report_markers = ('ho ten bn', 'ho ten', 'phieu ket qua', 'ma bn', 'ket qua chan doan')
            if any(m in header_fold for m in report_markers):
                is_patient_report = True
            elif sum(1 for p in part_folds if p in header_fold) >= 2:
                is_patient_report = True

        if is_patient_file or is_patient_report:
            seen_ids.add(row['id'])
            d = dict(row)
            d['score'] = 1.0
            d['dense_score'] = 1.0
            d['sparse_score'] = 0.0
            d['method'] = 'pdf_patient'
            matched.append(d)

    log.info(f"[PDF] Patient '{patient_name}' → {len(matched)} chunks (strict)")
    return matched[:limit]


def pdf_results_to_ui_docs(pdf_results: List[Dict], patient_name: str = '') -> List[Dict]:
    """Chuyển chunk PDF → danh sách hiển thị UI (filename, section, excerpt)."""
    docs = []
    seen_files = set()
    for r in pdf_results:
        meta = _parse_meta(r.get('metadata'))
        filename = meta.get('filename') or meta.get('file_name') or ''
        if not filename or filename in seen_files:
            continue
        seen_files.add(filename)
        section = meta.get('section', 'general')
        content = (r.get('content') or '').strip()
        docs.append({
            'filename': filename,
            'file_type': 'TXT' if filename.lower().endswith('.txt') else 'PDF',
            'section': section,
            'excerpt': content[:500],
            'patient_name': patient_name or meta.get('patient_name', ''),
        })
    return docs

def append_pdf_chunks(context_parts: List[str], pdf_results: List[Dict], header: str = "BÁO CÁO PDF:") -> None:
    """Format and append PDF search results to context."""
    if not pdf_results:
        return
    
    import json
    context_parts.append(header)
    for r in pdf_results:
        meta = r.get("metadata", {})
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except:
                meta = {}
                
        section = meta.get("section", "general")
        filename = meta.get("filename", meta.get("file_name", "Tài_liệu_PDF"))
        score = r.get("score", 0)
        content = r.get("content", "").strip()
        
        if content:
            context_parts.append(f"[{filename} | {section.upper()}] {content}")


def _parse_patient_name_from_content(content: str) -> str:
    m = re.search(
        r'(?:Họ tên BN|Ho ten BN|Họ tên|Họ và tên)[:\s]+([A-Za-zÀ-ỹ][A-Za-zÀ-ỹ\s]{3,60})',
        content, re.I,
    )
    if m:
        return m.group(1).strip().split('\n')[0].strip()
    return ''


def _parse_meta(raw) -> dict:
    import json
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return {}
    return {}


def _study_id_from_filename(filename: str):
    import re
    m = re.search(r'_(\d+)\.pdf$', filename, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r'(\d{4,})\.pdf$', filename, re.I)
    if m:
        return int(m.group(1))
    return None


def _lookup_study_worklist(study_id: int) -> dict:
    """Map study_id (từ tên file PDF) → worklist card."""
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT s.id AS study_id, s.modality, s.study_date, s.body_part, s.status,
                   p.full_name AS patient_name, p.patient_id AS patient_code,
                   dr.id AS report_id, dr.conclusion, dr.findings
            FROM studies s
            JOIN patients p ON s.patient_id = p.id
            LEFT JOIN diagnostic_reports dr ON dr.study_id = s.id
            WHERE s.id = %s
            LIMIT 1
        """, (study_id,))
        row = cur.fetchone()
        cur.close()
        release_db(conn)
        if not row:
            return {}
        d = dict(row)
        d['study_date'] = str(d.get('study_date') or '')
        d['conclusion'] = (d.get('conclusion') or d.get('findings') or '')[:200]
        return d
    except Exception as e:
        log.warning(f"[PDF] study lookup {study_id}: {e}")
        return {}


def pdf_results_to_studies(pdf_results: List[Dict]) -> List[Dict]:
    """Chuyển kết quả PDF search → worklist cards (link study_id từ filename)."""
    if not pdf_results:
        return []

    studies = []
    seen = set()
    for r in pdf_results:
        meta = _parse_meta(r.get("metadata"))
        filename = meta.get("filename") or meta.get("file_name") or ""
        if not filename or filename in seen:
            continue

        study_id = _study_id_from_filename(filename)
        card = None
        if study_id:
            card = _lookup_study_worklist(study_id)
        if card and card.get('study_id'):
            key = card['study_id']
            if key in seen:
                continue
            seen.add(key)
            seen.add(filename)
            card['score'] = float(r.get('score') or 0)
            content = (r.get('content') or '').strip()
            if content and not card.get('conclusion'):
                card['conclusion'] = content[:200]
            card['pdf_filename'] = filename
            studies.append(card)
            continue

        # Fallback: card từ chunk (không có study trong DB)
        content = (r.get('content') or '').strip()
        if not content:
            continue
        seen.add(filename)
        pname = meta.get('patient_name', '') or _parse_patient_name_from_content(content)
        studies.append({
            'study_id': study_id or filename,
            'patient_name': pname,
            'patient_code': meta.get('patient_code', ''),
            'study_date': meta.get('study_date', ''),
            'modality': meta.get('modality', 'PDF'),
            'body_part': meta.get('section', meta.get('body_part', '')),
            'status': 'REPORTED',
            'conclusion': content[:200],
            'score': float(r.get('score') or 0),
            'pdf_filename': filename,
        })

    log.info(f"[PDF] Worklist cards from PDF: {len(studies)}")
    return studies
