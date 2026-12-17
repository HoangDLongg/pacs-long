# PACS++ Mini: Medical Imaging Platform & Hybrid/Graph RAG Assistant

**Live Demo:** [https://pacs.noaceee.online](https://pacs.noaceee.online)  
**Source Repository:** [https://github.com/HoangDLongg/pacs-long](https://github.com/HoangDLongg/pacs-long)

---

## Abstract

PACS++ Mini is a full-stack Picture Archiving and Communication System (PACS) integrated with a domain-specific medical Retrieval-Augmented Generation (RAG) assistant and automated chest X-ray screening. The platform combines a React 19 single-page DICOM viewer powered by Cornerstone.js v4, an Orthanc DICOM storage server, a FastAPI core API gateway, and a dedicated hybrid RAG microservice backed by PostgreSQL with `pgvector`, BM25 sparse retrieval, and a NetworkX medical knowledge graph.

---

## 1. System Architecture

The system is structured around two Python microservices, a single-page web client, and containerized infrastructure:

| Component | Port | Responsibility |
|---|---|---|
| **Web Client** (`frontend-react`) | `4173` | React 19 + Vite 8 SPA, Cornerstone.js v4 DICOM viewer, reverse proxy for `/api` and `/rag` |
| **Core Backend** (`backend-v2`) | `8000` | Authentication (JWT + RBAC), Worklist, DICOM/Orthanc proxy, Reporting, PDF export, TorchXRayVision AI |
| **Chatbot & RAG Service** (`chatbot`) | `8001` | Hybrid search (`pgvector` + BM25 + NetworkX Graph), streaming LLM synthesis, document ingestion |
| **PostgreSQL + pgvector** | `5432` | Relational clinical metadata (`patients`, `studies`, `diagnostic_reports`) and 1024-d vector embeddings |
| **Orthanc PACS** | `8042` / `4242` | DICOM storage, WADO-URI / instance retrieval, and C-STORE receiver |

All internal services are bound to `127.0.0.1` and exposed externally solely through a Cloudflare Tunnel (`pacs.noaceee.online`) with TLS termination.

---

## 2. Core Capabilities

### 2.1 Web PACS & Clinical Workflow
- **DICOM Viewing:** Interactive viewing, window/level adjustment, and side-by-side study comparison using Cornerstone.js v4.
- **Role-Based Access Control (RBAC):** Four distinct roles (`admin`, `doctor`, `technician`, `patient`) enforced via HS256 JWT access tokens, refresh token rotation, bcrypt password hashing, and SlowAPI rate limiting.
- **Diagnostic Reporting:** Structured reporting (`findings`, `conclusion`, `recommendation`) with automatic report embedding and hospital-grade Unicode PDF export via ReportLab.
- **Responsive Interface:** Adaptive layout supporting desktop monitors, tablets, and mobile devices.

### 2.2 Hybrid & Graph RAG Pipeline
- **Unified Dense + Sparse Retrieval:** Fuses 1024-dimensional `intfloat/multilingual-e5-large` embeddings in `pgvector` with `BM25Okapi` keyword scoring and Reciprocal Rank Fusion (RRF), followed by cross-encoder reranking.
- **Knowledge Graph Reasoning:** `NetworkX MultiDiGraph` modeling patients, studies, diagnostic reports, diseases, and modalities to resolve multi-hop clinical timeline queries.
- **Knowledge Corpus:** Pre-loaded with 68 clinical diagnostic reports, 603 Vietnamese disease reference articles (`ViMedical_Disease`), and 5,400 Vietnamese chest X-ray reports (`ViX-Ray`), totaling 23,063 indexed chunks in `chatbot_embeddings`.
- **Resilient LLM Synthesis:** Streaming responses via Gemini (`gemini-2.5-flash` with automatic fallback across `gemini-3.5-flash` and `gemini-3.1-flash-lite`), plus optional Groq and local Ollama support.

### 2.3 Automated Chest X-Ray Screening
- Integrates `TorchXRayVision` (`densenet121-res224-all`) with 224x224 normalization and asynchronous background execution to screen 18 thoracic pathologies from uploaded DICOM studies.

---

## 3. Demo Access

The live deployment at [https://pacs.noaceee.online](https://pacs.noaceee.online) provides 1-click demo login buttons directly on the sign-in screen using public clinical datasets (TCIA, ViX-Ray):

| Role | Username | Password | Capabilities |
|---|---|---|---|
| **Doctor** | `bacsi.demo` | `Demo@2026` | Worklist, DICOM Viewer, Diagnostic Reporting, AI Chat, Semantic Search |
| **Technician** | `ktv.demo` | `Demo@2026` | Worklist, DICOM Upload, Study Management |
| **Patient** | `AP-95DK` | `AP-95DK@` | Personal Studies & Diagnostic Reports |

*Note: Demo accounts are restricted from modifying demo passwords or deleting sample studies.*

---

## 4. Repository Structure

```text
pacs-mini/
├── backend-v2/          # Core FastAPI service, DB migrations, TorchXRayVision, bulk scripts
├── chatbot/             # Hybrid + Graph RAG FastAPI microservice
├── frontend-react/      # React 19 + Vite 8 + Cornerstone.js v4 frontend
├── orthanc/             # Orthanc PACS configuration
├── pgadmin/             # pgAdmin server definition
├── docker-compose.yml   # PostgreSQL (pgvector), Orthanc, and pgAdmin stack
├── start-all.ps1        # Production startup script (Windows)
└── stop-all.ps1         # Service shutdown script (Windows)
```

---

## 5. Local Deployment

### Prerequisites
- Docker Desktop (with WSL2 on Windows)
- Python 3.12
- Node.js LTS

### Setup & Run
1. **Start infrastructure containers (PostgreSQL + Orthanc + pgAdmin):**
   ```bash
   docker compose up -d
   ```

2. **Initialize Python virtual environments and install dependencies:**
   ```bash
   cd backend-v2 && python -m venv venv && venv/Scripts/pip install -r requirements.txt
   cd ../chatbot && python -m venv venv && venv/Scripts/pip install -r requirements.txt
   ```

3. **Configure environment files:**  
   Copy `backend-v2/.env.example` to `backend-v2/.env` and `chatbot/.env`, setting database credentials, `JWT_SECRET`, and `GEMINI_API_KEY`.

4. **Create an administrator account and start all services:**
   ```powershell
   cd backend-v2 && .\venv\Scripts\python.exe scripts\create_admin.py
   cd .. && powershell -ExecutionPolicy Bypass -File .\start-all.ps1
   ```
