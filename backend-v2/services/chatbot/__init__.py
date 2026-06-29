"""
services/chatbot/ — PACS Chatbot Service

Adapted from RAGCHATBOTV2 for medical domain.

Modules:
  - llm_client: Ollama LLM client (streaming + non-streaming)
  - intent_detector: Medical intent classification
  - rag_chain: RAG pipeline (search → rerank → synthesize)
  - router: FastAPI endpoints
"""

from services.chatbot.router import router

__all__ = ["router"]
