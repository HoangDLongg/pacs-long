# 🎤 KỊCH BẢN THUYẾT TRÌNH BẢO VỆ ĐỒ ÁN (BẢN LỜI NÓI CHI TIẾT)

*Kịch bản này được thiết kế theo cấu trúc "Tại sao làm (Why) -> Làm như thế nào (How) -> Kết quả đạt được (Result)", rất phù hợp để trình bày trước hội đồng bảo vệ.*

---

## 1. MỞ ĐẦU: ĐẶT VẤN ĐỀ
"Chào quý thầy cô, đề tài của em là Xây dựng hệ thống PACS tích hợp Chatbot AI. 
Trong thực tế tại các bệnh viện, em nhận thấy 2 vấn đề lớn:
1. Bác sĩ tốn rất nhiều thời gian để gõ tay báo cáo X-quang, và rất dễ bỏ sót các tổn thương nhỏ nếu phải đọc quá nhiều phim một ngày.
2. Khi cần tra cứu lại bệnh sử của một bệnh nhân, bác sĩ phải lật tìm hàng tá file PDF và báo cáo cũ, rất thủ công.
Vì vậy, em đã xây dựng hệ thống này với 2 công nghệ cốt lõi để giải quyết 2 bài toán trên: **CNN (Học sâu)** để hỗ trợ đọc phim, và **Composite RAG** để hỏi đáp bệnh án."

---

## 2. CHỨC NĂNG 1: MÔ HÌNH CNN DENSENET121 (HỖ TRỢ CHẨN ĐOÁN)
*(Tại sao lại có CNN trong bài RAG?)*
**Tại sao (Why):** "Đầu tiên, hệ thống cần có dữ liệu chẩn đoán. Thay vì bắt bác sĩ phải tự ngồi gõ báo cáo từ số 0, em tích hợp AI nhận diện ảnh để nó 'gợi ý' trước cho bác sĩ."
**Làm thế nào (How):** "Ngay khi kỹ thuật viên đẩy 1 tấm ảnh X-quang DICOM lên hệ thống Orthanc, ở Back-end em chạy ngầm một mô hình **DenseNet121** (đã được Transfer Learning trên thư viện TorchXRayVision). Mô hình này sẽ quét ma trận điểm ảnh và trả về xác suất của 18 loại bệnh lý ngực khác nhau (ví dụ Tràn dịch màng phổi 90%)."
**Kết quả (Result):** "Kết quả đạt được là: Khi bác sĩ mở ca chụp lên, họ đã có sẵn một bản nháp phân tích bệnh lý từ AI làm tài liệu tham khảo. Việc này giúp giảm tải áp lực chẩn đoán và tránh bỏ sót tổn thương. (Đến đây bạn mở giao diện upload DICOM và show kết quả % bệnh lý)."

---

## 3. CHỨC NĂNG 2: TÌM KIẾM LAI (HYBRID SEARCH) VÀ CHỐNG ẢO GIÁC
*(RAG của em hoạt động như thế nào?)*
**Tại sao (Why):** "Sau khi có kho báo cáo bệnh án đồ sộ, bài toán đặt ra là làm sao để bác sĩ 'trò chuyện' với kho dữ liệu này. Nếu dùng RAG (Vector Search) thông thường, AI rất dễ bị ảo giác (Hallucination) - ví dụ hỏi bệnh của ông A thì nó lại lấy nhầm bệnh án của bà B vì từ khóa giống nhau."
**Làm thế nào (How):** "Để giải quyết, em không dùng Vector đơn thuần mà xây dựng **Hybrid Search**: Trộn điểm giữa Vector (mô hình E5) và BM25 (khớp từ khóa cứng) bằng công thức **RRF**. Đặc biệt, em code thêm một bộ lọc siêu chuẩn (Post-filter): Hệ thống NLP sẽ trích xuất tên bệnh nhân từ câu hỏi, và CHỈ quét trong các báo cáo của đúng bệnh nhân đó."
**Kết quả (Result):** "Kết quả là độ chính xác (Precision) của Chatbot tăng vọt. Nó không bao giờ lấy nhầm hồ sơ của người khác, và bắt được đúng các thuật ngữ y khoa khó."

---

## 4. CHỨC NĂNG 3: ĐỒ THỊ TRI THỨC (GRAPH RAG) - TRÙM CUỐI
*(Graph RAG làm được điều gì mà RAG thường không làm được?)*
**Tại sao (Why):** "Khi bác sĩ hỏi những câu hỏi mang tính suy luận như: *'Bệnh nhân này có diễn biến bệnh thế nào?'* hoặc *'Có nguy cơ biến chứng gì không?'*, RAG thường sẽ chịu chết vì nó chỉ biết tìm câu chữ giống nhau chứ không hiểu logic y khoa."
**Làm thế nào (How):** "Đó là lúc em đưa **Knowledge Graph (Đồ thị tri thức)** vào hệ thống. Em lập trình để hệ thống tự động nối các Node (Đỉnh): Bệnh nhân ↔ Ca chụp ↔ Bệnh lý. Thay vì đọc văn bản, hệ thống sẽ 'leo' trên các đường đi của đồ thị để xem bệnh nhân này đã từng bị bệnh gì, và những người giống bệnh nhân này thường mắc thêm bệnh gì (Comorbidities)."
**Kết quả (Result):** "Kết quả tạo ra sự đột phá: Chatbot của em có khả năng **Suy luận đa bước (Multi-hop reasoning)**. Thầy cô có thể hỏi *"Tiểu đường thường đi kèm bệnh gì?"* - hệ thống sẽ phân tích mạng lưới và đưa ra câu trả lời dựa trên tần suất dữ liệu thực tế."

---

## 5. CHỨC NĂNG 4: INTENT ROUTING VÀ FALLBACK MODEL
*(Hệ thống có sập không?)*
**Tại sao & Làm thế nào:** "Để hệ thống thông minh, em xây dựng **Intent Router** (Bộ định tuyến ý định). Người dùng hỏi đếm số ca, nó sẽ tự động chạy SQL (NL2SQL). Người dùng hỏi tài liệu, nó chạy Vector. 
Đặc biệt, nếu API của LLM (như Groq) bị quá tải báo lỗi 429, hệ thống có cơ chế **Fallback**: Tự động chuyển qua Gemini, nếu lỗi tiếp tự động chuyển qua Ollama chạy Local."
**Kết quả (Result):** "Kết quả là một hệ thống cực kỳ ổn định, liền mạch (High Availability), sẵn sàng cho môi trường doanh nghiệp thực tế. (Show log hệ thống tự nhảy Fallback)."

---

## 6. TỔNG KẾT & KẾT QUẢ CUỐI CÙNG
"Tóm lại, trong 3 tháng đồ án, em đã làm được 3 việc lớn:
1. Xây dựng thành công PACS Server chuẩn y tế (Orthanc) tích hợp AI phân tích ảnh (DenseNet121).
2. Xây dựng Chatbot y tế KHÔNG bị ảo giác nhờ Hybrid Search và Graph RAG.
3. Đóng gói thành một ứng dụng End-to-End hoàn chỉnh, có giao diện trực quan cho bác sĩ sử dụng.
Em xin kết thúc phần trình bày và chuyển sang Demo hệ thống thực tế ạ!"
