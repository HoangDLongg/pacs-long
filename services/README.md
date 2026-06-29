# PACS Microservices Architecture

## Overview

Hệ thống PACS được tách thành 5 microservices chính:

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Compose                           │
├─────────────────────────────────────────────────────────────┤
│ postgres (metadata)    │  qdrant (vectors)  │  neo4j (graph) │
│ Port 5432              │  Port 6333         │  Port 7474     │
└─────────────────────────────────────────────────────────────┘
        │                      │                    │
        └──────────────────────┴────────────────────┘
                               │
                               ▼
                    ┌───────────────────┐
                    │ Gateway (FastAPI) │
                    │ Port 8000         │
                    └───────────────────┘
```

## Services

| Service | Port | Description | Dependencies |
|---------|------|-------------|--------------|
| **gateway** | 8000 | API Gateway, orchestration | All services |
| **rag-service** | 8001 | Vector search, BM25, PDF OCR | Qdrant, PostgreSQL |
| **graph-service** | 8002 | Knowledge graph, entity extraction | Neo4j |
| **ai-service** | 8003 | DICOM analysis, disease detection | TorchXRayVision |
| **llm-service** | 8004 | LLM calls (Groq/Gemini/Ollama) | LLM APIs |

## Quick Start

### 1. Start databases

```bash
docker compose -f docker-compose.microservices.yml up -d postgres qdrant neo4j
```

### 2. Start microservices

```bash
docker compose -f docker-compose.microservices.yml up -d
```

### 3. Test services

```bash
cd services
python test_services.py
```

## API Endpoints

### Gateway (Port 8000)

- `POST /chat` - Main chat endpoint (orchestrates RAG + Graph + AI + LLM)
- `POST /chat/stream` - Streaming chat
- `POST /upload/pdf` - Upload PDF for OCR + embedding
- `GET /health` - Check health of all services

### RAG Service (Port 8001)

- `POST /search/vector` - Vector similarity search (Qdrant)
- `POST /search/bm25` - BM25 keyword search (PostgreSQL)
- `POST /search/hybrid` - Hybrid search (Vector + BM25 + RRF)
- `POST /embed` - Create embedding for report
- `POST /upload/pdf` - Upload PDF → OCR → Embedding
- `POST /migrate` - Migrate embeddings from PostgreSQL to Qdrant

### Graph Service (Port 8002)

- `POST /entities/extract` - Extract entities from text
- `POST /entities/create` - Create entity in graph
- `POST /relations/create` - Create relation between entities
- `POST /query` - Query graph database
- `GET /patients/{id}/diseases` - Get patient diseases
- `POST /init/from-database` - Initialize graph from PostgreSQL

### AI Service (Port 8003)

- `POST /analyze` - Analyze DICOM image
- `GET /results/{study_id}` - Get analysis results for study
- `GET /results/patient/{patient_id}` - Get patient analyses

### LLM Service (Port 8004)

- `POST /generate` - Generate text (non-streaming)
- `POST /generate/stream` - Generate text (streaming)
- `GET /models` - List available models

## Migration từ Monolith

### 1. Migrate embeddings to Qdrant

```bash
# Start RAG service
docker compose -f docker-compose.microservices.yml up -d rag-service

# Run migration
curl -X POST http://localhost:8001/migrate \
  -H "Content-Type: application/json" \
  -d '{"limit": 100}'
```

### 2. Initialize graph from database

```bash
# Start Graph service
docker compose -f docker-compose.microservices.yml up -d graph-service

# Initialize
curl -X POST http://localhost:8002/init/from-database
```

## Development

### Run single service locally

```bash
cd services/rag-service
pip install -r requirements.txt
python main.py
```

### View logs

```bash
docker compose -f docker-compose.microservices.yml logs -f rag-service
```

## Architecture Decisions

1. **Qdrant over pgvector**: Better performance for vector search, dedicated service
2. **Neo4j over NetworkX**: Production-ready graph database, ACID compliance
3. **Separate LLM service**: Centralized LLM calls, easier to swap models
4. **Gateway pattern**: Single entry point, service orchestration

## Future Improvements

- [ ] Service discovery (Consul/etcd)
- [ ] Message queue (RabbitMQ/Kafka)
- [ ] Caching (Redis)
- [ ] Monitoring (Prometheus/Grafana)
- [ ] Tracing (Jaeger)
- [ ] API versioning
- [ ] Rate limiting per service
