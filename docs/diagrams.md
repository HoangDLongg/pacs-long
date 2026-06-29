# Sơ đồ kiến trúc — Hệ thống PACS-RAG

## 1. Sơ đồ tổng quan hệ thống (System Architecture)

```mermaid
graph TB
    subgraph Client["Client Layer"]
        Browser["Web Browser"]
    end

    subgraph Frontend["Frontend — React + Vite"]
        UI_Login["Login"]
        UI_Worklist["Worklist"]
        UI_Viewer["DICOM Viewer<br/>(Cornerstone3D)"]
        UI_Report["Report"]
        UI_Chat["Chat"]
        UI_Admin["Admin"]
        UI_Search["Search"]
        UI_PdfImport["PDF Import"]
    end

    subgraph Backend["Backend — FastAPI (Port 8000)"]
        API_Auth["Auth API"]
        API_Worklist["Worklist API"]
        API_Dicom["DICOM API"]
        API_Report["Report API"]
        API_Chat["Chat API"]
        API_Admin["Admin API"]
        API_Search["Search API"]
        API_AI["AI Analysis API"]
        API_Ask["Ask API"]
        API_Export["Export API"]
        API_Stats["Stats API"]

        subgraph Core["Core Modules"]
            RAG_Engine["RAG Engine<br/>(Hybrid Search)"]
            Embeddings["Embeddings<br/>(e5-large 1024d)"]
            AI_Analysis["AI Analysis<br/>(TorchXRayVision)"]
            NL2SQL["NL2SQL Engine"]
            QueryRouter["Query Router"]
            AuthUtils["Auth Utils<br/>(JWT)"]
        end
    end

    subgraph ChatbotService["Chatbot Service — FastAPI (Port 8001)"]
        GraphRAG["Graph RAG<br/>(NetworkX)"]
        LLM_Client["LLM Client<br/>(Groq→Gemini→Ollama)"]
        QueryProcessor["Query Processor<br/>(8 intents)"]
    end

    subgraph Infrastructure["Infrastructure"]
        PostgreSQL[("PostgreSQL<br/>+ pgvector")]
        Orthanc["Orthanc<br/>DICOM Server"]
    end

    subgraph External["External Services"]
        Groq["Groq API"]
        Gemini["Gemini API"]
        Ollama["Ollama<br/>(Local LLM)"]
    end

    Browser --> Frontend
    Frontend -->|"REST API"| Backend
    Frontend -->|"SSE Stream"| ChatbotService
    Backend --> PostgreSQL
    Backend --> Orthanc
    ChatbotService --> PostgreSQL
    ChatbotService --> Groq
    ChatbotService --> Gemini
    ChatbotService --> Ollama
```

## 2. Sơ đồ luồng xử lý DICOM Upload

```mermaid
sequenceDiagram
    participant User as Technician/Admin
    participant FE as Frontend
    participant BE as Backend
    participant DB as PostgreSQL
    participant AI as AI Model
    participant Orthanc as Orthanc Server

    User->>FE: Upload file .dcm
    FE->>BE: POST /api/dicom/upload

    BE->>BE: Parse DICOM metadata<br/>(PatientID, StudyUID, Modality)
    BE->>DB: Upsert Patient
    BE->>Orthanc: Upload DICOM file
    BE->>DB: Upsert Study
    BE->>DB: Auto-create patient account

    BE-->>AI: Background: AI Analysis
    AI->>AI: Load TorchXRayVision
    AI->>AI: Preprocess image (224x224)
    AI->>AI: Predict 18 pathologies
    AI->>DB: Store AI results

    BE->>FE: Response (study_id, ai_queued)
    FE->>FE: Refresh Worklist
```

## 3. Sơ đồ luồng Chat RAG

```mermaid
sequenceDiagram
    participant User as User
    participant FE as Frontend
    participant CS as Chatbot Service
    participant DB as PostgreSQL
    participant LLM as LLM (Groq/Gemini/Ollama)

    User->>FE: Nhập câu hỏi
    FE->>CS: POST /api/chat (SSE)

    CS->>CS: Intent Detection<br/>(8 loại intent)
    CS->>DB: SQL Query (patient/study data)
    CS->>DB: Vector Search (pgvector)
    CS->>DB: BM25 Search (keyword)
    CS->>CS: Hybrid Search (RRF fusion)
    CS->>CS: Graph RAG (NetworkX)
    CS->>CS: Build Context

    CS->>LLM: Generate Answer<br/>(with context)
    LLM-->>CS: Stream response
    CS-->>FE: SSE chunks
    FE-->>User: Display answer
```

## 4. Sơ đồ Database (ERD)

```mermaid
erDiagram
    patients ||--o{ studies : has
    patients ||--o| users : linked
    users ||--o{ studies : uploads
    users ||--o{ diagnostic_reports : writes
    studies ||--o| diagnostic_reports : has
    studies ||--o{ ai_analysis : analyzed_by
    users ||--o{ rag_sessions : has
    rag_sessions ||--o{ rag_turns : contains
    users ||--o{ refresh_tokens : has
    users ||--o{ rag_pipeline_logs : logs
    patients ||--o{ chatbot_embeddings : has

    patients {
        int id PK
        string patient_id UK
        string full_name
        date birth_date
        char gender
        string phone
        text address
    }

    users {
        int id PK
        string username UK
        string password_hash
        string full_name
        string role
        boolean is_active
        boolean must_change_password
        int linked_patient_id FK
    }

    studies {
        int id PK
        string study_uid UK
        int patient_id FK
        date study_date
        string modality
        string body_part
        text description
        string status
        int technician_id FK
        string orthanc_id
        int num_instances
    }

    diagnostic_reports {
        int id PK
        int study_id FK
        int doctor_id FK
        text findings
        text conclusion
        text recommendation
        timestamp report_date
        vector embedding
    }

    ai_analysis {
        int id PK
        string patient_id
        int study_id
        jsonb findings
        jsonb predictions
        float confidence
        string model_version
        timestamp analyzed_at
    }

    chatbot_embeddings {
        int id PK
        text content
        string source
        jsonb metadata
        vector embedding
        timestamp created_at
    }

    rag_sessions {
        int id PK
        int user_id FK
        string title
    }

    rag_turns {
        int id PK
        int session_id FK
        int turn_number
        text question
        text answer
        string intent
    }
```

## 5. Sơ đồ Hybrid Search Flow

```mermaid
flowchart TD
    Query["User Query"] --> IntentDetect["Intent Detection<br/>(8 types)"]

    IntentDetect -->|patient/study| SQLPath["SQL Query Path"]
    IntentDetect -->|semantic| SemanticPath["Semantic Search Path"]
    IntentDetect -->|statistics| StatsPath["Statistics Path"]
    IntentDetect -->|general| GeneralPath["General RAG Path"]

    SQLPath --> NL2SQL["NL2SQL Engine<br/>(Gemini fallback)"]
    NL2SQL --> SQLResult["SQL Results"]

    SemanticPath --> Embed["Embed Query<br/>(e5-large 1024d)"]
    Embed --> VectorSearch["Vector Search<br/>(pgvector cosine)"]
    Embed --> BM25Search["BM25 Search<br/>(keyword)"]
    VectorSearch --> RRF["Reciprocal Rank<br/>Fusion (RRF)"]
    BM25Search --> RRF
    RRF --> Rerank["Rerank Results"]
    Rerank --> SemanticResult["Semantic Results"]

    GeneralPath --> GraphRAG["Graph RAG<br/>(NetworkX)"]
    GraphRAG --> EntityExtract["Entity Extraction"]
    EntityExtract --> GraphQuery["Graph Query"]
    GraphQuery --> GraphResult["Graph Results"]

    SQLResult --> Context["Build Context"]
    SemanticResult --> Context
    GraphResult --> Context
    StatsPath --> Context

    Context --> LLM["LLM Generation<br/>(Groq→Gemini→Ollama)"]
    LLM --> Answer["Stream Answer (SSE)"]
```

## 6. Sơ đồ AI Analysis Pipeline

```mermaid
flowchart LR
    DICOM["DICOM File"] --> Parse["Parse Metadata"]
    Parse --> Preprocess["Preprocess<br/>(224×224 grayscale)"]
    Preprocess --> Model["DenseNet121<br/>(TorchXRayVision)"]
    Model --> Predict["18 Pathologies<br/>(probability 0-1)"]
    Predict --> Filter["Filter > 0.5<br/>(significant findings)"]
    Filter --> Store["Store in<br/>ai_analysis table"]
    Store --> Display["Display in<br/>Report Page + PDF"]
```
