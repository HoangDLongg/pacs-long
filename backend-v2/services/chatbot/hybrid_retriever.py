"""
Hybrid RAG Retriever - Unified Architecture
Combines: FAISS (Dense) + BM25 (Sparse) + Contextual Chunking + HyDE

Architecture:
    ┌─────────────────────────────────────────────────────────────────┐
    │                    HYBRID RETRIEVAL PIPELINE                    │
    │                                                                 │
    │  Query ─┬─→ Dense Search (FAISS) ────────┬─→ RRF → Top-K       │
    │         ├─→ Sparse Search (BM25) ─────────┤                     │
    │         └─→ HyDE (optional) ──────────────┘                     │
    └─────────────────────────────────────────────────────────────────┘
"""

import os
import json
import pickle
import numpy as np
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import re
import time
from core.unicode_utils import normalize_text
from config import mPs_Retriever, mPs_VietnameseNormalizer

# Import Vietnamese Normalizer for extended stopwords
try:
    from core.nlp import VietnameseTextNormalizer
    _vietnamese_normalizer = VietnameseTextNormalizer(mPs_VietnameseNormalizer)
    VIETNAMESE_NORMALIZER_AVAILABLE = True
except ImportError:
    _vietnamese_normalizer = None
    VIETNAMESE_NORMALIZER_AVAILABLE = False
    print("[Warning] VietnameseTextNormalizer not available")

# FAISS for dense retrieval
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("[Warning] FAISS not available, falling back to brute-force search")


# BM25 for sparse retrieval
try:
    from rank_bm25 import BM25Okapi
    BM25_AVAILABLE = True
except ImportError:
    BM25_AVAILABLE = False
    print("[Warning] BM25 not available, sparse search disabled")

# Cross-Encoder for Reranking
try:
    from sentence_transformers import CrossEncoder
    RERANKER_AVAILABLE = True
except ImportError:
    RERANKER_AVAILABLE = False
    print("[Warning] sentence-transformers not available, Reranking disabled")



class HybridRetriever:
    """
    Hybrid Retriever combining Dense (FAISS) + Sparse (BM25) search
    with optional HyDE query expansion.
    """

    def __init__(
        self,
        embedding_model=None,
        index_dir: str = "/home/javis-ai/Javis_AI_UAT/api/data/indices",
        vector_dim: int = 1024,
        use_hyde: bool = False,
        hyde_llm_url: str = "http://192.168.3.7:6801/v1/chat/completions",
        hyde_model: str = "openai/gpt-oss-20b"
    ):
        """
        Initialize Hybrid Retriever.

        Args:
            embedding_model: Pre-loaded embedding model (BGE-M3)
            index_dir: Directory to store/load indices
            vector_dim: Dimension of embedding vectors
            use_hyde: Enable HyDE (Hypothetical Document Embedding)
            hyde_llm_url: LLM API URL for HyDE
            hyde_model: Model name for HyDE
        """
        self.embedding_model = embedding_model
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.vector_dim = vector_dim
        self.use_hyde = use_hyde
        self.hyde_llm_url = hyde_llm_url
        self.hyde_model = hyde_model

        # Initialize Reranker
        self.reranker = None
        if RERANKER_AVAILABLE:
            try:
                # Use a lightweight but powerful reranker. 
                # Note: This will download model (~1GB) on first run
                model_name = "BAAI/bge-reranker-v2-m3" 
                print(f"[HybridRetriever] Loading Reranker: {model_name}...")
                self.reranker = CrossEncoder(model_name, max_length=512)
            except Exception as e:
                print(f"[HybridRetriever] Failed to load Reranker: {e}")


        # Indices storage (per intent)
        self.faiss_indices: Dict[str, faiss.Index] = {}
        self.bm25_indices: Dict[str, BM25Okapi] = {}
        self.doc_stores: Dict[str, List[Dict]] = {}  # Store document metadata

        # Vietnamese tokenizer for BM25 - sử dụng extended stopwords từ VietnameseNormalizer
        if VIETNAMESE_NORMALIZER_AVAILABLE and _vietnamese_normalizer:
            self.stopwords = _vietnamese_normalizer.get_stopwords()
            print(f"[HybridRetriever] Using extended stopwords: {len(self.stopwords)} words")
        else:
            # Fallback to basic stopwords
            self.stopwords = {'là', 'của', 'và', 'có', 'được', 'trong', 'những',
                              'gì', 'bao', 'gồm', 'như', 'thế', 'nào', 'cho', 'này',
                              'đó', 'với', 'các', 'một', 'để', 'theo', 'khi', 'từ'}
            print(f"[HybridRetriever] Using basic stopwords: {len(self.stopwords)} words")

    def _tokenize_vietnamese(self, text: str) -> List[str]:
        """Simple Vietnamese tokenizer for BM25."""
        # Chuẩn hóa Unicode NFC trước khi tokenize để đảm bảo so sánh đúng
        text = normalize_text(text) or ""
        text = text.lower()
        # Remove punctuation but keep Vietnamese characters
        text = re.sub(r'[^\w\sàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúúụủũưừứựửữỳýỵỷỹđ]', ' ', text)
        tokens = text.split()
        # Remove stopwords and short tokens
        tokens = [t for t in tokens if t not in self.stopwords and len(t) > 1]
        return tokens

    def _get_index_path(self, intent: str, index_type: str) -> Path:
        """Get path for index file."""
        # Chuẩn hóa Unicode NFC trước khi tạo safe name để đảm bảo đường dẫn nhất quán
        intent = normalize_text(intent) or ""
        safe_name = re.sub(r'[^\w]', '_', intent)
        return self.index_dir / f"{safe_name}_{index_type}.pkl"

    def build_index(
        self,
        documents: List[Dict],
        intent: str,
        force_rebuild: bool = False
    ) -> None:
        """
        Build FAISS and BM25 indices for a topic.

        Args:
            documents: List of dicts with 'id', 'text', 'heading', 'metadata'
            intent: Topic identifier
            force_rebuild: Force rebuild even if index exists
        """
        faiss_path = self._get_index_path(intent, "faiss")
        bm25_path = self._get_index_path(intent, "bm25")
        docs_path = self._get_index_path(intent, "docs")

        # Check if indices exist
        if not force_rebuild and faiss_path.exists() and bm25_path.exists():
            print(f"[HybridRetriever] Loading existing indices for '{intent}'")
            self.load_index(intent)
            return

        print(f"[HybridRetriever] Building indices for '{intent}' ({len(documents)} docs)")
        start_time = time.time()

        # Handle empty documents case
        if not documents:
            print(f"[HybridRetriever] No documents to index for '{intent}'")
            self.doc_stores[intent] = []
            return

        # Store documents
        self.doc_stores[intent] = documents

        # Build FAISS index (Dense)
        if FAISS_AVAILABLE and self.embedding_model:
            print("  → Building FAISS index...")
            embeddings = []
            for doc in documents:
                # [IMPROVEMENT] Contextual Indexing
                # Thay vì chỉ vector hóa 'text', ta vector hóa: Heading + Context + Text
                # Điều này giúp Vector "hiểu" được đoạn văn thuộc về mục nào.
                heading = doc.get('heading', '')
                context = doc.get('contextual_text', '') or ''
                text_content = doc.get('text', '')
                
                # Combine them (Ưu tiên: Heading > Context > Text)
                content_to_embed = f"{heading}\n{context}\n{text_content}".strip()
                
                if content_to_embed:
                    vec = self._encode_single(content_to_embed)
                    embeddings.append(vec)
                else:
                    embeddings.append(np.zeros(self.vector_dim))

            embeddings = np.array(embeddings).astype('float32')

            # Use IVF index for large datasets, flat for small
            n_docs = len(documents)
            if n_docs > 1000:
                # IVF index with clustering
                n_clusters = min(int(np.sqrt(n_docs)), 100)
                quantizer = faiss.IndexFlatIP(self.vector_dim)
                index = faiss.IndexIVFFlat(quantizer, self.vector_dim, n_clusters, faiss.METRIC_INNER_PRODUCT)
                index.train(embeddings)
                index.add(embeddings)
                index.nprobe = min(10, n_clusters)
            else:
                # Flat index for small datasets
                index = faiss.IndexFlatIP(self.vector_dim)
                faiss.normalize_L2(embeddings)  # Normalize for cosine similarity
                index.add(embeddings)

            self.faiss_indices[intent] = index
            print(f"    FAISS: {n_docs} vectors indexed")

        # Build BM25 index (Sparse)
        if BM25_AVAILABLE:
            print("  → Building BM25 index...")
            tokenized_docs = [self._tokenize_vietnamese(doc.get('text', '')) for doc in documents]
            bm25 = BM25Okapi(tokenized_docs)
            self.bm25_indices[intent] = bm25
            print(f"    BM25: {len(tokenized_docs)} documents indexed")

        # Save indices
        self._save_index(intent)

        elapsed = time.time() - start_time
        print(f"[HybridRetriever] Index built in {elapsed:.2f}s")

    def _encode_single(self, text: str) -> np.ndarray:
        """Encode single text to vector."""
        if self.embedding_model is None:
            raise ValueError("Embedding model not initialized")

        # Handle different embedding model interfaces
        if hasattr(self.embedding_model, 'encode'):
            result = self.embedding_model.encode([text])
            if isinstance(result, dict):
                return result['dense_vecs'][0]
            return result[0]
        else:
            raise ValueError("Unknown embedding model interface")

    def _save_index(self, intent: str) -> None:
        """Save indices to disk."""
        # Save FAISS index
        if intent in self.faiss_indices:
            faiss_path = self._get_index_path(intent, "faiss")
            faiss.write_index(self.faiss_indices[intent], str(faiss_path))

        # Save BM25 index
        if intent in self.bm25_indices:
            bm25_path = self._get_index_path(intent, "bm25")
            with open(bm25_path, 'wb') as f:
                pickle.dump(self.bm25_indices[intent], f)

        # Save document store
        if intent in self.doc_stores:
            docs_path = self._get_index_path(intent, "docs")
            with open(docs_path, 'wb') as f:
                pickle.dump(self.doc_stores[intent], f)

    def load_index(self, intent: str) -> bool:
        """Load indices from disk."""
        faiss_path = self._get_index_path(intent, "faiss")
        bm25_path = self._get_index_path(intent, "bm25")
        docs_path = self._get_index_path(intent, "docs")

        try:
            # Load document store first
            if docs_path.exists():
                with open(docs_path, 'rb') as f:
                    self.doc_stores[intent] = pickle.load(f)

                # Check if loaded index is empty - return False to trigger rebuild
                if not self.doc_stores.get(intent):
                    print(f"[HybridRetriever] Loaded empty index for '{intent}', needs rebuild")
                    return False

            # Load FAISS
            if FAISS_AVAILABLE and faiss_path.exists():
                self.faiss_indices[intent] = faiss.read_index(str(faiss_path))

            # Load BM25
            if BM25_AVAILABLE and bm25_path.exists():
                with open(bm25_path, 'rb') as f:
                    self.bm25_indices[intent] = pickle.load(f)

            return True
        except Exception as e:
            print(f"[HybridRetriever] Error loading index: {e}")
            return False

    def _hyde_expand_query(self, query: str, force_hyde: bool = True) -> str:
        """
        HyDE: Generate hypothetical document for query.
        """
        if not force_hyde:
            return query

        import requests

        prompt = f"""Bạn là chuyên gia về quy định ngân hàng và chính sách thẻ. Dựa trên câu hỏi sau, hãy viết một đoạn văn ngắn (2-3 câu) như thể đó là câu trả lời chính xác từ tài liệu quy định chính thức.\n\nCâu hỏi: {query}\n\nViết đoạn trả lời ngắn gọn (như trích từ văn bản pháp quy):"""

        try:
            response = requests.post(
                self.hyde_llm_url,
                json={
                    "model": self.hyde_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "max_completion_tokens": 200
                },
                timeout=20
            )
            if response.status_code == 200:
                resp_json = response.json()
                message = resp_json["choices"][0]["message"]
                hyde_answer = (
                    message.get("content") or
                    message.get("reasoning_content") or
                    message.get("reasoning") or
                    ""
                )
                if hyde_answer:
                    expanded_query = f"{query}\n\n{hyde_answer}"
                    print(f"[HyDE] Generated answer: {hyde_answer[:100]}...")
                    return expanded_query
                else:
                    print(f"[HyDE] Empty response from LLM")
            else:
                print(f"[HyDE] HTTP {response.status_code}: {response.text[:200]}")
        except Exception as e:
            print(f"[HyDE] Error: {e}")

        return query

    def _rerank_results(self, query: str, results: List[Dict], top_k: int) -> List[Dict]:
        """
        Rerank a list of results using Cross-Encoder.
        """
        if not self.reranker or not results:
            return results[:top_k]

        pairs = []
        for doc in results:
            text = f"{doc.get('heading', '')} {doc.get('text', '')}"
            pairs.append([query, text])

        scores = self.reranker.predict(pairs)

        for i, doc in enumerate(results):
            doc['reranker_score'] = float(scores[i])

        results.sort(key=lambda x: x['reranker_score'], reverse=True)

        return results[:top_k]

    def search(
        self,
        query: str,
        intent: str,
        top_k: int = 5,
        dense_weight: float = 0.5,
        sparse_weight: float = 0.5,
        use_hyde: Optional[bool] = None
    ) -> List[Dict]:
        """
        Hybrid search combining Dense + Sparse retrieval.
        """
        start_time = time.time()

        intent = normalize_text(intent) or ""
        query = normalize_text(query) or ""

        if intent not in self.doc_stores:
            if not self.load_index(intent):
                print(f"[HybridRetriever] No index for '{intent}'")
                return []

        documents = self.doc_stores.get(intent, [])
        if not documents:
            return []

        use_hyde_now = use_hyde if use_hyde is not None else self.use_hyde
        search_query = self._hyde_expand_query(query, force_hyde=use_hyde_now) if use_hyde_now else query

        dense_results = {}
        sparse_results = {}

        if intent in self.faiss_indices and self.embedding_model:
            query_vec = self._encode_single(search_query)
            query_vec = np.array([query_vec]).astype('float32')
            faiss.normalize_L2(query_vec)

            index = self.faiss_indices[intent]
            k = min(top_k * 2, len(documents))
            scores, indices = index.search(query_vec, k)

            for score, idx in zip(scores[0], indices[0]):
                if idx >= 0 and idx < len(documents):
                    dense_results[idx] = float(score)

        if intent in self.bm25_indices:
            bm25 = self.bm25_indices[intent]
            query_tokens = self._tokenize_vietnamese(query)
            scores = bm25.get_scores(query_tokens)

            top_indices = np.argsort(scores)[::-1][:top_k * 2]
            max_score = max(scores) if max(scores) > 0 else 1

            for idx in top_indices:
                if scores[idx] > 0:
                    sparse_results[int(idx)] = scores[idx] / max_score

        rrf_scores = {}
        k_rrf = 60

        dense_ranked = sorted(dense_results.items(), key=lambda x: x[1], reverse=True)
        for rank, (doc_id, _) in enumerate(dense_ranked):
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + dense_weight / (k_rrf + rank + 1)

        sparse_ranked = sorted(sparse_results.items(), key=lambda x: x[1], reverse=True)
        for rank, (doc_id, _) in enumerate(sparse_ranked):
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + sparse_weight / (k_rrf + rank + 1)

        initial_candidates_rrf = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)

        combined_results = []
        for doc_id, rrf_score in initial_candidates_rrf:
            doc = documents[doc_id].copy()
            doc['rrf_score'] = rrf_score
            doc['dense_score'] = dense_results.get(doc_id, 0)
            doc['sparse_score'] = sparse_results.get(doc_id, 0)
            combined_results.append(doc)

        if self.reranker:
            candidates_for_rerank = combined_results[:max(top_k * 3, 10)]
            print(f"[HybridRetriever] Reranking top {len(candidates_for_rerank)} candidates...")
            final_results = self._rerank_results(query, candidates_for_rerank, top_k)
        else:
            final_results = combined_results[:top_k]

        search_time = (time.time() - start_time) * 1000
        print(f"[HybridRetriever] Search completed in {search_time:.1f}ms (dense={len(dense_results)}, sparse={len(sparse_results)})")

        return final_results


def build_index_from_database(
    intent: str,
    retriever: HybridRetriever,
    force_rebuild: bool = False
) -> None:
    """Build hybrid index from existing database documents."""
    from core.database.connect2database import get_connection_with_cursor, closeconnection

    intent = normalize_text(intent) or ""
    print(f"[IndexBuilder] Loading documents for '{intent}'")

    conn, cur = get_connection_with_cursor()
    cur.execute(
        "SELECT id, text_chunk, text, heading, is_title, intent, metadata, contextual_text FROM rag WHERE intent = %s",
        (intent,)
    )
    rows = cur.fetchall()
    closeconnection(conn, cur)
    print(f"[IndexBuilder] SQL get rows={len(rows)}")
    
    documents = []
    for row in rows:
        doc_id, text_chunk, text, heading, is_title, _, metadata, contextual_text = row
        documents.append({
            'id': doc_id,
            'text_chunk': text_chunk,
            'text': text,
            'heading': heading,
            'is_title': is_title,
            'metadata': metadata,
            'contextual_text': contextual_text
        })

    docs_path = retriever._get_index_path(intent, "docs")
    in_memory_count = len(retriever.doc_stores.get(intent, []))

    file_cache_count = 0
    if docs_path.exists():
        try:
            with open(docs_path, 'rb') as f:
                cached_docs = pickle.load(f)
                file_cache_count = len(cached_docs) if cached_docs else 0
        except Exception:
            file_cache_count = 0

    cached_count = max(in_memory_count, file_cache_count)

    if not force_rebuild and len(documents) > 0 and cached_count < len(documents):
        force_rebuild = True

    if not force_rebuild and in_memory_count == 0 and file_cache_count > 0:
        retriever.load_index(intent)
        return

    if not force_rebuild and in_memory_count == 0 and len(documents) > 0:
        force_rebuild = True

    retriever.build_index(documents, intent, force_rebuild=force_rebuild)


_retriever_instance: Optional[HybridRetriever] = None

def get_hybrid_retriever(use_hyde=False) -> HybridRetriever:
    """Get or create singleton HybridRetriever instance."""
    global _retriever_instance

    if _retriever_instance is None:
        from core.database.connect2database import get_text_embedder
        print("[HybridRetriever] Initializing...")
        embedding_model = get_text_embedder()
        _retriever_instance = HybridRetriever(
            embedding_model=embedding_model.model,
            use_hyde=use_hyde
        )

    return _retriever_instance
