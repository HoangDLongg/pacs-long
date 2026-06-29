# CHƯƠNG 5 KẾT LUẬN

## 5.1 Tổng kết đồ án

Đề tài "Hệ thống PACS tích hợp RAG cho Chatbot Y khoa và Phân tích AI" đã được thực hiện thành công, đáp ứng đầy đủ các mục tiêu đã đề ra.

### 5.1.1 Các mục tiêu đã đạt được

**Mục tiêu 1: Hệ thống quản lý DICOM hoàn chỉnh**

- Upload, parse DICOM bằng `DicomParser.parse()` (pydicom)
- Lưu trữ trên Orthanc qua `OrthancClient`
- Viewer với Cornerstone.js, streaming qua WADO endpoint
- Worklist với filter, pagination, search
- Cascade delete: embeddings → ai_analysis → reports → studies

**Mục tiêu 2: Chatbot RAG cho y khoa**

- Hybrid Search: Keyword (ILIKE) + Dense (pgvector cosine) + Sparse (BM25Okapi) + RRF (k=60)
- Graph RAG: NetworkX MultiDiGraph (5 node types, 5 edge types)
- Multi-LLM: Groq `qwen/qwen3-32b` → Gemini `gemini-2.5-flash` → Ollama `qwen2.5:3b`
- 6 intent types (`IntentClassifier`) + handler routing + SSE streaming

**Mục tiêu 3: AI phân tích hình ảnh X-ray**

- TorchXRayVision DenseNet121 (`densenet121-res224-all`)
- 18 pathologies, threshold > 0.5
- Auto-trigger khi upload DICOM
- Tích hợp vào trang Report

**Mục tiêu 4: Giao diện người dùng hiện đại**

- React 19 + Vite 8, 12 pages
- 3 vai trò nghiệp vụ (admin, doctor, patient)
- JWT authentication + RBAC

### 5.1.2 Số liệu thống kê


| Hạng mục             | Số lượng                  |
| -------------------- | ------------------------- |
| API endpoints        | 40+                       |
| Frontend pages       | 12                        |
| Database tables      | 14                        |
| Core modules         | 20+                       |
| AI pathologies       | 18                        |
| Embedding dimensions | 1024                      |
| Intent types         | 6 (backend-v2 ChatOrchestrator) |
| LLM providers        | 3                         |


## 5.2 Đánh giá ưu nhược điểm hệ thống

### 5.2.1 Ưu điểm

1. **Tích hợp end-to-end:** Upload DICOM → AI analysis → Report → PDF trong cùng hệ thống
2. **Hybrid Search:** Kết hợp 4 phương pháp (keyword, dense, sparse, RRF) cho kết quả chính xác
3. **Multi-LLM availability:** Fallback chain Groq → Gemini → Ollama đảm bảo hệ thống luôn sẵn sàng
4. **Graph RAG:** NetworkX knowledge graph khai thác mối quan hệ giữa bệnh nhân, bệnh lý
5. **Giao diện hiện đại:** React SPA với UX tốt, responsive
6. **Phân quyền chặt chẽ:** 3 vai trò nghiệp vụ, JWT + BCrypt + RBAC
7. **Diacritics restoration:** Khôi phục dấu tiếng Việt qua 3-tier pipeline

### 5.2.2 Nhược điểm

1. **AI chỉ hỗ trợ X-ray ngực:** Không hỗ trợ CT, MR, Ultrasound cho AI analysis
2. **NetworkX giới hạn:** Không phù hợp khi data > 10K nodes (cần migration sang Neo4j)
3. **NL2SQL deprecated:** Tính năng NL2SQL đã bị tắt (`NL2SQL_ENABLED=false`)
4. **Chưa có OAuth2/SSO:** Sử dụng JWT đơn giản
5. **Phụ thuộc external LLM:** Groq, Gemini có rate limit và có thể thay đổi API

## 5.3 Định hướng phát triển tương lai

### 5.3.1 Ngắn hạn (3-6 tháng)

- Multi-modal AI: Hỗ trợ CT, MR analysis
- OAuth2/SSO integration
- Automated testing (unit + integration + E2E)

### 5.3.2 Trung hạn (6-12 tháng)

- Migration NetworkX → Neo4j cho scalability
- CI/CD pipeline (GitHub Actions)
- Mobile app (React Native)

### 5.3.3 Dài hạn (1-2 năm)

- Federated Learning cho multi-hospital
- Multi-language support
- HIS/RIS integration

## 5.4 Bài học kinh nghiệm

1. **Python + FastAPI** là lựa chọn đúng đắn cho backend AI/ML
2. **pgvector** giúp vector search trực tiếp trong PostgreSQL, giảm complexity
3. **Hybrid approach** (kết hợp nhiều phương pháp) cho kết quả tốt hơn dùng một phương pháp đơn lẻ
4. **Background processing** (threading) giúp AI analysis không block user
5. **Pre-trained models** (TorchXRayVision) tiết kiệm thời gian training
6. **Prompt engineering** ảnh hưởng lớn đến chất lượng LLM response

---
