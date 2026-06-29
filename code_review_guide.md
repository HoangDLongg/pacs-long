# 💻 BÍ KÍP MỞ CODE ĐỂ THẦY CHẤM ĐIỂM (THEO TỪNG TASK)

*Đây là cẩm nang để khi thầy nói: "Mở code phần X lên tôi xem", bạn biết chính xác cần mở file nào, chỉ vào dòng nào để lấy điểm.*

---

## TASK 1: Tích hợp mô hình học sâu (DenseNet121) phân tích X-quang
**👉 File cần mở:** `backend-v2/core/ai_analysis.py`
**👉 Dòng code cần chỉ cho thầy:** (Hàm `analyze_single_image` hoặc `analyze_dicom_bytes`)
```python
# CHỈ CHO THẦY CHỖ NẠP MODEL
_model_name = "densenet121-res224-all"
# Singleton pattern nạp model TorchXRayVision
_model = xrv.models.DenseNet(weights=_model_name)
_model.eval()

# CHỈ CHO THẦY CHỖ LỌC NHÃN (NGƯỠNG 0.5)
probabilities = torch.sigmoid(output).squeeze().cpu().numpy()
findings = []
for i, path_name in enumerate(xrv.datasets.default_pathologies):
    prob = float(probabilities[i])
    if prob >= 0.5:  # <-- Ngưỡng 50%
        findings.append(...)
```

**👉 File thứ 2 (Luồng chạy ngầm):** `backend-v2/api/dicom.py`
Chỉ cho thầy dòng 130-150: Dùng `threading.Thread(target=run_ai_from_bytes)` để chạy AI ngầm không làm đơ web khi upload ảnh.

---

## TASK 2: Xây dựng module tìm kiếm lai (Hybrid Search)
**👉 File cần mở:** `chatbot/hybrid/retriever.py` (hoặc `pdf_search.py`)
**👉 Dòng code cần chỉ cho thầy:** (Hàm `hybrid_search`)
Chỉ ngay vào đoạn code tính công thức **RRF (Reciprocal Rank Fusion)** để gộp điểm Sparse (BM25) và Dense (Vector pgvector).
```python
# CHỈ CHO THẦY CÔNG THỨC RRF ĐỂ CHỨNG MINH LÀ HYBRID THẬT
for res in vector_results:
    doc_id = res['metadata']['id']
    score = res['score']
    rrf_scores[doc_id]['dense_score'] = score
    rrf_scores[doc_id]['rrf'] += 1.0 / (60 + rank) # k=60

for res in bm25_results:
    doc_id = res['id']
    score = res['score']
    rrf_scores[doc_id]['sparse_score'] = score
    rrf_scores[doc_id]['rrf'] += 1.0 / (60 + rank) # k=60
```
*Nhấn mạnh:* "Em không dùng thư viện ăn sẵn của Langchain, em tự viết thuật toán RRF để tối ưu độ chính xác ạ".

---

## TASK 3: Tích hợp Đồ thị tri thức (Graph RAG)
**👉 File cần mở:** `chatbot/graph/reasoning.py`
**👉 Dòng code cần chỉ cho thầy:** Mở hàm `trace_progression` hoặc `find_comorbidities`.
```python
# CHỈ CHO THẦY CÁCH CODE "BÒ" TRÊN GRAPH (NETWORKX) ĐỂ TÌM BỆNH ĐỒNG MẮC
def find_comorbidities(G, disease: str, limit=5):
    # Tìm node bệnh
    nodes = [n for n, d in G.nodes(data=True) if d.get('type') == 'Disease' and d.get('name') == disease]
    
    # Tìm các bệnh nhân mắc bệnh này
    patients = set()
    for disease_node in nodes:
        patients.update(n for n in G.neighbors(disease_node) if G.nodes[n].get('type') == 'Patient')
        
    # Đếm xem những bệnh nhân này còn mắc bệnh nào khác không
    for p in patients:
        other_diseases = [n for n in G.neighbors(p) if G.nodes[n].get('type') == 'Disease' and n not in nodes]
        # Cộng dồn tần suất...
```
*Nhấn mạnh:* "Đây là Multi-hop reasoning. Em duyệt qua tập Bệnh nhân mắc bệnh A, tìm ra tập Bệnh lý B mà họ cùng mắc, từ đó đếm ra bệnh đồng mắc, RAG Vector bình thường không làm được trò này."

---

## TASK 4: NL2SQL (Truy vấn CSDL tự nhiên) và Bộ định tuyến (Intent Router)
**👉 File cần mở:** `chatbot/hybrid/context_cases.py`
**👉 Dòng code cần chỉ cho thầy:** 
```python
# CHỈ CHO THẦY INTENT ROUTER RẼ NHÁNH
if pq.intent == 'unread':
    # Gọi hàm SQL đếm ca chưa đọc
    unread, total_count = get_unread_studies(limit=20)
    context_parts.append(f"TỔNG CỘNG CÓ {total_count} CA CHƯA ĐỌC...")

elif pq.intent in ['statistics', 'count']:
    # Gọi SQL thống kê theo tháng
    stats = get_studies_by_month(pq.month, pq.year)
```
*Nhấn mạnh:* "Em xử lý NL2SQL bằng cách dùng NLP bóc tách Ý định (Intent) trước, nếu thấy rơi vào nhóm 'Hỏi thống kê' thì em sẽ không gọi Vector Search (vì Vector search tìm số liệu cứng rất ngu), mà em rẽ nhánh gọi file SQL thuần tóm lấy dữ liệu."

---

## TASK 5: Cơ chế Fallback AI và Chống Ảo Giác (Lấy điểm cộng tuyệt đối)
**👉 File cần mở:** `chatbot/hybrid/llm_stream.py`
**👉 Dòng code cần chỉ cho thầy:** 
```python
# CHỈ CHO THẦY CƠ CHẾ TRY-EXCEPT DỰ PHÒNG
if USE_GROQ:
    try:
        async for chunk in ask_groq_stream(user_msg):
            yield chunk
        return # Nếu Groq sống thì return luôn
    except Exception as e:
        log.warning(f"[Fallback] Groq failed, switching to Gemini: {e}")

if USE_GEMINI:
    try:
        # Nếu Groq chết/hết rate limit -> tự động nhảy sang chạy Gemini
        async for chunk in ask_gemini_stream(question, context):
            yield chunk
```
*Nhấn mạnh:* "Hệ thống của em thiết kế High Availability. Nếu API của Llama Groq chết hoặc hết Rate Limit 429, khối `try-except` của em sẽ bắt lỗi và lập tức swap (đổi) sang API của Google Gemini để người dùng không bị gián đoạn."
