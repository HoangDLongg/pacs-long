"""
core/embeddings.py — multilingual-e5-large Embedding Singleton
Spec: 03_backend L22, TECHNICAL 2.1
UC18: Tự động tạo embedding khi lưu báo cáo

Model: intfloat/multilingual-e5-large (1024d, đa ngôn ngữ, MIT license)
Benchmark: nDCG@10=0.904, MRR=0.944 trên 75 báo cáo y tế tiếng Việt

Pattern adapted from project 6803_RAG (hybrid_retriever.py)
"""

import logging
import os
import re
import sys
import unicodedata
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


_COMBINING_RE = re.compile(r"[\u0300-\u036f]")


def normalize_text(text: str, strip_diacritics: bool = False) -> str:
    """Unicode-normalize text. Optionally strip Vietnamese diacritics.

    - Always NFC-normalize (gộp ký tự tổ hợp → 1 codepoint).
    - strip_diacritics=True: 'viêm phổi' → 'viem phoi' (đ → d).
      Dùng cho BM25 để query không dấu vẫn match doc có dấu.
    """
    if not text:
        return ""
    nfc = unicodedata.normalize("NFC", text)
    if not strip_diacritics:
        return nfc
    nfd = unicodedata.normalize("NFD", nfc)
    stripped = _COMBINING_RE.sub("", nfd)
    return stripped.replace("đ", "d").replace("Đ", "D")


# ============================================================
# Diacritics Restoration (query không dấu → có dấu)
# 3-tier: (1) JSON medical vocab (2) corpus dict (3) RoBERTa
# Cho phép dense search hoạt động khi user gõ không dấu
# ============================================================

_DIACRITICS_DICT: Optional[Dict[str, str]] = None
_ROBERTA_MODEL = None
_ROBERTA_TOKENIZER = None
_ROBERTA_LOADED = False  # Track if we already tried loading

# Vietnamese diacritics character set
_VN_DIAC_CHARS = frozenset(
    "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡ"
    "ùúụủũưừứựửữỳýỵỷỹđ"
)


def _has_vietnamese_diacritics(text: str) -> bool:
    """Check xem text có chứa dấu tiếng Việt không."""
    return any(c in _VN_DIAC_CHARS for c in text.lower())


def _load_medical_vocab() -> Dict[str, str]:
    """Load static medical vocabulary từ config/medical_vocab_vn.json.

    Flatten all categories (anatomy, pathology, ...) into one dict.
    """
    import json
    from pathlib import Path

    vocab_path = Path(__file__).parent.parent / "config" / "medical_vocab_vn.json"
    try:
        with open(vocab_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        result = {}
        for category, mappings in raw.items():
            if category.startswith("_"):
                continue  # Skip metadata
            if isinstance(mappings, dict):
                for ascii_key, vn_word in mappings.items():
                    result[ascii_key.lower()] = vn_word
        logger.info(f"[Diacritics] Loaded medical vocab: {len(result)} entries")
        return result
    except Exception as e:
        logger.warning(f"[Diacritics] Failed to load medical_vocab_vn.json: {e}")
        return {}


def _build_corpus_dict() -> Dict[str, str]:
    """Build dictionary ascii→diacritics từ corpus báo cáo & kiến thức y tế.

    Hỗ trợ chạy cả từ backend-v2 (database.connection) lẫn chatbot slim venv
    (utils.database hoặc psycopg2 trực tiếp).
    """
    conn = None
    release_fn = None
    try:
        from psycopg2.extras import RealDictCursor
        from collections import Counter

        try:
            from database.connection import get_connection, release_connection
            conn = get_connection()
            release_fn = release_connection
        except Exception:
            try:
                from utils.database import get_db, release_db
                conn = get_db()
                release_fn = release_db
            except Exception:
                import psycopg2
                conn = psycopg2.connect(
                    host=os.getenv("DB_HOST", "localhost"),
                    port=os.getenv("DB_PORT", "5432"),
                    database=os.getenv("DB_NAME", "pacs_db"),
                    user=os.getenv("DB_USER", "pacs_user"),
                    password=os.getenv("DB_PASSWORD", ""),
                )
                release_fn = lambda c: c.close()

        cur = conn.cursor(cursor_factory=RealDictCursor)
        texts: List[str] = []

        try:
            cur.execute("SELECT findings, conclusion FROM diagnostic_reports")
            for r in cur.fetchall():
                if r.get("findings"):
                    texts.append(r["findings"])
                if r.get("conclusion"):
                    texts.append(r["conclusion"])
        except Exception:
            conn.rollback()

        try:
            cur.execute(
                "SELECT content FROM chatbot_embeddings "
                "WHERE source IN ('upload', 'report') LIMIT 6000"
            )
            for r in cur.fetchall():
                if r.get("content"):
                    texts.append(r["content"])
        except Exception:
            conn.rollback()

        cur.close()

        word_freq: Dict[str, Counter] = {}
        word_re = re.compile(
            r"[a-zA-Zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡ"
            r"ùúụủũưừứựửữỳýỵỷỹđÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔ"
            r"ỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]+"
        )

        for text in texts:
            for t in word_re.findall(text):
                w = t.lower()
                if len(w) < 2:
                    continue
                nfd = unicodedata.normalize("NFD", w)
                ascii_key = _COMBINING_RE.sub("", nfd).replace("đ", "d")
                if ascii_key not in word_freq:
                    word_freq[ascii_key] = Counter()
                # Count BOTH accented and unaccented forms so genuine unaccented
                # Vietnamese words (e.g. 'do', 'ho', 'da', 'nam') stay unaccented.
                word_freq[ascii_key][w] += 1

        result = {}
        for ascii_key, counter in word_freq.items():
            best_word, best_cnt = counter.most_common(1)[0]
            if best_word != ascii_key and best_cnt >= 2:
                result[ascii_key] = best_word

        logger.info(f"[Diacritics] Corpus dict: {len(result)} word mappings (from {len(texts)} docs)")
        return result
    except Exception as e:
        logger.warning(f"[Diacritics] Failed to build corpus dict: {e}")
        return {}
    finally:
        if conn is not None and release_fn is not None:
            try:
                release_fn(conn)
            except Exception:
                pass


def _build_diacritics_dict() -> Dict[str, str]:
    """Build merged dictionary: medical_vocab (priority) + corpus dict."""
    # 1. Start with static medical vocab (hand-curated, high quality)
    merged = _load_medical_vocab()

    # 2. Add corpus-derived words (only for keys not in medical vocab)
    corpus = _build_corpus_dict()
    for k, v in corpus.items():
        if k not in merged:
            merged[k] = v

    logger.info(f"[Diacritics] Total dict: {len(merged)} entries "
                f"(medical={len(merged) - len(corpus)}, corpus={len(corpus)})")
    return merged


def _get_roberta_model():
    """Lazy-load XLM-RoBERTa accent marker (fallback for unknown words)."""
    global _ROBERTA_MODEL, _ROBERTA_TOKENIZER, _ROBERTA_LOADED

    if _ROBERTA_LOADED:
        return _ROBERTA_MODEL, _ROBERTA_TOKENIZER

    _ROBERTA_LOADED = True
    try:
        from transformers import AutoTokenizer, AutoModelForTokenClassification
        import torch

        model_name = "peterhung/vietnamese-accent-marker-xlm-roberta"
        logger.info(f"[Diacritics] Loading RoBERTa: {model_name}...")
        _ROBERTA_TOKENIZER = AutoTokenizer.from_pretrained(model_name)
        _ROBERTA_MODEL = AutoModelForTokenClassification.from_pretrained(model_name)
        _ROBERTA_MODEL.eval()
        logger.info(f"[Diacritics] RoBERTa loaded OK")
    except Exception as e:
        logger.warning(f"[Diacritics] RoBERTa unavailable: {e}")
        _ROBERTA_MODEL = None
        _ROBERTA_TOKENIZER = None

    return _ROBERTA_MODEL, _ROBERTA_TOKENIZER


def _roberta_restore(text: str) -> str:
    """Dùng XLM-RoBERTa để khôi phục dấu cho text."""
    model, tokenizer = _get_roberta_model()
    if model is None or tokenizer is None:
        return text

    try:
        import torch
        inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=128)
        with torch.no_grad():
            outputs = model(**inputs)

        predictions = torch.argmax(outputs.logits, dim=-1)[0]
        tokens = tokenizer.convert_ids_to_tokens(inputs["input_ids"][0])

        # Reconstruct text from predicted labels
        id2label = model.config.id2label
        result_tokens = []
        for token, pred_id in zip(tokens, predictions):
            if token in ("<s>", "</s>", "<pad>"):
                continue
            label = id2label.get(int(pred_id), token)
            # Token classification: label IS the accented form
            if label and label != "O":
                result_tokens.append(label)
            else:
                clean = token.replace("▁", " ").strip()
                if clean:
                    result_tokens.append(clean)

        restored = " ".join(result_tokens)
        # Clean up spacing
        restored = re.sub(r"\s+", " ", restored).strip()
        return restored if restored else text
    except Exception as e:
        logger.warning(f"[Diacritics] RoBERTa inference failed: {e}")
        return text


def restore_diacritics(text: str) -> str:
    """Khôi phục dấu tiếng Việt cho query không dấu.

    Pipeline 3 tầng:
      1. Dictionary lookup (medical_vocab + corpus) — ~0.1ms, cover ~95%
      2. XLM-RoBERTa fallback cho từ chưa biết — ~200ms
      3. Giữ nguyên nếu cả 2 không cover

    'ton thuong phoi dang mo kinh' → 'tổn thương phổi dạng mờ kính'
    """
    if not text or _has_vietnamese_diacritics(text):
        return text  # Already has diacritics, skip

    global _DIACRITICS_DICT
    if _DIACRITICS_DICT is None:
        _DIACRITICS_DICT = _build_diacritics_dict()

    text_lower = text.lower()

    # Tier 1: Multi-word phrase matching (longer phrases first, word-boundary safe)
    result_text = text_lower
    phrase_keys = sorted(
        [k for k in _DIACRITICS_DICT if " " in k],
        key=len, reverse=True
    )
    for phrase in phrase_keys:
        if phrase in result_text:
            result_text = re.sub(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
                _DIACRITICS_DICT[phrase],
                result_text,
            )

    # Tier 2: Single-word matching for remaining ASCII words
    words = result_text.split()
    unknown_indices = []
    for i, w in enumerate(words):
        if not _has_vietnamese_diacritics(w) and len(w) > 1:
            if w in _DIACRITICS_DICT:
                words[i] = _DIACRITICS_DICT[w]
            else:
                unknown_indices.append(i)

    result = " ".join(words)

    # Tier 3: RoBERTa fallback (disabled by default on CPU to avoid ~1.1GB RAM & 60s+ stall)
    if unknown_indices and os.getenv("ENABLE_ROBERTA_DIACRITICS", "false").lower() == "true":
        unknown_text = " ".join(words[i] for i in unknown_indices)
        logger.info(f"[Diacritics] {len(unknown_indices)} unknown words, "
                     f"trying RoBERTa: '{unknown_text}'")
        roberta_result = _roberta_restore(text)
        if roberta_result != text and _has_vietnamese_diacritics(roberta_result):
            # RoBERTa produced diacritics — use its full output
            result = roberta_result

    if result != text:
        logger.info(f"[Diacritics] '{text}' → '{result}'")
    return result


# ============================================================
# BM25 cho Sparse Search (copy from 6803 hybrid_retriever.py)
# ============================================================
try:
    from rank_bm25 import BM25Okapi
    BM25_AVAILABLE = True
except ImportError:
    BM25_AVAILABLE = False
    logger.warning("[Embedding] rank-bm25 not available, sparse search disabled")

# Vietnamese stopwords (from 6803_rag) — both diacritic + ASCII forms
# để hoạt động với tokenizer đã strip dấu.
_STOPWORDS_RAW = {
    'là', 'của', 'và', 'có', 'được', 'trong', 'những',
    'gì', 'bao', 'gồm', 'như', 'thế', 'nào', 'cho', 'này',
    'đó', 'với', 'các', 'một', 'để', 'theo', 'khi', 'từ',
    'không', 'bên', 'hai', 'phải', 'trái', 'bình', 'thường',
}
STOPWORDS = {normalize_text(s, strip_diacritics=True) for s in _STOPWORDS_RAW}


def tokenize_vietnamese(text: str) -> List[str]:
    """
    Simple Vietnamese tokenizer cho BM25.
    Diacritic-insensitive: strip dấu để query 'viem phoi' match doc 'viêm phổi'.
    Copy from 6803_rag/core/rag/hybrid_retriever.py:_tokenize_vietnamese
    """
    text = normalize_text(text or "", strip_diacritics=True).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    tokens = text.split()
    tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 1]
    return tokens


# ============================================================
# Embedding Model Singleton (e5-large thay BGE-M3)
# ============================================================

class EmbeddingModel:
    """Singleton wrapper cho multilingual-e5-large model"""

    _instance = None
    _model = None

    @classmethod
    def get_model(cls):
        """Lazy-load model lần đầu tiên, fallback về intfloat/multilingual-e5-large nếu fail."""
        if cls._model is None:
            from config import EMBEDDING_MODEL
            from sentence_transformers import SentenceTransformer

            # Thử load model chính
            try:
                logger.info(f"[Embedding] Loading {EMBEDDING_MODEL} (lần đầu, mất ~30s)...")
                cls._model = SentenceTransformer(EMBEDDING_MODEL)
                logger.info(f"[Embedding] {EMBEDDING_MODEL} loaded OK")
            except Exception as e:
                # Fallback về bản gốc nếu model chính không tồn tại
                fallback = "intfloat/multilingual-e5-large"
                logger.warning(f"[Embedding] {EMBEDDING_MODEL} failed: {e}")
                logger.info(f"[Embedding] Fallback → {fallback}")
                try:
                    cls._model = SentenceTransformer(fallback)
                    logger.info(f"[Embedding] {fallback} loaded OK (fallback)")
                except Exception as e2:
                    logger.error(f"[Embedding] Fallback cũng failed: {e2}")
                    raise
        return cls._model

    @classmethod
    def _grpc_client(cls):
        if not os.getenv("AI_GRPC_TARGET", "").strip():
            return None
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)
        from shared import ai_grpc_client
        return ai_grpc_client

    @classmethod
    def encode(cls, text: str) -> Optional[list]:
        """
        Encode text → dense vector 1024 chiều
        e5-large cần prefix "passage: " cho documents, "query: " cho queries
        Spec UC18 step 2-3: findings + " " + conclusion → vector float32
        """
        if not text or not text.strip():
            return None

        grpc_cli = cls._grpc_client()
        if grpc_cli is not None:
            return grpc_cli.embed_text(text.strip(), prefix="passage")

        model = cls.get_model()
        # Prefix "passage: " cho document embedding (theo e5 spec)
        # normalize_embeddings=True → cosine similarity = dot product (pattern 6805)
        prefixed = f"passage: {text}"
        vector = model.encode([prefixed], normalize_embeddings=True)[0].tolist()
        return vector

    @classmethod
    def encode_query(cls, text: str) -> Optional[list]:
        """
        Encode query → dense vector 1024 chiều
        e5-large cần prefix "query: " cho search queries

        Tự động khôi phục dấu tiếng Việt nếu query không có dấu,
        vì model fine-tuned nhạy với diacritics (sim ≈ 0 khi thiếu dấu).
        """
        if not text or not text.strip():
            return None

        # Restore diacritics cho query không dấu
        text = restore_diacritics(text.strip())

        grpc_cli = cls._grpc_client()
        if grpc_cli is not None:
            return grpc_cli.embed_text(text, prefix="query")

        model = cls.get_model()
        prefixed = f"query: {text}"
        vector = model.encode([prefixed], normalize_embeddings=True)[0].tolist()
        return vector

    @classmethod
    def encode_batch(cls, texts: list) -> list:
        """Encode nhiều documents cùng lúc (nhanh hơn encode từng cái)"""
        if not texts:
            return []

        grpc_cli = cls._grpc_client()
        if grpc_cli is not None:
            return grpc_cli.embed_batch(texts, prefix="passage")

        model = cls.get_model()
        # Prefix "passage: " cho tất cả documents
        prefixed = [f"passage: {t}" for t in texts]
        vectors = model.encode(prefixed, batch_size=8, normalize_embeddings=True)
        return [vec.tolist() for vec in vectors]

    @classmethod
    def make_report_text(cls, findings: str, conclusion: str) -> str:
        """
        Ghép text báo cáo cho embedding
        Spec UC18 step 2: findings + " " + conclusion
        """
        parts = []
        if findings and findings.strip():
            parts.append(findings.strip())
        if conclusion and conclusion.strip():
            parts.append(conclusion.strip())
        return " ".join(parts)
