import re
import math
import logging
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
        self.stopwords = {'là', 'của', 'và', 'có', 'được', 'trong', 'những',
                          'gì', 'bao', 'gồm', 'như', 'thế', 'nào', 'cho', 'này',
                          'đó', 'với', 'các', 'một', 'để', 'theo', 'khi', 'từ'}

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
    results = _pdf_retriever.search(query, top_k=limit * 3 if patient_name else limit)
    
    if patient_name and results:
        # Lọc: chỉ giữ chunks có chứa tên bệnh nhân
        name_lower = patient_name.lower()
        name_parts = name_lower.split()
        
        filtered = []
        for r in results:
            content = (r.get('content', '') or '').lower()
            # Khớp nếu tên đầy đủ hoặc ít nhất 2 phần của tên xuất hiện trong chunk
            if name_lower in content:
                filtered.append(r)
            elif len(name_parts) >= 2 and sum(1 for p in name_parts if p in content) >= 2:
                filtered.append(r)
        
        if filtered:
            log.info(f"PDF_Filter: {len(results)} → {len(filtered)} chunks (filtered by '{patient_name}')")
            return filtered[:limit]
        # Nếu lọc ra rỗng, trả về kết quả gốc nhưng log cảnh báo
        log.info(f"PDF_Filter: No chunks matched '{patient_name}', returning unfiltered")
    
    return results[:limit]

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
            context_parts.append(f"[{section.upper()}] (score={score:.4f}) {content}")
