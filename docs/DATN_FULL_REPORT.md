# BÁO CÁO ĐỒ ÁN TỐT NGHIỆP

## ĐỀ TÀI: HỆ THỐNG PACS TÍCH HỢP RAG CHO CHATBOT Y KHOA VÀ PHÂN TÍCH AI

---

**Sinh viên thực hiện:** [Họ tên sinh viên]

**Mã số sinh viên:** [MSSV]

**Giảng viên hướng dẫn:** [Họ tên GVHD]

**Bộ môn:** [Tên bộ môn]

**Khoa:** [Tên khoa]

**Trường:** [Tên trường]

**Năm học:** 2025-2026

---

# LỜI CẢM ƠN

Em xin chân thành cảm ơn [Tên giảng viên hướng dẫn] — giảng viên hướng dẫn, đã tận tình chỉ bảo, hướng dẫn và hỗ trợ em trong suốt quá trình thực hiện đồ án này.

Em xin cảm ơn các thầy cô trong khoa [Tên khoa] đã truyền đạt kiến thức quý báu trong suốt quá trình học tập.

Em xin cảm ơn gia đình và bạn bè đã luôn động viên, hỗ trợ em trong học tập.

Cuối cùng, em xin cảm ơn tất cả những người đã đóng góp ý kiến, góp phần hoàn thiện đồ án này.

---

# MỤC LỤC

LỜI CẢM ƠN ................................................ vii
MỤC LỤC .................................................. ix
DANH MỤC CÁC HÌNH ẢNH .................................. xi
DANH MỤC BẢNG BIỂU ...................................... xiv

CHƯƠNG 1 GIỚI THIỆU ..................................... 1
  1.1 Đặt vấn đề ......................................... 1
  1.2 Mục tiêu đề tài .................................... 4
  1.3 Phạm vi nghiên cứu ................................. 6
  1.4 Phương pháp nghiên cứu ............................. 9
  1.5 Bố cục đồ án ....................................... 11

CHƯƠNG 2 CƠ SỞ LÝ THUYẾT VÀ CÔNG NGHỆ ÁP DỤNG ....... 12
  2.1 Cơ sở lý thuyết ................................... 12
  2.2 Công nghệ áp dụng ................................ 22

CHƯƠNG 3 PHÂN TÍCH THIẾT KẾ HỆ THỐNG .................. 26
  3.1 Khảo sát hiện trạng và giải pháp ................ 26
  3.2 Phân tích hệ thống ................................ 55
  3.3 Biểu đồ Use Case .................................. 60
  3.4 Biểu đồ hoạt động ................................. 68
  3.5 Biểu đồ lớp phân tích ............................. 78
  3.6 Biểu đồ tuần tự ................................... 84
  3.7 Biểu đồ lớp thiết kế ECB (Hình 3.29–3.40) ....... 92
  3.8 Thiết kế cơ sở dữ liệu (ERD — Hình 3.43) ........ 108
  3.9 Kiến trúc package (Hình 3.41–3.42) .............. 115

CHƯƠNG 4 XÂY DỰNG CHƯƠNG TRÌNH ........................ 105
  4.1 Công nghệ sử dụng ................................ 105
  4.2 Xây dựng các thuật toán cốt lõi .................. 108
    4.2.1 Thuật toán tìm kiếm lai (Hybrid Search) ...... 108
    4.2.2 Pipeline RAG (Retrieval-Augmented Generation)  112
    4.2.3 Thuật toán phân tích ảnh y tế bằng AI ........ 116
  4.3 Kết quả thực nghiệm .............................. 119

CHƯƠNG 5 KẾT LUẬN ...................................... 162
  5.1 Tổng kết đồ án ................................... 162
  5.2 Đánh giá ưu nhược điểm hệ thống .................. 165
  5.3 Định hướng phát triển tương lai .................. 168
  5.4 Bài học kinh nghiệm .............................. 170

TÀI LIỆU THAM KHẢO ..................................... 172
PHỤ LỤC ................................................ 175

---

# DANH MỤC CÁC HÌNH ẢNH

Hình 2.1 — Kiến trúc tổng quan hệ thống PACS-RAG
Hình 2.2 — Pipeline xử lý AI phân tích ảnh X-quang
Hình 3.1 — Biểu đồ Use Case tổng quan (13 UC + Đăng nhập)
Hình 3.2 — Biểu đồ hoạt động: Upload DICOM (UC01)
Hình 3.3 — Biểu đồ hoạt động: Xem Worklist (UC06)
Hình 3.4 — Biểu đồ hoạt động: Xem Viewer (UC07)
Hình 3.5 — Biểu đồ hoạt động: Xem báo cáo (UC08)
Hình 3.6 — Biểu đồ hoạt động: Tạo/Sửa Báo cáo (UC09)
Hình 3.7 — Biểu đồ hoạt động: Xuất PDF (UC10)
Hình 3.8 — Biểu đồ hoạt động: Chat RAG (UC11)
Hình 3.9 — Biểu đồ hoạt động: Phân tích AI (UC12)
Hình 3.10 — Biểu đồ hoạt động: Search (UC13)
Hình 3.11 — Biểu đồ hoạt động: Quản trị hệ thống (UC05)
Hình 3.12 — Biểu đồ hoạt động: Dashboard thống kê (UC04)
Hình 3.13 — Biểu đồ hoạt động: Import PDF (UC03)
Hình 3.14 — Biểu đồ hoạt động: Xóa Study (UC02)
Hình 3.15 — Biểu đồ lớp phân tích
Hình 3.16 — Biểu đồ tuần tự: Upload DICOM (UC01)
Hình 3.17 — Biểu đồ tuần tự: Xem Worklist (UC06)
Hình 3.18 — Biểu đồ tuần tự: Xem Viewer (UC07)
Hình 3.19 — Biểu đồ tuần tự: Xem báo cáo (UC08)
Hình 3.20 — Biểu đồ tuần tự: Tạo/Sửa Báo cáo (UC09)
Hình 3.21 — Biểu đồ tuần tự: Xuất PDF (UC10)
Hình 3.22 — Biểu đồ tuần tự: Chat RAG (UC11)
Hình 3.23 — Biểu đồ tuần tự: Phân tích AI (UC12)
Hình 3.24 — Biểu đồ tuần tự: Search (UC13)
Hình 3.25 — Biểu đồ tuần tự: Quản trị hệ thống (UC05)
Hình 3.26 — Biểu đồ tuần tự: Dashboard thống kê (UC04)
Hình 3.27 — Biểu đồ tuần tự: Import PDF (UC03)
Hình 3.28 — Biểu đồ tuần tự: Xóa Study (UC02)
Hình 3.29 — Biểu đồ lớp thiết kế ECB: Upload DICOM (UC01)
Hình 3.30 — Biểu đồ lớp thiết kế ECB: Xóa Study (UC02)
Hình 3.31 — Biểu đồ lớp thiết kế ECB: Import PDF (UC03)
Hình 3.32 — Biểu đồ lớp thiết kế ECB: Quản trị hệ thống (UC05)
Hình 3.33 — Biểu đồ lớp thiết kế ECB: Xem Worklist (UC06)
Hình 3.34 — Biểu đồ lớp thiết kế ECB: Xem Viewer (UC07)
Hình 3.35 — Biểu đồ lớp thiết kế ECB: Xem báo cáo (UC08)
Hình 3.36 — Biểu đồ lớp thiết kế ECB: Tạo/Sửa báo cáo (UC09)
Hình 3.37 — Biểu đồ lớp thiết kế ECB: Xuất PDF (UC10)
Hình 3.38 — Biểu đồ lớp thiết kế ECB: Chat RAG (UC11)
Hình 3.39 — Biểu đồ lớp thiết kế ECB: Phân tích AI (UC12)
Hình 3.40 — Biểu đồ lớp thiết kế ECB: Tìm kiếm (UC13)
Hình 3.41 — Cấu trúc package Backend
Hình 3.42 — Cấu trúc Chatbot Service (tùy chọn)
Hình 3.43 — Biểu đồ thực thể quan hệ (ERD)
Hình 3.44 — Pipeline RAG thiết kế (Chatbot Service)
Hình 4.1 — Sơ đồ hoạt động "Thuật toán tìm kiếm lai (Hybrid Search)"
Hình 4.2 — Sơ đồ hoạt động "Pipeline RAG (Retrieval-Augmented Generation)"
Hình 4.3 — Sơ đồ hoạt động "Thuật toán phân tích ảnh y tế bằng AI"

*(Số trang được cập nhật tự động khi xuất sang Word.)*

---

# DANH MỤC BẢNG BIỂU

Bảng 2.1 — Các thành phần của PACS
Bảng 2.2 — Các tag DICOM quan trọng trong dự án
Bảng 2.3 — So sánh các phương pháp tìm kiếm
Bảng 2.4 — So sánh các LLM
Bảng 2.5 — 18 loại bệnh lý TorchXRayVision
Bảng 2.6 — Công nghệ sử dụng trong dự án
Bảng 3.1 — Danh sách actor và ánh xạ Use Case
Bảng 3.2 — Đặc tả Use Case Upload DICOM (UC01)
Bảng 3.3 — Đặc tả Use Case Chat RAG (UC11)
Bảng 3.4 — Danh sách bảng dữ liệu
Bảng 3.5 — Indexes
Bảng 4.1 — API Endpoints
Bảng 4.2 — Intent types
Bảng 4.3 — Kết quả benchmark
Bảng 4.4 — Thống kê dữ liệu

*(Số trang được cập nhật tự động khi xuất sang Word.)*

---

# CHƯƠNG 1 GIỚI THIỆU

## 1.1 Đặt vấn đề

Y học hiện đại đang trong giai đoạn chuyển đổi số mạnh mẽ, trong đó công nghệ thông tin đóng vai trò then chốt trong việc nâng cao chất lượng chẩn đoán, điều trị và quản lý bệnh nhân. Một trong những lĩnh vực chịu ảnh hưởng sâu sắc nhất của quá trình số hóa này là chẩn đoán hình ảnh — ngành y chuyên về việc sử dụng các kỹ thuật chụp chiếu như X-ray, CT, MRI để phát hiện và theo dõi bệnh lý. Theo báo cáo của Tổ chức Y tế Thế giới (WHO), nhu cầu chụp chiếu chẩn đoán tăng trung bình 8-10% mỗi năm trên toàn cầu, đặt ra thách thức lớn về khả năng quản lý, lưu trữ và khai thác hiệu quả khối lượng hình ảnh y khoa khổng lồ được tạo ra hàng ngày.

Trong bối cảnh đó, hệ thống PACS (Picture Archiving and Communication System) — hệ thống lưu trữ và truyền tải hình ảnh y khoa số — đã trở thành nền tảng không thể thiếu tại hầu hết các cơ sở y tế hiện đại. Thay vì lưu trữ và truyền tải hình ảnh trên phim nhựa như trước đây, PACS cho phép lưu trữ toàn bộ hình ảnh y khoa dưới dạng số, hỗ trợ truyền tải qua mạng và hiển thị trên các thiết bị số. Điều này không chỉ giúp tiết kiệm chi phí vật tư và không gian lưu trữ, mà còn tạo điều kiện cho việc chẩn đoán từ xa, hội chẩn đa chuyên khoa và lưu trữ lâu dài hồ sơ bệnh nhân một cách an toàn và hiệu quả. Tại Việt Nam, quá trình triển khai PACS đang diễn ra mạnh mẽ, đặc biệt tại các bệnh viện tuyến tỉnh và trung ương, với tỷ lệ áp dụng tăng đáng kể trong giai đoạn 2020-2025.

Tuy nhiên, các hệ thống PACS truyền thống hiện nay chủ yếu tập trung vào chức năng lưu trữ và hiển thị hình ảnh, chưa khai thác hết tiềm năng của khối dữ liệu y khoa phong phú này. Về khả năng tìm kiếm, người dùng — thường là bác sĩ chẩn đoán hình ảnh — chỉ có thể tìm kiếm theo các trường dữ liệu cố định như mã bệnh nhân (PatientID), ngày chụp (StudyDate), hoặc loại chụp (Modality). Hệ thống không hỗ trợ tìm kiếm bằng ngôn ngữ tự nhiên, chẳng hạn như "Tìm tất cả bệnh nhân có hình ảnh xẹp phổi" hay "Cho tôi xem các ca CT ngực có nốt mờ trong tháng qua". Điều này gây khó khăn trong việc tra cứu nhanh các ca bệnh tương tự phục vụ mục đích học tập, nghiên cứu hoặc hội chẩn.

Về hỗ trợ chẩn đoán, bác sĩ đọc phim phải dựa hoàn toàn vào kinh nghiệm và kiến thức chuyên môn của cá nhân. Đặc biệt đối với các ca phức tạp hoặc khi bác sĩ trẻ chưa có nhiều kinh nghiệm, việc thiếu một hệ thống hỗ trợ ra quyết định lâm sàng (Clinical Decision Support System) có thể dẫn đến nguy cơ bỏ sót hoặc chẩn đoán sai. Các nghiên cứu gần đây cho thấy trí tuệ nhân tạo (AI), đặc biệt là các mô hình deep learning như DenseNet, đã chứng minh khả năng phát hiện bệnh lý từ hình ảnh X-ray ngực với độ chính xác cao. Việc tích hợp AI vào hệ thống PACS sẽ giúp giảm tải áp lực cho bác sĩ, tăng tỷ lệ phát hiện sớm và nâng cao chất lượng chẩn đoán.

Về khả năng tương tác, các hệ thống PACS hiện tại không cung cấp cơ chế cho phép người dùng truy vấn thông tin một cách tự nhiên. Bác sĩ, kỹ thuật viên và đặc biệt là bệnh nhân không có kênh tương tác để tra cứu thông tin như "Kết quả chụp X-ray của bệnh nhân Nguyễn Văn A ngày hôm nay như thế nào?" hay "Tổng hợp các ca viêm phổi trong tháng này". Một chatbot thông minh dựa trên kỹ thuật RAG (Retrieval-Augmented Generation) — kết hợp khả năng tìm kiếm thông tin với khả năng sinh ngôn ngữ tự nhiên của mô hình ngôn ngữ lớn (LLM) — sẽ là giải pháp hiệu quả để giải quyết vấn đề này.

Về quy trình làm việc, các hệ thống PACS truyền thống thường thiếu sự tích hợp end-to-end. Quy trình từ lúc chụp ảnh DICOM, phân tích hình ảnh, tạo báo cáo chẩn đoán đến xuất báo cáo PDF thường được thực hiện rời rạc trên nhiều phần mềm khác nhau, gây mất thời gian và dễ xảy ra sai sót. Một hệ thống tích hợp hoàn chỉnh sẽ cho phép upload DICOM, tự động phân tích bằng AI, bác sĩ viết báo cáo với gợi ý từ AI, và xuất báo cáo PDF — tất cả trong cùng một giao diện thống nhất.

Với những thực trạng và thách thức nêu trên, việc xây dựng một hệ thống PACS hiện đại tích hợp RAG cho chatbot y khoa và phân tích AI là hoàn toàn cần thiết. Hệ thống này không chỉ giải quyết các hạn chế của PACS truyền thống về tìm kiếm, hỗ trợ chẩn đoán và tương tác, mà còn tối ưu hóa quy trình làm việc, nâng cao chất lượng dịch vụ y tế và đáp ứng xu hướng chuyển đổi số trong lĩnh vực chăm sóc sức khỏe.

## 1.2 Mục tiêu đề tài

### 1.2.1 Mục tiêu tổng quát

Đồ án tốt nghiệp này tập trung vào việc thiết kế và triển khai một hệ thống PACS hiện đại cho cơ sở y tế, tích hợp chatbot RAG thông minh và mô hình phân tích hình ảnh AI. Bằng cách phân tích yêu cầu, thiết kế kiến trúc hệ thống và triển khai các tính năng, đồ án này không chỉ nhằm mục đích học tập mà còn góp phần tạo ra một sản phẩm thực tiễn, đáp ứng nhu cầu ngày càng cao trong lĩnh vực số hóa chẩn đoán hình ảnh y khoa tại Việt Nam.

Phạm vi nghiên cứu của đồ án tập trung vào việc thiết kế và triển khai một hệ thống hoàn chỉnh với các chức năng chính như:

**Quản lý hình ảnh DICOM:** Cho phép quản trị viên upload file DICOM (.dcm) từ các thiết bị chụp X-ray, CT, MRI vào hệ thống. Hệ thống tự động parse metadata từ file DICOM (PatientID, StudyUID, Modality, StudyDate, BodyPart) bằng thư viện pydicom và lưu trữ trên Orthanc server thông qua REST API. Hình ảnh được hiển thị trên viewer chuyên dụng sử dụng Cornerstone.js hỗ trợ điều chỉnh Window/Level, zoom, pan, giúp bác sĩ đọc phim một cách thuận tiện.

**Quản lý worklist (danh sách ca chụp):** Cung cấp giao diện quản lý danh sách các ca chụp với khả năng lọc theo ngày chụp, loại chụp (Modality: CR, CT, MR, US, DX, MG), trạng thái (PENDING, REPORTED, VERIFIED), tìm kiếm theo tên hoặc mã bệnh nhân, và phân trang. Dashboard thống kê tổng quan hiển thị tổng số ca chụp, số ca chờ đọc, số ca đã đọc và số ca đã duyệt, giúp nhân viên theo dõi hiệu suất làm việc.

**Phân tích hình ảnh bằng AI:** Tích hợp mô hình TorchXRayVision với kiến trúc DenseNet121 (pretrained `densenet121-res224-all`) để tự động phân tích hình ảnh X-ray ngực khi upload DICOM. Mô hình có khả năng phát hiện 18 loại bệnh lý khác nhau (Atelectasis, Cardiomegaly, Consolidation, Edema, Effusion, Emphysema, Fibrosis, Hernia, Infiltration, Mass, Nodule, Pleural_Thickening, Pneumonia, Pneumothorax, Lung Opacity, Lung Lesion, Enlarged Cardiomediastinum, Fracture) với mức độ tin cậy hiển thị dưới dạng phần trăm. Kết quả phân tích AI được lưu vào bảng `ai_analysis` và tích hợp trực tiếp vào trang báo cáo.

**Quản lý báo cáo chẩn đoán:** Cho phép bác sĩ tạo mới, chỉnh sửa báo cáo chẩn đoán cho từng ca chụp với các trường: kết quả (Findings), kết luận (Conclusion), đề nghị (Recommendation). Báo cáo được xuất ra định dạng PDF với font tiếng Việt (DejaVuSans) sử dụng ReportLab.

**Chatbot RAG cho y khoa:** Cung cấp chatbot thông minh (chạy trên port 8001) cho phép người dùng truy vấn thông tin y khoa bằng ngôn ngữ tự nhiên. Chatbot sử dụng kỹ thuật RAG kết hợp: Vector Search (pgvector cosine similarity), BM25 (ILIKE keyword matching với query expansion), và Reciprocal Rank Fusion (RRF, k=60, vector weight=0.6, BM25 weight=0.4). Hệ thống hỗ trợ 8 loại ý định: statistics, unread, compare, timeline, similar, recent, explain, search. Multi-LLM fallback chain: Groq (`qwen/qwen3-32b`) → Gemini (`gemini-2.5-flash`) → Ollama (`qwen2.5:3b`).

**Graph RAG với NetworkX:** Xây dựng knowledge graph từ dữ liệu PostgreSQL với các node types: patient, study, report, disease, modality và các edge types: HAS_STUDY, HAS_REPORT, HAS_DISEASE, MENTIONS_DISEASE, USES_MODALITY. Graph được serialize bằng pickle với SHA256 integrity check và cache invalidation dựa trên DB timestamp.

**Quản lý người dùng và phân quyền:** Hệ thống mô hình hóa **3 vai trò nghiệp vụ**: Admin (quản trị/vận hành), Doctor (bác sĩ), Patient (bệnh nhân). Xác thực bằng JWT (JSON Web Token) với refresh token rotation. Phân quyền chi tiết theo vai trò (RBAC) thông qua `RoleGuard` component ở frontend. Cụ thể: Admin quản lý upload DICOM, dashboard, quản trị hệ thống; Doctor truy cập Worklist, Viewer, báo cáo, Chat, Search; Patient chỉ truy cập MyStudies, Viewer và xem báo cáo cá nhân. Bệnh nhân được auto-create khi upload DICOM mới (username = patient_id, password = patient_id + "@"). Backend API chủ yếu kiểm tra xác thực (JWT); phân quyền chi tiết được thực hiện ở frontend.

**Import báo cáo PDF:** Cho phép upload PDF báo cáo từ bên ngoài, trích xuất text bằng PyMuPDF với OCR fallback (Tesseract, EasyOCR, PaddleOCR), semantic chunking theo sections (patient info, findings, conclusion, recommendation), embedding và lưu trữ vào bảng `chatbot_embeddings`.

### 1.2.2 Sản phẩm bàn giao

1. Source code hoàn chỉnh: backend (`backend-v2/`, FastAPI port 8000), frontend (`frontend-react/`, React+Vite port 3000), chatbot service (`chatbot-service/main_simple.py`, FastAPI port 8001)
2. Docker Compose: **4 dịch vụ lõi** (PostgreSQL pgvector, Orthanc, Backend, Frontend); pgAdmin và Chatbot Service (8001) bổ sung
3. Database schema (`init_db.sql`) với 14 bảng và auto-migration scripts
4. API documentation tự động (Swagger/OpenAPI tại `/docs`)
5. Báo cáo đồ án tốt nghiệp
6. Slide thuyết trình
7. Biểu đồ UML và ERD

## 1.3 Phạm vi nghiên cứu

Phạm vi nghiên cứu không chỉ giới hạn trong việc phát triển hệ thống PACS mà còn mở rộng đến việc phân tích yêu cầu, thiết kế kiến trúc hệ thống và thực hiện các bài kiểm tra để đảm bảo rằng hệ thống hoạt động hiệu quả và đáp ứng nhu cầu của người dùng. Đồ án sẽ được thực hiện thông qua các giai đoạn chính:

**Phân tích nhu cầu:** Xác định và phân tích các yêu cầu của người dùng (quản trị viên, bác sĩ, bệnh nhân) và yêu cầu nghiệp vụ (quản lý DICOM, báo cáo, chatbot, AI) thông qua khảo sát quy trình làm việc tại cơ sở y tế, nghiên cứu các hệ thống PACS hiện có (Orthanc, dcm4che, ClearCanvas), và tham khảo ý kiến chuyên gia chẩn đoán hình ảnh. Từ đó xác định rõ 7 nhóm chức năng chính: quản lý DICOM, quản lý báo cáo, chatbot RAG, phân tích AI, tìm kiếm hybrid, quản trị hệ thống, và phân quyền người dùng.

**Thiết kế hệ thống:** Xây dựng kiến trúc hệ thống tổng thể với 3 lớp (Frontend React, Backend FastAPI, Chatbot Service), lựa chọn công nghệ và công cụ phù hợp để triển khai dự án. Thiết kế cơ sở dữ liệu quan hệ với 14 bảng trên PostgreSQL + pgvector, thiết kế API RESTful với 40+ endpoints, thiết kế giao diện người dùng với 12 trang, **13 use case nghiệp vụ** (3 actor: Admin, Bác sĩ, Bệnh nhân) cùng UC00 Đăng nhập. Sử dụng các biểu đồ UML (Use Case, Activity, Sequence, Class) và biểu đồ ERD để mô tả chi tiết hệ thống.

**Xây dựng hệ thống:** Xây dựng giao diện người dùng bằng React 19 + Vite 8 với 12 trang (Worklist, Viewer, Report, Chat, Search, Admin, v.v.) và các phần xử lý backend bằng Python/FastAPI bao gồm: upload DICOM với parse metadata tự động, phân tích hình ảnh X-ray bằng TorchXRayVision DenseNet121, chatbot RAG với hybrid search (Vector + BM25 + RRF) và Graph RAG (NetworkX), multi-LLM fallback (Groq → Gemini → Ollama), xuất báo cáo PDF bằng ReportLab, và quản lý người dùng với JWT authentication.

**Kiểm thử và triển khai:** Tiến hành kiểm tra chức năng của hệ thống nhằm đảm bảo đáp ứng đầy đủ yêu cầu đề ra, bao gồm: kiểm tra từng API endpoint, kiểm tra tích hợp frontend-backend, kiểm tra luồng upload DICOM → AI analysis → report, kiểm tra chatbot với các loại intent khác nhau, kiểm tra phân quyền 3 vai trò, và triển khai bằng Docker Compose (**4 dịch vụ lõi** + pgAdmin/Chatbot tùy chọn).

**Đánh giá và cải tiến:** Tiến hành đánh giá hiệu suất hệ thống (response time, throughput, AI accuracy), thu thập phản hồi từ người dùng thực (bác sĩ, kỹ thuật viên) và cải thiện hệ thống dựa trên những thông tin nhận được. Đánh giá chất lượng RAG bằng các metrics (nDCG@10, MRR) và benchmark embedding model trên bộ dữ liệu y khoa tiếng Việt.

### 1.3.1 Phạm vi chức năng

**Nhóm chức năng quản lý DICOM:**

- Upload file .dcm, parse metadata bằng `DicomParser.parse()` (`core/dicom_parser.py`)
- Lưu trữ trên Orthanc server qua `OrthancClient` (`core/orthanc_client.py`)
- Hiển thị hình ảnh với Cornerstone.js viewer, streaming qua WADO endpoint (`GET /api/dicom/wado`)
- Quản lý worklist với filter, pagination, search (`api/worklist.py`)
- Xóa study kèm cascade delete: embeddings → ai_analysis → diagnostic_reports → studies
- Auto-create patient account khi upload DICOM mới

**Nhóm chức năng báo cáo:**

- CRUD báo cáo: `POST /api/report`, `PUT /api/report/{id}`, `GET /api/report/{study_id}`
- Xuất PDF: `GET /api/report/{study_id}/pdf` với ReportLab + DejaVuSans font
- Tích hợp AI analysis hiển thị trên trang Report

**Nhóm chức năng Chat RAG (chatbot-service/main_simple.py):**

- Chat SSE streaming: `POST /api/chat/sessions/{sid}/messages`
- 8 intent: statistics, unread, compare, timeline, similar, recent, explain, search
- Hybrid search: Vector (pgvector, threshold 0.20) + BM25 (ILIKE + query expansion) + RRF (k=60)
- Graph RAG: NetworkX MultiDiGraph với 5 node types, 5 edge types
- Multi-LLM: Groq → Gemini → Ollama
- Answer validation: kiểm tra hallucination, disease consistency, date validity
- PDF upload + OCR: PyMuPDF extraction, section-based chunking

**Nhóm chức năng phân tích AI (core/ai_analysis.py):**

- Model: TorchXRayVision DenseNet121 (`densenet121-res224-all`)
- 18 pathologies, threshold > 0.5
- Auto-trigger khi upload DICOM (background thread)
- API: `POST /api/ai/analyze`, `POST /api/ai/analyze-batch`, `GET /api/ai/results/{study_id}`

**Nhóm chức năng quản trị (api/admin.py):**

- Dashboard: `GET /api/stats/summary`, `GET /api/stats/by-date`, `GET /api/stats/by-modality`
- DB overview: `GET /api/admin/db-overview`, `GET /api/admin/table/{table_name}`
- Vector explorer: `GET /api/admin/vector/{table_name}/{row_id}`
- User management: `GET /api/admin/users`
- OCR test: `POST /api/admin/test-ocr`
- Pipeline logs: `GET /api/admin/pipeline-logs`

### 1.3.2 Phạm vi kỹ thuật


| Hạng mục      | Công nghệ                                                                                                      | Phiên bản              |
| ------------- | -------------------------------------------------------------------------------------------------------------- | ---------------------- |
| Backend       | Python, FastAPI                                                                                                | 3.10+, 0.111.0         |
| Frontend      | React, Vite                                                                                                    | 19, 8                  |
| Database      | PostgreSQL + pgvector                                                                                          | pg16                   |
| Embedding     | intfloat/multilingual-e5-large (bản gốc)                                                                       | 1024 chiều             |
| AI/ML         | TorchXRayVision DenseNet121                                                                                    | densenet121-res224-all |
| DICOM Server  | Orthanc                                                                                                        | Latest                 |
| LLM (Chatbot) | Groq qwen/qwen3-32b, Gemini gemini-2.5-flash, Ollama qwen2.5:3b                                                | —                      |
| LLM (Backend) | Groq qwen/qwen3-32b → Gemini gemini-2.5-flash → Ollama qwen2.5-coder:7b (rag_generator); NL2SQL/PDF chỉ Ollama | —                      |
| Reranker      | cross-encoder/ms-marco-MiniLM-L-6-v2                                                                           | —                      |
| Graph         | NetworkX MultiDiGraph                                                                                          | 3.x                    |
| PDF Gen       | ReportLab + DejaVuSans                                                                                         | 4.2.0                  |
| OCR           | PyMuPDF + Tesseract + EasyOCR + PaddleOCR                                                                      | —                      |
| Container     | Docker, Docker Compose                                                                                         | 4 dịch vụ lõi (+ pgAdmin, Chatbot) |


### 1.3.3 Giới hạn đề tài

- Chỉ hỗ trợ phân tích AI cho hình ảnh X-ray ngực (18 pathologies)
- NL2SQL engine đã deprecated (`NL2SQL_ENABLED=false`)
- NetworkX giới hạn khi dữ liệu lớn (>10K nodes)
- Chưa tích hợp HIS/RIS
- Hiệu năng phụ thuộc tốc độ API bên thứ ba (Groq, Gemini)

## 1.4 Phương pháp nghiên cứu

### 1.4.1 Phương pháp thu thập yêu cầu

- **Phân tích tài liệu:** Nghiên cứu các hệ thống PACS hiện có (Orthanc, dcm4che, ClearCanvas)
- **Khảo sát thực tế:** Tìm hiểu quy trình làm việc tại cơ sở y tế
- **Tham khảo chuyên gia:** Trao đổi với bác sĩ chẩn đoán hình ảnh
- **Nghiên cứu công nghệ:** Đánh giá RAG, AI, Vector Database, LLM

### 1.4.2 Phương pháp thiết kế

- **UML:** Biểu đồ Use Case, Activity, Sequence, Class
- **ERD:** Thiết kế cơ sở dữ liệu quan hệ
- **Biểu đồ kiến trúc:** Mô tả tổng quan hệ thống

### 1.4.3 Phương pháp phát triển

- **Agile/Scrum:** Phát triển theo sprint
- **Code Review:** Review code trước khi merge
- **Refactoring:** Tái cấu trúc code định kỳ

### 1.4.4 Phương pháp đánh giá

- **Functional Testing:** Kiểm tra từng tính năng
- **Integration Testing:** Kiểm tra tích hợp frontend-backend-database
- **Performance Testing:** Đánh giá response time, throughput

## 1.5 Bố cục đồ án

**Chương 1 — Giới thiệu:** Bối cảnh, mục tiêu, phạm vi, phương pháp nghiên cứu.

**Chương 2 — Cơ sở lý thuyết:** PACS, RAG, pgvector, Hybrid Search, LLM, TorchXRayVision, Graph RAG, NetworkX.

**Chương 3 — Phân tích thiết kế:** Yêu cầu chức năng/phi chức năng, UML (Use Case, Activity, Sequence, Class), ERD.

**Chương 4 — Xây dựng chương trình:** Triển khai backend (FastAPI), frontend (React), chatbot (main_simple.py), AI analysis, kết quả thực nghiệm.

**Chương 5 — Kết luận:** Tổng kết, ưu nhược điểm, định hướng phát triển.

# CHƯƠNG 2 CƠ SỞ LÝ THUYẾT VÀ CÔNG NGHỆ ÁP DỤNG


## 2.1 Cơ sở lý thuyết

### 2.1.1 PACS và chẩn đoán hình ảnh số

PACS (Picture Archiving and Communication System) là hệ thống lưu trữ, truyền tải và hiển thị hình ảnh y khoa dưới dạng số, thay thế phương pháp lưu trữ trên phim nhựa truyền thống [11]. PACS đóng vai trò trung tâm trong quy trình chẩn đoán hình ảnh hiện đại, cho phép lưu trữ ca chụp, truy cập tức thời qua mạng nội bộ và hỗ trợ hội chẩn từ xa.

Một kiến trúc PACS điển hình gồm bốn nhóm thành phần: (1) **thiết bị chụp** (modalities: CR, CT, MR, US, DX, MG…); (2) **máy chủ lưu trữ DICOM**; (3) **workstation/viewer** phục vụ đọc và phân tích hình ảnh; (4) **hệ thống báo cáo** gắn kết quả chẩn đoán với từng ca chụp. PACS thường liên kết với HIS (Hospital Information System) và RIS (Radiology Information System) để đồng bộ thông tin bệnh nhân và chỉ định chụp.

**Ưu điểm:** giảm chi phí vật tư, tăng khả năng chia sẻ dữ liệu, hỗ trợ lưu trữ dài hạn.

**Hạn chế của mô hình PACS cổ điển:** tra cứu chủ yếu theo metadata cố định; khó khai thác ngữ nghĩa trong báo cáo; thiếu tích hợp sâu với các kỹ thuật trí tuệ nhân tạo và hỏi đáp tự nhiên — động lực để nghiên cứu mở rộng kiến trúc PACS thông minh (Chương 3).

### 2.1.2 Tiêu chuẩn DICOM

DICOM (Digital Imaging and Communications in Medicine) là tiêu chuẩn quốc tế do ACR và NEMA xây dựng từ năm 1983, quy định định dạng, truyền tải và trao đổi dữ liệu hình ảnh y khoa số [11]. DICOM đảm bảo tính liên thông (interoperability) giữa thiết bị chụp, máy chủ lưu trữ, viewer và các hệ thống thông tin lâm sàng (HIS, RIS, PACS).

Cấu trúc file DICOM gồm hai phần: **metadata** (PatientID, StudyDate, Modality, StudyInstanceUID…) mô tả ngữ cảnh lâm sàng và kỹ thuật; **pixel data** chứa dữ liệu hình ảnh thô. Việc tuân thủ DICOM là điều kiện tiên quyết khi xây dựng bất kỳ giải pháp lưu trữ hay hiển thị hình ảnh y khoa nào.

### 2.1.3 RAG (Retrieval-Augmented Generation)

RAG (Retrieval-Augmented Generation) là kỹ thuật kết hợp **truy hồi thông tin** (Retrieval) với **sinh văn bản** (Generation) của mô hình ngôn ngữ lớn. Lewis và cộng sự (2020) đề xuất RAG nhằm giảm **hiện tượng ảo giác** (hallucination) và khắc phục **giới hạn tri thức** (knowledge cutoff) của LLM [1].

Quy trình RAG gồm bốn bước: (1) xử lý và phân tích truy vấn; (2) truy hồi tài liệu liên quan từ kho dữ liệu; (3) tăng cường ngữ cảnh (augmentation) bằng cách ghép tài liệu truy hồi vào prompt; (4) LLM sinh câu trả lời dựa trên ngữ cảnh được cung cấp.

**Các biến thể tiêu biểu:**

| Biến thể | Đặc điểm | Ưu điểm | Nhược điểm |
|----------|----------|---------|------------|
| Naive RAG | Truy hồi đơn giản → nối prompt → sinh văn bản | Dễ triển khai; ít thành phần | Context dài, dễ nhiễu; độ chính xác hạn chế |
| Advanced RAG | Bổ sung hybrid search, rerank, kiểm tra grounding | Phù hợp miền chuyên môn; độ tin cậy cao hơn | Pipeline phức tạp; nhiều tham số cần hiệu chỉnh |
| Modular RAG | Tách retriever, reranker, generator, validator | Linh hoạt thay thế từng module | Yêu cầu thiết kế tích hợp chặt chẽ |

Trong lĩnh vực y khoa, RAG cho phép hệ thống trả lời dựa trên **corpus nội bộ** (báo cáo, hồ sơ ca chụp) thay vì kiến thức tổng quát của LLM — hướng tiếp cận phù hợp với yêu cầu truy nguồn và giảm rủi ro ảo giác lâm sàng.

### 2.1.4 Vector embedding

Vector embedding là kỹ thuật chuyển đổi các thực thể (từ vựng, câu, văn bản) thành các vector số học trong không gian nhiều chiều. Kỹ thuật này cho phép máy tính nắm bắt ngữ nghĩa văn bản thông qua việc tính toán khoảng cách giữa các vector; độ đo phổ biến nhất là **Cosine Similarity** (độ tương đồng cosin) [6].

Trong lĩnh vực y tế, vector embedding giúp nhận diện sự tương đồng ngữ nghĩa giữa các thuật ngữ — ví dụ *“xẹp phổi”* và *“atelectasis”* — từ đó khắc phục hạn chế của phương pháp tìm kiếm so khớp chuỗi (exact matching). **Tìm kiếm dense** (dense retrieval) dựa trên embedding là thành phần cốt lõi của hệ thống truy hồi ngữ nghĩa hiện đại.

**Ưu điểm:** hiểu ngữ nghĩa; hỗ trợ đa ngôn ngữ; phù hợp truy vấn mô tả dài.

**Nhược điểm:** phụ thuộc chất lượng mô hình embedding; kém hiệu quả với mã định danh ngắn (PatientID, tên riêng).

### 2.1.5 Tìm kiếm lai (Hybrid Search)

Không tồn tại phương pháp truy hồi duy nhất tối ưu cho mọi loại truy vấn. **Hybrid Search** kết hợp nhiều kênh truy hồi để bù trừ điểm mạnh — điểm yếu lẫn nhau:

| Phương pháp | Cơ chế | Ưu điểm | Nhược điểm |
|-------------|--------|---------|------------|
| Keyword matching | So khớp chuỗi (ILIKE, inverted index) | Chính xác với mã, tên riêng | Không nắm bắt ngữ nghĩa |
| Dense retrieval | Cosine similarity trên embedding | Hiểu ngữ nghĩa; đa ngôn ngữ | Yếu với truy vấn ngắn |
| Sparse retrieval (BM25) | Mô hình xác suất Okapi BM25 [2] | Hiệu quả với từ khóa chuyên ngành | Không liên kết đồng nghĩa sâu |
| Hybrid fusion | Trộn xếp hạng (ví dụ RRF) | Cân bằng semantic và lexical | Tăng độ phức tạp triển khai |

**Reciprocal Rank Fusion (RRF)** là phương pháp trộn xếp hạng được Cormack và cộng sự (2009) đề xuất [3], không yêu cầu chuẩn hóa điểm số giữa các hệ truy hồi khác thang. Công thức (2.1):

$$\text{score}(d) = \frac{w_{\text{dense}}}{k + \text{rank}_{\text{dense}}(d)} + \frac{w_{\text{sparse}}}{k + \text{rank}_{\text{sparse}}(d)}$$

Trong đó $d$ là tài liệu được đánh giá; $k$ là hằng số làm mịn (thường chọn $k = 60$); $w_{\text{dense}}$, $w_{\text{sparse}}$ là trọng số tương ứng; $\text{rank}_{\text{dense}}(d)$, $\text{rank}_{\text{sparse}}(d)$ là thứ hạng của $d$ trong danh sách dense và sparse.

**Reranking** (sắp xếp lại) bằng mô hình cross-encoder là bước tinh chỉnh bổ sung: mô hình đọc cặp (truy vấn, đoạn văn) và chấm điểm liên quan chính xác hơn bi-encoder, nhưng với chi phí tính toán cao hơn [6].

### 2.1.6 Mô hình ngôn ngữ lớn (LLM)

Mô hình ngôn ngữ lớn (Large Language Model — LLM) là các mô hình học sâu dựa trên kiến trúc **Transformer**, sử dụng cơ chế self-attention để mô hình hóa phụ thuộc dài hạn trong chuỗi văn bản [16]. LLM được huấn luyện trên quy mô corpus lớn, có khả năng hiểu và sinh ngôn ngữ tự nhiên đa dạng.

Trong pipeline RAG, LLM đóng vai trò **tổng hợp và diễn đạt** thông tin đã truy hồi; câu trả lời phụ thuộc trực tiếp vào chất lượng ngữ cảnh đầu vào. Các kỹ thuật **grounding** và **answer validation** được nghiên cứu nhằm phát hiện câu trả lời lệch khỏi nguồn — đặc biệt quan trọng trong miền y khoa.

### 2.1.7 Mạng thần kinh tích chập (CNN) trong phân tích ảnh y tế

Mạng thần kinh tích chập (Convolutional Neural Network — CNN) là kiến trúc học sâu phù hợp xử lý dữ liệu ảnh: các lớp convolution trích xuất đặc trưng không gian cục bộ, pooling giảm chiều không gian, fully-connected phân loại. CNN đã chứng minh hiệu quả vượt trội so với phương pháp hand-crafted features trong nhiều bài toán phân loại hình ảnh y khoa.

**DenseNet** (Densely Connected Convolutional Networks) do Huang và cộng sự (2017) đề xuất [4]: mỗi lớp nhận đầu vào từ tất cả các lớp trước (dense connectivity), tái sử dụng đặc trưng, giảm số tham số và cải thiện luồng gradient. DenseNet121 — biến thể 121 lớp — thường được dùng cho phân loại ảnh X-quang ngực dạng **multi-label** (một ảnh có thể mang nhiều nhãn bệnh lý đồng thời).

**Transfer learning** (học chuyển giao) từ các dataset quy mô lớn (CheXpert, NIH ChestX-ray, MIMIC-CXR…) cho phép triển khai mô hình pretrained mà không cần huấn luyện lại từ đầu — hướng tiếp cận phổ biến khi dữ liệu gán nhãn y khoa khan hiếm.

### 2.1.8 Đồ thị tri thức và Graph RAG

**Đồ thị tri thức** (Knowledge Graph — KG) biểu diễn thực thể (entity) và quan hệ (relation) dưới dạng đỉnh (node) và cạnh (edge). Trong miền y tế, KG có thể mô hình hóa: bệnh nhân — ca chụp — báo cáo — chẩn đoán — modality.

**Graph RAG** mở rộng RAG truyền thống bằng cách bổ sung truy hồi theo **cấu trúc quan hệ**: trả lời câu hỏi dạng thống kê, timeline, liên kết bệnh nhân–bệnh lý mà vector similarity đơn thuần khó đáp ứng. Graph RAG kết hợp kết quả duyệt đồ thị với đoạn văn truy hồi được để LLM tổng hợp câu trả lời toàn diện hơn.

### 2.1.9 Phương pháp OOAD và ngôn ngữ UML

Đề tài áp dụng phương pháp **Phân tích và Thiết kế Hướng đối tượng** (Object-Oriented Analysis and Design — OOAD), sử dụng **Unified Modeling Language** (UML) để mô hình hóa kiến trúc hệ thống. Các biểu đồ UML được sử dụng gồm: Use Case (chức năng và tác nhân), Activity (luồng nghiệp vụ), Sequence (tương tác thành phần), Class (cấu trúc tĩnh), cùng **ERD** (Entity–Relationship Diagram) cho thiết kế cơ sở dữ liệu. Chi tiết từng biểu đồ trình bày tại Chương 3.

## 2.2 Công nghệ áp dụng

Phần này trình bày các công nghệ được lựa chọn triển khai hệ thống, kèm biện luận lý do phù hợp với bài toán PACS tích hợp RAG (quyết định thiết kế chi tiết tại Chương 3 và Chương 4).

### 2.2.1 Python và FastAPI

**Python** là ngôn ngữ lập trình phổ biến trong AI/ML và xử lý dữ liệu y khoa, với hệ sinh thái phong phú: PyTorch, sentence-transformers, pydicom, NetworkX.

**FastAPI** là framework xây dựng REST API trên nền ASGI, hỗ trợ **xử lý bất đồng bộ** (async/await) hiệu quả cho các tác vụ I/O-bound — gọi API LLM, truy vấn cơ sở dữ liệu, streaming SSE [8].

| Tiêu chí | Ưu điểm | Lý do phù hợp đề tài |
|----------|---------|----------------------|
| Hiệu năng I/O | Async native, uvicorn ASGI | Chatbot streaming, nhiều request đồng thời |
| Tài liệu API | OpenAPI/Swagger tự động | Hỗ trợ kiểm thử và tích hợp frontend |
| Hệ sinh thái | Tích hợp tốt thư viện ML | RAG, embedding, DICOM trên cùng stack |

### 2.2.2 PostgreSQL, pgvector và Orthanc

**PostgreSQL** là hệ quản trị CSDL quan hệ mã nguồn mở, đảm bảo tính **ACID** (Atomicity, Consistency, Isolation, Durability) — yêu cầu then chốt khi lưu báo cáo, metadata bệnh nhân và embedding trong cùng transaction.

**pgvector** là extension cho phép lưu trữ và truy vấn vector ngay trong PostgreSQL, hỗ trợ index IVFFlat cho approximate nearest neighbor search [7]. Kết hợp pgvector giúp **không duy trì hai CSDL phân tán** (relational + vector DB riêng), giảm độ phức tạp đồng bộ và bảo trì.

**Orthanc** là DICOM server mã nguồn mở, cung cấp REST API và WADO phục vụ lưu trữ pixel data, tách biệt với metadata quan hệ trên PostgreSQL [10] — mô hình phổ biến cho PACS quy mô vừa và nghiên cứu.

| Tiêu chí | Ưu điểm | Lý do phù hợp đề tài |
|----------|---------|----------------------|
| ACID + vector | Một CSDL cho báo cáo và embedding | Tránh đồng bộ Pinecone/Milvus riêng |
| Orthanc REST | Nhẹ, Docker-ready | Upload/stream DICOM cho viewer web |
| Chi phí | Mã nguồn mở | Phù hợp môi trường demo và mở rộng nghiên cứu |

### 2.2.3 React, Vite và Cornerstone.js

**React** là thư viện JavaScript xây dựng giao diện component-based; **Vite** là công cụ build nhanh cho SPA [9]. Kết hợp cho phép triển khai giao diện web đa trang (worklist, viewer, báo cáo, chat, search) mà không yêu cầu cài client riêng.

**Cornerstone.js** là thư viện mã nguồn mở chuyên render DICOM trên trình duyệt (Window/Level, zoom, pan), tích hợp WADO từ Orthanc [14].

| Tiêu chí | Ưu điểm | Lý do phù hợp đề tài |
|----------|---------|----------------------|
| SPA | Trải nghiệm liền mạch | Quy trình end-to-end trên một nền tảng |
| Cornerstone | Chuẩn DICOM web | Đọc phim không phụ thuộc viewer desktop |
| Phân quyền UI | Role-based routing | Bác sĩ, kỹ thuật viên, bệnh nhân, admin |

### 2.2.4 Công nghệ RAG: embedding, hybrid search, LLM và đồ thị

| Thành phần | Công nghệ | Ưu điểm | Lý do chọn |
|------------|-----------|---------|------------|
| Embedding | multilingual-e5-large (1024-d) | Hỗ trợ tiếng Việt tốt trên MTEB; prefix query/passage | Báo cáo chủ yếu tiếng Việt, xen thuật ngữ Anh |
| Sparse | BM25 (rank-bm25) | Hiệu quả lexical [2] | Khớp thuật ngữ y khoa trong findings/conclusion |
| Fusion | RRF, $k=60$ [3] | Trộn thứ hạng ổn định | Dense và BM25 khác thang điểm |
| Rerank | cross-encoder MiniLM | Tăng P@K trước khi đưa vào LLM [6] | Chạy CPU, phù hợp quy mô đồ án |
| LLM | Groq / Gemini / Ollama | Cloud nhanh + fallback local | Giảm phụ thuộc một nhà cung cấp; bảo mật nội bộ |
| Graph | NetworkX MultiDiGraph [13] | Thuần Python; không cần Neo4j | Quy mô hàng nghìn node đủ cho demo |

Chatbot Service (RAG đầy đủ: 8 intent, Graph RAG, validation) chạy process riêng, dùng chung PostgreSQL với Backend — chi tiết kiến trúc tại mục 3.9.

### 2.2.5 Phân tích ảnh X-quang: TorchXRayVision và DenseNet121

**TorchXRayVision** cung cấp mô hình pretrained phân loại bệnh lý X-quang ngực, huấn luyện trên các corpus công khai (NIH, CheXpert, MIMIC…) [5][12]. **DenseNet121** (`densenet121-res224-all`) được chọn làm backbone vì cân bằng độ chính xác và tài nguyên [4].

| Tiêu chí | Ưu điểm | Lý do chọn |
|----------|---------|------------|
| Pretrained | Không cần huấn luyện từ đầu | Dữ liệu gán nhãn y khoa khan hiếm |
| Multi-label | 18 nhãn bệnh lý ngực | Gợi ý tham khảo trên trang Báo cáo |
| Inference-only | Triển khai nhanh | Phù hợp phạm vi đồ án (CR/DX ngực) |

Kết quả AI mang tính **tham khảo**; bác sĩ vẫn là người đọc phim và ký báo cáo chính thức.

### 2.2.6 Docker Compose và triển khai

**Docker Compose** đóng gói hệ thống thành các container độc lập, đảm bảo môi trường triển khai nhất quán giữa phát triển và demo [15].

**Bốn dịch vụ lõi:** PostgreSQL (pgvector), Orthanc, Backend FastAPI, Frontend React — đủ demo end-to-end. pgAdmin (quản trị DB) và Chatbot Service (port 8001) là thành phần bổ sung.

| Dịch vụ | Vai trò |
|---------|---------|
| PostgreSQL + pgvector | CSDL quan hệ và vector search |
| Orthanc | Lưu trữ DICOM, REST/WADO |
| Backend | API, AI analysis, báo cáo, search |
| Frontend | Giao diện người dùng web |
| Chatbot Service (tùy chọn) | Pipeline RAG + Graph |

*Bảng 2.1 — Stack triển khai (phiên bản chi tiết: `requirements.txt`, `package.json`).*


# CHƯƠNG 3 PHÂN TÍCH THIẾT KẾ HỆ THỐNG


> **Hướng dẫn copy vào Word:** Bảng dưới liệt kê đường dẫn file hình/sơ đồ. Mở file → export PNG (StarUML/diagrams.net) → chèn vào Word. Nội dung mô tả lớp ECB (§3.7) đã có sẵn bảng attribute/method — copy trực tiếp.

### Bảng 3.0 — Ánh xạ nhanh Hình ↔ File nguồn

| Hình | Loại | UC | File nguồn |
|------|------|-----|------------|
| 3.1 | Use Case tổng quan | — | vẽ tay / StarUML |
| 3.2–3.4 | Phân rã UC | Admin/Bác sĩ/BN | `docs/diagrams/Hinh_3.{2,3,4}_Phan_ra_*_final.png` |
| 3.2–3.14 | Activity | UC01–UC13 | `docs/diagrams/Hinh_3.*_*_*.drawio` (activity) |
| 3.15 | Lớp phân tích | — | vẽ tay |
| 3.16–3.28 | Tuần tự (ECB lifeline) | UC01–UC13 | `docs/diagrams/Hinh_3.*_*_seq.drawio` |
| 3.29–3.40 | Lớp thiết kế ECB | UC01–UC13 | `docs/diagrams/staruml/Hinh_3.*_UC*_*.mdj` |
| 3.41 | Package Backend | — | §3.9.1 (text) |
| 3.42 | Chatbot Service | — | §3.9.2 (text) |
| 3.43 | ERD (14 bảng) | — | `docs/diagrams/Hinh_3.43_ERD_final.png` |
| 3.44 | Pipeline RAG (thiết kế) | UC11 | §3.9.2 (text) |

**Regenerate sơ đồ:** xem `docs/diagrams/README.md`.

## 3.1 Khảo sát hiện trạng và giải pháp

Phần này khảo sát thực trạng triển khai PACS tại Việt Nam, các giải pháp hiện có và khoảng trống mà hệ thống đồ án hướng tới — làm cơ sở cho phân tích yêu cầu và thiết kế ở các mục tiếp theo.

### 3.1.1 Thực trạng triển khai PACS tại Việt Nam

Theo xu hướng chuyển đổi số y tế, nhu cầu chụp chiếu chẩn đoán tăng trung bình 8–10%/năm (WHO). Hầu hết bệnh viện tuyến tỉnh và trung ương đã triển khai PACS, nhưng **mức độ khai thác** chênh lệch rõ:

- **Bệnh viện lớn (tuyến trung ương):** PACS thương mại (Agfa, GE, Siemens), tích hợp HIS/RIS, đội ngũ IT chuyên trách — chủ yếu lưu trữ, worklist, đọc phim.
- **Bệnh viện vừa (tuyến tỉnh):** PACS mã nguồn mở hoặc thương mại giá rẻ, tích hợp cơ bản, thiếu nhân sự IT.
- **Bệnh viện nhỏ (tuyến huyện):** Chưa triển khai PACS đầy đủ, còn phụ thuộc phim truyền thống.

Nhu cầu thực tế của bác sĩ chẩn đoán hình ảnh ngày càng vượt khả năng PACS truyền thống:

- Tra cứu ca **tương tự** hoặc theo **mô tả lâm sàng**, không chỉ mã bệnh nhân.
- **Tóm tắt / thống kê** nhanh (“bao nhiêu ca viêm phổi tháng này?”).
- **Gợi ý sơ bộ** từ AI khi đọc X-quang ngực.
- **Một luồng** upload → AI → báo cáo → PDF, không chuyển qua nhiều phần mềm rời rạc.

### 3.1.2 Khó khăn thường gặp trong vận hành

| Khó khăn | Mô tả | Hệ quả |
|----------|-------|--------|
| Tìm kiếm hạn chế | Chỉ lọc PatientID, ngày, modality | Mất thời gian tra cứu ca tương tự, nghiên cứu |
| Thiếu hỗ trợ AI | Bác sĩ đọc phim thuần kinh nghiệm | Nguy cơ bỏ sót ở ca khó, bác sĩ trẻ |
| Không hỏi đáp tự nhiên | Không chatbot trên dữ liệu nội bộ | Không tận dụng kho báo cáo đã lưu |
| Quy trình rời rạc | Upload, viewer, báo cáo, PDF trên công cụ khác nhau | Sai sót, chậm trễ |
| Giao diện cũ | Một số PACS legacy không responsive | Trải nghiệm kém trên trình duyệt hiện đại |

*Bảng 3.1 — Khó khăn thường gặp với PACS truyền thống*

### 3.1.3 Khảo sát các giải pháp hiện có

**Orthanc và PACS mã nguồn mở**

Orthanc là DICOM server mã nguồn mở, nhẹ, triển khai Docker, có REST API và plugin viewer. Điểm mạnh: chi phí thấp, dễ tích hợp programmatic — phù hợp đồ án và bệnh viện vừa. Hạn chế: mặc định chỉ lưu trữ + viewer; không báo cáo chẩn đoán, RAG hay AI tích hợp. dcm4che (Java) mạnh enterprise nhưng phức tạp triển khai hơn.

**PACS thương mại**

GE Centricity, Philips IntelliSpace, Agfa Enterprise Imaging tích hợp sâu HIS/RIS, worklist, viewer chuyên nghiệp. Ưu điểm: ổn định, hỗ trợ vendor, tuân thủ bệnh viện lớn. Hạn chế: chi phí license cao; tùy biến RAG/chatbot tiếng Việt khó; pipeline AI thường đóng, khó mở rộng nghiên cứu.

**Chatbot và LLM y khoa tổng quát**

ChatGPT, Gemini web trả lời y khoa chung nhưng **không truy cập** dữ liệu PACS nội bộ — dễ ảo giác, không trích nguồn ca cụ thể, rủi ro bảo mật khi đưa báo cáo ra ngoài. Các nghiên cứu Clinical RAG / MedRAG chứng minh RAG giảm ảo giác nhưng thường là prototype, chưa gắn Orthanc + worklist + viewer + PDF end-to-end.

### 3.1.4 Hệ thống đồ án giải quyết vấn đề gì?

Xuất phát từ khảo sát trên, đồ án tập trung **bốn vấn đề cốt lõi**:

**Vấn đề 1 — Tìm kiếm báo cáo kém linh hoạt:** Hybrid search (dense + BM25 + RRF) và trang Search — vừa khớp tên/mã, vừa hiểu mô tả lâm sàng tiếng Việt.

**Vấn đề 2 — Không hỏi đáp trên dữ liệu nội bộ:** Chatbot RAG (8 intent) + Graph RAG (thống kê, timeline, ca tương tự), có validation giảm ảo giác.

**Vấn đề 3 — Thiếu gợi ý AI khi đọc phim:** TorchXRayVision trên X-quang ngực — gợi ý 18 nhãn bệnh lý, bác sĩ quyết định cuối.

**Vấn đề 4 — Quy trình rời rạc:** Một giao diện web: upload DICOM → AI nền → worklist → viewer → báo cáo → PDF → chatbot tra cứu.

| Tiêu chí | Orthanc cơ bản | PACS thương mại | LLM web tổng quát | Hệ thống đồ án |
|----------|----------------|-----------------|-------------------|----------------|
| Lưu trữ DICOM | Có | Có | Không | Có |
| Viewer web | Plugin | Có | Không | Có |
| Báo cáo + PDF tiếng Việt | Không | Có | Không | Có |
| Tìm kiếm semantic / hybrid | Không | Hạn chế | Không (nội bộ) | Có |
| Chatbot RAG trên DB bệnh viện | Không | Hiếm / đóng | Không | Có |
| Graph RAG (thống kê, timeline) | Không | Hiếm | Không | Có |
| AI gợi ý X-quang ngực | Không | Một số có (trả phí) | Không | Có |
| Mã nguồn mở / Docker | Có | Không | N/A | Có |
| End-to-end một nền tảng | Không | Một phần | Không | Có |

*Bảng 3.2 — So sánh giải pháp theo tiêu chí chính*

Khoảng trống rõ ràng: chưa có giải pháp mã nguồn mở vừa đủ PACS cơ bản, vừa tích hợp RAG tiếng Việt và AI X-quang trong một pipeline demo — đó là định hướng thiết kế của đồ án.

### 3.1.5 Giới thiệu giao diện hệ thống

Hệ thống PACS-RAG được xây dựng với giao diện web hiện đại sử dụng React 19, thiết kế theo Hospital Dark Theme — tông màu tối phù hợp với môi trường đọc phim y khoa, giảm mỏi mắt khi làm việc lâu. Giao diện bao gồm 12 trang, responsive trên desktop và tablet.

**Trang Đăng nhập (`/login`):**

Giao diện đăng nhập được thiết kế đơn giản với form username/password và nút đăng nhập. Hệ thống hỗ trợ 3 vai trò nghiệp vụ: Admin (quản trị viên), Doctor (bác sĩ), Patient (bệnh nhân). Sau khi đăng nhập thành công, hệ thống phân quyền hiển thị menu và trang phù hợp với vai trò người dùng. JWT token được lưu trong localStorage với thời hạn 30 phút, có refresh token tự động gia hạn.

**Trang Worklist (`/worklist`):**

Đây là trang chính nơi quản trị viên và bác sĩ quản lý danh sách ca chụp. Giao diện bao gồm:

- **Header stats:** Hiển thị tổng quan số ca chụp theo trạng thái (PENDING, REPORTED, VERIFIED) dưới dạng cards
- **Bộ lọc:** Filter theo modality (CT, MR, CR, DX, US, MG), trạng thái, ngày chụp, tìm kiếm tên bệnh nhân
- **Bảng danh sách:** Hiển thị thông tin ca chụp bao gồm tên bệnh nhân, mã BN, modality, ngày chụp, trạng thái, mô tả. Mỗi hàng có nút actions: xem viewer, xem báo cáo, xóa study
- **Upload DICOM:** Nút upload cho phép kéo thả hoặc chọn file .dcm, hiển thị progress bar khi upload
- **Phân quyền:** Quản trị viên upload/xóa ca và quản trị hệ thống; Bác sĩ xem worklist, đọc phim, viết báo cáo, chatbot và tìm kiếm; Bệnh nhân không truy cập Worklist

**Trang Viewer (`/viewer/{study_id}`):**

Trang xem ảnh DICOM sử dụng Cornerstone.js — thư viện chuyên dụng cho medical imaging. Giao diện chia làm 2 phần:

- **Panel trái:** Hiển thị ảnh DICOM với các công cụ: zoom, pan, window/level, invert, reset. Hỗ trợ cuộn chuột để chuyển giữa các slices (đối với CT/MR nhiều slices)
- **Panel phải:** Hiển thị thông tin DICOM metadata (Patient Name, Study Date, Modality, Body Part) và kết quả AI Analysis nếu có

**Trang Report (`/report/{study_id}`):**

Giao diện tạo và xem báo cáo chẩn đoán bao gồm:

- **Thông tin ca chụp:** Tên bệnh nhân, mã BN, ngày chụp, modality
- **Form báo cáo:** 3 trường chính — Findings (kết quả mô tả), Conclusion (kết luận), Recommendation (đề nghị). Hỗ trợ markdown formatting
- **Nút lưu và xuất PDF:** Lưu báo cáo (tự động tạo embedding) và xuất file PDF với font tiếng Việt

**Trang Chat (`/chat`):**

Chatbot RAG cho phép bác sĩ hỏi đáp tự nhiên về dữ liệu bệnh nhân. Giao diện bao gồm:

- **Sidebar trái:** Danh sách các phiên chat (sessions), nút tạo phiên mới
- **Vùng chat chính:** Hiển thị tin nhắn theo kiểu chat bubble, hỗ trợ streaming SSE (hiển thị từng ký tự khi LLM đang trả lời)
- **Input area:** Ô nhập câu hỏi, nút gửi, nút upload PDF
- **Câu hỏi mẫu:** Các câu hỏi gợi ý như "Thống kê ca CT trong tháng 5", "Bệnh nhân Nguyễn Văn A bị gì?", "Tìm báo cáo về viêm phổi"
- **Phân quyền:** Chỉ Doctor và Admin mới truy cập được. Patient bị RoleGuard chặn ở frontend

**Trang Search (`/search`):**

Trang tìm kiếm hybrid cho phép tìm báo cáo theo 3 phương pháp:

- **Keyword search:** Tìm kiếm chuỗi ký tự chính xác (SQL ILIKE)
- **Dense search:** Tìm kiếm ngữ nghĩa bằng vector embedding (pgvector cosine similarity)
- **Hybrid search:** Kết hợp Dense + BM25 + RRF — mặc định, cho kết quả tốt nhất
- Giao diện hiển thị kết quả với score, highlight từ khóa trùng khớp, và nút xem chi tiết báo cáo

**Trang Admin (`/admin`):**

Quản trị hệ thống chỉ dành cho Admin, bao gồm:

- **Dashboard:** Thống kê tổng quan — tổng bệnh nhân, tổng ca chụp, tổng báo cáo, phân bố modality
- **User management:** Xem danh sách tài khoản (username, role, trạng thái); chưa có CRUD user qua giao diện
- **Database explorer:** Xem dữ liệu các bảng trong database
- **Vector explorer:** Xem chunk/embedding, kiểm tra nội dung RAG
- **Pipeline logs:** Nhật ký hoạt động (OCR, embedding, AI analysis)
- **Import PDF:** Tab nhúng trong trang Quản trị — tải lên báo cáo PDF bên ngoài vào kho tra cứu chatbot

**Trang MyStudies (`/my-studies`):**

Trang riêng cho bệnh nhân (Patient) xem danh sách ca chụp và báo cáo của mình. Giao diện tương tự Worklist nhưng chỉ hiển thị dữ liệu của bệnh nhân đang đăng nhập, không có nút upload hay xóa.

**Các trang khác:**

- **PDF Import:** Tab nhúng trong Admin (`/admin` → Import) — upload PDF vào corpus RAG
- **Compare (`/compare`):** So sánh 2 ca chụp cạnh nhau
- **Change Password (`/change-password`):** Đổi mật khẩu (bắt buộc cho patient khi lần đầu đăng nhập)
- **Help (`/help`):** Trang trợ giúp hướng dẫn sử dụng hệ thống

## 3.2 Phân tích hệ thống

Phần này chuyển các khái niệm lý thuyết Chương 2 thành yêu cầu và mô hình thiết kế cụ thể. Bảng dưới đây ánh xạ nhanh từng khối lý thuật sang vị trí thiết kế tương ứng trong chương này.

| Lý thuyết (Ch2) | Thiết kế (Ch3) | Ghi chú |
|-----------------|----------------|---------|
| 2.1.1 PACS | §3.1.1–3.1.2, UC06–UC10 | Khảo sát hạn chế PACS cổ điển → yêu cầu worklist, viewer, báo cáo |
| 2.1.2 DICOM | UC01, UC02; §3.8 | Upload/xóa study; metadata trên PostgreSQL, pixel data trên Orthanc |
| 2.1.3 RAG | UC11; §3.9.2 | Pipeline retrieve → augment → generate; Chatbot Service tách process |
| 2.1.4 Vector embedding | UC09, UC13; bảng `reports` §3.8 | Embedding sinh khi lưu báo cáo; dense retrieval trong Search |
| 2.1.5 Hybrid Search | UC13; §3.2.1 (Vấn đề 1) | BM25 + dense + RRF ($k=60$); rerank cross-encoder |
| 2.1.6 LLM | UC11 | Sinh câu trả lời sau grounding; validation giảm ảo giác |
| 2.1.7 CNN / DenseNet | UC12 | Gợi ý multi-label trên X-quang ngực; bác sĩ quyết định cuối |
| 2.1.8 Knowledge Graph | UC11 (Graph RAG) | NetworkX trên entity bệnh nhân–ca–báo cáo; intent thống kê/timeline |
| 2.1.9 OOAD / UML | §3.3–§3.7 | Use Case → Activity → Sequence → Class (ECB) |
| 2.2 Công nghệ áp dụng | §3.8, §3.9 | ERD PostgreSQL+pgvector; package Backend, Frontend, Orthanc, Docker |

*Bảng 3.2.1 — Ánh xạ lý thuyết Chương 2 ↔ thiết kế Chương 3*

### 3.2.1 Yêu cầu chức năng

Hệ thống phân quyền theo **ba vai trò**: Quản trị viên, Bác sĩ và Bệnh nhân. Yêu cầu được trình bày theo **hai chiều**: (1) bốn vấn đề cốt lõi tại mục 3.1.4 — liên kết trực tiếp lý thuyết Chương 2; (2) nhóm chức năng theo vai trò — tương ứng các use case UC00–UC13 tại mục 3.3.

**Theo bốn vấn đề cốt lõi (§3.1.4)**

| Vấn đề | Yêu cầu chức năng | UC | Cơ sở lý thuyết (Ch2) |
|--------|-------------------|-----|------------------------|
| **1 — Tìm kiếm báo cáo kém linh hoạt** | Tìm kiếm keyword, dense và hybrid trên kho báo cáo; tự sinh embedding khi lưu báo cáo | UC09, UC13 | §2.1.4, §2.1.5 |
| **2 — Không hỏi đáp trên dữ liệu nội bộ** | Chatbot RAG tiếng Việt (8 intent); Graph RAG cho thống kê, timeline, ca tương tự; import PDF vào corpus | UC03, UC11 | §2.1.3, §2.1.6, §2.1.8 |
| **3 — Thiếu gợi ý AI khi đọc phim** | Phân tích X-quang ngực (CR/DX), hiển thị nhãn bệnh lý tham khảo trên Viewer/Báo cáo | UC12 | §2.1.7 |
| **4 — Quy trình rời rạc** | Một giao diện web: upload DICOM → worklist → viewer → báo cáo → PDF → tra cứu/chat | UC01–UC10 | §2.1.1, §2.1.2, §2.2 |

*Bảng 3.2.2 — Yêu cầu chức năng theo bốn vấn đề cốt lõi*

**Theo vai trò người dùng**

**Chức năng chung (mọi vai trò)**

- Đăng nhập, đăng xuất
- Đổi mật khẩu
- Xem hướng dẫn sử dụng

**Chức năng của Bệnh nhân**

- Xem danh sách ca chụp của bản thân
- Xem ảnh DICOM (Viewer)
- Xem báo cáo chẩn đoán (chế độ chỉ đọc)

**Chức năng của Bác sĩ**

- Xem worklist — danh sách ca chụp, lọc theo ngày, modality, trạng thái
- Xem ảnh DICOM (Viewer), so sánh hai ca chụp
- Xem báo cáo chẩn đoán
- Tạo và chỉnh sửa báo cáo (kết quả, kết luận, đề nghị)
- Xuất báo cáo PDF tiếng Việt
- Xem kết quả phân tích AI trên X-quang ngực
- Tìm kiếm báo cáo (từ khóa, ngữ nghĩa, hybrid)
- Chatbot RAG — hỏi đáp tiếng Việt trên dữ liệu bệnh viện (thống kê, timeline, ca tương tự…)

**Chức năng của Quản trị viên**

- Upload file DICOM
- Xóa ca chụp (kèm dữ liệu liên quan)
- Import báo cáo PDF vào kho RAG
- Dashboard thống kê (số ca, phân bố modality, trạng thái)
- Quản trị hệ thống: danh sách người dùng, duyệt dữ liệu CSDL, vector/embedding, nhật ký pipeline
- Sử dụng đầy đủ chức năng của Bác sĩ (worklist, tìm kiếm, chatbot…)

### 3.2.2 Yêu cầu phi chức năng

**Giao diện và trải nghiệm người dùng:** Giao diện web thân thiện, tông tối phù hợp môi trường đọc phim y khoa; bố cục rõ ràng theo vai trò (worklist, viewer, báo cáo, chat). Người dùng có thể thao tác upload → xem phim → viết báo cáo → tra cứu mà không cần chuyển phần mềm khác.

**Hiệu năng:** API phản hồi trong thời gian chấp nhận được (mục tiêu dưới 2 giây cho thao tác thông thường); tìm kiếm hybrid và chatbot RAG phản hồi đủ nhanh cho tra cứu tương tác (mục tiêu dưới 5 giây cho truy vấn RAG, tùy LLM).

**Bảo mật:** Xác thực JWT, mật khẩu mã hóa bcrypt; phân quyền theo vai trò (RBAC) ở giao diện. Dữ liệu bệnh nhân chỉ hiển thị đúng phạm vi (bệnh nhân chỉ xem ca của mình). Giới hạn tần suất truy cập API (rate limiting) chống lạm dụng.

**Độ tin cậy y khoa:** Kết quả AI và chatbot mang tính **gợi ý / hỗ trợ tra cứu**, không thay thế chẩn đoán của bác sĩ. Chatbot có cơ chế grounding/validation để giảm ảo giác; báo cáo chính thức do bác sĩ ký.

**Ngôn ngữ và dữ liệu:** Hỗ trợ tiếng Việt trên giao diện, báo cáo PDF và chatbot; xử lý báo cáo thiếu dấu thanh điệu trong pipeline tìm kiếm.

**Triển khai và bảo trì:** Hệ thống đóng gói Docker Compose (PostgreSQL, Orthanc, Backend, Frontend); tài liệu API tự động (OpenAPI); mã nguồn mở, dễ mở rộng module RAG hoặc thay mô hình embedding/LLM.

*Các chỉ tiêu đo lường chi tiết (P@5, MRR, latency) trình bày tại Chương 5.*
## 3.3 Biểu đồ Use Case

### 3.3.1 Danh sách Actor

Hệ thống mô hình hóa **ba vai trò nghiệp vụ**, khớp với yêu cầu chức năng mục 3.2.1:


| Actor        | Vai trò       | Quyền chính (nghiệp vụ)                                           | Trang được phép truy cập                        |
| ------------ | ------------- | ----------------------------------------------------------------- | ----------------------------------------------- |
| Admin        | Quản trị viên | Upload/xóa ca, import PDF, dashboard, quản trị DB/pipeline; toàn quyền như Bác sĩ | Admin, Worklist, Search, Chat, Viewer, Report   |
| Doctor       | Bác sĩ        | Worklist, xem phim, báo cáo, chat AI, tìm kiếm, xuất PDF         | Worklist, Viewer, Report, Chat, Search, Help    |
| Patient      | Bệnh nhân     | Xem ca cá nhân, xem báo cáo (chỉ đọc), xuất PDF ca của mình     | MyStudies, Viewer, Report, Help                 |


> **Lưu ý phân quyền:** Bệnh nhân không truy cập Worklist, Search, Chat, Admin. Phân quyền thực hiện ở giao diện (`RoleGuard`) theo vai trò đăng nhập.

**Bảng 3.3 — Ánh xạ Actor → Use Case**


| Actor        | Use Case                                                   |
| ------------ | ---------------------------------------------------------- |
| Admin        | UC01, UC02, UC03, UC04, UC05, UC06–UC13 (toàn quyền)       |
| Doctor       | UC06, UC07, UC08, UC09, UC10, UC11, UC12, UC13             |
| Patient      | UC07, UC08, UC10 (chỉ ca của mình)                         |
| Cả 3 vai trò | UC00 (Đăng nhập), UC00b (Đổi mật khẩu — `<<extend>>` UC00) |


### 3.3.2 Biểu đồ Use Case tổng quan

**Hình 3.1 — Biểu đồ Use Case tổng quan (13 UC + Đăng nhập)**

```
                    ┌──────────────────────────────────────────────┐
                    │           Hệ thống PACS-RAG                │
                    │                                              │
  Admin ────────────┤  UC01 Upload DICOM                           │
                    │  UC02 Xóa Study                              │
                    │  UC03 Import PDF                             │
                    │  UC04 Dashboard thống kê                     │
                    │  UC05 Quản trị hệ thống                      │
                    │                                              │
  Doctor ───────────┤  UC06 Xem Worklist                           │
                    │  UC07 Xem Viewer          ◄──── Patient      │
                    │  UC08 Xem báo cáo         ◄──── Patient      │
                    │  UC09 Tạo/Sửa báo cáo                        │
                    │  UC10 Xuất PDF                               │
                    │  UC11 Chat RAG                               │
                    │  UC12 Phân tích AI                           │
                    │  UC13 Search                                 │
                    │                                              │
                    └──────────────────┬───────────────────────────┘
                                       │ <<include>>
                                       ▼
                              ┌─────────────────┐
                              │ UC00 Đăng nhập  │
                              └────────┬────────┘
                                       │ <<extend>>
                                       ▼
                              ┌─────────────────┐
                              │ UC00b Đổi MK    │
                              └─────────────────┘

Quan hệ bổ sung:
  UC09 Tạo/Sửa báo cáo  <<extend>>  UC08 Xem báo cáo  (chỉ Bác sĩ)
  UC12 Phân tích AI      <<include>>  UC01 Upload DICOM (tự động, background)
```

### 3.3.3 Đặc tả Use Case

> Định dạng đặc tả theo mẫu use case chuẩn; nội dung bám sát triển khai trong `backend-v2/` và `frontend-react/` (tham chiếu mã nguồn ghi ở cột *Ghi chú kỹ thuật*).

**UC00 — Đăng nhập**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Đăng nhập |
| **Tác nhân chính** | Quản trị viên, Bác sĩ, Bệnh nhân |
| **Mục đích** | Cho phép người dùng xác thực danh tính và truy cập các chức năng theo vai trò được cấp. |
| **Mức độ ưu tiên** | Bắt buộc |
| **Điều kiện kích hoạt** | Người dùng mở trang **Đăng nhập** và chọn **Đăng nhập**. |
| **Điều kiện tiên quyết** | Người dùng chưa đăng nhập; đã được cấp tài khoản (`is_active = true`). |
| **Điều kiện thành công** | Phiên đăng nhập hợp lệ được thiết lập; hệ thống chuyển đến trang mặc định theo vai trò (Bệnh nhân → *Ca chụp của tôi*; các vai trò còn lại → *Worklist*). |
| **Điều kiện thất bại** | Không thiết lập được phiên; hệ thống hiển thị thông báo lỗi. |
| **Luồng sự kiện chính** | 1. Hệ thống hiển thị form Đăng nhập (tên đăng nhập, mật khẩu). 2. Người dùng nhập thông tin và nhấn **Đăng nhập**. 3. Hệ thống kiểm tra tên đăng nhập tồn tại, tài khoản đang hoạt động và mật khẩu khớp (mã hóa bcrypt). 4. Hệ thống cấp token truy cập và token làm mới, ghi nhận nhật ký đăng nhập. 5. Hệ thống chuyển hướng theo vai trò người dùng. |
| **Luồng thay thế** | 3a. Sai tên đăng nhập hoặc mật khẩu → thông báo *"Sai tài khoản hoặc mật khẩu"*, quay lại bước 2. 3b. Vượt giới hạn 5 lần đăng nhập/phút/IP → thông báo quá tải, yêu cầu thử lại sau. 5a. Người dùng đã đăng nhập truy cập lại trang Đăng nhập → tự chuyển về trang mặc định của vai trò. |
| **Ghi chú kỹ thuật** | `auth.py::login`, `LoginForm.jsx`, `useAuth.js`; cờ `must_change_password` trả về khi đăng nhập nhưng **chưa** ép chuyển trang — người dùng tự vào *Đổi mật khẩu* (UC00b). |

**UC00b — Đổi mật khẩu**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Đổi mật khẩu |
| **Tác nhân chính** | Quản trị viên, Bác sĩ, Bệnh nhân |
| **Mục đích** | Cho phép người dùng thay mật khẩu, đặc biệt sau khi tài khoản bệnh nhân được tạo tự động (UC01). |
| **Mức độ ưu tiên** | Bắt buộc |
| **Quan hệ** | `<<extend>>` UC00 |
| **Điều kiện kích hoạt** | Người dùng chọn **Đổi mật khẩu** trên menu hoặc được nhắc (tài khoản mới). |
| **Điều kiện tiên quyết** | Đã đăng nhập (UC00). |
| **Điều kiện thành công** | Mật khẩu mới được lưu; hệ thống chuyển về trang mặc định theo vai trò. |
| **Điều kiện thất bại** | Mật khẩu không đổi; hệ thống hiển thị lỗi cụ thể. |
| **Luồng sự kiện chính** | 1. Hệ thống hiển thị form (mật khẩu hiện tại, mật khẩu mới, xác nhận mật khẩu mới). 2. Người dùng nhập và nhấn **Xác nhận**. 3. Hệ thống kiểm tra: mật khẩu cũ đúng; mật khẩu mới ≥ 8 ký tự; mật khẩu mới khác mật khẩu cũ; hai ô xác nhận khớp nhau. 4. Hệ thống mã hóa và lưu mật khẩu mới, ghi nhật ký đổi mật khẩu. 5. Chuyển hướng về trang chức năng theo vai trò. |
| **Luồng thay thế** | 3a. Mật khẩu cũ sai → *"Mật khẩu cũ không đúng"*. 3b. Mật khẩu mới < 8 ký tự hoặc trùng mật khẩu cũ → thông báo lỗi tương ứng. |
| **Ghi chú kỹ thuật** | `auth.py::change_password`, `ChangePassword/index.jsx`; mật khẩu mặc định bệnh nhân auto-create: `{PatientID}@`. |

**UC01 — Upload DICOM**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Upload DICOM |
| **Tác nhân chính** | Quản trị viên |
| **Mục đích** | Đưa file ảnh DICOM vào hệ thống, tạo ca chụp trên Worklist và kích hoạt phân tích AI nền. |
| **Mức độ ưu tiên** | Bắt buộc |
| **Điều kiện kích hoạt** | Tác nhân chọn **Upload DICOM** trên trang Worklist và chọn file. |
| **Điều kiện tiên quyết** | Đã đăng nhập với vai trò Quản trị viên; file có đuôi `.dcm`. |
| **Điều kiện thành công** | Ca chụp mới (hoặc cập nhật) xuất hiện trên Worklist; ảnh lưu vào kho DICOM; phân tích AI được xếp hàng chạy nền (UC12). |
| **Điều kiện thất bại** | Không có ca chụp mới; hệ thống báo lỗi. |
| **Luồng sự kiện chính** | 1. Hệ thống hiển thị vùng kéo-thả/chọn file DICOM. 2. Tác nhân chọn file `.dcm`. 3. Hệ thống đọc metadata DICOM (PatientID, StudyInstanceUID, ngày chụp, modality…). 4. Hệ thống kiểm tra PatientID và StudyUID không rỗng; modality thuộc tập hỗ trợ (CR, CT, MR, US, DX, MG). 5. Hệ thống ghi nhận/thêm hồ sơ bệnh nhân và ca chụp vào cơ sở dữ liệu. 6. Hệ thống tải pixel data lên máy chủ DICOM (Orthanc). 7. Nếu chưa có tài khoản bệnh nhân tương ứng PatientID → tạo tài khoản Bệnh nhân (mật khẩu mặc định `{PatientID}@`, bắt buộc đổi mật khẩu). 8. Hệ thống khởi chạy phân tích AI nền trên file vừa upload (UC12). 9. Thông báo tải lên thành công và làm mới Worklist. |
| **Luồng thay thế** | 4a. Thiếu PatientID hoặc StudyUID → báo lỗi, không lưu. 6a. Orthanc tạm thời không phản hồi → vẫn lưu metadata ca chụp; ghi cảnh báo (upload không bị hủy). 5a. StudyUID đã tồn tại → cập nhật ca (tăng số instance), không tạo ca trùng. 8a. Mô hình AI chưa sẵn sàng → bỏ qua phân tích; upload vẫn thành công. |
| **Ghi chú kỹ thuật** | `dicom.py::upload_dicom`, `DicomParser.parse`, `UploadZone.jsx`; AI: thread nền `analyze_dicom_bytes`. |

**UC02 — Xóa ca chụp**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Xóa ca chụp |
| **Tác nhân chính** | Quản trị viên |
| **Mục đích** | Loại bỏ ca chụp và dữ liệu liên quan khỏi hệ thống. |
| **Mức độ ưu tiên** | Trung bình |
| **Điều kiện kích hoạt** | Tác nhân chọn **Xóa** trên một dòng Worklist. |
| **Điều kiện tiên quyết** | Đã đăng nhập với vai trò Quản trị viên; ca chụp tồn tại. |
| **Điều kiện thành công** | Ca chụp và dữ liệu liên quan (báo cáo, AI, embedding) bị xóa; Worklist cập nhật. |
| **Điều kiện thất bại** | Ca chụp vẫn còn; thông báo lỗi. |
| **Luồng sự kiện chính** | 1. Tác nhân nhấn **Xóa**. 2. Hệ thống hiển thị hộp thoại xác nhận. 3. Tác nhân xác nhận. 4. Hệ thống xóa embedding chatbot, kết quả AI, báo cáo và bản ghi ca chụp. 5. Hệ thống xóa study trên Orthanc (nếu có). 6. Nếu bệnh nhân không còn ca nào → xóa tài khoản bệnh nhân liên kết và hồ sơ bệnh nhân. 7. Làm mới Worklist. |
| **Luồng thay thế** | 3a. Hủy xác nhận → kết thúc, không xóa. 5a. Orthanc không xóa được → vẫn xóa dữ liệu metadata; ghi cảnh báo. |
| **Ghi chú kỹ thuật** | `worklist.py::delete_study`; cascade gồm `chatbot_embeddings`, `ai_analysis`, `diagnostic_reports`, `studies`. |

**UC03 — Import báo cáo PDF**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Import báo cáo PDF |
| **Tác nhân chính** | Quản trị viên |
| **Mục đích** | Đưa báo cáo PDF bên ngoài vào kho tra cứu để chatbot và tìm kiếm khai thác. |
| **Mức độ ưu tiên** | Trung bình |
| **Điều kiện kích hoạt** | Quản trị viên mở trang Quản trị, tab **Import PDF**, chọn file. |
| **Điều kiện tiên quyết** | Đăng nhập Quản trị viên; dịch vụ Chatbot (port 8001) đang chạy; file định dạng PDF. |
| **Điều kiện thành công** | Nội dung PDF được trích xuất, chia đoạn và lưu vào kho embedding; có thể tra cứu qua Chat (UC11). |
| **Điều kiện thất bại** | Không có dữ liệu mới; thông báo lỗi theo từng file. |
| **Luồng sự kiện chính** | 1. Hệ thống hiển thị vùng chọn/tải PDF. 2. Quản trị viên chọn một hoặc nhiều file PDF. 3. Hệ thống gửi từng file tới dịch vụ Chatbot để xử lý. 4. Dịch vụ trích xuất text (PyMuPDF), từ chối nếu nội dung < 50 ký tự. 5. Dịch vụ chia theo section (patient info, findings, conclusion…), ghi đè chunk cũ cùng tên file, lưu vào `chatbot_embeddings`. 6. Hiển thị kết quả từng file (số đoạn đã lưu / lỗi). |
| **Luồng thay thế** | 4a. PDF scan không có lớp text hoặc quá ngắn → báo lỗi file đó, tiếp tục file khác (nếu có). 3a. Dịch vụ Chatbot không phản hồi → tab Import hiển thị trạng thái lỗi kết nối. |
| **Ghi chú kỹ thuật** | `Admin/index.jsx::PdfImportTab`, `chatbot-service/main_simple.py::upload_pdf_standalone`; không qua trang Chat (upload PDF trong Chat là luồng phụ của UC11). |

**UC04 — Xem thống kê Worklist**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Xem thống kê Worklist |
| **Tác nhân chính** | Quản trị viên, Bác sĩ |
| **Mục đích** | Cung cấp cái nhìn nhanh về số ca chụp theo trạng thái xử lý. |
| **Mức độ ưu tiên** | Trung bình |
| **Điều kiện kích hoạt** | Tác nhân mở trang **Worklist**. |
| **Điều kiện tiên quyết** | Đã đăng nhập với vai trò Quản trị viên hoặc Bác sĩ. |
| **Điều kiện thành công** | Bốn chỉ số hiển thị: tổng ca, chờ báo cáo (PENDING), đã báo cáo (REPORTED), đã duyệt (VERIFIED). |
| **Điều kiện thất bại** | Không tải được thống kê; hiển thị cảnh báo lỗi trên Worklist. |
| **Luồng sự kiện chính** | 1. Tác nhân mở Worklist. 2. Hệ thống song song tải danh sách ca và số liệu thống kê. 3. Hệ thống đếm số ca theo cột `studies.status`. 4. Hiển thị 4 thẻ thống kê phía trên bảng Worklist. |
| **Luồng thay thế** | 2a. Lỗi quyền truy cập → chặn trang (403), không hiển thị Worklist. |
| **Ghi chú kỹ thuật** | `worklist.py::get_dashboard_stats`, `StatCard.jsx`; thống kê mở rộng trên trang Quản trị (UC05) dùng thêm `GET /api/stats/summary`. |

**UC05 — Quản trị hệ thống**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Quản trị hệ thống |
| **Tác nhân chính** | Quản trị viên |
| **Mục đích** | Giám sát người dùng, dữ liệu, pipeline RAG và thực hiện thao tác bảo trì. |
| **Mức độ ưu tiên** | Trung bình |
| **Điều kiện kích hoạt** | Quản trị viên chọn menu **Quản trị**. |
| **Điều kiện tiên quyết** | Đăng nhập với vai trò Quản trị viên. |
| **Điều kiện thành công** | Thông tin giám sát được hiển thị theo tab đã chọn. |
| **Điều kiện thất bại** | Không truy cập được (sai vai trò) hoặc tab lỗi tải dữ liệu. |
| **Luồng sự kiện chính** | 1. Hệ thống mở trang Quản trị với các tab: Người dùng, Hệ thống, Pipeline RAG, Nhật ký, Cơ sở dữ liệu, Kiểm tra OCR, Import PDF, Migration. 2. Quản trị viên chọn tab. 3. Hệ thống tải và hiển thị dữ liệu tương ứng (danh sách user, trạng thái dịch vụ, log pipeline, duyệt bảng DB whitelist, kết quả OCR thử nghiệm…). 4. (Tùy chọn) Quản trị viên chạy migration DB hoặc import PDF (UC03). |
| **Luồng thay thế** | 1a. Vai trò không phải Admin → chặn bởi `RoleGuard`, không vào trang. 3a. Lỗi API → hiển thị thông báo trên tab. |
| **Ghi chú kỹ thuật** | `admin.py` (tất cả endpoint `_require_admin`); duyệt bảng giới hạn: `patients`, `studies`, `diagnostic_reports`, `chatbot_embeddings`, `users`, … |

**UC06 — Xem Worklist**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Xem Worklist |
| **Tác nhân chính** | Quản trị viên, Bác sĩ |
| **Mục đích** | Tra cứu, lọc và thao tác trên danh sách ca chụp. |
| **Mức độ ưu tiên** | Bắt buộc |
| **Điều kiện kích hoạt** | Tác nhân mở trang **Worklist**. |
| **Điều kiện tiên quyết** | Đã đăng nhập với vai trò Quản trị viên hoặc Bác sĩ. |
| **Điều kiện thành công** | Bảng ca chụp hiển thị đúng bộ lọc; thao tác dẫn tới Viewer/Báo cáo/Upload/Xóa hoạt động. |
| **Điều kiện thất bại** | Không có quyền hoặc lỗi tải dữ liệu. |
| **Luồng sự kiện chính** | 1. Hệ thống tải danh sách ca (tối đa 200 bản ghi, phân trang client 25/trang) kèm thống kê (UC04). 2. Tác nhân lọc theo ngày, modality, trạng thái báo cáo (PENDING/REPORTED/VERIFIED). 3. Hệ thống cập nhật bảng. 4. Tác nhân chọn **Xem** (UC07), **Báo cáo** (UC08), **Upload** (UC01 — Quản trị viên), **Xóa** (UC02 — Quản trị viên) hoặc chọn 2 ca để **So sánh**. |
| **Luồng thay thế** | 3a. Không có ca phù hợp → thông báo *"Không có ca chụp nào phù hợp"*. |
| **Ghi chú kỹ thuật** | `worklist.py::get_worklist`; Bệnh nhân dùng `/my-studies` (`get_my_studies`, lọc `linked_patient_id`). |

**UC07 — Xem ảnh DICOM (Viewer)**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Xem ảnh DICOM (Viewer) |
| **Tác nhân chính** | Quản trị viên, Bác sĩ, Bệnh nhân |
| **Mục đích** | Hiển thị và tương tác với ảnh chẩn đoán trên trình duyệt. |
| **Mức độ ưu tiên** | Bắt buộc |
| **Điều kiện kích hoạt** | Tác nhân chọn **Xem** trên Worklist hoặc *Ca chụp của tôi*. |
| **Điều kiện tiên quyết** | Đã đăng nhập; ca chụp tồn tại; Bệnh nhân chỉ xem ca thuộc `linked_patient_id`. |
| **Điều kiện thành công** | Ảnh DICOM hiển thị; công cụ zoom/pan/window-level hoạt động. |
| **Điều kiện thất bại** | Không hiển thị được ảnh; thông báo lỗi. |
| **Luồng sự kiện chính** | 1. Hệ thống mở Viewer và lấy danh sách instance DICOM của ca. 2. Hệ thống stream pixel data qua WADO (kèm token xác thực). 3. Cornerstone3D render ảnh. 4. Tác nhân dùng công cụ: Window/Level, Zoom, Pan, cuộn slice (CT/MR), đo Length/Angle. 5. Panel metadata hiển thị thông tin ca và gợi ý AI (nếu có). |
| **Luồng thay thế** | 2a. Orthanc không có instance → Viewer báo lỗi tải ảnh. 2b. Bệnh nhân xem ca không thuộc hồ sơ mình → từ chối truy cập (403). 5a. Chưa có AI → ẩn hoặc hiển thị *"Đang phân tích…"*. |
| **Ghi chú kỹ thuật** | `dicom.py::get_study_instances`, `get_wado`, `Viewer/index.jsx`. |

**UC08 — Xem báo cáo chẩn đoán**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Xem báo cáo chẩn đoán |
| **Tác nhân chính** | Quản trị viên, Bác sĩ, Bệnh nhân |
| **Mục đích** | Hiển thị nội dung báo cáo và gợi ý AI của một ca chụp. |
| **Mức độ ưu tiên** | Bắt buộc |
| **Điều kiện kích hoạt** | Tác nhân chọn **Báo cáo** từ Worklist, Viewer hoặc kết quả Tìm kiếm. |
| **Điều kiện tiên quyết** | Ca chụp tồn tại; Bệnh nhân chỉ xem ca của mình. |
| **Điều kiện thành công** | Trang báo cáo hiển thị (kết quả mô tả, kết luận, đề nghị, AI); Bệnh nhân chỉ xem, không chỉnh sửa. |
| **Điều kiện thất bại** | Không truy cập được hoặc lỗi tải. |
| **Luồng sự kiện chính** | 1. Hệ thống tải thông tin ca và báo cáo nếu có. 2. Hiển thị kết quả mô tả, kết luận, đề nghị và gợi ý AI. 3. Quản trị viên/Bác sĩ thấy nút **Chỉnh sửa** (UC09); Bệnh nhân chỉ xem. |
| **Luồng thay thế** | 1a. Chưa có báo cáo → Bệnh nhân: *"Đang chờ kết quả"*; Bác sĩ: có thể tạo mới (UC09). |
| **Ghi chú kỹ thuật** | `report.py::get_report`; autosave nháp localStorage `pacs_report_draft_{studyId}` (2s debounce). |

**UC09 — Tạo/Sửa báo cáo**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Tạo/Sửa báo cáo |
| **Tác nhân chính** | Quản trị viên, Bác sĩ |
| **Mục đích** | Ghi nhận kết quả chẩn đoán chính thức và index nội dung cho tìm kiếm/chatbot. |
| **Mức độ ưu tiên** | Bắt buộc |
| **Quan hệ** | `<<extend>>` UC08 |
| **Điều kiện kích hoạt** | Bác sĩ/Admin chọn **Chỉnh sửa** hoặc tạo báo cáo mới trên trang Báo cáo. |
| **Điều kiện tiên quyết** | Đăng nhập Bác sĩ hoặc Admin; ca chụp tồn tại. |
| **Điều kiện thành công** | Báo cáo lưu DB; `studies.status = REPORTED`; embedding và chunk RAG được cập nhật. |
| **Điều kiện thất bại** | Báo cáo không lưu; hiển thị lỗi. |
| **Luồng sự kiện chính** | 1. Hệ thống chuyển form sang chế độ chỉnh sửa. 2. Tác nhân nhập **Kết quả mô tả** và **Kết luận** (bắt buộc), **Đề nghị** (tùy chọn). 3. Nhấn **Lưu**. 4. Hệ thống kiểm tra không để trống findings/conclusion. 5. Ghi mới (`POST`) hoặc cập nhật (`PUT`) bản ghi `diagnostic_reports`. 6. Sinh embedding e5-large; ingest chunk vào kho RAG. 7. Thông báo lưu thành công. |
| **Luồng thay thế** | 4a. Thiếu trường bắt buộc → chặn lưu, highlight lỗi trên form. 3a. Hủy chỉnh sửa → quay chế độ xem (UC08). |
| **Ghi chú kỹ thuật** | `report.py::create_report`, `update_report`; chỉ Quản trị viên/Bác sĩ được ghi; Bệnh nhân chỉ đọc. |

**UC10 — Xuất báo cáo PDF**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Xuất báo cáo PDF |
| **Tác nhân chính** | Quản trị viên, Bác sĩ, Bệnh nhân |
| **Mục đích** | Tạo file PDF tiếng Việt từ báo cáo đã lưu để lưu trữ hoặc in. |
| **Mức độ ưu tiên** | Cao |
| **Điều kiện kích hoạt** | Tác nhân nhấn **Xuất PDF** trên trang Báo cáo. |
| **Điều kiện tiên quyết** | Báo cáo đã tồn tại; Bệnh nhân chỉ xuất ca của mình. |
| **Điều kiện thành công** | File PDF tải về máy người dùng. |
| **Điều kiện thất bại** | Không tạo được PDF; thông báo lỗi. |
| **Luồng sự kiện chính** | 1. Tác nhân nhấn **Xuất PDF**. 2. Hệ thống lấy báo cáo, thông tin bệnh nhân, ca chụp và AI (nếu có). 3. Tạo PDF bằng ReportLab (font DejaVuSans, header bệnh viện). 4. Trình duyệt tải file `application/pdf`. |
| **Luồng thay thế** | 2a. Chưa có báo cáo → báo lỗi 404. |
| **Ghi chú kỹ thuật** | `report.py::export_pdf`, `report.js::exportPdf`. |

**UC11 — Hỏi đáp Chatbot RAG**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Hỏi đáp Chatbot RAG |
| **Tác nhân chính** | Quản trị viên, Bác sĩ |
| **Mục đích** | Tra cứu và hỏi đáp tiếng Việt trên dữ liệu nội bộ (báo cáo, hồ sơ, thống kê, đồ thị quan hệ). |
| **Mức độ ưu tiên** | Cao |
| **Điều kiện kích hoạt** | Tác nhân mở trang **Chat** và gửi câu hỏi (hoặc tải PDF vào phiên chat). |
| **Điều kiện tiên quyết** | Đăng nhập Admin/Bác sĩ; dịch vụ Chatbot (8001) hoạt động. |
| **Điều kiện thành công** | Câu trả lời hiển thị (streaming); lượt hỏi–đáp lưu trong phiên; có thể kèm thẻ ca chụp liên quan. |
| **Điều kiện thất bại** | Không có câu trả lời hoặc lỗi dịch vụ. |
| **Luồng sự kiện chính** | 1. Hệ thống tải danh sách phiên chat hoặc tạo phiên mới khi gửi tin đầu tiên. 2. Tác nhân nhập câu hỏi tiếng Việt. 3. Dịch vụ Chatbot phân loại intent (8 loại: thống kê, timeline, ca tương tự, giải thích, tìm kiếm…). 4. Truy hồi ngữ cảnh: truy vấn SQL/Graph, hybrid search trên embedding, chunk PDF. 5. LLM sinh câu trả lời (ưu tiên Groq → Gemini → Ollama), stream từng đoạn (SSE). 6. Hiển thị câu trả lời và metadata ca liên quan. 7. Lưu tin nhắn vào `chatbot_messages`. |
| **Luồng thay thế** | 3a. Intent mơ hồ → fallback tìm kiếm semantic. 5a. LLM lỗi/timeout → thông báo lỗi hoặc câu trả lời mẫu. 1b. Tải PDF trong phiên → trích xuất và chunk vào embedding (tương tự UC03 cho một file). |
| **Ghi chú kỹ thuật** | FE gọi `chatbot-service` (`Chat/index.jsx`, `api/chat.js`); backend `api/chat.py` + `ChatOrchestrator` tồn tại nhưng **không** là luồng FE mặc định. |

**UC12 — Phân tích ảnh X-quang bằng AI**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Phân tích ảnh X-quang bằng AI |
| **Tác nhân chính** | Hệ thống (tự động); Bác sĩ (xem kết quả) |
| **Mục đích** | Gợi ý sơ bộ bệnh lý ngực trên ảnh CR/DX để hỗ trợ bác sĩ đọc phim. |
| **Mức độ ưu tiên** | Cao |
| **Quan hệ** | `<<include>>` UC01 |
| **Điều kiện kích hoạt** | Tự động sau khi upload DICOM thành công (UC01). |
| **Điều kiện tiên quyết** | File DICOM hợp lệ; mô hình TorchXRayVision DenseNet121 đã nạp. |
| **Điều kiện thành công** | Bản ghi `ai_analysis` lưu 18 nhãn có confidence > 0.5; hiển thị trên Viewer/Báo cáo/PDF. |
| **Điều kiện thất bại** | Không có gợi ý AI; upload vẫn thành công. |
| **Luồng sự kiện chính** | 1. Sau UC01, hệ thống chạy thread nền phân tích byte ảnh. 2. Mô hình `densenet121-res224-all` suy luận multi-label 18 pathology. 3. Lọc nhãn có xác suất > 0.5; dịch tên bệnh sang tiếng Việt. 4. Lưu vào `ai_analysis`. 5. Bác sĩ xem trên trang Báo cáo/Viewer — **chỉ mang tính tham khảo**. |
| **Luồng thay thế** | 2a. Mô hình chưa cài → bỏ qua, `ai_analysis_queued = false`. |
| **Ghi chú kỹ thuật** | `core/ai_analysis.py`, trigger trong `dicom.py::upload_dicom`; API thủ công `POST /api/ai/analyze` (không bắt buộc auth trong code hiện tại). |

**UC13 — Tìm kiếm báo cáo**

| Trường | Nội dung |
|--------|----------|
| **Tên use case** | Tìm kiếm báo cáo |
| **Tác nhân chính** | Quản trị viên, Bác sĩ |
| **Mục đích** | Tra cứu báo cáo theo từ khóa hoặc mô tả lâm sàng (semantic/hybrid). |
| **Mức độ ưu tiên** | Cao |
| **Điều kiện kích hoạt** | Tác nhân mở trang **Tìm kiếm**, nhập truy vấn và nhấn tìm. |
| **Điều kiện tiên quyết** | Đăng nhập Admin/Bác sĩ; có ít nhất một báo cáo đã lưu (để có kết quả). |
| **Điều kiện thành công** | Danh sách báo cáo liên quan hiển thị; tác nhân mở chi tiết hoặc so sánh ca. |
| **Điều kiện thất bại** | Không có kết quả hoặc lỗi tìm kiếm. |
| **Luồng sự kiện chính** | 1. Tác nhân nhập câu hỏi/từ khóa (không để trống). 2. Hệ thống chạy song song: (a) tìm keyword ILIKE trên findings/conclusion/tên BN; (b) pipeline Ask — phân loại PATIENT_LOOKUP hoặc SEMANTIC, hybrid search (dense + BM25 + RRF), top 10. 3. Kiểm tra refusal (câu hỏi nhạy cảm) — có thể từ chối trả lời. 4. Hiển thị thẻ kết quả keyword và RAG. 5. Tác nhân chọn xem Viewer/Báo cáo hoặc **Tóm tắt AI** (gọi Ask với `summarize=true`, Ollama). |
| **Luồng thay thế** | 2a. Embedding chưa sẵn sàng → ưu tiên keyword. 4a. Không có kết quả → gợi ý đổi từ khóa. 5a. Timeout Ask (60s/150s) → hủy và báo lỗi. |
| **Ghi chú kỹ thuật** | `Search/index.jsx`, `search.py`, `ask.py`, `rag_engine.py::hybrid_search`; giới hạn Ask 10 req/phút/IP. |
## 3.4 Biểu đồ hoạt động (Activity Diagram)

> **Ánh xạ UC:** Hình 3.2→UC01, 3.3→UC06, 3.4→UC07, 3.5→UC08, 3.6→UC09, 3.7→UC10, 3.8→UC11, 3.9→UC12, 3.10→UC13, 3.11→UC05, 3.12→UC04, 3.13→UC03, 3.14→UC02.

### 3.4.1 Hoạt động Upload DICOM (UC01)

**Hình 3.2 — Biểu đồ hoạt động: Upload DICOM (UC01)**

```
┌─────────┐
│  Start  │
└────┬────┘
     │
     ▼
┌─────────────────┐
│ Chọn file .dcm  │
└────────┬────────┘
         │
         ▼
    ◇ File hợp lệ?
    │           │
    Không       Có
    │           │
    ▼           ▼
┌────────┐  ┌─────────────────┐
│ Báo    │  │ DicomParser     │
│ lỗi    │  │ .parse()        │
└────────┘  └────────┬────────┘
                     │
                     ▼
                ◇ Đủ PatientID + StudyUID?
                │           │
                Không       Có
                │           │
                ▼           ▼
            ┌────────┐  ┌─────────────────┐
            │ Báo    │  │ Upsert Patient  │
            │ lỗi    │  └────────┬────────┘
            └────────┘           │
                                 ▼
                         ┌─────────────────┐
                         │ OrthancClient   │
                         │ .upload_dicom() │
                         └────────┬────────┘
                                  │
                                  ▼
                         ┌─────────────────┐
                         │ Upsert Study    │
                         └────────┬────────┘
                                  │
                                  ▼
                         ┌─────────────────┐
                         │ Auto-create     │
                         │ patient account │
                         └────────┬────────┘
                                  │
                                  ▼
                         ┌─────────────────┐
                         │ Trigger AI      │
                         │ (background)    │
                         └────────┬────────┘
                                  │
                                  ▼
                              ┌───────┐
                              │  End  │
                              └───────┘
```

### 3.4.2 Hoạt động Xem Worklist (UC06)

**Hình 3.3 — Biểu đồ hoạt động: Xem Worklist (UC06)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Mở trang Worklist    │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ GET /api/worklist    │
│ (filter params)      │
└──────────┬───────────┘
           ▼
     ◇ Có filter?
     │            │
     Có           Không
     │            │
     ▼            │
┌──────────────┐  │
│ Thêm WHERE   │  │
│ (modality/   │  │
│  status/date)│  │
└──────┬───────┘  │
       │          │
       ▼          ▼
┌──────────────────────┐
│ Query PostgreSQL     │
│ JOIN patients,studies│
│ + LIMIT/OFFSET       │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ Hiển thị bảng +      │
│ dashboard stats      │
└──────────┬───────────┘
           ▼
       ┌───────┐
       │  End  │
       └───────┘
```

### 3.4.3 Hoạt động Xem Viewer (UC07)

**Hình 3.4 — Biểu đồ hoạt động: Xem Viewer (UC07)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Click "Xem" / mở     │
│ /viewer/{study_id}   │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ GET /api/dicom/wado  │
└──────────┬───────────┘
           ▼
   ◇ Orthanc online?
   │              │
   Không          Có
   │              │
   ▼              ▼
┌────────┐  ┌──────────────────┐
│ Báo    │  │ Cornerstone.js   │
│ lỗi    │  │ render ảnh       │
└────────┘  └────────┬─────────┘
                     ▼
            ┌──────────────────┐
            │ Hiển thị tools + │
            │ metadata + AI    │
            └────────┬─────────┘
                     ▼
                 ┌───────┐
                 │  End  │
                 └───────┘
```

### 3.4.4 Hoạt động Xem báo cáo (UC08)

**Hình 3.5 — Biểu đồ hoạt động: Xem báo cáo (UC08)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Mở /report/{id}      │
│ GET /api/report/{id} │
└──────────┬───────────┘
           ▼
    ◇ Đã có báo cáo?
    │             │
    Có            Chưa
    │             │
    ▼             ▼
┌────────────┐ ┌──────────────────┐
│ Hiển thị   │ │ Patient:         │
│ findings,  │ │ "Đang chờ KQ"    │
│ conclusion,│ │ Doctor: có thể   │
│ AI (read-  │ │ chuyển UC09      │
│ only)      │ └────────┬─────────┘
└─────┬──────┘          │
      │                 │
      └────────┬────────┘
               ▼
           ┌───────┐
           │  End  │
           └───────┘
```

### 3.4.5 Hoạt động Tạo/Sửa Báo cáo (UC09)

**Hình 3.6 — Biểu đồ hoạt động: Tạo/Sửa Báo cáo (UC09)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Mở trang Report      │
│ GET /api/report/{id} │
└──────────┬───────────┘
           ▼
    ◇ Đã có báo cáo?
    │             │
    Có            Chưa
    │             │
    ▼             ▼
┌────────┐  ┌──────────────────┐
│ View   │  │ Edit mode +      │
│ mode   │  │ hiển thị AI      │
└───┬────┘  └────────┬─────────┘
    │                ▼
    │       ┌──────────────────┐
    │       │ Nhập findings,   │
    │       │ conclusion,      │
    │       │ recommendation   │
    │       └────────┬─────────┘
    │                ▼
    │           ◇ Đủ trường?
    │           │          │
    │           Không      Có
    │           │          │
    │           ▼          ▼
    │      ┌────────┐ ┌──────────────┐
    │      │ Báo    │ │ POST/PUT     │
    │      │ lỗi    │ │ → embedding  │
    │      └────────┘ │ → REPORTED   │
    │                 └──────┬───────┘
    │                        │
    └────────┬───────────────┘
             ▼
         ┌───────┐
         │  End  │
         └───────┘
```

### 3.4.6 Hoạt động Xuất PDF (UC10)

**Hình 3.7 — Biểu đồ hoạt động: Xuất PDF (UC10)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Click "Xuất PDF"     │
│ GET /report/{id}/pdf │
└──────────┬───────────┘
           ▼
   ◇ Font DejaVuSans?
   │              │
   Không          Có
   │              │
   ▼              │
┌──────────────┐  │
│ Fallback     │  │
│ font mặc định│  │
└──────┬───────┘  │
       │          │
       ▼          ▼
┌──────────────────────┐
│ ReportLab sinh PDF   │
│ (BN, findings,       │
│  conclusion, AI)     │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ Trả file + download  │
└──────────┬───────────┘
           ▼
       ┌───────┐
       │  End  │
       └───────┘
```

### 3.4.7 Hoạt động Chat RAG (UC11)

**Hình 3.8 — Biểu đồ hoạt động: Chat RAG (UC11)**

```
┌─────────┐
│  Start  │
└────┬────┘
     │
     ▼
┌─────────────────┐
│ Nhập câu hỏi    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Intent Detection│
│ (8 intents)     │
└────────┬────────┘
         │
         ▼
    ◇ Intent?
    │    │    │    │
    ▼    ▼    ▼    ▼
┌────┐┌────┐┌────┐┌────┐
│stat││recn││time││srch│
│istc││t   ││line││    │
└──┬─┘└──┬─┘└──┬─┘└──┬─┘
   │     │     │     │
   ▼     ▼     ▼     ▼
┌────┐┌────┐┌────┐┌────┐
│glob││get_││pat.││hybr│
│al_q││recn││timl││id_s│
│uery││t   ││ine ││earch│
└──┬─┘└──┬─┘└──┬─┘└──┬─┘
   │     │     │     │
   ▼     ▼     ▼     ▼
┌─────────────────────────┐
│     Build Context       │
└────────────┬────────────┘
             │
             ▼
    ┌─────────────────┐
    │  LLM Generate   │
    │  Groq→Gem→Ollama│
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │  Answer         │
    │  Validation     │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │  Stream SSE     │
    └────────┬────────┘
             │
             ▼
         ┌───────┐
         │  End  │
         └───────┘
```

### 3.4.8 Hoạt động Phân tích AI (UC12)

**Hình 3.9 — Biểu đồ hoạt động: Phân tích AI (UC12)**

```
┌─────────┐
│  Start  │  (auto-trigger sau khi upload DICOM)
└────┬────┘
     ▼
┌──────────────────────┐
│ Background thread:   │
│ analyze_dicom_bytes()│
│ /analyze_series()    │
└──────────┬───────────┘
           ▼
   ◇ TorchXRayVision có?
   │               │
   Không           Có
   │               │
   ▼               ▼
┌────────┐  ┌──────────────────┐
│ Skip + │  │ Preprocess:      │
│ log    │  │ resize 224×224,  │
│ warning│  │ normalize        │
└────────┘  └────────┬─────────┘
                     ▼
            ┌──────────────────┐
            │ DenseNet121      │
            │ inference        │
            │ → 18 scores      │
            └────────┬─────────┘
                     ▼
            ┌──────────────────┐
            │ Filter > 0.5 →   │
            │ translate_disease│
            └────────┬─────────┘
                     ▼
            ┌──────────────────┐
            │ Lưu ai_analysis  │
            └────────┬─────────┘
                     ▼
                 ┌───────┐
                 │  End  │
                 └───────┘
```

### 3.4.9 Hoạt động Search (UC13)

**Hình 3.10 — Biểu đồ hoạt động: Search (UC13)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Nhập query + chọn    │
│ method (hybrid)      │
│ POST /api/search     │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ Encode query → 1024d │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ Dense (≥0.40) +      │
│ BM25 sparse search   │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ RRF fusion (k=60)    │
└──────────┬───────────┘
           ▼
   ◇ Reranker OK?
   │           │
   Không       Có
   │           │
   │           ▼
   │     ┌──────────────┐
   │     │ Cross-encoder│
   │     │ rerank       │
   │     └──────┬───────┘
   │            │
   └─────┬──────┘
         ▼
┌──────────────────────┐
│ Metadata filter +    │
│ hiển thị kết quả+score│
└──────────┬───────────┘
           ▼
       ┌───────┐
       │  End  │
       └───────┘
```

### 3.4.10 Hoạt động Quản trị hệ thống (UC05)

**Hình 3.11 — Biểu đồ hoạt động: Quản trị hệ thống (UC05)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Mở trang Admin       │
└──────────┬───────────┘
           ▼
   ◇ Chọn mục giám sát?
   ┌─────────┬──────────────┬───────────────┬──────────────┐
   ▼         ▼              ▼               ▼              ▼
 Users    DB overview   System info    RAG pipeline   Tác vụ vận hành
 GET      GET            GET            GET            POST test-ocr /
 /admin/  /admin/        /admin/        /admin/        run-migration
 users    db-overview    system         rag-pipeline
   │         │              │               │              │
   └─────────┴──────┬───────┴───────────────┴──────────────┘
                    ▼
          ┌────────────────────┐
          │ Hiển thị kết quả   │
          │ (bảng/biểu đồ/log) │
          └─────────┬──────────┘
                    ▼
                ┌───────┐
                │  End  │
                └───────┘
```

### 3.4.11 Hoạt động Dashboard thống kê (UC04)

**Hình 3.12 — Biểu đồ hoạt động: Dashboard thống kê (UC04)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Mở Admin → Dashboard │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ GET /api/stats/summary│
│ + worklist/stats     │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ Tính tổng patients/  │
│ studies/reports      │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ Phân bố modality +   │
│ status               │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ Hiển thị cards +     │
│ biểu đồ              │
└──────────┬───────────┘
           ▼
       ┌───────┐
       │  End  │
       └───────┘
```

### 3.4.12 Hoạt động Import PDF (UC03)

**Hình 3.13 — Biểu đồ hoạt động: Import PDF (UC03)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Chọn file PDF + upload│
└──────────┬───────────┘
           ▼
   ◇ Có text layer?
   │              │
   Có             Không
   │              │
   ▼              ▼
┌──────────┐ ┌──────────────┐
│ PyMuPDF  │ │ Tesseract OCR│
│ extract  │ │ (scan)       │
└────┬─────┘ └──────┬───────┘
     │              │
     └──────┬───────┘
            ▼
    ◇ Trích được text?
    │              │
    Không          Có
    │              │
    ▼              ▼
┌────────┐  ┌──────────────┐
│ Báo    │  │ Chunk        │
│ lỗi    │  │ (512/64) →   │
│        │  │ encode →     │
│        │  │ lưu chunks   │
└────────┘  └──────┬───────┘
                   ▼
               ┌───────┐
               │  End  │
               └───────┘
```

### 3.4.13 Hoạt động Xóa Study (UC02)

**Hình 3.14 — Biểu đồ hoạt động: Xóa Study (UC02)**

```
┌─────────┐
│  Start  │
└────┬────┘
     ▼
┌──────────────────────┐
│ Click "Xóa" trên     │
│ Worklist             │
└──────────┬───────────┘
           ▼
    ◇ Xác nhận?
    │          │
    Không      Có
    │          │
    ▼          ▼
┌────────┐ ┌──────────────────┐
│ Hủy    │ │ DELETE /worklist │
│        │ │ /{study_id}      │
└────────┘ └────────┬─────────┘
                    ▼
           ┌──────────────────┐
           │ Cascade delete:  │
           │ ai_analysis →    │
           │ chunks → reports │
           │ → studies        │
           └────────┬─────────┘
                    ▼
            ◇ Orthanc OK?
            │           │
            404         OK
            │           │
            ▼           ▼
       ┌────────┐ ┌──────────────┐
       │ Log    │ │ Xóa trên     │
       │ warning│ │ Orthanc      │
       └───┬────┘ └──────┬───────┘
           └──────┬──────┘
                  ▼
              ┌───────┐
              │  End  │
              └───────┘
```

## 3.5 Biểu đồ lớp phân tích (Class Diagram)

### 3.5.1 Các lớp chính

**Hình 3.15 — Biểu đồ lớp phân tích**

```
┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                       User                                  │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - username: string (unique)                                  │
│ - password_hash: string (bcrypt)                             │
│ - full_name: string                                          │
│ - role: enum(admin,doctor,patient) * — đồ án 3 vai trò; DB có thể còn technician (legacy)
│ - is_active: boolean                                         │
│ - must_change_password: boolean                              │
│ - linked_patient_id: int (FK → patients)                     │
├─────────────────────────────────────────────────────────────┤
│ + AuthUtils.verify_password(): boolean                       │
│ + AuthUtils.create_access_token(): string                    │
│ + AuthUtils.get_current_user(): User                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                      Patient                                │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - patient_id: string (unique)                                │
│ - full_name: string                                          │
│ - birth_date: date                                           │
│ - gender: char (M/F)                                         │
│ - phone: string                                              │
│ - address: text                                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                       Study                                 │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - study_uid: string (unique)                                 │
│ - patient_id: int (FK → patients)                            │
│ - study_date: date                                           │
│ - modality: enum(CR,CT,MR,US,DX,MG)                         │
│ - body_part: string                                          │
│ - status: enum(PENDING,REPORTED,VERIFIED)                    │
│ - technician_id: int (FK → users)                            │
│ - orthanc_id: string                                         │
│ - num_instances: int                                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                 DiagnosticReport                             │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - study_id: int (FK, unique)                                 │
│ - doctor_id: int (FK → users)                                │
│ - findings: text                                             │
│ - conclusion: text                                           │
│ - recommendation: text                                       │
│ - embedding: vector(1024)                                    │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                    AIAnalysis                                │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - patient_id: varchar(100)                                   │
│ - study_id: int                                              │
│ - findings: jsonb                                            │
│ - predictions: jsonb                                         │
│ - confidence: float                                          │
│ - model_version: varchar(100)                                │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    <<service>>                               │
│                    RAGEngine                                 │
├─────────────────────────────────────────────────────────────┤
│ - embedding_model: EmbeddingModel                            │
│ - bm25_cache: dict                                           │
├─────────────────────────────────────────────────────────────┤
│ + keyword_search(query, limit): List                         │
│ + dense_search(query, limit, threshold): List                │
│ + sparse_search(query, limit): List                          │
│ + hybrid_search(query, limit): List                          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    <<service>>                               │
│                 AIAnalysisService                            │
├─────────────────────────────────────────────────────────────┤
│ - model: DenseNet121 (singleton)                             │
│ - model_name: "densenet121-res224-all"                       │
├─────────────────────────────────────────────────────────────┤
│ + analyze_single_image(dicom_path): dict                     │
│ + analyze_dicom_bytes(bytes): dict                           │
│ + analyze_dicom_series(dicom_path): dict                     │
│ + store_ai_results(conn, data): void                         │
│ + translate_disease(en_name): string                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    <<service>>                               │
│                 DicomParser                                  │
├─────────────────────────────────────────────────────────────┤
│ + parse(file_bytes): dict                                    │
│ + extract_report_text(dicom_path): string                    │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    <<service>>                               │
│                 OrthancClient                                │
├─────────────────────────────────────────────────────────────┤
│ + upload_dicom(file_bytes): dict                             │
│ + get_study(study_id): dict                                  │
│ + delete_study(orthanc_id): boolean                          │
└─────────────────────────────────────────────────────────────┘
```

## 3.6 Biểu đồ tuần tự (Sequence Diagram)

### 3.6.1 Tuần tự Upload DICOM (UC01)

**Hình 3.16 — Biểu đồ tuần tự: Upload DICOM (UC01)**

```
Admin         Frontend      Backend       PostgreSQL     Orthanc      AI Model
    │            │              │              │            │            │
    │─Upload────▶│              │              │            │            │
    │            │─POST /upload─▶│              │            │            │
    │            │              │─DicomParser  │            │            │
    │            │              │ .parse()     │            │            │
    │            │              │              │            │            │
    │            │              │─INSERT ptnt──▶│            │            │
    │            │              │◀─patient_id───│            │            │
    │            │              │              │            │            │
    │            │              │─OrthancClient│            │            │
    │            │              │ .upload()────▶│            │            │
    │            │              │◀─orthanc_id──│            │            │
    │            │              │              │            │            │
    │            │              │─INSERT study─▶│            │            │
    │            │              │◀─study_id────│            │            │
    │            │              │              │            │            │
    │            │              │─INSERT user──▶│            │            │
    │            │              │              │            │            │
    │            │◀─{study_id}──│              │            │            │
    │◀─Refresh───│              │              │            │            │
    │            │              │              │            │            │
    │            │              │──────────────Background────────────────│
    │            │              │              │            │─analyze()──▶│
    │            │              │              │            │◀─results────│
    │            │              │─INSERT ai────▶│            │            │
```

### 3.6.2 Tuần tự Xem Worklist (UC06)

**Hình 3.17 — Biểu đồ tuần tự: Xem Worklist (UC06)**

```
User          Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Mở Worklist─▶│              │              │
  │              │─GET /worklist▶│              │
  │              │  (filter)     │              │
  │              │              │─SELECT JOIN──▶│
  │              │              │  patients,    │
  │              │              │  studies,     │
  │              │              │  reports      │
  │              │              │◀─rows────────│
  │              │              │─stats query──▶│
  │              │              │◀─counts──────│
  │              │◀─list+stats──│              │
  │◀─Hiển thị───│              │              │
```

### 3.6.3 Tuần tự Xem Viewer (UC07)

**Hình 3.18 — Biểu đồ tuần tự: Xem Viewer (UC07)**

```
User          Frontend      Backend       Orthanc
  │              │              │              │
  │─Click Xem───▶│              │              │
  │              │─GET /dicom/──▶│              │
  │              │  wado         │              │
  │              │              │─fetch DICOM──▶│
  │              │              │◀─dicom bytes─│
  │              │◀─stream──────│              │
  │              │─render        │              │
  │              │ (Cornerstone) │              │
  │◀─Hiển thị───│              │              │
  │  ảnh + tools  │              │              │
```

### 3.6.4 Tuần tự Xem báo cáo (UC08)

**Hình 3.19 — Biểu đồ tuần tự: Xem báo cáo (UC08)**

```
User          Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Mở Report───▶│              │              │
  │              │─GET /report/─▶│              │
  │              │  {study_id}   │              │
  │              │              │─SELECT report▶│
  │              │              │◀─data────────│
  │              │◀─report JSON─│              │
  │              │─render readonly              │
  │◀─Hiển thị───│  (Patient) hoặc             │
  │  findings +  │  nút Edit (Doctor)          │
  │  AI results  │              │              │
```

### 3.6.5 Tuần tự Tạo/Sửa Báo cáo (UC09)

**Hình 3.20 — Biểu đồ tuần tự: Tạo/Sửa Báo cáo (UC09)**

```
Doctor        Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Nhập+Lưu────▶│              │              │
  │              │─POST/PUT─────▶│              │
  │              │  /api/report  │              │
  │              │              │─encode        │
  │              │              │ embedding     │
  │              │              │ (1024d)       │
  │              │              │─INSERT/UPDATE▶│
  │              │              │  report +     │
  │              │              │  embedding    │
  │              │              │─UPDATE study─▶│
  │              │              │  status=      │
  │              │              │  REPORTED     │
  │              │◀─success─────│              │
  │◀─Hiển thị───│              │              │
```

### 3.6.6 Tuần tự Xuất PDF (UC10)

**Hình 3.21 — Biểu đồ tuần tự: Xuất PDF (UC10)**

```
User          Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Click PDF───▶│              │              │
  │              │─GET /report/─▶│              │
  │              │  {id}/pdf     │              │
  │              │              │─SELECT report▶│
  │              │              │◀─data────────│
  │              │              │─ReportLab     │
  │              │              │ render PDF    │
  │              │              │ (DejaVuSans)  │
  │              │◀─PDF file────│              │
  │◀─Download───│              │              │
```

### 3.6.7 Tuần tự Chat RAG (UC11)

**Hình 3.22 — Biểu đồ tuần tự: Chat RAG (UC11)**

```
User          Frontend      Chatbot Svc    PostgreSQL     LLM API
  │              │              │              │              │
  │─Nhập hỏi────▶│              │              │              │
  │              │─POST /chat───▶│              │              │
  │              │  (SSE)        │              │              │
  │              │              │              │              │
  │              │              │─Intent detect─│              │
  │              │              │◀─intent──────│              │
  │              │              │              │              │
  │              │              │─build_context─│              │
  │              │              │  (hybrid_search│             │
  │              │              │   /global_query│             │
  │              │              │   /local_query)│             │
  │              │              │◀─context─────│              │
  │              │              │              │              │
  │              │              │─ask_llm      │              │
  │              │              │  _stream()───▶│              │
  │              │              │◀─stream──────│──────────────│
  │              │              │              │              │
  │              │              │─answer_valid──│              │
  │              │              │              │              │
  │              │◀─SSE chunks──│              │              │
  │◀─Display────│              │              │              │
```

### 3.6.8 Tuần tự Phân tích AI (UC12)

**Hình 3.23 — Biểu đồ tuần tự: Phân tích AI (UC12)**

```
Backend(bg)        AI Model          PostgreSQL
   │                  │                  │
   │─analyze_dicom───▶│                  │
   │  _bytes()        │                  │
   │                  │─preprocess        │
   │                  │ (resize,norm)     │
   │                  │─DenseNet121       │
   │                  │ inference         │
   │                  │◀─18 scores        │
   │◀─predictions─────│                  │
   │─filter>0.5 +      │                  │
   │ translate_disease │                  │
   │─INSERT ai_analysis──────────────────▶│
```

### 3.6.9 Tuần tự Search (UC13)

**Hình 3.24 — Biểu đồ tuần tự: Search (UC13)**

```
Doctor        Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Nhập query──▶│              │              │
  │              │─POST /search─▶│              │
  │              │              │─encode query  │
  │              │              │ → 1024d       │
  │              │              │─dense search─▶│
  │              │              │─bm25 search──▶│
  │              │              │◀─candidates──│
  │              │              │─RRF (k=60) +  │
  │              │              │ rerank        │
  │              │◀─results─────│              │
  │◀─Hiển thị───│              │              │
  │  + score      │              │              │
```

### 3.6.10 Tuần tự Quản trị hệ thống (UC05)

**Hình 3.25 — Biểu đồ tuần tự: Quản trị hệ thống (UC05)**

```
Admin         Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Mở Admin────▶│              │              │
  │              │─GET /admin/──▶│              │
  │              │  users        │─SELECT──────▶│
  │              │              │◀─rows────────│
  │              │◀─users───────│              │
  │              │─GET /admin/──▶│              │
  │              │  db-overview  │─SELECT meta─▶│
  │              │              │◀─stats───────│
  │              │◀─overview────│              │
  │◀─Bảng/biểu──│              │              │
  │  đồ/log      │              │              │
```

### 3.6.11 Tuần tự Dashboard thống kê (UC04)

**Hình 3.26 — Biểu đồ tuần tự: Dashboard thống kê (UC04)**

```
Admin         Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Mở Dashboard▶│              │              │
  │              │─GET /stats/──▶│              │
  │              │  summary      │              │
  │              │              │─aggregate────▶│
  │              │              │  (COUNT,      │
  │              │              │   GROUP BY)   │
  │              │              │◀─counts──────│
  │              │◀─stats───────│              │
  │◀─Cards+charts│              │              │
```

### 3.6.12 Tuần tự Import PDF (UC03)

**Hình 3.27 — Biểu đồ tuần tự: Import PDF (UC03)**

```
User          Frontend      Backend       PostgreSQL
  │              │              │              │
  │─Chọn PDF────▶│              │              │
  │              │─POST /upload─▶│              │
  │              │              │─PyMuPDF/OCR   │
  │              │              │ extract text  │
  │              │              │─chunk(512/64) │
  │              │              │─encode        │
  │              │              │ embeddings    │
  │              │              │─INSERT docs──▶│
  │              │              │ + chunks      │
  │              │◀─doc_id+chunks│              │
  │◀─Thông báo──│              │              │
```

### 3.6.13 Tuần tự Xóa Study (UC02)

**Hình 3.28 — Biểu đồ tuần tự: Xóa Study (UC02)**

```
Admin       Frontend     Backend      PostgreSQL    Orthanc
  │            │             │             │            │
  │─Xóa+xác────▶│             │             │            │
  │  nhận       │             │             │            │
  │            │─DELETE──────▶│             │            │
  │            │ /worklist/{id}│             │            │
  │            │             │─cascade─────▶│            │
  │            │             │ delete       │            │
  │            │             │ (ai→chunks→  │            │
  │            │             │  reports→    │            │
  │            │             │  studies)    │            │
  │            │             │─delete_study──────────────▶│
  │            │             │◀─ok/404───────────────────│
  │            │◀─success────│             │            │
  │◀─Refresh──│             │             │            │
```

## 3.7 Biểu đồ lớp thiết kế (Design Class Diagram — ECB)

Mô hình **Entity–Control–Boundary**: mỗi Use Case có biểu đồ lớp thiết kế riêng (`<<boundary>> Form_*`, `<<control>> ctrl_*`, `<<entity>>` / `<<service>> Ent_*`). Attribute/method bám `backend-v2` + `frontend-react` (`docs/diagrams/ecb_design_data.py`).

**Làm hình:** mở `.mdj` trong StarUML → Export PNG → chèn Word.

**Regenerate:** `python docs/diagrams/staruml/generate_ecb_mdj.py --all`

### Bảng 3.2 — Ánh xạ Hình 3.29–3.40 ↔ UC ↔ File StarUML

| Hình | UC | Tên | File StarUML |
|------|-----|-----|--------------|
| 3.29 | UC01 | Upload DICOM | `docs/diagrams/staruml/Hinh_3.29_UC01_Upload_DICOM.mdj` |
| 3.30 | UC02 | Xóa Study | `docs/diagrams/staruml/Hinh_3.30_UC02_Xoa_Study.mdj` |
| 3.31 | UC03 | Import PDF | `docs/diagrams/staruml/Hinh_3.31_UC03_Import_PDF.mdj` |
| 3.32 | UC05 | Quản trị hệ thống | `docs/diagrams/staruml/Hinh_3.32_UC05_Quan_tri.mdj` |
| 3.33 | UC06 | Xem Worklist | `docs/diagrams/staruml/Hinh_3.33_UC06_Worklist.mdj` |
| 3.34 | UC07 | Xem Viewer | `docs/diagrams/staruml/Hinh_3.34_UC07_Viewer.mdj` |
| 3.35 | UC08 | Xem báo cáo | `docs/diagrams/staruml/Hinh_3.35_UC08_Xem_bao_cao.mdj` |
| 3.36 | UC09 | Tạo/Sửa báo cáo | `docs/diagrams/staruml/Hinh_3.36_UC09_Tao_Sua_bao_cao.mdj` |
| 3.37 | UC10 | Xuất PDF | `docs/diagrams/staruml/Hinh_3.37_UC10_Xuat_PDF.mdj` |
| 3.38 | UC11 | Chat RAG | `docs/diagrams/staruml/Hinh_3.38_UC11_Chat_RAG.mdj` |
| 3.39 | UC12 | Phân tích AI | `docs/diagrams/staruml/Hinh_3.39_UC12_Phan_tich_AI.mdj` |
| 3.40 | UC13 | Tìm kiếm | `docs/diagrams/staruml/Hinh_3.40_UC13_Tim_kiem.mdj` |

### Quy ước đặt tên lớp (đồng bộ biểu đồ tuần tự §3.6)

| Stereotype | Tiền tố | Ví dụ | Mã nguồn |
|------------|---------|-------|----------|
| boundary | Form_ | Form_Chat | frontend-react/src/pages/* |
| control | ctrl_ | ctrl_ChatRAG | backend-v2/api/*.py |
| control | ctrl_ | ctrl_ChatOrchestrator | backend-v2/core/chat_orchestrator.py |
| entity | Ent_ | Ent_RagSession | PostgreSQL |
| service | Ent_ | Ent_RAGEngine | backend-v2/core/*.py |

### 3.7.1 UC01 — Upload DICOM (Hình 3.29)

**Hình 3.29 — Biểu đồ lớp thiết kế: Upload DICOM (UC01)**

File: `docs/diagrams/staruml/Hinh_3.29_UC01_Upload_DICOM.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_UploadDicom | <<boundary>> | + file: File | + handleUpload() / + handleFile() |
| ctrl_UploadDicom | <<control>> | — | + upload_dicom() |
| Ent_Patient | <<entity>> | + id: int / + patient_id: String / + full_name: String / + birth_date: Date / + gender: char | — |
| Ent_Study | <<entity>> | + id: int / + study_uid: String / + patient_id: int / + modality: String / + status: String / + orthanc_id: String | — |
| Ent_User | <<entity>> | + id: int / + username: String / + role: String / + linked_patient_id: int | — |
| Ent_DicomParser | <<service>> | — | + parse() / + extract_report_text() |
| Ent_OrthancClient | <<service>> | — | + upload_dicom() / + find_study_by_uid() |

Quan hệ: Form_UploadDicom → ctrl_UploadDicom, ctrl_UploadDicom → Ent_Patient, ctrl_UploadDicom → Ent_Study, ctrl_UploadDicom → Ent_User, ctrl_UploadDicom → Ent_DicomParser, ctrl_UploadDicom → Ent_OrthancClient.

### 3.7.2 UC02 — Xóa Study (Hình 3.30)

**Hình 3.30 — Biểu đồ lớp thiết kế: Xóa Study (UC02)**

File: `docs/diagrams/staruml/Hinh_3.30_UC02_Xoa_Study.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_Worklist | <<boundary>> | + study_id: int | + handleDelete() |
| ctrl_XoaStudy | <<control>> | — | + delete_study() |
| Ent_Study | <<entity>> | + id: int / + study_uid: String / + orthanc_id: String | — |
| Ent_DiagnosticReport | <<entity>> | + id: int / + study_id: int | — |
| Ent_AIAnalysis | <<entity>> | + id: int / + study_id: int / + findings: JSONB | — |
| Ent_OrthancClient | <<service>> | — | + delete_study() |

Quan hệ: Form_Worklist → ctrl_XoaStudy, ctrl_XoaStudy → Ent_Study, ctrl_XoaStudy → Ent_DiagnosticReport, ctrl_XoaStudy → Ent_AIAnalysis, ctrl_XoaStudy → Ent_OrthancClient.

### 3.7.3 UC03 — Import PDF (Hình 3.31)

**Hình 3.31 — Biểu đồ lớp thiết kế: Import PDF (UC03)**

File: `docs/diagrams/staruml/Hinh_3.31_UC03_Import_PDF.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_ImportPDF | <<boundary>> | + file: File / + session_id: int | + handleUploadPDF() |
| ctrl_ImportPDF | <<control>> | — | + upload_file() |
| Ent_RagDocument | <<entity>> | + id: int / + filename: String / + file_type: String / + user_id: int / + session_id: int / + total_chunks: int | — |
| Ent_RagDocumentChunk | <<entity>> | + id: int / + document_id: int / + chunk_index: int / + embedding: vector(1024) | — |
| Ent_DocumentIngestion | <<service>> | — | + ingest_document() / + _extract_text() / + _chunk_text() / + _store_document() |

Quan hệ: Form_ImportPDF → ctrl_ImportPDF, ctrl_ImportPDF → Ent_DocumentIngestion, Ent_DocumentIngestion → Ent_RagDocument, Ent_DocumentIngestion → Ent_RagDocumentChunk.

### 3.7.4 UC04 — Dashboard thống kê

**Không có Hình trong dải 3.29–3.40.** UC04 gom thống kê trên trang Admin; không tách lớp Form/ctrl/Ent riêng mà tái sử dụng thiết kế quản trị và worklist.

| Thành phần | Stereotype | Mã nguồn / API |
|------------|------------|----------------|
| Form_QuanTri (tab Dashboard) | <<boundary>> | `frontend-react/src/pages/Admin/index.jsx` |
| ctrl_Worklist | <<control>> | `get_dashboard_stats()` — `GET /api/worklist/stats/dashboard` |
| ctrl_QuanTri | <<control>> | `GET /api/stats/summary`, `GET /api/stats/by-modality` |
| Ent_Study, Ent_Patient, Ent_DiagnosticReport | <<entity>> | Truy vấn COUNT / GROUP BY trên PostgreSQL |

Tham chiếu luồng: **Hình 3.12** (Activity), **Hình 3.26** (Sequence).

### 3.7.5 UC05 — Quản trị hệ thống (Hình 3.32)

**Hình 3.32 — Biểu đồ lớp thiết kế: Quản trị hệ thống (UC05)**

File: `docs/diagrams/staruml/Hinh_3.32_UC05_Quan_tri.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_QuanTri | <<boundary>> | + activeTab: String | + handleUpload() |
| ctrl_QuanTri | <<control>> | — | + get_users() / + get_system_info() / + get_rag_pipeline() / + get_pipeline_logs() / + get_db_overview() / + run_migration_endpoint() |
| Ent_User | <<entity>> | + id: int / + username: String / + role: String / + is_active: bool | — |
| Ent_RagPipelineLog | <<entity>> | + id: int / + action: String / + status: String / + user_id: int / + duration_ms: int | — |
| Ent_PipelineLogger | <<service>> | — | + log_pipeline() / + get_pipeline_logs() |

Quan hệ: Form_QuanTri → ctrl_QuanTri, ctrl_QuanTri → Ent_User, ctrl_QuanTri → Ent_RagPipelineLog, ctrl_QuanTri → Ent_PipelineLogger.

### 3.7.6 UC06 — Xem Worklist (Hình 3.33)

**Hình 3.33 — Biểu đồ lớp thiết kế: Xem Worklist (UC06)**

File: `docs/diagrams/staruml/Hinh_3.33_UC06_Worklist.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_Worklist | <<boundary>> | + date: String / + modality: String / + status: String / + patient_search: String / + page: int | + fetchData() |
| ctrl_Worklist | <<control>> | — | + get_worklist() / + get_dashboard_stats() / + get_study_detail() |
| Ent_Study | <<entity>> | + id: int / + modality: String / + status: String / + study_date: Date / + patient_id: int | — |
| Ent_Patient | <<entity>> | + id: int / + patient_id: String / + full_name: String | — |

Quan hệ: Form_Worklist → ctrl_Worklist, ctrl_Worklist → Ent_Study, ctrl_Worklist → Ent_Patient.

### 3.7.7 UC07 — Xem Viewer (Hình 3.34)

**Hình 3.34 — Biểu đồ lớp thiết kế: Xem Viewer (UC07)**

File: `docs/diagrams/staruml/Hinh_3.34_UC07_Viewer.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_Viewer | <<boundary>> | + study_id: int / + instances: String[] / + currentIdx: int | + initCornerstone() / + activateTool() / + applyWlPreset() |
| ctrl_Viewer | <<control>> | — | + get_study_instances() / + get_wado() |
| Ent_Study | <<entity>> | + id: int / + orthanc_id: String / + num_instances: int | — |
| Ent_OrthancClient | <<service>> | — | + get_study_instances() / + get_instance_file() / + get_instance_parent_study() |

Quan hệ: Form_Viewer → ctrl_Viewer, ctrl_Viewer → Ent_Study, ctrl_Viewer → Ent_OrthancClient.

### 3.7.8 UC08 — Xem báo cáo (Hình 3.35)

**Hình 3.35 — Biểu đồ lớp thiết kế: Xem báo cáo (UC08)**

File: `docs/diagrams/staruml/Hinh_3.35_UC08_Xem_bao_cao.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_XemBaoCao | <<boundary>> | + study_id: int / + findings: String / + conclusion: String | — |
| ctrl_XemBaoCao | <<control>> | — | + get_report() |
| Ent_DiagnosticReport | <<entity>> | + id: int / + study_id: int / + findings: Text / + conclusion: Text / + recommendation: Text | — |
| Ent_AIAnalysis | <<entity>> | + findings: JSONB / + predictions: JSONB / + confidence: float / + model_version: String | — |

Quan hệ: Form_XemBaoCao → ctrl_XemBaoCao, ctrl_XemBaoCao → Ent_DiagnosticReport, ctrl_XemBaoCao → Ent_AIAnalysis.

### 3.7.9 UC09 — Tạo/Sửa báo cáo (Hình 3.36)

**Hình 3.36 — Biểu đồ lớp thiết kế: Tạo/Sửa báo cáo (UC09)**

File: `docs/diagrams/staruml/Hinh_3.36_UC09_Tao_Sua_bao_cao.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_TaoSuaBaoCao | <<boundary>> | + study_id: int / + findings: String / + conclusion: String / + recommendation: String / + reportId: int | + handleSave() |
| ctrl_TaoSuaBaoCao | <<control>> | + body: ReportRequest | + create_report() / + update_report() |
| Ent_DiagnosticReport | <<entity>> | + id: int / + study_id: int / + embedding: vector(1024) | — |
| Ent_Study | <<entity>> | + id: int / + status: String | — |
| Ent_EmbeddingModel | <<service>> | — | + encode() / + make_report_text() |

Quan hệ: Form_TaoSuaBaoCao → ctrl_TaoSuaBaoCao, ctrl_TaoSuaBaoCao → Ent_DiagnosticReport, ctrl_TaoSuaBaoCao → Ent_Study, ctrl_TaoSuaBaoCao → Ent_EmbeddingModel.

### 3.7.10 UC10 — Xuất PDF (Hình 3.37)

**Hình 3.37 — Biểu đồ lớp thiết kế: Xuất PDF (UC10)**

File: `docs/diagrams/staruml/Hinh_3.37_UC10_Xuat_PDF.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_XuatPDF | <<boundary>> | + study_id: int | + handleExportPdf() |
| ctrl_XuatPDF | <<control>> | — | + export_pdf() |
| Ent_DiagnosticReport | <<entity>> | + findings: Text / + conclusion: Text / + recommendation: Text / + report_date: Timestamp | — |

Quan hệ: Form_XuatPDF → ctrl_XuatPDF, ctrl_XuatPDF → Ent_DiagnosticReport.

### 3.7.11 UC11 — Chat RAG (Hình 3.38)

**Hình 3.38 — Biểu đồ lớp thiết kế: Chat RAG (UC11)**

File: `docs/diagrams/staruml/Hinh_3.38_UC11_Chat_RAG.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_Chat | <<boundary>> | + message: String / + session_id: int / + pdf_text: String | + handleSendMessage() / + handleNewSession() / + handleUploadPDF() |
| ctrl_ChatRAG | <<control>> | — | + create_session() / + list_sessions() / + send_message() / + upload_file() |
| ctrl_ChatOrchestrator | <<control>> | + classifier: IntentClassifier | + process_message() / + _rewrite_query() / + _route_to_handler() / + _save_turn() |
| Ent_RagSession | <<entity>> | + id: int / + user_id: int / + title: String | — |
| Ent_RagTurn | <<entity>> | + session_id: int / + turn_number: int / + question: Text / + answer: Text / + intent: String / + report_ids: int[] | — |
| Ent_RAGEngine | <<service>> | — | + keyword_search() / + dense_search() / + hybrid_search() |

Quan hệ: Form_Chat → ctrl_ChatRAG, ctrl_ChatRAG → ctrl_ChatOrchestrator, ctrl_ChatOrchestrator → Ent_RagSession, ctrl_ChatOrchestrator → Ent_RagTurn, ctrl_ChatOrchestrator → Ent_RAGEngine.

### 3.7.12 UC12 — Phân tích AI (Hình 3.39)

**Hình 3.39 — Biểu đồ lớp thiết kế: Phân tích AI (UC12)**

File: `docs/diagrams/staruml/Hinh_3.39_UC12_Phan_tich_AI.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| ctrl_PhanTichAI | <<control>> | — | + ai_status() / + analyze_study() / + analyze_batch() / + get_ai_results() / + run_ai_analysis_task() |
| Ent_AIAnalysis | <<entity>> | + id: int / + patient_id: String / + study_id: int / + findings: JSONB / + predictions: JSONB / + confidence: float | — |
| Ent_Study | <<entity>> | + id: int / + orthanc_id: String / + modality: String | — |
| Ent_AIAnalysisService | <<service>> | — | + analyze_dicom_bytes() / + analyze_dicom_series() / + store_ai_results() |
| Ent_OrthancClient | <<service>> | — | + get_study_instances() / + get_instance_file() |

Quan hệ: ctrl_PhanTichAI → Ent_AIAnalysis, ctrl_PhanTichAI → Ent_Study, ctrl_PhanTichAI → Ent_AIAnalysisService, Ent_AIAnalysisService → Ent_OrthancClient.

### 3.7.13 UC13 — Tìm kiếm (Hình 3.40)

**Hình 3.40 — Biểu đồ lớp thiết kế: Tìm kiếm (UC13)**

File: `docs/diagrams/staruml/Hinh_3.40_UC13_Tim_kiem.mdj`

| Lớp | Stereotype | Thuộc tính | Phương thức |
|-----|------------|------------|-------------|
| Form_TimKiem | <<boundary>> | + query: String | + handleSearch() |
| ctrl_TimKiem | <<control>> | + body: SearchRequest | + search_keyword() / + search_reports() |
| Ent_DiagnosticReport | <<entity>> | + id: int / + findings: Text / + conclusion: Text / + embedding: vector(1024) | — |
| Ent_RAGEngine | <<service>> | — | + keyword_search() / + dense_search() / + hybrid_search() |

Quan hệ: Form_TimKiem → ctrl_TimKiem, ctrl_TimKiem → Ent_DiagnosticReport, ctrl_TimKiem → Ent_RAGEngine.

## 3.8 Thiết kế cơ sở dữ liệu

Hệ quản trị cơ sở dữ liệu: **PostgreSQL 16** kết hợp extension **pgvector** (lưu và tìm kiếm vector embedding 1024 chiều ngay trong CSDL quan hệ). Toàn hệ thống gồm **14 bảng**.

### 3.8.1 Biểu đồ thực thể quan hệ

*Hình 3.43 — Biểu đồ thực thể quan hệ (ERD)*

**File:** `docs/diagrams/Hinh_3.43_ERD_final.png` (sinh từ schema thật: `init_db.sql` + auto-migration + chatbot-service; chèn trực tiếp vào Word).

Biểu đồ gồm **14 bảng**, nhóm theo 4 miền (PACS, RAG backend, tài liệu ingestion, chatbot). Đường liền nét = FK trong PostgreSQL (13 quan hệ); đường nét đứt = quan hệ logic `ai_analysis.study_id → studies` (chỉ có index, không khai báo `REFERENCES`).

**Regenerate:** `python docs/diagrams/generate_erd_png.py`

### 3.8.2 Thiết kế cơ sở dữ liệu

*Bảng 3.3 — Mô tả bảng "patients"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| patient_id | VARCHAR(50) | Mã bệnh nhân (UNIQUE) |
| full_name | VARCHAR(100) | Họ tên bệnh nhân |
| birth_date | DATE | Ngày sinh |
| gender | CHAR(1) | Giới tính (M/F) |
| phone | VARCHAR(20) | Số điện thoại |
| address | TEXT | Địa chỉ |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.4 — Mô tả bảng "users"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| username | VARCHAR(50) | Tên đăng nhập (UNIQUE) |
| password_hash | VARCHAR(255) | Mật khẩu đã băm (BCrypt) |
| full_name | VARCHAR(100) | Họ tên |
| role | VARCHAR(20) | Vai trò (admin/doctor/patient) |
| is_active | BOOLEAN | Trạng thái hoạt động |
| must_change_password | BOOLEAN | Bắt buộc đổi mật khẩu lần đầu |
| linked_patient_id | INT | Khoá ngoại → patients (tài khoản bệnh nhân) |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.5 — Mô tả bảng "studies"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| study_uid | VARCHAR(200) | DICOM StudyInstanceUID (UNIQUE) |
| patient_id | INT | Khoá ngoại → patients |
| study_date | DATE | Ngày chụp |
| modality | VARCHAR(10) | Loại ảnh (CR/CT/MR/US/DX/MG) |
| body_part | VARCHAR(50) | Bộ phận chụp |
| description | TEXT | Mô tả ca chụp |
| status | VARCHAR(20) | Trạng thái (PENDING/REPORTED/VERIFIED) |
| technician_id | INT | Khoá ngoại → users (người upload) |
| orthanc_id | VARCHAR(200) | Mã study trên Orthanc |
| num_instances | INT | Số ảnh trong ca |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.6 — Mô tả bảng "diagnostic_reports"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| study_id | INT | Khoá ngoại → studies (UNIQUE, 1 ca 1 báo cáo) |
| doctor_id | INT | Khoá ngoại → users (bác sĩ viết) |
| findings | TEXT | Mô tả tổn thương |
| conclusion | TEXT | Kết luận |
| recommendation | TEXT | Khuyến nghị |
| report_date | TIMESTAMP | Thời điểm tạo báo cáo |
| embedding | vector(1024) | Vector ngữ nghĩa (e5-large) |
| created_at | TIMESTAMP | Thời gian tạo |
| updated_at | TIMESTAMP | Thời gian cập nhật |

*Bảng 3.7 — Mô tả bảng "refresh_tokens"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| user_id | INT | Khoá ngoại → users (ON DELETE CASCADE) |
| token_hash | VARCHAR(255) | Băm refresh token (UNIQUE) |
| expires_at | TIMESTAMPTZ | Thời điểm hết hạn |
| revoked | BOOLEAN | Đã thu hồi hay chưa |
| created_at | TIMESTAMPTZ | Thời gian tạo |
| updated_at | TIMESTAMPTZ | Thời gian cập nhật |

*Bảng 3.8 — Mô tả bảng "rag_sessions"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| user_id | INT | Khoá ngoại → users |
| title | VARCHAR(200) | Tiêu đề phiên chat |
| created_at | TIMESTAMP | Thời gian tạo |
| updated_at | TIMESTAMP | Thời gian cập nhật |

*Bảng 3.9 — Mô tả bảng "rag_turns"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| session_id | INT | Khoá ngoại → rag_sessions (ON DELETE CASCADE) |
| turn_number | INT | Số thứ tự lượt hỏi–đáp |
| question | TEXT | Câu hỏi |
| answer | TEXT | Câu trả lời |
| intent | VARCHAR(30) | Loại ý định đã phân loại |
| report_ids | INT[] | Mảng ID báo cáo đã truy hồi |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.10 — Mô tả bảng "ai_analysis"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| patient_id | VARCHAR(100) | Mã bệnh nhân |
| study_id | INTEGER | Khoá ngoại → studies |
| findings | JSONB | Danh sách bệnh lý phát hiện |
| predictions | JSONB | Điểm xác suất 18 nhãn |
| confidence | FLOAT | Độ tin cậy cao nhất |
| model_version | VARCHAR(100) | Tên model (densenet121-res224-all) |
| analyzed_at | TIMESTAMP | Thời điểm phân tích |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.11 — Mô tả bảng "rag_pipeline_logs"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| action | VARCHAR(50) | Hành động (ingest, ocr, embed…) |
| filename | VARCHAR(500) | Tên tệp xử lý |
| file_type | VARCHAR(20) | Loại tệp |
| status | VARCHAR(20) | Trạng thái (success/failed) |
| user_id | INTEGER | Khoá ngoại → users |
| details | JSONB | Chi tiết bước xử lý |
| error_message | TEXT | Thông báo lỗi (nếu có) |
| duration_ms | INTEGER | Thời gian xử lý (ms) |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.12 — Mô tả bảng "rag_documents"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| filename | VARCHAR(255) | Tên tệp đã upload |
| file_type | VARCHAR(20) | Loại tệp (pdf/dicom/txt) |
| user_id | INTEGER | Khoá ngoại → users |
| session_id | INTEGER | Khoá ngoại → rag_sessions |
| total_chunks | INTEGER | Số chunk đã tách |
| raw_text | TEXT | Toàn văn trích xuất |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.13 — Mô tả bảng "rag_document_chunks"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| document_id | INTEGER | Khoá ngoại → rag_documents (ON DELETE CASCADE) |
| chunk_index | INTEGER | Vị trí chunk trong tài liệu |
| chunk_text | TEXT | Nội dung chunk |
| embedding | vector(1024) | Vector ngữ nghĩa của chunk |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.14 — Mô tả bảng "chatbot_conversations"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | VARCHAR(36) | Khoá chính (UUID) |
| title | VARCHAR(500) | Tiêu đề hội thoại |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.15 — Mô tả bảng "chatbot_messages"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| conversation_id | VARCHAR(36) | Khoá ngoại → chatbot_conversations (CASCADE) |
| role | VARCHAR(20) | Vai trò (user/assistant) |
| content | TEXT | Nội dung tin nhắn |
| intent | VARCHAR(50) | Loại ý định |
| metadata | JSONB | Dữ liệu kèm theo |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.16 — Mô tả bảng "chatbot_embeddings"*

| Tên cột | Kiểu dữ liệu | Mô tả |
|---------|--------------|-------|
| id | SERIAL | Khoá chính |
| content | TEXT | Nội dung chunk tài liệu |
| chunk_index | INTEGER | Vị trí chunk |
| source | VARCHAR(100) | Nguồn (upload…) |
| patient_id | VARCHAR(100) | Mã bệnh nhân liên quan |
| patient_name | VARCHAR(200) | Tên bệnh nhân |
| metadata | JSONB | Dữ liệu kèm theo |
| created_at | TIMESTAMP | Thời gian tạo |

*Bảng 3.17 — Danh sách Index*

| Bảng | Index | Loại | Mục đích |
|------|-------|------|----------|
| diagnostic_reports | idx_reports_embedding | IVFFlat (lists=10) | Tìm vector cosine báo cáo |
| rag_document_chunks | idx_chunks_embedding | IVFFlat (lists=50) | Tìm vector cosine chunk |
| studies | idx_studies_patient | B-tree | Lọc ca theo bệnh nhân |
| studies | idx_studies_date | B-tree | Lọc ca theo ngày |
| studies | idx_studies_status | B-tree | Lọc theo trạng thái |
| ai_analysis | idx_ai_analysis_study | B-tree | Lấy kết quả AI theo ca |
| rag_turns | idx_rag_turns_session | B-tree | Lấy lượt chat theo phiên |

## 3.9 Kiến trúc package và dịch vụ

### 3.9.1 Cấu trúc package Backend

**Hình 3.41 — Cấu trúc package Backend**

```
backend-v2/
├── api/                          <<package>>
│   ├── auth.py                  <<controller>> /api/auth/*
│   ├── worklist.py              <<controller>> /api/worklist/*
│   ├── dicom.py                 <<controller>> /api/dicom/*
│   ├── report.py                <<controller>> /api/report/*
│   ├── chat.py                  <<controller>> /api/chat/*
│   ├── ai_analysis.py           <<controller>> /api/ai/*
│   ├── admin.py                 <<controller>> /api/admin/*
│   ├── search.py                <<controller>> /api/search/*
│   ├── ask.py                   <<controller>> /api/ask
│   ├── stats.py                 <<controller>> /api/stats/*
│   ├── export.py                <<controller>> /api/export/*
│   └── dicom_editor.py          <<controller>> /api/editor/*
│
├── core/                         <<package>>
│   ├── ai_analysis.py           <<service>> TorchXRayVision
│   ├── auth_utils.py            <<service>> JWT
│   ├── database.py              <<utility>> DB connection
│   ├── dicom_parser.py          <<utility>> DICOM parsing
│   ├── embeddings.py            <<service>> e5-large embedding
│   ├── rag_engine.py            <<service>> Hybrid search
│   ├── rag_generator.py         <<service>> LLM generation
│   ├── rag_safety.py            <<service>> Refusal checks
│   ├── reranker.py              <<service>> Cross-encoder
│   ├── intent_classifier.py     <<service>> 6 intents
│   ├── query_router.py          <<service>> PATIENT_LOOKUP vs SEMANTIC
│   ├── query_parser.py          <<utility>> Filter extraction
│   ├── grounding.py             <<service>> Answer validation
│   ├── orthanc_client.py        <<service>> Orthanc API
│   ├── pdf_extractor.py         <<utility>> PDF text extraction
│   ├── document_ingestion.py    <<service>> PDF→chunk→embed→store
│   └── handlers/                <<package>>
│       ├── patient_handler.py
│       ├── statistical_handler.py
│       ├── semantic_handler.py
│       ├── list_studies_handler.py
│       └── pdf_handler.py
│
├── services/chatbot/             <<package>>
│   ├── router.py                <<controller>> /api/chatbot/*
│   ├── rag_chain.py             <<service>> RAG chain
│   ├── llm_client.py            <<service>> Ollama client
│   └── intent_detector.py       <<service>> Intent detection
│
├── database/
│   └── init_db.sql              <<schema>> 7 tables + indexes
│
├── config.py                     <<config>>
└── main.py                       <<entrypoint>>
```

### 3.9.2 Cấu trúc Chatbot Service

Pipeline RAG thiết kế bám sát lý thuyết §2.1.3 (RAG), §2.1.5 (hybrid search, RRF) và §2.1.8 (Graph RAG). Luồng xử lý một truy vấn chat được mô hình hóa như sau:

```
[Câu hỏi người dùng]
        │
        ▼
┌───────────────────┐
│ Intent Classifier │  ← 8 intent (patient, statistical, semantic, …)
└─────────┬─────────┘
          ▼
┌───────────────────┐
│   Query Router    │
└─────────┬─────────┘
          │
    ┌─────┼─────┬──────────────┐
    ▼     ▼     ▼              ▼
  SQL   Graph  Hybrid       PDF/List
 lookup  RAG   Search       handlers
 (BN)  (NX)   Dense+BM25
              → RRF → Rerank
    └─────┬─────┴──────────────┘
          ▼
┌───────────────────┐
│ Context Augment   │  ← ghép đoạn truy hồi vào prompt
└─────────┬─────────┘
          ▼
┌───────────────────┐
│       LLM         │  ← Groq / Gemini / Ollama
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ Grounding /       │  ← kiểm tra ảo giác, trích nguồn
│ Validation        │
└─────────┬─────────┘
          ▼
   [Câu trả lời + nguồn]
```

*Hình 3.44 — Pipeline RAG thiết kế (Chatbot Service)*

Sơ đồ tuần tự tương tác thành phần (UC11): Hình 3.22; sơ đồ hoạt động chi tiết từng bước thuật toán: Hình 4.2 (Chương 4).

**Hình 3.42 — Cấu trúc Chatbot Service (tùy chọn)**

```
chatbot-service/
├── main_simple.py               <<entrypoint>> FastAPI :8001
│
└── graph/                        <<package>>
    ├── builder.py               <<service>> Build NetworkX graph
    ├── storage.py               <<utility>> Pickle + SHA256 cache
    ├── queries.py               <<service>> Graph queries
    ├── query_processor.py       <<service>> 8 intents + entity extraction
    ├── query_expansion.py       <<utility>> Keyword expansion
    ├── answer_validator.py      <<service>> Hallucination check
    ├── entities.py              <<model>> Entity data classes
    └── prompts.py               <<config>> LLM prompt templates
```



# CHƯƠNG 4 XÂY DỰNG CHƯƠNG TRÌNH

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
| Triển khai | Docker Compose | Latest | **4 dịch vụ lõi** (+ pgAdmin, Chatbot) |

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
| Số dịch vụ Docker | 4 |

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

# TÀI LIỆU THAM KHẢO

1. Lewis, P. et al. (2020). "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks." NeurIPS.
2. Robertson, S. E. & Zaragoza, H. (2009). "The Probabilistic Relevance Framework: BM25 and Beyond." Foundations and Trends in Information Retrieval.
3. Cormack, G. V. et al. (2009). "Reciprocal rank fusion outperforms condorcet and individual rank learning methods." SIGIR.
4. Huang, G. et al. (2017). "Densely Connected Convolutional Networks." CVPR.
5. Cohen, J. P. et al. (2022). "TorchXRayVision: A library of chest X-ray datasets and models." MIDL.
6. Reimers, N. & Gurevych, I. (2019). "Sentence-BERT." EMNLP.
7. pgvector Documentation. [https://github.com/pgvector/pgvector](https://github.com/pgvector/pgvector)
8. FastAPI Documentation. [https://fastapi.tiangolo.com/](https://fastapi.tiangolo.com/)
9. React Documentation. [https://react.dev/](https://react.dev/)
10. Orthanc Documentation. [https://www.orthanc-server.com/](https://www.orthanc-server.com/)
11. DICOM Standard. [https://www.dicomstandard.org/](https://www.dicomstandard.org/)
12. TorchXRayVision GitHub. [https://github.com/mlmed/torchxrayvision](https://github.com/mlmed/torchxrayvision)
13. NetworkX Documentation. [https://networkx.org/](https://networkx.org/)
14. Cornerstone.js Documentation. [https://www.cornerstonejs.org/](https://www.cornerstonejs.org/)
15. Docker Documentation. [https://docs.docker.com/](https://docs.docker.com/)
16. Vaswani, A. et al. (2017). "Attention Is All You Need." Advances in Neural Information Processing Systems, 30.

---

# PHỤ LỤC

## Phụ lục A: Docker Compose

File đầy đủ: `docker-compose.yml`. **4 dịch vụ lõi** (postgres, orthanc, backend, frontend — backend/frontend cần `--profile dev`). **pgAdmin** (5050) luôn có trong file; **Chatbot Service** chạy riêng tại `chatbot-service/` port 8001.

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    ports: ["5432:5432"]
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backend-v2/database/init_db.sql:/docker-entrypoint-initdb.d/init_db.sql
    environment:
      POSTGRES_DB: ${DB_NAME:-pacs_db}
      POSTGRES_USER: ${DB_USER:-pacs_user}
      POSTGRES_PASSWORD: ${DB_PASS}

  orthanc:
    image: orthancteam/orthanc:latest
    ports: ["8042:8042", "4242:4242"]
    volumes:
      - ./orthanc/orthanc.json:/etc/orthanc/orthanc.json:ro
      - orthanc_data:/var/lib/orthanc/db

  backend:
    build: ./backend-v2
    ports: ["8000:8000"]
    depends_on: [postgres, orthanc]
    environment:
      DB_HOST: postgres
      OLLAMA_URL: http://host.docker.internal:11434

  frontend:
    build: ./frontend-react
    ports: ["3000:3000"]
    depends_on: [backend]

volumes:
  postgres_data:
  orthanc_data:
```

## Phụ lục B: Database Schema (init_db.sql)

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE patients (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(50) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    birth_date DATE,
    gender CHAR(1) CHECK (gender IN ('M', 'F')),
    phone VARCHAR(20),
    address TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin','doctor','technician','patient')),
    is_active BOOLEAN DEFAULT TRUE,
    must_change_password BOOLEAN DEFAULT FALSE,
    linked_patient_id INT REFERENCES patients(id),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE studies (
    id SERIAL PRIMARY KEY,
    study_uid VARCHAR(200) UNIQUE NOT NULL,
    patient_id INT REFERENCES patients(id),
    study_date DATE NOT NULL,
    modality VARCHAR(10) CHECK (modality IN ('CR','CT','MR','US','DX','MG')),
    body_part VARCHAR(50),
    description TEXT,
    status VARCHAR(20) DEFAULT 'PENDING' CHECK (status IN ('PENDING','REPORTED','VERIFIED')),
    technician_id INT REFERENCES users(id),
    orthanc_id VARCHAR(200),
    num_instances INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE diagnostic_reports (
    id SERIAL PRIMARY KEY,
    study_id INT REFERENCES studies(id) UNIQUE,
    doctor_id INT REFERENCES users(id),
    findings TEXT NOT NULL,
    conclusion TEXT NOT NULL,
    recommendation TEXT,
    report_date TIMESTAMP DEFAULT NOW(),
    embedding vector(1024),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE refresh_tokens (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE rag_sessions (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id),
    title VARCHAR(200),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE rag_turns (
    id SERIAL PRIMARY KEY,
    session_id INT REFERENCES rag_sessions(id) ON DELETE CASCADE,
    turn_number INT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT,
    intent VARCHAR(30),
    report_ids INT[],
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Phụ lục C: API Endpoints


| Method | Path                              | File              | Description            |
| ------ | --------------------------------- | ----------------- | ---------------------- |
| POST   | /api/auth/login                   | auth.py           | Đăng nhập              |
| POST   | /api/auth/refresh                 | auth.py           | Refresh token          |
| POST   | /api/auth/logout                  | auth.py           | Đăng xuất              |
| GET    | /api/auth/me                      | auth.py           | Thông tin user         |
| POST   | /api/auth/change-password         | auth.py           | Đổi mật khẩu           |
| GET    | /api/worklist                     | worklist.py       | Danh sách studies      |
| GET    | /api/worklist/stats/dashboard     | worklist.py       | Dashboard stats        |
| GET    | /api/worklist/my-studies          | worklist.py       | Studies của patient    |
| GET    | /api/worklist/{study_id}          | worklist.py       | Chi tiết study         |
| DELETE | /api/worklist/{study_id}          | worklist.py       | Xóa study              |
| POST   | /api/dicom/upload                 | dicom.py          | Upload DICOM           |
| GET    | /api/dicom/instances/{id}         | dicom.py          | DICOM instances        |
| GET    | /api/dicom/wado                   | dicom.py          | DICOM streaming        |
| GET    | /api/report/{study_id}            | report.py         | Xem báo cáo            |
| POST   | /api/report                       | report.py         | Tạo báo cáo            |
| PUT    | /api/report/{id}                  | report.py         | Sửa báo cáo            |
| GET    | /api/report/{study_id}/pdf        | report.py         | Xuất PDF               |
| GET    | /api/search/keyword               | search.py         | Keyword search         |
| POST   | /api/search                       | search.py         | Dense/Hybrid search    |
| POST   | /api/ask                          | ask.py            | NLP Q&A                |
| GET    | /api/ai/status                    | ai_analysis.py    | AI status              |
| POST   | /api/ai/analyze                   | ai_analysis.py    | Phân tích đơn          |
| POST   | /api/ai/analyze-batch             | ai_analysis.py    | Phân tích batch        |
| GET    | /api/ai/results/{study_id}        | ai_analysis.py    | Kết quả AI             |
| GET    | /api/stats/summary                | stats.py          | Thống kê tổng          |
| GET    | /api/stats/by-date                | stats.py          | Thống kê theo ngày     |
| GET    | /api/stats/by-modality            | stats.py          | Thống kê theo modality |
| GET    | /api/admin/users                  | admin.py          | Danh sách users        |
| GET    | /api/admin/db-overview            | admin.py          | DB overview            |
| GET    | /api/admin/table/{name}           | admin.py          | Table data             |
| GET    | /api/admin/vector/{table}/{id}    | admin.py          | Vector detail          |
| POST   | /api/admin/test-ocr               | admin.py          | OCR test               |
| GET    | /api/admin/pipeline-logs          | admin.py          | Pipeline logs          |
| POST   | /api/chat/sessions                | chat.py           | Tạo session            |
| GET    | /api/chat/sessions                | chat.py           | List sessions          |
| POST   | /api/chat/sessions/{sid}/messages | chat.py           | Gửi tin nhắn (SSE)     |
| POST   | /api/chat/sessions/{sid}/upload   | chat.py           | Upload PDF             |
| DELETE | /api/chat/sessions/{sid}          | chat.py           | Xóa session            |
| GET    | /health                           | main.py           | Health check           |


