# CHƯƠNG 3: PHÂN TÍCH THIẾT KẾ HỆ THỐNG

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

