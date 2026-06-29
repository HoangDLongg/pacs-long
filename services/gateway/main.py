"""
Gateway Service - API Gateway + Orchestrator
Port: 8000
Dependencies: All microservices
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
import uvicorn
import httpx
import os

app = FastAPI(title="PACS Gateway", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Service URLs
RAG_SERVICE_URL = os.getenv("RAG_SERVICE_URL", "http://localhost:8001")
GRAPH_SERVICE_URL = os.getenv("GRAPH_SERVICE_URL", "http://localhost:8002")
AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://localhost:8003")
LLM_SERVICE_URL = os.getenv("LLM_SERVICE_URL", "http://localhost:8004")


# Models
class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    patient_id: Optional[str] = None
    study_id: Optional[int] = None


class ChatResponse(BaseModel):
    response: str
    sources: List[Dict] = []
    worklist: List[Dict] = []


# Health check
@app.get("/health")
async def health():
    """Check health of all services"""
    services = {}
    async with httpx.AsyncClient() as client:
        for name, url in [
            ("rag-service", RAG_SERVICE_URL),
            ("graph-service", GRAPH_SERVICE_URL),
            ("ai-service", AI_SERVICE_URL),
            ("llm-service", LLM_SERVICE_URL),
        ]:
            try:
                resp = await client.get(f"{url}/health", timeout=2.0)
                services[name] = resp.json()
            except Exception as e:
                services[name] = {"status": "error", "error": str(e)}
    return {"gateway": "ok", "services": services}


# Chat endpoint - Main orchestrator
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Main chat endpoint - orchestrates RAG + Graph + AI + LLM
    
    Flow:
    1. Query → Graph Service (extract entities)
    2. Query → RAG Service (vector + BM25 search)
    3. If patient/study → AI Service (get analysis)
    4. Context → LLM Service (generate response)
    5. Return response + worklist
    """
    try:
        async with httpx.AsyncClient() as client:
            # Step 1: Extract entities from query
            entities = []
            try:
                entity_resp = await client.post(
                    f"{GRAPH_SERVICE_URL}/entities/extract",
                    json={"text": req.query},
                    timeout=5.0
                )
                if entity_resp.status_code == 200:
                    entities = entity_resp.json()
            except Exception:
                pass
            
            # Step 2: RAG search
            rag_results = []
            try:
                rag_resp = await client.post(
                    f"{RAG_SERVICE_URL}/search/hybrid",
                    json={"query": req.query, "top_k": 5},
                    timeout=10.0
                )
                if rag_resp.status_code == 200:
                    rag_results = rag_resp.json()
            except Exception:
                pass
            
            # Step 3: Get AI analysis if patient/study specified
            ai_results = []
            if req.study_id:
                try:
                    ai_resp = await client.get(
                        f"{AI_SERVICE_URL}/results/{req.study_id}",
                        timeout=5.0
                    )
                    if ai_resp.status_code == 200:
                        ai_results = ai_resp.json()
                except Exception:
                    pass
            
            # Step 4: Generate LLM response
            context = f"Query: {req.query}\n\nRAG Results: {rag_results}\n\nAI Analysis: {ai_results}\n\nEntities: {entities}"
            
            llm_resp = await client.post(
                f"{LLM_SERVICE_URL}/generate",
                json={
                    "prompt": context,
                    "system_prompt": "You are a medical assistant. Answer based on the provided context.",
                    "stream": False
                },
                timeout=30.0
            )
            
            if llm_resp.status_code == 200:
                llm_result = llm_resp.json()
                return ChatResponse(
                    response=llm_result.get("response", ""),
                    sources=rag_results,
                    worklist=ai_results
                )
            else:
                raise HTTPException(status_code=500, detail="LLM service error")
                
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Service timeout")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Streaming chat endpoint
@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """Streaming chat endpoint"""
    # TODO: Implement streaming with SSE
    raise HTTPException(status_code=501, detail="Not implemented yet")


# PDF upload endpoint
@app.post("/upload/pdf")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload PDF → RAG Service (OCR + Embedding)"""
    try:
        async with httpx.AsyncClient() as client:
            files = {"file": (file.filename, await file.read(), file.content_type)}
            resp = await client.post(
                f"{RAG_SERVICE_URL}/upload/pdf",
                files=files,
                timeout=60.0
            )
            return resp.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
