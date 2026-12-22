import re
import math
import json
import logging
import unicodedata
from typing import List, Dict, Optional
import numpy as np

# Giả định có rank_bm25 cài sẵn
try:
    from rank_bm25 import BM25Okapi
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
    - Sparse Search: BM25Okapi
    - RRF: Hợp nhất và lọc
    """

    def __init__(self):
        self.bm25_index = None
        self.corpus = []
        raw_stopwords = {
            'là', 'của', 'và', 'có', 'được', 'trong', 'những',
            'gì', 'bao', 'gồm', 'như', 'thế', 'nào', 'cho', 'này',
            'đó', 'do', 'với', 'các', 'một', 'để', 'theo', 'khi', 'từ',
            'tại', 'sao', 'vì', 'về', 'bị', 'cũng', 'hay', 'hoặc',
        }
        self.stopwords = {self._strip_accents(w) for w in raw_stopwords}

    @staticmethod
    def _strip_accents(text: str) -> str:
        if not text:
            return ""
        text = unicodedata.normalize("NFC", text).lower()
        text = text.replace("đ", "d")
        return "".join(
            c for c in unicodedata.normalize("NFD", text)
            if unicodedata.category(c) != "Mn"
        )

    _INTERROGATIVE_RE = re.compile(
        r'\b(?:(?:do|tu|o)\s+dau|(?:tai|vi)\s+sao|(?:la|bi)\s+gi|nhu\s+the\s+nao|the\s+nao)\b'
    )
    _IMAGING_QUERY_RE = re.compile(
        r'\b(?:x\s*quang|xquang|chup|phim|ct|mri|sieu\s+am|vixray|mo\s+kinh|not\s+mo|'
        r'dam\s+mo|tham\s+nhiem|tran\s+dich|tran\s+khi|xep\s+phoi|long\s+nguc|bong\s+tim|'
        r'vom\s+hoanh|ron\s+phoi|goc\s+suon|ket\s+luan|mo\s+ta)\b'
    )

    def _tokenize(self, text: str, strip_interrogatives: bool = False) -> List[str]:
        if not text:
            return []
        text = self._strip_accents(text)
        if strip_interrogatives:
            text = self._INTERROGATIVE_RE.sub(' ', text)
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        tokens = text.split()
        return [t for t in tokens if t not in self.stopwords and len(t) > 1]

    @staticmethod
    def _filename_text(metadata) -> str:
        if not metadata:
            return ""
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except Exception:
                return ""
        fn = (metadata.get("filename") or "") if isinstance(metadata, dict) else ""
        if not fn:
            return ""
        stem = re.sub(r'\.[a-z0-9]{1,5}$', '', fn.lower())
        return re.sub(r'[-_]+', ' ', stem)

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
                fname_txt = self._filename_text(doc.get('metadata'))
                # Include title/filename stem (2x weight) so disease-name queries match immediately
                full_text = f"{fname_txt} {fname_txt} {doc.get('content', '')}" if fname_txt else doc.get('content', '')
                tokenized_corpus.append(self._tokenize(full_text))
            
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
            try:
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
                return results
            finally:
                release_db(conn)
        except Exception as e:
            log.error(f"[PDFHybrid] Dense search error: {e}")
            return []

    def sparse_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Tìm kiếm từ khóa bằng BM25 trên PDF chunks."""
        if not self.bm25_index or not self.corpus:
            return []
            
        tokens = self._tokenize(query, strip_interrogatives=True)
        if not tokens:
            return []
            
        scores = self.bm25_index.get_scores(tokens)
        # Fetch wider candidate pool then boost exact adjacent phrase matches
        # (e.g., "cam cum" / "benh cum" beats unrelated "cam giac ... dau dau cum")
        cand_k = min(len(self.corpus), max(top_k * 3, 30))
        top_indices = np.argsort(scores)[::-1][:cand_k]
        bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]

        results = []
        for idx in top_indices:
            score = float(scores[idx])
            if score <= 0:
                continue
            doc = dict(self.corpus[idx])
            if bigrams:
                fn_txt = self._filename_text(doc.get("metadata"))
                doc_ascii = self._strip_accents(f"{fn_txt} {doc.get('content', '')[:1500]}")
                doc_ascii = re.sub(r'[^a-z0-9\s]', ' ', doc_ascii)
                doc_ascii = re.sub(r'\s+', ' ', doc_ascii)
                hits = sum(1 for bg in bigrams if bg in doc_ascii)
                if hits:
                    score *= (1.0 + 0.45 * hits)
            doc["sparse_score"] = score
            results.append(doc)

        results.sort(key=lambda x: x["sparse_score"], reverse=True)
        return results[:top_k]

    @staticmethod
    def _doc_filename(doc: Dict) -> str:
        m = doc.get("metadata") or {}
        if isinstance(m, str):
            try:
                m = json.loads(m)
            except Exception:
                m = {}
        return (m.get("filename") or "") if isinstance(m, dict) else ""

    def search(self, query: str, top_k: int = 8) -> List[Dict]:
        if not self.bm25_index and getattr(self, '_build_attempted', False) is False:
            self._build_attempted = True
            self.build_index()
            
        if not self.bm25_index:
            # Nếu vẫn không có (do không có data PDF nào), fallback về dense
            return self.dense_search(query, top_k)

        fetch_k = max(top_k * 2, 15)
        dense_results = self.dense_search(query, fetch_k)
        sparse_results = self.sparse_search(query, fetch_k)

        # Balanced RRF (k=20) so exact BM25 medical-term hits are never
        # mathematically drowned out by disjoint dense results.
        w_dense = 0.45
        w_sparse = 0.55
        k_rrf = 20
        rrf_scores = {}
        doc_map = {}

        dense_filtered = [d for d in dense_results if d.get('dense_score', 0) >= 0.20]

        for rank, doc in enumerate(dense_filtered):
            did = doc["id"]
            rrf_scores[did] = rrf_scores.get(did, 0) + w_dense / (k_rrf + rank + 1)
            doc_map[did] = doc

        for rank, doc in enumerate(sparse_results):
            did = doc["id"]
            rrf_scores[did] = rrf_scores.get(did, 0) + w_sparse / (k_rrf + rank + 1)
            if did not in doc_map:
                doc_map[did] = doc
                doc_map[did]['dense_score'] = 0.0
            else:
                doc_map[did]['sparse_score'] = doc.get('sparse_score', 0.0)

        q_ascii = self._strip_accents(query)
        is_imaging_q = bool(self._IMAGING_QUERY_RE.search(q_ascii))

        # Hợp nhất & tránh 21k báo cáo ViX-Ray lấn át bài bệnh học khi câu hỏi không phải về X-quang
        final_list = []
        for did, score in rrf_scores.items():
            doc = doc_map[did]
            d_score = doc.get("dense_score", 0)
            s_score = doc.get("sparse_score", 0)

            if d_score < 0.20 and s_score < 0.15:
                continue

            fn = self._doc_filename(doc)
            if not is_imaging_q and fn.startswith("vixray_"):
                score *= 0.45

            doc["score"] = score
            doc["method"] = "pdf_hybrid"
            final_list.append(doc)

        final_list.sort(key=lambda x: x["score"], reverse=True)

        # Keep diversity: max 3 chunks per article, and at most 1 vixray chunk on non-imaging queries
        selected = []
        per_file: Dict[str, int] = {}
        vixray_cnt = 0
        for doc in final_list:
            fn = self._doc_filename(doc) or f"id_{doc['id']}"
            if not is_imaging_q and fn.startswith("vixray_"):
                if vixray_cnt >= 1:
                    continue
                vixray_cnt += 1
            if per_file.get(fn, 0) >= 3:
                continue
            per_file[fn] = per_file.get(fn, 0) + 1
            selected.append(doc)
            if len(selected) >= top_k:
                break

        log.info(f"[PDFHybrid] '{query[:30]}' → {len(selected)} results: "
                 + ", ".join(self._doc_filename(d) or f"report_{d.get('id')}" for d in selected))
        return selected

# Singleton instance
_pdf_retriever = PDFHybridRetriever()

def search_uploaded_docs(query: str, limit: int = 8) -> List[Dict]:
    """Hàm interface gọi từ bên ngoài để search kho PDF."""
    return _pdf_retriever.search(query, top_k=limit)

def _extract_relevant_excerpt(content: str, query: str = "", max_chars: int = 1200) -> str:
    """Rút trích đoạn liên quan nhất khi một chunk bài báo y khoa quá dài (VD 15KB)."""
    if not content or len(content) <= max_chars:
        return content

    # Remove web breadcrumb / footer boilerplate lines
    skip_prefixes = (
        "http://", "https://", "trang chủ", "chuyên mục bệnh học",
        "hotline:", "fanpage:", "website:", "tham khảo thêm:",
    )
    raw_lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    clean_lines = [
        ln for ln in raw_lines
        if not ln.lower().startswith(skip_prefixes) and len(ln) > 3
    ]
    if not clean_lines:
        return content[:max_chars]

    # Group lines into ~350-char blocks
    blocks: List[str] = []
    buf: List[str] = []
    buf_len = 0
    for ln in clean_lines:
        buf.append(ln)
        buf_len += len(ln) + 1
        if buf_len >= 320:
            blocks.append("\n".join(buf))
            buf, buf_len = [], 0
    if buf:
        blocks.append("\n".join(buf))

    q_tokens = set(_pdf_retriever._tokenize(query, strip_interrogatives=True)) if query else set()
    # Expand intent focus keywords when user asks "do đâu" / "nguyên nhân" / "tại sao"
    q_ascii = _pdf_retriever._strip_accents(query)
    focus_bonus = set()
    if any(k in q_ascii for k in ("do dau", "nguyen nhan", "tai sao", "vi sao", "lay")):
        focus_bonus.update({"nguyen", "nhan", "virus", "rut", "khuan", "gay", "lay", "muoi", "tac"})
    if any(k in q_ascii for k in ("trieu chung", "dau hieu", "bieu hien")):
        focus_bonus.update({"trieu", "chung", "dau", "hieu", "bieu", "hien", "sot", "ho"})
    if any(k in q_ascii for k in ("dieu tri", "chua", "thuoc", "phong")):
        focus_bonus.update({"dieu", "tri", "thuoc", "phong", "ngua", "vac", "xin"})

    scored = []
    for idx, blk in enumerate(blocks):
        b_tokens = set(_pdf_retriever._tokenize(blk))
        # Penalize pure table-of-contents blocks (many numbered headings, few sentences)
        is_toc = blk.count("1.") + blk.count("2.") + blk.count("3.") >= 3 and blk.count(".") <= 5
        score = len(q_tokens & b_tokens) * 3.0 + len(focus_bonus & b_tokens) * 2.0
        if is_toc:
            score *= 0.2
        scored.append((score, idx, blk))

    # Always keep the first non-TOC intro block + highest-scoring relevant blocks
    chosen_indices = []
    total_len = 0
    for score, idx, blk in sorted(scored, key=lambda x: (-x[0], x[1])):
        if idx in chosen_indices:
            continue
        if total_len + len(blk) > max_chars and chosen_indices:
            continue
        chosen_indices.append(idx)
        total_len += len(blk) + 5
        if total_len >= max_chars - 120:
            break

    if not chosen_indices:
        return "\n".join(blocks[:2])[:max_chars]

    chosen_indices.sort()
    return "\n...\n".join(blocks[i] for i in chosen_indices)[:max_chars]


def append_pdf_chunks(
    context_parts: List[str],
    pdf_results: List[Dict],
    header: str = "BÁO CÁO PDF:",
    query: str = "",
) -> None:
    """Format and append PDF search results to context."""
    if not pdf_results:
        return
    
    context_parts.append(header)
    for r in pdf_results:
        meta = r.get("metadata", {})
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except Exception:
                meta = {}
                
        section = meta.get("section", "general")
        score = r.get("score", 0)
        content = _extract_relevant_excerpt(r.get("content", "").strip(), query=query)
        
        if content:
            src = meta.get("filename") or (f"report_{meta.get('report_id')}" if meta.get("report_id") else "")
            context_parts.append(f"[{src} | {section.upper()}] (score={score:.4f}) {content}")
