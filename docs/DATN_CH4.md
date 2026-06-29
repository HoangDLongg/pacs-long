# CHƯƠNG 4: XÂY DỰNG CHƯƠNG TRÌNH

## 4.1 Công nghệ sử dụng

### 4.1.1 Công nghệ chính

| Hạng mục | Công nghệ | Phiên bản | Lý do chọn |
|----------|-----------|-----------|------------|
| Backend | Python + FastAPI | 3.10+, 0.111 | Async, kiểm tra kiểu, tự sinh Swagger |
| Frontend | React + Vite | 19, 8 | Component hoá, HMR, build nhanh |
| Hệ quản trị CSDL | PostgreSQL + pgvector | pg16 | ACID, tìm kiếm vector, JSONB |
| DICOM Server | Orthanc | Latest | Nhẹ, REST API, mã nguồn mở |
| Mô hình AI | TorchXRayVision (DenseNet121) | 1.0+ | Pretrained, 18 nhãn bệnh phổi |
| Embedding | sentence-transformers (e5-large) | 2.7+ | 1024 chiều, đa ngôn ngữ |
| Đồ thị tri thức | NetworkX | 3.x | Thuần Python, dựng graph nhanh |
| Triển khai | Docker Compose | Latest | **4 dịch vụ lõi** (Postgres, Orthanc, Backend, Frontend); pgAdmin + Chatbot bổ sung |

### 4.1.2 Thư viện và dịch vụ khác

- **Truy hồi văn bản:** rank-bm25 (BM25Okapi), numpy.
- **LLM:** Groq API (`qwen/qwen3-32b`), Google Gemini (`gemini-2.5-flash`), Ollama (`qwen2.5:3b`) chạy cục bộ.
- **Xử lý PDF/OCR:** PyMuPDF, pytesseract, easyocr, paddleocr; xuất PDF bằng ReportLab (font DejaVuSans hỗ trợ tiếng Việt).
- **Ảnh y tế:** pydicom (đọc DICOM), torch, scikit-image, opencv-python.
- **Bảo mật:** python-jose (JWT), passlib + bcrypt (băm mật khẩu), slowapi (rate limit).
- **Frontend:** Cornerstone.js (xem ảnh DICOM), HashRouter, Server-Sent Events (SSE) cho chat.

## 4.2 Xây dựng các thuật toán cốt lõi

Hệ thống có ba thuật toán mang tính "đặc sản", quyết định chất lượng sản phẩm: (1) **tìm kiếm lai** kết hợp ngữ nghĩa và từ khoá, (2) **pipeline RAG** sinh câu trả lời có dẫn chứng, và (3) **phân tích ảnh y tế bằng AI**. Phần này trình bày nguyên lý, sơ đồ hoạt động và ví dụ minh hoạ cho từng thuật toán; mã nguồn chi tiết nằm trong `backend-v2/core/`.

### 4.2.1 Thuật toán tìm kiếm lai (Hybrid Search)

Tìm kiếm thuần ngữ nghĩa (vector) bắt tốt ý nghĩa nhưng yếu với tên riêng, mã bệnh nhân; tìm kiếm thuần từ khoá (BM25) thì ngược lại. Thuật toán tìm kiếm lai chạy **song song** hai phương pháp rồi **trộn kết quả** bằng Reciprocal Rank Fusion (RRF), nhờ đó vừa hiểu ngữ nghĩa vừa khớp chính xác từ khoá. Hàm cài đặt là `hybrid_search()` trong `core/rag_engine.py`.

*Hình 4.1 — Sơ đồ hoạt động "Thuật toán tìm kiếm lai (Hybrid Search)"*

**File StarUML:** `docs/diagrams/staruml/Hinh_4.1_Hybrid_Search_activity.mdj` — mở StarUML → chỉnh layout nếu cần → Export PNG chèn Word.

**Regenerate:** `python docs/diagrams/staruml/generate_ch4_fig41_mdj.py`

Các bước thực hiện:

- **B1:** Nhận truy vấn `q` và số kết quả `top_k`. Nếu câu hỏi ngắn (≤ 3 từ) thì cân bằng lại trọng số về `0.5 / 0.5` để tăng vai trò từ khoá.
- **B2:** Chạy song song hai nhánh truy hồi:
  - `dense_search`: mã hoá câu hỏi bằng mô hình **e5-large** (1024 chiều, thêm tiền tố `query:`), so khớp với cột `diagnostic_reports.embedding` bằng khoảng cách cosine của pgvector — độ tương đồng = `1 − (embedding <=> q)`.
  - `sparse_search`: tính điểm **BM25Okapi** sau khi tách từ tiếng Việt; có cache theo "vân tay" dữ liệu (số bản ghi + thời điểm cập nhật mới nhất) để khỏi dựng lại chỉ mục mỗi lần.
- **B3:** Trộn hai danh sách bằng **RRF** với `k = 60`: mỗi tài liệu cộng điểm `weight / (k + rank + 1)` theo thứ hạng ở từng nhánh (trọng số dense `0.6`, sparse `0.4`).
- **B4:** Tính lại **điểm tổng hợp** = `dense·0.6 + sparse·0.4` (nếu chỉ một nhánh có điểm thì lấy thẳng điểm đó).
- **B5:** **Lọc nhiễu:** loại tài liệu có `dense < 0.40` **và** `sparse < 0.15` (không đủ liên quan).
- **B6:** Sắp xếp theo điểm tổng hợp giảm dần, lấy `top_k`.
- **B7:** Nếu bật rerank, đưa qua **cross-encoder** (`ms-marco-MiniLM-L-6-v2`) để xếp hạng lại tinh hơn; nếu lỗi thì giữ thứ tự RRF. Trả danh sách kết quả (`method = hybrid`).

**Ví dụ:** Truy vấn *"viêm phổi thuỳ dưới phổi phải"*.

- `dense_search` trả: Báo cáo #12 (0.78), #5 (0.52), #30 (0.31).
- `sparse_search` (BM25) trả: Báo cáo #12 (0.90), #8 (0.60).
- RRF + điểm tổng hợp: #12 đứng đầu cả hai nhánh → điểm cao nhất `0.78·0.6 + 0.90·0.4 = 0.828`; #5 chỉ có dense → điểm `0.52`; #8 chỉ có sparse → `0.60`.
- Báo cáo #30 (dense 0.31, sparse 0) bị **loại** vì dưới ngưỡng.
- Kết quả trả về: **#12 → #8 → #5**.

### 4.2.2 Pipeline RAG (Retrieval-Augmented Generation)

Đây là chức năng trọng tâm của đồ án. Khi bác sĩ lưu báo cáo, hệ thống tự sinh sẵn **embedding 1024 chiều** cho nội dung báo cáo — đó là "nguyên liệu" để chatbot truy hồi. Pipeline RAG nhận câu hỏi tiếng Việt, **truy hồi** dữ liệu liên quan (SQL + Graph + tìm kiếm lai), **ghép ngữ cảnh**, rồi để **LLM sinh** câu trả lời và **hậu kiểm** chống bịa. Toàn bộ nằm trong endpoint chat (trả về dạng SSE để hiển thị dần).

*Hình 4.2 — Sơ đồ hoạt động "Pipeline RAG (Retrieval-Augmented Generation)"*

Các bước thực hiện:

- **B1:** Lưu câu hỏi vào `chatbot_messages` (`role = user`).
- **B2:** `process_query()` phân tích câu hỏi thành **ý định (intent)** và **thực thể** (bệnh, bộ phận, modality, tên bệnh nhân, tháng/năm, giới hạn) bằng **luật regex + từ điển** — dễ kiểm soát và gỡ lỗi hơn dùng mô hình ML cho miền y khoa tiếng Việt.
- **B3:** **Định tuyến nguồn dữ liệu** theo intent (8 nhóm, xét theo thứ tự ưu tiên):

| Intent | Nguồn dữ liệu truy hồi |
|--------|------------------------|
| `unread` | SQL: các ca chưa có báo cáo |
| `statistics` | SQL theo `study_date` + Graph thống kê bệnh |
| `recent` | SQL các ca mới nhất |
| `compare` | SQL từng bệnh nhân (≥ 2 tên) |
| `timeline` | SQL lịch sử khám của bệnh nhân |
| `similar` | Graph + SQL ca tương tự |
| `search` | PDF + SQL + Graph + **kết quả phân tích AI** |
| `default` | **Tìm kiếm lai: Vector + BM25 + RRF** (mục 4.2.1) |

- **B4:** `build_context()` gộp dữ liệu truy hồi thành một chuỗi **ngữ cảnh** (cắt tối đa 8000 ký tự), kèm danh sách study/bệnh nhân; gửi trước một SSE event `metadata` để frontend vẽ "worklist mini".
- **B5:** `ask_llm_stream()` ghép ngữ cảnh + `SYSTEM_PROMPT` (vai trò trợ lý y khoa: ưu tiên kết luận của bác sĩ, không bịa, trả lời tiếng Việt) rồi gọi LLM theo thứ tự ưu tiên **Groq → Gemini → Ollama**.
- **B6:** Gom câu trả lời, **cắt bỏ thẻ `<think>…</think>`** của model, sau đó chia thành mẩu 20 ký tự gửi qua SSE để tạo hiệu ứng "đang gõ chữ".
- **B7:** `validate_answer()` chấm điểm chống bịa qua 5 kiểm tra (tên bệnh nhân, tên bệnh, ngày tháng có trong ngữ cảnh không; có né tránh chung chung không; có dùng dữ liệu cụ thể không); điểm `< 0.5` bị coi là không hợp lệ (hiện ghi log để giám sát chất lượng).
- **B8:** Lưu câu trả lời (`role = assistant`) kèm `validation_score`, gửi SSE event `done`.

**Ví dụ:** Câu hỏi *"Bệnh nhân Nguyễn Văn Tuấn có những lần chụp nào?"*.

- **B2:** intent = `timeline`, thực thể: tên bệnh nhân = "Nguyễn Văn Tuấn".
- **B3–B4:** rẽ nhánh `timeline` → SQL lấy lịch sử khám của bệnh nhân, ghép ngữ cảnh gồm: ngày chụp, modality, kết luận từng ca + kết quả AI tương ứng.
- **B5–B6:** LLM (Groq) sinh câu trả lời liệt kê theo thời gian: *"Bệnh nhân có 3 lần chụp: 12/01 (CR ngực — viêm phổi), 03/03 (CT ngực — theo dõi), …"*.
- **B7:** kiểm tra tên "Nguyễn Văn Tuấn" và các ngày đều có trong ngữ cảnh → `validation_score` cao → câu trả lời được chấp nhận.

### 4.2.3 Thuật toán phân tích ảnh y tế bằng AI

Khi một ca DICOM được tải lên, hệ thống chạy nền một mô hình học sâu để **gợi ý sơ bộ** các bất thường, giúp bác sĩ định hướng trước khi đọc phim. Mô hình là **DenseNet121** pretrained (`densenet121-res224-all`) của thư viện TorchXRayVision, phân loại đa nhãn **18 bệnh lý** vùng ngực. Hàm cài đặt: `analyze_single_image()` trong `core/ai_analysis.py`.

*Hình 4.3 — Sơ đồ hoạt động "Thuật toán phân tích ảnh y tế bằng AI"*

Các bước thực hiện:

- **B1:** Luồng nền nhận file DICOM (không chặn phản hồi upload cho người dùng).
- **B2:** `preprocess_dicom()`: đọc ma trận điểm ảnh; **đảo cường độ** nếu ảnh là `MONOCHROME1`; **resize 224×224**; **chuẩn hoá** giá trị về khoảng `[-1024, 1024]` đúng yêu cầu của model; đưa về tensor `(1, 1, 224, 224)`.
- **B3:** `get_model()` nạp DenseNet121 một lần (singleton, lazy-load) rồi đặt chế độ `eval()`.
- **B4:** Lan truyền xuôi: `model(tensor)` → vector **18 điểm xác suất**, mỗi điểm ứng với một bệnh lý.
- **B5:** Duyệt 18 nhãn; nhãn nào có `score > 0.5` thì thêm vào danh sách `findings` `{disease, confidence}`.
- **B6:** Sắp xếp `findings` theo độ tin cậy giảm dần; `confidence` tổng = điểm cao nhất.
- **B7:** Lưu kết quả vào bảng `ai_analysis` (cột `findings`, `predictions` kiểu JSONB). Bác sĩ thấy gợi ý này khi mở trang Báo cáo.

**Ví dụ:** Ảnh X-quang ngực (modality CR).

- **B4:** model trả 18 điểm, trong đó: Pneumonia `0.82`, Effusion `0.61`, Cardiomegaly `0.45`, các nhãn còn lại `< 0.4`.
- **B5:** ngưỡng `0.5` → `findings = [Pneumonia 0.82, Effusion 0.61]`; Cardiomegaly `0.45` bị loại.
- **B6–B7:** sắp xếp → Pneumonia đứng đầu, `confidence = 0.82`; lưu `ai_analysis`. Trang Báo cáo hiển thị gợi ý *"Pneumonia 82%, Effusion 61%"* để bác sĩ đối chiếu.

## 4.3 Kết quả thực nghiệm

### 4.3.1 Hiệu năng

| Tác vụ | Thời gian | Ghi chú |
|--------|-----------|---------|
| Upload + parse DICOM | < 2s | Gồm cả upload Orthanc |
| Phân tích AI (lần đầu) | ~15s | Tải + nạp model |
| Phân tích AI (đã cache) | ~5s | Model đã nạp |
| Tìm kiếm lai | < 1s | Vector + BM25 + RRF |
| LLM trả lời (Groq) | 2–5s | qwen/qwen3-32b |
| LLM trả lời (Gemini) | 3–7s | gemini-2.5-flash |
| LLM trả lời (Ollama) | 5–15s | qwen2.5:3b (cục bộ) |
| Xuất PDF | < 3s | ReportLab |
| Tải Worklist (200 ca) | < 1s | Truy vấn PostgreSQL |
| Dựng đồ thị tri thức | < 1s | NetworkX từ cache |

### 4.3.2 Thống kê dữ liệu

| Chỉ số | Số lượng |
|--------|----------|
| Bảng cơ sở dữ liệu | 14 |
| API endpoint | 40+ |
| Trang giao diện | 13 |
| Module lõi | 20+ |
| Số nhãn bệnh AI | 18 |
| Số chiều embedding | 1024 |
| Số intent chatbot | 8 |
| Số dịch vụ Docker | 4 lõi (+ pgAdmin, Chatbot tùy chọn) |
