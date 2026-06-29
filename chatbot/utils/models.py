import os
import sys
import time
import logging

log = logging.getLogger(__name__)

# Add backend-v2 to path for embedding model
BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "backend-v2")
sys.path.insert(0, BACKEND_ROOT)

_embedding_model = None

def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        try:
            from core.embeddings import EmbeddingModel
            _embedding_model = EmbeddingModel
            log.info("Embedding model loaded")
        except Exception as e:
            log.warning(f"Embedding model not available: {e}")
    return _embedding_model

_knowledge_graph = None

def get_knowledge_graph():
    global _knowledge_graph
    if _knowledge_graph is None:
        try:
            # Need to append chatbot root for graph import
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
            from graph.storage import get_or_build_graph
            start = time.time()
            _knowledge_graph = get_or_build_graph()
            log.info(f"[Graph] Loaded in {time.time()-start:.2f}s: {_knowledge_graph.number_of_nodes()} nodes")
        except Exception as e:
            log.warning(f"Graph not available: {e}")
    return _knowledge_graph

_ai_model = None

def get_ai_model():
    """Get or initialize AI model (singleton)"""
    global _ai_model
    if _ai_model is not None:
        return _ai_model
    try:
        from core.ai_analysis import get_model
        _ai_model = get_model()
        if _ai_model:
            log.info("[AI] Model loaded successfully")
        return _ai_model
    except Exception as e:
        log.warning(f"[AI] Model not available: {e}")
    return None
