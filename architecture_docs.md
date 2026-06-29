# 🏛️ TÀI LIỆU KIẾN TRÚC CHI TIẾT (LEVEL FUNCTION)

Tài liệu này đi sâu vào **từng hàm (function)** bên trong các file của module `graph/` và `hybrid/`.

---

## 🧠 1. Module `graph/` (Xử lý Ngôn ngữ NLP & Đồ thị tri thức)

### 🎯 `query_processor.py` (Trái tim NLP)
- `process_query(query, history)`: Hàm chính được gọi từ bên ngoài. Quyết định xem sẽ dùng LLM hay Regex để phân tích câu hỏi. Trả về object `ProcessedQuery`.
- `_process_query_llm(query, history)`: Gửi câu hỏi và lịch sử chat cho Gemini để trích xuất JSON chứa Intent (Ý định) và Entities (Thực thể: Bệnh, Tên người...).
- `_process_query_regex(query)`: Hàm dự phòng (Fallback) khi LLM lỗi. Dùng vòng lặp và điều kiện if/else để bóc tách từ khóa.
- Các hàm Regex nội bộ: `_extract_intent()`, `_extract_patient_names()`, `_extract_time()`, `_extract_limit()`, `_extract_from_dict()`.

### 🕸️ `builder.py` (Xây dựng đồ thị)
- `build_knowledge_graph()`: Truy vấn toàn bộ Database (bệnh nhân, bệnh lý, bác sĩ, báo cáo) để vẽ nên mạng lưới NetworkX.
- `_add_patient_nodes()`, `_add_disease_nodes()`, `_add_study_nodes()`: Các hàm thêm đỉnh (node) và cạnh (edge) vào đồ thị.
- `_extract_diseases_from_text()`: Dùng NLP để đọc nội dung báo cáo chẩn đoán và rút trích các loại bệnh mà bệnh nhân mắc phải để nối đỉnh.

### 💾 `storage.py` (Lưu trữ đồ thị)
- `get_knowledge_graph()`: Hàm Singleton. Nếu đồ thị đã có trên RAM thì trả về luôn, nếu chưa thì gọi `load_graph()`.
- `load_graph()`: Đọc file `graph_cache.gpickle` từ ổ cứng. Nếu file cũ quá hoặc không tồn tại, nó sẽ gọi `build_knowledge_graph()` để tạo mới.
- `save_graph(G)`: Lưu đồ thị xuống ổ cứng để lần sau load cho nhanh.

### 🧠 `reasoning.py` (Suy luận Y khoa Đa bước)
- `reasoning_to_context(G, question, entities)`: Hàm chính. Đọc xem câu hỏi thuộc loại nào để kích hoạt luồng suy luận tương ứng.
- `predict_risk(G, patient_id)`: **Dự đoán nguy cơ**. Tìm các bệnh nhân giống hệt bệnh nhân hiện tại, xem họ mắc bệnh gì tiếp theo, từ đó tính xác suất %.
- `find_comorbidities(G, disease)`: **Tìm bệnh đồng mắc**. Đếm xem người mắc bệnh X thường mắc kèm bệnh Y nào nhất.
- `trace_progression(G, patient_id)`: **Theo dõi diễn biến**. Sắp xếp lịch sử khám của 1 bệnh nhân theo thời gian để xem bệnh tiến triển ra sao.
- `analyze_temporal_trends(G, disease)`: **Phân tích xu hướng**. Đếm số ca mắc bệnh X theo từng tháng/năm.
- `detect_infection_clusters(G, disease)`: **Tìm ổ dịch**. Nhóm các ca bệnh giống nhau xuất hiện cùng một khoảng thời gian ngắn.

### 🛡️ `answer_validator.py` (Kiểm duyệt ảo giác LLM)
- `validate_answer(answer, context)`: Gọi một LLM siêu nhỏ (hoặc prompt đặc biệt) để chấm điểm câu trả lời xem có khớp với context gốc không.
- `_check_hallucination()`: Quét tìm các từ khóa y khoa "lạ" tự nhiên xuất hiện trong câu trả lời nhưng không hề có trong báo cáo PACS.

### 🔍 `queries.py` (Hỗ trợ truy vấn đồ thị)
- `find_patients_by_disease(G, disease)`: Liệt kê ID những người mắc bệnh X.
- `find_disease_by_patient(G, patient_id)`: Liệt kê danh sách bệnh của 1 người.
- `find_similar_patients(G, patient_id)`: Tìm những bệnh nhân có chung nhiều đặc điểm hoặc chung mã bệnh lý.

### 📖 `entities.py`, `prompts.py`, `query_expansion.py`
- Không có hàm xử lý phức tạp, chủ yếu chứa các class DTO (như `QueryEntities`), các chuỗi String Prompt, và từ điển Mapping (`DISEASE_DICT`) để chuẩn hóa từ vựng (VD: K phổi -> Ung thư phổi).

---

## ⚙️ 2. Module `hybrid/` (Động cơ Tìm kiếm & Trạm điều phối)

### 🚦 `context_cases.py` (Trạm điều phối Router)
- `build_context(question, history)`: **Hàm quan trọng nhất**. Gọi `process_query()` lấy Intent. Tùy theo Intent (`search`, `unread`, `statistics`, `compare`...) mà nó rẽ nhánh đi gọi SQL hay gọi Vector. Sau đó nó "nhào nặn" các kết quả lại thành một chuỗi văn bản khổng lồ (Context).
- `append_ai_analysis_context()`: Gắn thêm kết quả phân tích ảnh của AI (nếu ca đó có chạy model AI) vào ngữ cảnh.
- `_studies_to_worklist()`: Format lại dữ liệu JSON trả về cho giao diện Frontend.

### 🧲 `retriever.py` (Tìm kiếm Báo cáo PACS)
- `class HybridRetriever`: Chứa model nhúng Embedding và model tìm kiếm Sparse.
- `build_index()`: Chạy 1 lần lúc bật server. Biến toàn bộ bảng `diagnostic_reports` thành BM25 Index lưu trên RAM.
- `hybrid_search(query, top_k)`: Trộn điểm Dense (từ pgvector) và Sparse (từ BM25) bằng công thức toán học **RRF**. Trả về danh sách top báo cáo giống câu hỏi nhất.

### 📄 `pdf_search.py` (Tìm kiếm Tài liệu PDF / Sách)
- `class PDFHybridRetriever`: Chứa logic tương tự `retriever.py` nhưng dùng cho bảng `chatbot_embeddings`.
- `search_uploaded_docs(query, limit, patient_name)`: Hàm gọi từ bên ngoài. Có chức năng siêu lọc (Filter): nếu truyền vào `patient_name`, nó sẽ vứt hết các đoạn PDF không chứa tên người này để chống nhiễu (Hallucination).
- `append_pdf_chunks()`: Gọt dũa kết quả PDF thành văn bản string để nhét vào Context.

### 🗄️ `sql_stats.py` (Truy vấn CSDL SQL)
- `get_unread_studies(limit)`: Chạy lệnh `SELECT COUNT(*)` lấy tổng ca chưa đọc, sau đó lấy top ca mới nhất. Trả về `(danh_sách, tổng_số)`.
- `get_studies_by_month(month, year)`: Lệnh SQL GROUP BY để đếm thống kê theo thời gian.
- `search_patients(query)`: Chạy SQL LIKE để tìm hồ sơ bệnh nhân khi bác sĩ gõ tên.
- `get_ai_analysis(study_id)`: Trích xuất các dòng đánh giá từ model AI (Lung Opacity, Effusion...).

### 🌊 `llm_stream.py` (Luồng Stream & AI Fallback)
- `ask_llm_stream(question, context, history)`: Cắt ngắn `context` nếu quá dài (bảo vệ RAM / Quota). Sau đó gọi cơ chế Fallback: Thử gọi Groq, nếu `Exception` (như 429, 413) thì gọi Gemini, nếu lỗi tiếp thì gọi Ollama.
- `ask_groq_stream()`, `ask_gemini_stream()`, `ask_ollama_stream()`: Các hàm call API HTTP thực tế, xử lý luồng (Stream) Server-Sent Events để chữ chạy từ từ trên màn hình. Nếu gặp lỗi HTTP 4xx, 5xx, lập tức `raise Exception` để kích hoạt Fallback.
