## **CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI**

## **1.1. Lý do chọn đề tài**

Y học hiện đại đang trong giai đoạn chuyển đổi số mạnh mẽ, trong đó công nghệ thông tin đóng vai trò then chốt trong việc nâng cao chất lượng chẩn đoán, điều trị và quản lý bệnh nhân. Một trong những lĩnh vực chịu ảnh hưởng sâu sắc nhất của quá trình số hóa này là **chẩn đoán hình ảnh** — ngành y chuyên về việc sử dụng các kỹ thuật chụp chiếu như X-ray, CT, MRI để phát hiện và theo dõi bệnh lý. Theo báo cáo của Tổ chức Y tế Thế giới (WHO), nhu cầu chụp chiếu chẩn đoán tăng trung bình 8–10% mỗi năm trên toàn cầu, đặt ra thách thức lớn về khả năng quản lý, lưu trữ và khai thác hiệu quả khối lượng hình ảnh y khoa khổng lồ được tạo ra hàng ngày.

Trong bối cảnh đó, hệ thống **PACS** (Picture Archiving and Communication System) — hệ thống lưu trữ và truyền tải hình ảnh y khoa số — đã trở thành nền tảng không thể thiếu tại hầu hết các cơ sở y tế hiện đại. Thay vì lưu trữ và truyền tải hình ảnh trên phim nhựa như trước đây, PACS cho phép lưu trữ toàn bộ hình ảnh y khoa dưới dạng số, hỗ trợ truyền tải qua mạng và hiển thị trên các thiết bị số. Điều này không chỉ giúp tiết kiệm chi phí vật tư và không gian lưu trữ, mà còn tạo điều kiện cho việc chẩn đoán từ xa, hội chẩn đa chuyên khoa và lưu trữ lâu dài hồ sơ bệnh nhân một cách an toàn và hiệu quả. Tại Việt Nam, quá trình triển khai PACS đang diễn ra mạnh mẽ, đặc biệt tại các bệnh viện tuyến tỉnh và trung ương, với tỷ lệ áp dụng tăng đáng kể trong giai đoạn 2020–2025.

Tuy nhiên, các hệ thống PACS truyền thống hiện nay chủ yếu tập trung vào chức năng lưu trữ và hiển thị hình ảnh, chưa khai thác hết tiềm năng của khối dữ liệu y khoa phong phú này. Về khả năng tìm kiếm, người dùng — thường là bác sĩ chẩn đoán hình ảnh — chỉ có thể tìm kiếm theo các trường dữ liệu cố định như mã bệnh nhân (PatientID), ngày chụp (StudyDate), hoặc loại chụp (Modality). Hệ thống không hỗ trợ tìm kiếm bằng ngôn ngữ tự nhiên, chẳng hạn như *"Tìm tất cả bệnh nhân có hình ảnh xẹp phổi"* hay *"Cho tôi xem các ca CT ngực có nốt mờ trong tháng qua"*. Điều này gây khó khăn trong việc tra cứu nhanh các ca bệnh tương tự phục vụ mục đích học tập, nghiên cứu hoặc hội chẩn.

Về hỗ trợ chẩn đoán, bác sĩ đọc phim phải dựa hoàn toàn vào kinh nghiệm và kiến thức chuyên môn của cá nhân. Đặc biệt đối với các ca phức tạp hoặc khi bác sĩ trẻ chưa có nhiều kinh nghiệm, việc thiếu một hệ thống hỗ trợ ra quyết định lâm sàng (Clinical Decision Support System) có thể dẫn đến nguy cơ bỏ sót hoặc chẩn đoán sai. Các nghiên cứu gần đây cho thấy trí tuệ nhân tạo (AI), đặc biệt là các mô hình deep learning như DenseNet, đã chứng minh khả năng phát hiện bệnh lý từ hình ảnh X-ray ngực với độ chính xác cao. Việc tích hợp AI vào hệ thống PACS sẽ giúp giảm tải áp lực cho bác sĩ, tăng tỷ lệ phát hiện sớm và nâng cao chất lượng chẩn đoán.

Về khả năng tương tác, các hệ thống PACS hiện tại không cung cấp cơ chế cho phép người dùng truy vấn thông tin một cách tự nhiên. Bác sĩ, quản trị viên và đặc biệt là bệnh nhân không có kênh tương tác để tra cứu thông tin như *"Kết quả chụp X-ray của bệnh nhân Nguyễn Văn A ngày hôm nay như thế nào?"* hay *"Tổng hợp các ca viêm phổi trong tháng này"*. Một chatbot thông minh dựa trên kỹ thuật **RAG** (Retrieval-Augmented Generation) — kết hợp khả năng tìm kiếm thông tin với khả năng sinh ngôn ngữ tự nhiên của mô hình ngôn ngữ lớn (LLM) — sẽ là giải pháp hiệu quả để giải quyết vấn đề này.

Về quy trình làm việc, các hệ thống PACS truyền thống thường thiếu sự tích hợp end-to-end. Quy trình từ lúc chụp ảnh DICOM, phân tích hình ảnh, tạo báo cáo chẩn đoán đến xuất báo cáo PDF thường được thực hiện rời rạc trên nhiều phần mềm khác nhau, gây mất thời gian và dễ xảy ra sai sót. Một hệ thống tích hợp hoàn chỉnh sẽ cho phép upload DICOM, tự động phân tích bằng AI, bác sĩ viết báo cáo với gợi ý từ AI, xuất báo cáo PDF, import PDF vào kho tri thức và chat tra cứu — tất cả trong cùng một giao diện thống nhất.

Với những thực trạng và thách thức nêu trên, việc xây dựng một hệ thống PACS hiện đại tích hợp RAG cho chatbot y khoa và phân tích AI là hoàn toàn cần thiết. Hệ thống này không chỉ giải quyết các hạn chế của PACS truyền thống về tìm kiếm, hỗ trợ chẩn đoán và tương tác, mà còn tối ưu hóa quy trình làm việc, nâng cao chất lượng dịch vụ y tế và đáp ứng xu hướng chuyển đổi số trong lĩnh vực chăm sóc sức khỏe.

## **1.2. Mục tiêu nghiên cứu**

### **1.2.1. Mục tiêu tổng quát**

Đồ án tập trung vào việc thiết kế và triển khai hệ thống PACS mini tích hợp chatbot RAG và mô hình AI phân tích X-quang ngực, nhằm tạo sản phẩm thực tiễn phục vụ số hóa chẩn đoán hình ảnh trong phạm vi nghiên cứu. Để đạt mục tiêu tổng quát, đề tài hướng tới các mục tiêu cụ thể sau:

- **Xây dựng module PACS hoàn chỉnh:** Upload file .dcm, parse metadata (PatientID, Modality, StudyDate…), lưu trữ Orthanc, worklist lọc/phân trang, viewer web (Cornerstone.js); module báo cáo (findings, conclusion, recommendation), xuất PDF tiếng Việt, lập chỉ mục embedding khi lưu.
- **Xây dựng chatbot RAG:** Pipeline truy hồi lai (pgvector + BM25 + RRF) kết hợp Graph RAG (NetworkX) và LLM (Groq/Gemini/Ollama); import PDF (PyMuPDF, OCR fallback), chunk theo section, embedding 1024 chiều; đánh giá P@k, MRR, nDCG@k trên truy vấn tiếng Việt.
- **Tích hợp mô hình AI gợi ý đọc phim ngực:** `densenet121-res224-all` (TorchXRayVision), 18 nhãn bệnh lý trên CR/DX; suy luận nền, ngưỡng 0,5; kết quả chỉ tham khảo.
- **Xây dựng giao diện web:** SPA React/Vite, phân quyền admin/bác sĩ/bệnh nhân; luồng Upload DICOM → Gợi ý AI → Viết báo cáo → Xuất PDF → Import PDF → Chat; triển khai Docker Compose.

### **1.2.2. Sản phẩm bàn giao**

Source code (backend, frontend, chatbot service); Docker Compose; schema CSDL; báo cáo đồ án; slide; biểu đồ UML/ERD.

## **1.3. Phạm vi và đối tượng nghiên cứu**

### **1.3.1. Phạm vi**

- **Về phạm vi chức năng và nghiệp vụ:** Đề tài tập trung xây dựng hệ thống PACS mini tích hợp chatbot RAG và mô hình AI, phục vụ **ba nhóm người dùng:** quản trị viên (upload DICOM, quản trị), bác sĩ chẩn đoán hình ảnh và bệnh nhân. Phạm vi bao gồm quản lý DICOM và worklist, viết/xuất báo cáo, tìm kiếm lai, chatbot RAG (hỏi đáp tiếng Việt, import PDF), phân tích AI trên X-quang ngực (CR/DX) và quản trị hệ thống. Quy trình demo: Upload DICOM → Gợi ý AI → Viết báo cáo → Xuất PDF → Import PDF → Chat.

- **Về công nghệ và phương pháp:**
  - Ba trụ cột: **PACS**, **RAG**, **mô hình học sâu** (gợi ý bệnh lý ngực).
  - **PACS:** Orthanc, pydicom, Cornerstone.js, ReportLab.
  - **RAG:** e5-large, pgvector, hybrid (dense + BM25 + RRF), Graph RAG (NetworkX), LLM fallback; import PDF + vector hóa chunk.
  - **AI:** TorchXRayVision DenseNet121, transfer learning inference-only, 18 nhãn, ngưỡng 0,5.
  - **Triển khai:** FastAPI, React/Vite, Docker Compose; chỉ số RAG theo mục tiêu §1.2.

### **1.3.2. Đối tượng nghiên cứu**

- **Tập dữ liệu:** DICOM, metadata, báo cáo tiếng Việt, PDF, embedding và chunk trong CSDL.
- **Pipeline RAG:** Dense/sparse retrieval, RRF, Graph RAG, LLM grounding/validation.
- **CNN và mô hình AI:** DenseNet121, `densenet121-res224-all`, phân loại đa nhãn 18 pathology.
- **Kỹ thuật xử lý và tích hợp:** Tiền xử lý ảnh 224×224; chuẩn hóa văn bản tiếng Việt; chunk PDF; kiến trúc 3 tầng; P@k, MRR, nDCG@k.

### **1.3.3. Giới hạn đề tài**

- AI chỉ **CR/DX ngực**; chưa CT, MRI, siêu âm.
- Chatbot/tìm kiếm trên **dữ liệu nội bộ**; chưa HIS/RIS/HL7/FHIR.
- Graph RAG phù hợp quy mô **demo/nghiên cứu**.
- Chatbot phụ thuộc dịch vụ LLM bên thứ ba (khi dùng API đám mây).
- Kết quả AI và chatbot **chỉ tham khảo**; bác sĩ quyết định lâm sàng.

## **1.4. Phương pháp nghiên cứu**

- **Thu thập và phân tích yêu cầu:** Khảo sát quy trình chẩn đoán hình ảnh; tài liệu PACS/DICOM/RAG; tham khảo chuyên gia; nghiên cứu Orthanc, dcm4che.
- **Thiết kế hệ thống:** OOAD; UML (Use Case, Activity, Sequence, Class), ERD; kiến trúc 3 tầng, PostgreSQL + pgvector, API RESTful.
- **Xây dựng hệ thống:** Module PACS, báo cáo, RAG (hybrid + Graph + chat + import PDF), AI (TorchXRayVision).
- **Kiểm thử và triển khai:** Tích hợp frontend–backend; luồng Upload → AI → Báo cáo → PDF → Import → Chat; phân quyền 3 vai trò; Docker Compose.
- **Đánh giá:** Benchmark RAG (P@k, MRR, nDCG@k); response time — chi tiết **Chương 4**.
