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

class HybridRetriever:
    """
    Hybrid Retriever phiên bản y tế (PACS):
    - Dense Search: Dùng pgvector (toán tử <=>) trên bảng diagnostic_reports.
    - Sparse Search: Dùng thuật toán BM25Okapi (rank_bm25) cache trên bộ nhớ.
    - RRF: Hợp nhất và lọc theo ngưỡng.
    """

    def __init__(self):
        self.bm25_index = None
        self.corpus = []
        # Các stopwords phổ biến tiếng Việt và y tế cơ bản
        self.stopwords = {'là', 'của', 'và', 'có', 'được', 'trong', 'những',
                          'gì', 'bao', 'gồm', 'như', 'thế', 'nào', 'cho', 'này',
                          'đó', 'với', 'các', 'một', 'để', 'theo', 'khi', 'từ',
                          'bệnh', 'nhân', 'hình', 'ảnh', 'kết', 'quả', 'thấy'}

    def _tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        text = text.lower()
        # Loại bỏ ký tự đặc biệt, giữ lại chữ cái và số
        text = re.sub(r'[^\w\sàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]', ' ', text)
        tokens = text.split()
        return [t for t in tokens if t not in self.stopwords and len(t) > 1]

    def build_index(self):
        """Khởi tạo hoặc cập nhật BM25 Index từ database PACS."""
        log.info("[HybridRetriever] Bắt đầu build BM25 Index từ diagnostic_reports...")
        conn = get_db()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        try:
            cur.execute("""
                SELECT dr.id AS report_id, dr.study_id, dr.findings, dr.conclusion,
                       dr.recommendation, dr.report_date,
                       s.modality, s.study_date, s.body_part, s.description, s.status,
                       p.full_name AS patient_name, p.patient_id AS patient_code
                FROM diagnostic_reports dr
                JOIN studies s ON dr.study_id = s.id
                JOIN patients p ON s.patient_id = p.id
            """)
            rows = cur.fetchall()
            self.corpus = []
            tokenized_corpus = []
            for row in rows:
                doc = dict(row)
                self.corpus.append(doc)
                # BM25 dựa trên findings + conclusion
                content = f"{doc.get('findings', '')} {doc.get('conclusion', '')}"
                tokenized_corpus.append(self._tokenize(content))
            
            if BM25Okapi:
                self.bm25_index = BM25Okapi(tokenized_corpus)
                log.info(f"[HybridRetriever] Đã build xong BM25 Index cho {len(self.corpus)} báo cáo.")
            else:
                log.warning("[HybridRetriever] Không có rank_bm25, BM25 bị vô hiệu hóa.")
        except Exception as e:
            log.error(f"[HybridRetriever] Lỗi khi build index: {e}")
        finally:
            cur.close()
            release_db(conn)

    def dense_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Tìm kiếm ngữ nghĩa dùng pgvector."""
        model = get_embedding_model()
        if not model:
            return []
        
        try:
            query_vec = model.encode_query(query)
            if query_vec is None:
                return []
            
            conn = get_db()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            # Dùng <=> theo đúng báo cáo
            cur.execute("""
                SELECT dr.id AS report_id, dr.study_id, dr.findings, dr.conclusion,
                       dr.recommendation, dr.report_date,
                       s.modality, s.study_date, s.body_part, s.description, s.status,
                       p.full_name AS patient_name, p.patient_id AS patient_code,
                       1 - (dr.embedding <=> %s::vector) AS score
                FROM diagnostic_reports dr
                JOIN studies s ON dr.study_id = s.id
                JOIN patients p ON s.patient_id = p.id
                WHERE dr.embedding IS NOT NULL
                ORDER BY dr.embedding <=> %s::vector
                LIMIT %s
            """, (str(query_vec), str(query_vec), top_k * 2))
            
            results = []
            for row in cur.fetchall():
                d = dict(row)
                d["dense_score"] = float(d.pop("score", 0))
                results.append(d)
                
            cur.close()
            release_db(conn)
            return results
        except Exception as e:
            log.error(f"[HybridRetriever] Dense search error: {e}")
            return []

    def sparse_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Tìm kiếm từ khóa bằng BM25Okapi."""
        if not self.bm25_index or not self.corpus:
            return []
            
        tokens = self._tokenize(query)
        if not tokens:
            return []
            
        scores = self.bm25_index.get_scores(tokens)
        top_indices = np.argsort(scores)[::-1][:top_k * 2]
        
        results = []
        max_score = max(scores) if max(scores) > 0 else 1.0
        
        for idx in top_indices:
            score = scores[idx]
            if score > 0:
                doc = self.corpus[idx].copy()
                doc["sparse_score"] = score / max_score  # Chuẩn hóa
                results.append(doc)
        return results

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Hybrid RRF Search đúng chuẩn luận văn 2.6.1."""
        if not self.corpus:
            self.build_index()
            
        dense_results = self.dense_search(query, top_k)
        sparse_results = self.sparse_search(query, top_k)
        
        # 1. Trọng số tự động điều chỉnh
        tokens = self._tokenize(query)
        if len(tokens) <= 3:
            w_dense = 0.5
            w_sparse = 0.5
        else:
            w_dense = 0.6
            w_sparse = 0.4
            
        # 2. Áp dụng RRF (k=60)
        k_rrf = 60
        rrf_scores = {}
        doc_map = {}
        
        # Lọc dense_score < 0.40 theo lý thuyết luận văn
        dense_filtered = [d for d in dense_results if d.get('dense_score', 0) >= 0.40]
        
        for rank, doc in enumerate(dense_filtered):
            did = doc["report_id"]
            rrf_scores[did] = rrf_scores.get(did, 0) + w_dense / (k_rrf + rank + 1)
            doc_map[did] = doc
            
        for rank, doc in enumerate(sparse_results):
            did = doc["report_id"]
            rrf_scores[did] = rrf_scores.get(did, 0) + w_sparse / (k_rrf + rank + 1)
            if did not in doc_map:
                doc_map[did] = doc
                doc_map[did]['dense_score'] = 0.0 # Nếu chỉ có bên sparse
                
        # Hợp nhất và chấm điểm
        final_list = []
        for did, score in rrf_scores.items():
            doc = doc_map[did]
            d_score = doc.get("dense_score", 0)
            s_score = doc.get("sparse_score", 0)
            
            # Lọc tiếp: nếu cả hai đều quá bé
            if d_score < 0.40 and s_score < 0.15:
                continue
                
            doc["score"] = score
            doc["method"] = "hybrid"
            final_list.append(doc)
            
        final_list.sort(key=lambda x: x["score"], reverse=True)
        result = final_list[:top_k]
        
        log.info(f"PACS_RRF: {len(result)} results for '{query[:30]}'")
        for idx, doc in enumerate(result[:3]):
            d_score = doc.get("dense_score", 0)
            s_score = doc.get("sparse_score", 0)
            patient = doc.get("patient_name", "Unknown")
            log.info(f"  [{idx+1}] Score:{doc['score']:.4f} (D:{d_score:.4f}, S:{s_score:.4f}) | Pt: {patient}")
            
        return result

# Singleton instance
_retriever = HybridRetriever()

def hybrid_search(query: str, top_k: int = 10) -> List[Dict]:
    return _retriever.search(query, top_k)
