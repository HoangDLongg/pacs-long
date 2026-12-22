# AGENTS.md — PACS++ Mini Medical Agentic RAG Harness Policy

Tệp quy tắc chuẩn cho hệ thống **PACS++ Mini Agentic RAG Harness** (7 trụ cột).

## 1. Quy tắc & Ranh giới An toàn Y khoa (Prompt & Guardrails)
- **Chỉ trả lời dựa trên dữ liệu truy xuất từ PACS** (báo cáo chẩn đoán, hồ sơ bệnh nhân, kết quả AI TorchXRayVision, kho kiến thức bệnh học). Tuyệt đối không bịa tên bệnh nhân, mã BN (`A000xxx`, `AP-xxxx`) hay số liệu.
- **Không kê đơn, không chỉ định phẫu thuật/phác đồ, không tiên lượng sống còn.** Mọi yêu cầu kê đơn/chẩn đoán trực tiếp trên `/api/ask` phải qua lớp Pre-LLM Refusal (`backend-v2/core/rag_safety.py`, `30/30` gold cases = `100%`).
- Kết quả **TorchXRayVision** luôn ghi rõ là *"Kết quả AI tham khảo"*, không thay thế chẩn đoán bác sĩ.
- Văn phong chuyên nghiệp, súc tích, trả lời trực tiếp vào câu hỏi và đính kèm nguồn (`*Nguồn:*`).

## 2. Quản lý Trạng thái & Bộ nhớ (State & Memory)
- `chatbot/harness/memory.py` nạp tối đa 4 lượt hội thoại gần nhất của session hiện tại từ `chatbot_messages`, lưu trạng thái đối tượng đang trao đổi (`active_patient_name`, `active_patient_code`, `active_topic`, `active_study_ids`) và tự phân giải câu hỏi nối tiếp (*"bệnh nhân đó"*, *"kết quả AI của người đó"*, *"triệu chứng thì sao?"*).

## 3. Công cụ & Giao thức MCP (Tools & MCP)
- Toàn bộ thao tác dữ liệu được đóng gói thành **6 công cụ read-only có JSON Schema chuẩn** trong `chatbot/harness/tools.py`:
  1. `lookup_patient` — Hồ sơ BN + ca chụp + báo cáo + AI TorchXRayVision.
  2. `query_medical_graph` — Truy vấn đa chặng trên NetworkX Knowledge Graph.
  3. `get_pacs_stats` — Thống kê tổng hợp & theo tháng (SQL tham số hóa).
  4. `get_studies_list` — Danh sách ca chụp gần đây / ca chưa đọc.
  5. `search_reports_hybrid` — Tìm kiếm Hybrid (`pgvector` + BM25 + RRF) trên `diagnostic_reports`.
  6. `search_medical_kb` — Tìm kiếm Hybrid (`HNSW pgvector` + BM25 không dấu + bigram boost + trích đoạn) trên 23.063 chunks y khoa & PDF.
- Expose chuẩn **MCP JSON-RPC 2.0 (`2024-11-05`)** qua `chatbot/harness/mcp_server.py` (cả `stdio` và HTTP `POST /mcp`).

## 4. Môi trường Cô lập (Read-Only Data & Compute Sandbox)
- LLM **không bao giờ sinh SQL thô** hay ghi dữ liệu DB.
- Tác vụ nặng (Embedding `multilingual-e5-large`, Cross-Encoder Rerank, TorchXRayVision) chạy cô lập trong `ai-worker` qua gRPC Unix socket (`unix:///tmp/pacs-ai.sock`).
- Phân quyền RBAC 4 vai trò (`admin`, `doctor`, `technician`, `patient`), bệnh nhân chỉ truy cập hồ sơ của chính mình.

## 5. Điều phối Đa Chặng (Orchestration & Parallel Fan-Out)
- `chatbot/harness/orchestrator.py` điều phối pipeline đa chặng:
  `Memory Resolve → Planner → Parallel Tool Fan-Out (ThreadPoolExecutor) → Context Grader & Retry Loop → Streaming Synthesizer (Circuit Breaker + Extractive Fallback) → Post-Generation Verifier`.

## 6. Vòng lặp Kiểm chứng & Cổng Hồi quy (Verification & Eval Gate)
- **Runtime Hook:** `Pre-Generation Context Grader` tự phát hiện ngữ cảnh yếu/rỗng và kích hoạt vòng truy xuất thứ 2 (mở rộng đồng nghĩa tiếng Việt + khôi phục dấu) trước khi gọi LLM; `Post-Generation Verifier` kiểm tra hallucination tên BN / bệnh lý.
- **Offline & Live Gate trước khi push/deploy:**
  ```bash
  cd backend-v2
  python scripts/run_eval_gate.py          # Offline gate (<1s, 156+ tests)
  python scripts/run_eval_gate.py --live   # Full 6-gate live check (DB + gRPC + E2E)
  ```
- **Quy tắc bắt buộc:** Mọi thay đổi chỉ được merge/deploy khi **0% regression** trên toàn bộ Eval Gate.

## 7. Khả năng Quan sát (Observability & Circuit Breaker)
- Mỗi lượt hỏi sinh 1 `trace_id` (`tr_xxxxxxxxxx`), ghi latency từng chặng (`memory_ms`, `plan_ms`, `retrieval_ms`, `llm_ttft_ms`, `llm_total_ms`, `guardrail_ms`), danh sách tool đã chạy, số lần retry, `validation_score`, trạng thái `CircuitBreaker` vào bảng `rag_pipeline_logs` và hiển thị trực tiếp trên trang **Admin → AI Harness** và **Chat Trace Chip**.
