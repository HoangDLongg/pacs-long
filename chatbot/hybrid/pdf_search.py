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

    def _tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        text = self._strip_accents(text)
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
            rrf_scores[did] = rrf_scores.get(did, 0) + w_dense / (k_rrf + rank + 1)
            doc_map[did] = doc
            
        for rank, doc in enumerate(sparse_results):
            did = doc["id"]
            rrf_scores[did] = rrf_scores.get(did, 0) + w_sparse / (k_rrf + rank + 1)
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
        def _fname(d):
            m = d.get("metadata") or {}
            if isinstance(m, str):
                try:
                    import json as _j; m = _j.loads(m)
                except Exception:
                    m = {}
            return m.get("filename") or f"report_{m.get('report_id', '?')}"
        log.info(f"[PDFHybrid] '{query[:30]}' → {len(final_list[:top_k])} results: "
                 + ", ".join(_fname(d) for d in final_list[:top_k]))
        return final_list[:top_k]

# Singleton instance
_pdf_retriever = PDFHybridRetriever()

def search_uploaded_docs(query: str, limit: int = 8) -> List[Dict]:
    """Hàm interface gọi từ bên ngoài để search kho PDF."""
    return _pdf_retriever.search(query, top_k=limit)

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
        score = r.get("score", 0)
        content = r.get("content", "").strip()
        
        if content:
            src = meta.get("filename") or (f"report_{meta.get('report_id')}" if meta.get("report_id") else "")
            context_parts.append(f"[{src} | {section.upper()}] (score={score:.4f}) {content}")
