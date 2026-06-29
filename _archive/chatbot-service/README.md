# PACS RAG Chatbot Service

RAG chatbot service for medical imaging PACS system with **CRAG (Corrective RAG)** pipeline.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    PACS RAG Chatbot Service                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   Intent     │    │    CRAG      │    │   RAG Chain  │  │
│  │  Detector    │───▶│  Pipeline    │───▶│   + LLM      │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                   │                    │          │
│         ▼                   ▼                    ▼          │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   Medical    │    │   Relevance  │    │   Hybrid     │  │
│  │   Intents    │    │   Grading    │    │  Retrieval   │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │  PostgreSQL  │    │    Redis     │    │    Ollama    │  │
│  │  + pgvector  │    │    Cache     │    │   (LLM)     │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Features

### Core Features
- **Medical Intent Detection**: Patient lookup, study lookup, report lookup, medical questions, statistics
- **CRAG Pipeline**: Relevance grading, query transformation, knowledge refinement
- **Hybrid Retrieval**: Vector search (pgvector) + BM25 keyword search
- **Reranking**: Cross-encoder reranking with BAAI/bge-reranker-v2-m3
- **Streaming**: Real-time SSE streaming responses
- **Conversation History**: Multi-turn conversation support

### CRAG Pipeline
1. **Relevance Grading**: Evaluate retrieved documents using LLM
2. **Query Transformation**: Rewrite queries when retrieval fails
3. **Knowledge Refinement**: Filter out irrelevant chunks
4. **Web Search Fallback**: General knowledge when database has no answer

### Medical Intents
- `patient_lookup`: Find patient information
- `study_lookup`: Find imaging studies
- `report_lookup`: Find medical reports
- `medical_question`: Ask about conditions/diseases
- `statistical`: Data statistics
- `general`: General questions/support

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL + pgvector
- **Cache**: Redis
- **LLM**: Ollama (qwen2.5-coder:7b)
- **Embeddings**: intfloat/multilingual-e5-large
- **Reranker**: BAAI/bge-reranker-v2-m3

## Quick Start

### 1. Install Dependencies

```bash
cd chatbot-service
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file:

```env
# Database
POSTGRES_USER=pacs
POSTGRES_PASSWORD=pacs_pass
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=pacs_rag

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:7b

# Redis (optional)
REDIS_URL=redis://localhost:6379/0

# Embeddings
EMBEDDING_MODEL=intfloat/multilingual-e5-large
EMBEDDING_DEVICE=cpu
```

### 3. Start Services

```bash
# Start PostgreSQL (with pgvector extension)
# Start Ollama
# Start Redis (optional)

# Start chatbot service
python main.py
```

### 4. Test API

```bash
# Health check
curl http://localhost:8001/health

# Chat request
curl -X POST http://localhost:8001/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "bệnh nhân Vo Xuan Nhat Bao Long bị bệnh gì?"}'

# Streaming chat
curl -X POST http://localhost:8001/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "cho tôi xem 10 ca chụp gần nhất"}'
```

## API Endpoints

### Chat
- `POST /api/chat` - Non-streaming chat
- `POST /api/chat/stream` - Streaming chat (SSE)

### Intent
- `POST /api/intent` - Detect intent only

### Health
- `GET /health` - Health check
- `GET /api/models` - List Ollama models
- `GET /api/config` - Get configuration

## Integration with PACS Backend

The chatbot service runs independently on port 8001. To integrate with the main PACS backend:

1. **Frontend**: Update chat component to call `http://localhost:8001/api/chat/stream`
2. **Backend**: Add proxy endpoint in PACS backend if needed
3. **Database**: Share the same PostgreSQL database (different tables)

## CRAG Pipeline Flow

```
User Question
     │
     ▼
┌─────────────────┐
│ Intent Detection │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Query Rewriting │ (multi-turn)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Hybrid Retrieval │ (vector + BM25)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Reranking     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Relevance Grade │ ◄─── CRAG
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
 HIGH      LOW/NONE
    │         │
    │    ┌────┴────┐
    │    │ Transform │ ◄─── CRAG
    │    │  Query   │
    │    └────┬────┘
    │         │
    │         ▼
    │    Retry Retrieval
    │         │
    │    ┌────┴────┐
    │    │ Still   │
    │    │ LOW?    │
    │    └────┬────┘
    │         │
    │         ▼
    │    Web Fallback ◄─── CRAG
    │         │
    └────┬────┘
         │
         ▼
┌─────────────────┐
│ Generate Answer │
└────────┬────────┘
         │
         ▼
    User Response
```

## Development

### Project Structure

```
chatbot-service/
├── main.py                    # FastAPI entry point
├── requirements.txt           # Dependencies
├── README.md                  # This file
├── .env                       # Environment variables
└── app/
    ├── config.py              # Configuration
    ├── database/
    │   ├── models.py          # SQLAlchemy models
    │   └── session.py         # Database session
    ├── retrieval/
    │   ├── hybrid_retriever.py
    │   ├── vector_retriever.py
    │   └── reranker.py
    ├── services/
    │   ├── llm_client.py      # Ollama client
    │   ├── pacs_rag_chain.py  # Main RAG chain
    │   ├── crag_pipeline.py   # CRAG pipeline
    │   ├── medical_intent_detector.py
    │   ├── query_rewriter.py
    │   └── ...
    └── cache/
        └── redis_cache.py
```

### Adding New Intents

1. Add pattern in `medical_intent_detector.py`
2. Update intent list in `config.py`
3. Add handler in `pacs_rag_chain.py`

### Customizing CRAG

Edit `crag_pipeline.py`:
- Adjust relevance thresholds
- Modify transformation prompts
- Change retry logic

## License

Internal use only - PACS RAG System
