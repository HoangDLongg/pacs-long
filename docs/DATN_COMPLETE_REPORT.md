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

CHƯƠNG 2 CƠ SỞ LÝ THUYẾT VÀ CÁC CÔNG NGHỆ LIÊN QUAN ... 12
  2.1 Hệ thống PACS ..................................... 12
  2.2 RAG (Retrieval-Augmented Generation) ............... 18
  2.3 Vector Database và pgvector ....................... 24
  2.4 Tìm kiếm lai (Hybrid Search) ..................... 30
  2.5 Mô hình ngôn ngữ lớn (LLM) ....................... 35
  2.6 TorchXRayVision — AI cho chẩn đoán hình ảnh ...... 40
  2.7 Graph RAG với NetworkX ............................ 45
  2.8 Các công nghệ sử dụng ............................. 48

CHƯƠNG 3 PHÂN TÍCH THIẾT KẾ HỆ THỐNG .................. 52
  3.1 Khảo sát hiện trạng ............................... 52
  3.2 Phân tích hệ thống ................................ 55
  3.3 Biểu đồ Use Case .................................. 60
  3.4 Biểu đồ hoạt động ................................. 68
  3.5 Biểu đồ lớp phân tích ............................. 78
  3.6 Biểu đồ tuần tự ................................... 84
  3.7 Biểu đồ lớp thiết kế ............................. 92
  3.8 Thiết kế cơ sở dữ liệu ........................... 96

CHƯƠNG 4 XÂY DỰNG CHƯƠNG TRÌNH ........................ 105
  4.1 Công nghệ sử dụng ................................ 105
  4.2 Xây dựng Backend ................................. 108
  4.3 Xây dựng Frontend ................................ 125
  4.4 Xây dựng hệ thống Chat RAG ....................... 135
  4.5 Xây dựng hệ thống phân tích AI .................. 148
  4.6 Kết quả thực nghiệm .............................. 155

CHƯƠNG 5 KẾT LUẬN ...................................... 162
  5.1 Tổng kết đồ án ................................... 162
  5.2 Đánh giá ưu nhược điểm hệ thống .................. 165
  5.3 Định hướng phát triển tương lai .................. 168
  5.4 Bài học kinh nghiệm .............................. 170

TÀI LIỆU THAM KHẢO ..................................... 172
PHỤ LỤC ................................................ 175

---

# DANH MỤC CÁC HÌNH ẢNH

Hình 2.1 — Kiến trúc hệ thống PACS tổng quan ................ 13
Hình 2.2 — Cấu trúc file DICOM ............................ 15
Hình 2.3 — Minh họa nguyên lý RAG .......................... 19
Hình 2.4 — Kiến trúc RAG trong dự án ....................... 21
Hình 2.5 — Vector similarity search ........................ 25
Hình 2.6 — pgvector index types ............................ 27
Hình 2.7 — Hybrid Search kết hợp Vector và BM25 ............ 31
Hình 2.8 — RRF Fusion algorithm ............................ 33
Hình 2.9 — Multi-LLM Fallback Chain ........................ 36
Hình 2.10 — DenseNet121 architecture ....................... 41
Hình 2.11 — AI Analysis pipeline ........................... 43
Hình 2.12 — NetworkX knowledge graph ....................... 46
Hình 3.1 — Sơ đồ tổng quan hệ thống ....................... 56
Hình 3.2 — Biểu đồ Use Case tổng quan ..................... 61
Hình 3.3 — Use Case cho Technician ........................ 62
Hình 3.4 — Use Case cho Doctor ............................ 63
Hình 3.5 — Use Case cho Patient ........................... 64
Hình 3.6 — Use Case cho Admin ............................. 65
Hình 3.7 — Hoạt động Upload DICOM ........................ 69
Hình 3.8 — Hoạt động Tạo báo cáo ......................... 72
Hình 3.9 — Hoạt động Chat RAG ............................ 75
Hình 3.10 — Hoạt động Phân tích AI ....................... 78
Hình 3.11 — Hoạt động Import PDF ......................... 80
Hình 3.12 — Biểu đồ lớp phân tích ....................... 85
Hình 3.13 — Tuần tự Upload DICOM ......................... 88
Hình 3.14 — Tuần tự Chat RAG ............................. 90
Hình 3.15 — Tuần tự Tạo báo cáo ......................... 92
Hình 3.16 — Biểu đồ lớp thiết kế ........................ 95
Hình 3.17 — Biểu đồ ERD .................................. 98
Hình 4.1 — Cấu trúc thư mục Backend ..................... 110
Hình 4.2 — Cấu trúc thư mục Frontend .................... 127
Hình 4.3 — Hybrid Search implementation ................. 138
Hình 4.4 — Intent Detection flow ........................ 140
Hình 4.5 — Multi-LLM Client ............................. 143
Hình 4.6 — AI Analysis pipeline code .................... 150
Hình 4.7 — Benchmark results ............................ 158

---

# DANH MỤC BẢNG BIỂU

Bảng 2.1 — Các thành phần của PACS ....................... 14
Bảng 2.2 — Các tag DICOM quan trọng ...................... 16
Bảng 2.3 — So sánh các phương pháp tìm kiếm ............. 30
Bảng 2.4 — So sánh các LLM .............................. 37
Bảng 2.5 — 18 loại bệnh lý TorchXRayVision .............. 42
Bảng 2.6 — Công nghệ sử dụng trong dự án ................ 49
Bảng 3.1 — Danh sách actor .............................. 60
Bảng 3.2 — Đặc tả Use Case Upload DICOM ................ 66
Bảng 3.3 — Đặc tả Use Case Chat RAG .................... 67
Bảng 3.4 — Danh sách bảng dữ liệu ..................... 100
Bảng 3.5 — Indexes ...................................... 103
Bảng 4.1 — API Endpoints ................................ 115
Bảng 4.2 — Intent types ................................. 139
Bảng 4.3 — Kết quả benchmark ............................ 158
Bảng 4.4 — Thống kê dữ liệu ............................ 160

---


# CHƯƠNG 1: GIỚI THIỆU

## 1.1 Đặt vấn đề

Trong bối cảnh y học hiện đại, công nghệ thông tin đóng vai trò ngày càng quan trọng trong việc nâng cao chất lượng chẩn đoán và điều trị. Một trong những công nghệ cốt lõi trong lĩnh vực chẩn đoán hình ảnh là hệ thống PACS (Picture Archiving and Communication System) — hệ thống lưu trữ và truyền tải hình ảnh y khoa số.

### 1.1.1 Thực trạng hệ thống PACS hiện nay

Theo báo cáo của Tổ chức Y tế Thế giới (WHO), tính đến năm 2025, hơn 80% các cơ sở y tế tại các nước phát triển đã triển khai hệ thống PACS. Tại Việt Nam, quá trình số hóa hình ảnh y khoa cũng đang diễn ra mạnh mẽ, đặc biệt tại các bệnh viện tuyến trung ương và tỉnh.

Tuy nhiên, các hệ thống PACS hiện nay chủ yếu tập trung vào chức năng lưu trữ và hiển thị hình ảnh, chưa khai thác hết tiềm năng của dữ liệu y khoa. Cụ thể:

**Về khả năng tìm kiếm:** Các hệ thống PACS truyền thống chỉ hỗ trợ tìm kiếm theo các trường dữ liệu cố định như mã bệnh nhân (PatientID), ngày chụp (StudyDate), hoặc loại chụp (Modality). Người dùng không thể tìm kiếm bằng ngôn ngữ tự nhiên, ví dụ: "Tìm tất cả bệnh nhân có hình ảnh xẹp phổi" hay "Cho tôi xem các ca CT ngực có nốt mờ trong tháng qua".

**Về hỗ trợ chẩn đoán:** Bác sĩ đọc phim phải dựa hoàn toàn vào kinh nghiệm và kiến thức chuyên môn. Không có hệ thống AI hỗ trợ gợi ý chẩn đoán ban đầu, đặc biệt đối với các ca phức tạp hoặc khi bác sĩ cần tham khảo ý kiến thứ hai.

**Về khả năng tương tác:** Không có cơ chế cho phép người dùng truy vấn thông tin một cách tự nhiên thông qua giao diện hội thoại. Bệnh nhân không thể tự tra cứu kết quả của mình một cách dễ dàng.

**Về quy trình làm việc:** Thiếu tích hợp end-to-end từ upload DICOM, phân tích AI, tạo báo cáo đến xuất PDF trong một hệ thống thống nhất. Các công đoạn thường được thực hiện trên nhiều phần mềm khác nhau.

### 1.1.2 Vai trò của AI và RAG trong y khoa

Trí tuệ nhân tạo (AI) đang cách mạng hóa lĩnh vực y khoa, đặc biệt trong chẩn đoán hình ảnh. Các mô hình deep learning như DenseNet, ResNet đã chứng minh khả năng phát hiện bệnh lý từ hình ảnh X-ray, CT, MRI với độ chính xác cao, thậm chí ngang ngửa hoặc vượt trội so với bác sĩ trong một số trường hợp cụ thể.

Song song đó, kỹ thuật RAG (Retrieval-Augmented Generation) đã nổi lên như một giải pháp hiệu quả để xây dựng các hệ thống chatbot thông minh. RAG kết hợp khả năng tìm kiếm thông tin (Retrieval) với khả năng sinh văn bản (Generation) của mô hình ngôn ngữ lớn (LLM), giúp chatbot trả lời câu hỏi dựa trên dữ liệu thực tế thay vì chỉ dựa trên kiến thức đã học.

### 1.1.3 Necessity của đề tài

Trước thực trạng trên, việc xây dựng một hệ thống PACS hiện đại tích hợp RAG cho chatbot y khoa và phân tích AI là cần thiết nhằm:

1. Nâng cao hiệu quả tìm kiếm thông tin y khoa
2. Hỗ trợ bác sĩ trong quá trình chẩn đoán
3. Cung cấp cơ chế tương tác tự nhiên cho người dùng
4. Tối ưu hóa quy trình làm việc từ upload đến báo cáo

## 1.2 Mục tiêu đề tài

### 1.2.1 Mục tiêu tổng quát

Xây dựng hệ thống PACS tích hợp RAG cho chatbot y khoa và phân tích AI, đáp ứng nhu cầu quản lý hình ảnh chẩn đoán, hỗ trợ chẩn đoán bằng AI, và cung cấp chatbot thông minh cho việc tra cứu thông tin y khoa.

### 1.2.2 Mục tiêu cụ thể

**Mục tiêu 1: Xây dựng hệ thống quản lý DICOM hoàn chỉnh**
- Upload, parse và lưu trữ file DICOM
- Hiển thị hình ảnh DICOM với viewer chuyên dụng
- Quản lý worklist (danh sách ca chụp)
- Quản lý báo cáo chẩn đoán với khả năng xuất PDF

**Mục tiêu 2: Xây dựng chatbot RAG cho y khoa**
- Triển khai hệ thống RAG kết hợp Vector Search và BM25
- Xây dựng Graph RAG với NetworkX knowledge graph
- Tích hợp Multi-LLM fallback (Groq → Gemini → Ollama)
- Hỗ trợ 8 loại intent khác nhau

**Mục tiêu 3: Tích hợp AI phân tích hình ảnh X-ray**
- Sử dụng TorchXRayVision DenseNet121 cho phân tích ngực X-ray
- Phát hiện 18 loại bệnh lý tự động
- Tích hợp kết quả AI vào báo cáo

**Mục tiêu 4: Xây dựng giao diện người dùng hiện đại**
- Responsive UI với React
- Hỗ trợ 4 vai trò: Admin, Doctor, Technician, Patient
- Dashboard thống kê real-time

## 1.3 Phạm vi nghiên cứu

### 1.3.1 Phạm vi chức năng

Đề tài tập trung vào các chức năng sau:

**Nhóm chức năng quản lý DICOM:**
- Upload file .dcm từ thiết bị chụp
- Parse DICOM metadata (PatientID, StudyUID, Modality, StudyDate, BodyPart)
- Lưu trữ file DICOM trên Orthanc server
- Hiển thị hình ảnh DICOM với Cornerstone3D viewer
- Quản lý worklist với filter, pagination, search
- Xóa study kèm tất cả dữ liệu liên quan (report, AI analysis, embeddings)

**Nhóm chức năng báo cáo:**
- Tạo mới báo cáo chẩn đoán
- Chỉnh sửa báo cáo (Doctor/Admin only)
- Xuất báo cáo định dạng PDF với header bệnh viện
- Tích hợp kết quả phân tích AI trong báo cáo
- Autosave draft — tự động lưu nháp
- AI Suggest — gợi ý báo cáo dựa trên báo cáo tương tự

**Nhóm chức năng Chat RAG:**
- Chat ngôn ngữ tự nhiên với streaming response (SSE)
- Tìm kiếm hybrid (Vector + BM25 + RRF)
- Graph RAG với knowledge graph (NetworkX)
- Multi-LLM fallback (Groq → Gemini → Ollama)
- Hỗ trợ 8 intent: patient_info, study_info, report_search, statistics, semantic, general, greeting, farewell

**Nhóm chức năng phân tích AI:**
- Phân tích hình ảnh X-ray ngực bằng TorchXRayVision
- Phát hiện 18 loại bệnh lý
- Tự động chạy khi upload DICOM
- Hiển thị kết quả trên trang Report

**Nhóm chức năng quản trị:**
- Dashboard thống kê (tổng studies, patients, reports)
- Database overview (7+ bảng)
- Vector explorer — xem chi tiết embedding
- Quản lý người dùng (4 vai trò)
- OCR test

### 1.3.2 Phạm vi kỹ thuật

| Hạng mục | Công nghệ |
|----------|-----------|
| Backend | Python 3.10+, FastAPI 0.111.0 |
| Frontend | React 18, Vite 5 |
| Database | PostgreSQL 16 + pgvector |
| AI/ML | TorchXRayVision, sentence-transformers |
| DICOM Server | Orthanc |
| Container | Docker, Docker Compose |

### 1.3.3 Giới hạn đề tài

- Chỉ hỗ trợ hình ảnh X-ray ngực (không hỗ trợ CT, MR cho AI)
- Chưa có OAuth2/SSO
- Chưa có CI/CD pipeline hoàn chỉnh
- NetworkX giới hạn khi data lớn (>10K nodes)

## 1.4 Phương pháp nghiên cứu

### 1.4.1 Phương pháp thu thập yêu cầu

- **Phân tích tài liệu:** Nghiên cứu các hệ thống PACS hiện có (Orthanc, dcm4che, ClearCanvas)
- **Khảo sát thực tế:** Tìm hiểu quy trình làm việc tại cơ sở y tế
- **Tham khảo chuyên gia:** Trao đổi với bác sĩ chẩn đoán hình ảnh
- **Nghiên cứu công nghệ:** Đánh giá các công nghệ RAG, AI, Vector Database

### 1.4.2 Phương pháp thiết kế

- **UML (Unified Modeling Language):** Sử dụng các biểu đồ Use Case, Activity, Sequence, Class để mô tả hệ thống
- **ERD (Entity-Relationship Diagram):** Thiết kế cơ sở dữ liệu
- **Biểu đồ kiến trúc:** Mô tả tổng quan hệ thống và các thành phần

### 1.4.3 Phương pháp phát triển

- **Agile/Scrum:** Phát triển theo sprint, mỗi sprint 1-2 tuần
- **Test-Driven Development (TDD):** Viết test trước khi code
- **Code Review:** Review code trước khi merge
- **Refactoring:** Tái cấu trúc code định kỳ

### 1.4.4 Phương pháp đánh giá

- **Functional Testing:** Kiểm tra từng tính năng
- **Integration Testing:** Kiểm tra tích hợp giữa các module
- **Performance Testing:** Đánh giá hiệu năng (response time, throughput)
- **User Acceptance Testing (UAT):** Thử nghiệm với người dùng thực

## 1.5 Bố cục đồ án

Đồ án gồm 5 chương:

**Chương 1 — Giới thiệu:** Trình bày bối cảnh, mục tiêu, phạm vi và phương pháp nghiên cứu.

**Chương 2 — Cơ sở lý thuyết và các công nghệ liên quan:** Trình bày các lý thuyết nền tảng về PACS, RAG, Vector Database, Hybrid Search, LLM, AI và các công nghệ sử dụng trong dự án.

**Chương 3 — Phân tích thiết kế hệ thống:** Phân tích yêu cầu, thiết kế hệ thống với các biểu đồ UML (Use Case, Activity, Sequence, Class) và thiết kế cơ sở dữ liệu (ERD).

**Chương 4 — Xây dựng chương trình:** Trình bày chi tiết quá trình triển khai backend, frontend, chatbot RAG, AI analysis và kết quả thực nghiệm.

**Chương 5 — Kết luận:** Tổng kết đồ án, đánh giá ưu nhược điểm và định hướng phát triển tương lai.


# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VÀ CÁC CÔNG NGHỆ LIÊN QUAN

## 2.1 Hệ thống PACS (Picture Archiving and Communication System)

### 2.1.1 Tổng quan về PACS

PACS (Picture Archiving and Communication System) là hệ thống lưu trữ và truyền tải hình ảnh y khoa số. Được phát triển từ thập niên 1990, PACS đã trở thành nền tảng không thể thiếu trong lĩnh vực chẩn đoán hình ảnh hiện đại.

**Định nghĩa:** PACS là một hệ thống công nghệ thông tin y tế bao gồm phần cứng, phần mềm và mạng lưới, được thiết kế để lưu trữ, phân phối, truy xuất và hiển thị hình ảnh y khoa số.

**Lịch sử phát triển:**
- **1982:** Thuật ngữ PACS được sử dụng lần đầu bởi Andre Duerinckx
- **1990s:** PACS bắt đầu được triển khai rộng rãi tại các bệnh viện lớn
- **2000s:** Tiêu chuẩn DICOM được hoàn thiện, giúp PACS tương thích giữa các nhà sản xuất
- **2010s:** Cloud PACS xuất hiện, cho phép truy cập từ xa
- **2020s:** Tích hợp AI và Machine Learning vào PACS

### 2.1.2 Các thành phần của hệ thống PACS

Hệ thống PACS bao gồm các thành phần chính sau:

**1. Modalities (Thiết bị chụp):**
Các thiết bị y tế tạo ra hình ảnh số theo tiêu chuẩn DICOM:
- **CR (Computed Radiography):** Chụp X-ray kỹ thuật số
- **DR (Digital Radiography):** Chụp X-ray kỹ thuật số trực tiếp
- **CT (Computed Tomography):** Chụp cắt lớp vi tính
- **MRI (Magnetic Resonance Imaging):** Chụp cộng hưởng từ
- **US (Ultrasound):** Siêu âm
- **MG (Mammography):** Chụp nhũ ảnh

**2. DICOM Server:**
Lưu trữ và quản lý file DICOM. Các phần mềm phổ biến:
- **Orthanc:** Mã nguồn mở, nhẹ, dễ triển khai
- **dcm4che:** Java-based, enterprise
- **Orthanc:** Được sử dụng trong dự án này

**3. Worklist:**
Danh sách ca chụp cần xử lý, bao gồm thông tin bệnh nhân, loại chụp, trạng thái.

**4. Viewer:**
Phần mềm xem và phân tích hình ảnh DICOM. Hỗ trợ:
- Window/Level adjustment
- Zoom, Pan, Rotate
- Measurement tools
- Multi-planar reconstruction (MPR)

**5. Reporting:**
Hệ thống tạo và quản lý báo cáo chẩn đoán.

### 2.1.3 Tiêu chuẩn DICOM

DICOM (Digital Imaging and Communications in Medicine) là tiêu chuẩn quốc tế cho truyền tải, lưu trữ và truy xuất thông tin y khoa số.

**Cấu trúc file DICOM:**
```
┌─────────────────────────┐
│      DICOM Header       │
│  ┌───────────────────┐  │
│  │ Preamble (128B)   │  │
│  │ DICM prefix (4B)  │  │
│  │ Meta Information  │  │
│  │   - TransferSyntax│  │
│  │   - SOPClassUID   │  │
│  │   - SOPInstanceUID│  │
│  └───────────────────┘  │
│  ┌───────────────────┐  │
│  │ Data Elements     │  │
│  │   - PatientID     │  │
│  │   - PatientName   │  │
│  │   - StudyDate     │  │
│  │   - Modality      │  │
│  │   - StudyInstanceUID│ │
│  │   - PixelData     │  │
│  └───────────────────┘  │
└─────────────────────────┘
```

**Các tag DICOM quan trọng trong dự án:**

| Tag | Tên | Mô tả |
|-----|-----|-------|
| (0010,0020) | PatientID | Mã bệnh nhân |
| (0010,0010) | PatientName | Tên bệnh nhân |
| (0010,0040) | PatientSex | Giới tính |
| (0008,0020) | StudyDate | Ngày chụp |
| (0008,0060) | Modality | Loại chụp |
| (0008,103E) | SeriesDescription | Mô tả series |
| (0020,000D) | StudyInstanceUID | UID study |
| (0020,000E) | SeriesInstanceUID | UID series |
| (0028,0010) | Rows | Số hàng pixel |
| (0028,0011) | Columns | Số cột pixel |
| (7FE0,0010) | PixelData | Dữ liệu hình ảnh |

### 2.1.4 Kiến trúc PACS trong dự án

Dự án xây dựng hệ thống PACS với kiến trúc hiện đại:

```
┌─────────────────────────────────────────────────────────────┐
│                      Client Layer                            │
│                   (Web Browser - React)                      │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐          │
│  │ Worklist│ │ Viewer  │ │ Report  │ │  Chat   │          │
│  └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘          │
└───────┼───────────┼───────────┼───────────┼────────────────┘
        │           │           │           │
        ▼           ▼           ▼           ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Gateway Layer                          │
│  ┌──────────────────────┐  ┌──────────────────────┐        │
│  │   Backend API        │  │  Chatbot Service     │        │
│  │   (FastAPI:8000)     │  │  (FastAPI:8001)      │        │
│  │   - Auth (JWT)       │  │  - RAG Engine        │        │
│  │   - DICOM CRUD       │  │  - Graph RAG         │        │
│  │   - Report CRUD      │  │  - LLM Client        │        │
│  │   - AI Analysis      │  │  - Query Processor   │        │
│  │   - Admin APIs       │  │  - Intent Detector   │        │
│  └──────────┬───────────┘  └──────────┬───────────┘        │
└─────────────┼─────────────────────────┼────────────────────┘
              │                         │
              ▼                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    Data Layer                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              PostgreSQL 16 + pgvector                │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐            │   │
│  │  │ patients │ │ studies  │ │ reports  │            │   │
│  │  └──────────┘ └──────────┘ └──────────┘            │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐            │   │
│  │  │   users  │ │ai_analysis│ │embeddings│           │   │
│  │  └──────────┘ └──────────┘ └──────────┘            │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Orthanc DICOM Server                    │   │
│  │              (Port 8042)                             │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 2.2 RAG (Retrieval-Augmented Generation)

### 2.2.1 Tổng quan về RAG

RAG (Retrieval-Augmented Generation) là kỹ thuật kết hợp khả năng tìm kiếm thông tin (Retrieval) với khả năng sinh văn bản (Generation) của mô hình ngôn ngữ lớn (LLM). Được Lewis et al. đề xuất vào năm 2020, RAG nhằm giải quyết hai vấn đề chính của LLM:

1. **Hallucination:** LLM có thể tạo ra thông tin sai lệch
2. **Knowledge cutoff:** Kiến thức của LLM giới hạn đến thời điểm huấn luyện

**Nguyên lý hoạt động của RAG:**

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   User       │     │  Retrieval   │     │  Generation  │
│   Query      │────▶│  (Search)    │────▶│  (LLM)       │
│              │     │              │     │              │
│ "Tìm BN có   │     │ Vector + BM25│     │ Context +    │
│  xẹp phổi"   │     │ → Top-K docs │     │ Query → Answer│
└──────────────┘     └──────────────┘     └──────────────┘
```

**Các bước chi tiết:**

1. **Query Processing:** Xử lý câu hỏi của người dùng (normalize, expand)
2. **Retrieval:** Tìm kiếm thông tin liên quan từ cơ sở dữ liệu
3. **Augmentation:** Kết hợp thông tin tìm được với câu hỏi để tạo context
4. **Generation:** LLM sinh câu trả lời dựa trên context

### 2.2.2 Các biến thể của RAG

**Naive RAG:**
- Retrieval đơn giản (vector search)
- Concatenate documents → LLM generate
- Ưu điểm: Đơn giản, dễ triển khai
- Nhược điểm: Không tối ưu context

**Advanced RAG:**
- Pre-retrieval: Query rewriting, expansion
- Retrieval: Hybrid search, reranking
- Post-retrieval: Compression, filtering
- Ưu điểm: Kết quả chính xác hơn
- Nhược điểm: Phức tạp hơn

**Modular RAG:**
- Tách biệt các module
- Có thể thay đổi từng module
- Pipeline linh hoạt
- Ưu điểm: Dễ mở rộng, maintain
- Nhược điểm: Cần thiết kế tốt

### 2.2.3 RAG trong dự án

Dự án sử dụng **Advanced RAG** với các cải tiến:

**Pre-retrieval:**
- Intent Detection: Phân loại câu hỏi (8 intent types)
- Query Rewriting: Cải thiện câu query
- Entity Extraction: Trích xuất entities (patient name, disease)

**Retrieval:**
- Hybrid Search: Vector + BM25
- RRF Fusion: Kết hợp kết quả
- Reranking: Sắp xếp lại kết quả

**Post-retrieval:**
- Context Compression: Giảm kích thước context
- Grounding Check: Kiểm tra tính chính xác

**Generation:**
- Multi-LLM Fallback: Groq → Gemini → Ollama
- Streaming: SSE cho real-time response

## 2.3 Vector Database và pgvector

### 2.3.1 Vector Embedding

Vector embedding là kỹ thuật chuyển đổi dữ liệu phi cấu trúc (text, image) thành vector số học có chiều cố định. Trong NLP, embedding nắm bắt ngữ nghĩa của văn bản.

**Ví dụ:**
```
"Xẹp phổi" → [0.12, -0.34, 0.56, ..., 0.78]  (1024 chiều)
"Atelectasis" → [0.11, -0.35, 0.55, ..., 0.79]  (1024 chiều)
```

Hai câu có nghĩa giống nhau sẽ có vector gần nhau trong không gian embedding.

### 2.3.2 Mô hình Embedding trong dự án

Dự án sử dụng mô hình `intfloat/multilingual-e5-large-instruct`:

| Đặc điểm | Giá trị |
|-----------|---------|
| Nhà phát triển | Microsoft |
| Số chiều | 1024 |
| Ngôn ngữ | Đa ngôn ngữ (Việt, Anh, Trung, Nhật, ...) |
| Max tokens | 512 |
| Architecture | BERT-based |
| Training data | Large-scale multilingual corpus |

**Tại chọn E5-large:**
- Hỗ trợ tiếng Việt tốt
- 1024 chiều — đủ chi tiết cho semantic search
- Hiệu quả trên benchmark MTEB
- Có instruct version cho query embedding

### 2.3.3 pgvector Extension

pgvector là extension của PostgreSQL cho phép lưu trữ và tìm kiếm vector trực tiếp trong database.

**Cài đặt:**
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

**Tạo bảng với vector column:**
```sql
CREATE TABLE diagnostic_reports (
    id SERIAL PRIMARY KEY,
    findings TEXT,
    conclusion TEXT,
    embedding vector(1024)
);
```

**Các phép toán khoảng cách:**

| Operator | Khoảng cách | Use case |
|----------|-------------|----------|
| `<->` | L2 (Euclidean) | Khoảng cách Euclidean |
| `<#>` | Negative inner product | Dot product |
| `<=>` | Cosine distance | Cosine similarity (phổ biến nhất) |

**Tìm kiếm cosine similarity:**
```sql
SELECT id, findings, 1 - (embedding <=> query_embedding) AS similarity
FROM diagnostic_reports
ORDER BY embedding <=> query_embedding
LIMIT 10;
```

**Tạo index IVFFlat:**
```sql
CREATE INDEX idx_reports_embedding
ON diagnostic_reports
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 10);
```

**So sánh các loại index:**

| Index | Tốc độ | Độ chính xác | Memory |
|-------|--------|-------------|--------|
| Sequential scan | Chậm | 100% | Thấp |
| IVFFlat | Nhanh | ~95% | Trung bình |
| HNSW | Rất nhanh | ~98% | Cao |

## 2.4 Tìm kiếm lai (Hybrid Search)

### 2.4.1 Tổng quan

Hybrid Search kết hợp nhiều phương pháp tìm kiếm để tận dụng ưu điểm của từng phương pháp:

| Phương pháp | Cơ chế | Ưu điểm | Nhược điểm |
|-------------|--------|---------|------------|
| Vector Search | Semantic similarity | Tìm theo ngữ nghĩa | Nhạy với từ đồng nghĩa |
| BM25 | Term frequency | Chính xác từ khóa | Không hiểu ngữ cảnh |
| Hybrid | Kết hợp cả hai | Tốt nhất | Phức tạp hơn |

### 2.4.2 Vector Search

Vector Search tìm kiếm dựa trên khoảng cách cosine giữa query vector và document vectors.

**Quy trình:**
1. Embed query → query_vector (1024d)
2. Tính cosine distance với tất cả document vectors
3. Sắp xếp theo distance tăng dần
4. Trả về top-K kết quả

**Công thức cosine similarity:**
```
cosine_sim(A, B) = (A · B) / (||A|| × ||B||)

Trong đó:
- A, B: hai vector
- A · B: tích vô hướng
- ||A||, ||B||: độ dài vector
```

### 2.4.3 BM25 Search

BM25 (Best Matching 25) là thuật toán tìm kiếm dựa trên tần suất từ, được Robertson và Zaragoza phát triển.

**Công thức BM25:**
```
BM25(D, Q) = Σ IDF(qi) × [f(qi, D) × (k1 + 1)] / [f(qi, D) + k1 × (1 - b + b × |D|/avgdl)]

Trong đó:
- Q: query
- D: document
- f(qi, D): tần suất từ qi trong document D
- |D|: độ dài document
- avgdl: độ dài trung bình của documents
- k1, b: hyperparameters (k1=1.5, b=0.75)
```

**Triển khai trong dự án:**
```python
from rank_bm25 import BM25Okapi

# Tokenize documents
tokenized_docs = [doc.split() for doc in documents]

# Build BM25 index
bm25 = BM25Okapi(tokenized_docs)

# Search
query_tokens = query.split()
scores = bm25.get_scores(query_tokens)
```

### 2.4.4 Reciprocal Rank Fusion (RRF)

RRF là kỹ thuật kết hợp kết quả từ nhiều phương pháp tìm kiếm, được Cormack et al. (2009) đề xuất.

**Công thức RRF:**
```
RRF_score(d) = Σ 1/(k + rank_i(d))

Trong đó:
- d: document
- k: hằng số (default = 60)
- rank_i(d): rank của document d trong method i
```

**Ví dụ:**
```
Document A:
- Vector Search: rank 3
- BM25 Search: rank 1
- RRF = 1/(60+3) + 1/(60+1) = 0.0159 + 0.0164 = 0.0323

Document B:
- Vector Search: rank 1
- BM25 Search: rank 5
- RRF = 1/(60+1) + 1/(60+5) = 0.0164 + 0.0154 = 0.0318

→ Document A ranked higher
```

### 2.4.5 Reranking

Reranking là bước sắp xếp lại kết quả sau khi fusion để cải thiện độ chính xác.

**Phương pháp reranking trong dự án:**
- Cross-encoder scoring
- Metadata boosting (study_date, modality)
- Diversity reranking (tránh kết quả quá giống nhau)

## 2.5 Mô hình ngôn ngữ lớn (LLM)

### 2.5.1 Tổng quan về LLM

Mô hình ngôn ngữ lớn (Large Language Model - LLM) là các mô hình AI được huấn luyện trên lượng lớn dữ liệu văn bản, có khả năng hiểu và sinh ngôn ngữ tự nhiên.

**Các LLM phổ biến:**
- **GPT-4 (OpenAI):** Mạnh nhất, đắt nhất
- **Claude (Anthropic):** An toàn, helpful
- **Gemini (Google):** Đa modal
- **LLaMA (Meta):** Mã nguồn mở
- **Groq:** Hardware-optimized LLM

### 2.5.2 Multi-LLM Fallback trong dự án

Dự án sử dụng 3 LLM với cơ chế fallback:

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Groq      │     │   Gemini    │     │   Ollama    │
│  (LLaMA)    │────▶│  (Google)   │────▶│  (Local)    │
│  Nhanh nhất │     │  Chất lượng │     │  Không giới │
│  Miễn phí   │     │  cao        │     │  hạn        │
└─────────────┘     └─────────────┘     └─────────────┘
      │                    │                    │
      ▼                    ▼                    ▼
  Rate limited         Cần API key          Cần GPU
  → Fallback           → Fallback           → Final
```

**So sánh chi tiết:**

| Đặc điểm | Groq | Gemini | Ollama |
|-----------|------|--------|--------|
| Tốc độ | ~100 tokens/s | ~50 tokens/s | ~20 tokens/s |
| Chất lượng | Tốt | Rất tốt | Tốt |
| Rate limit | 30 req/min | 60 req/min | Không giới hạn |
| Chi phí | Miễn phí | Miễn phí (limited) | Miễn phí |
| Latency | Thấp | Trung bình | Cao (local) |
| Model | LLaMA 3.1 | Gemini Pro | LLaMA 3.1 |

### 2.5.3 Prompt Engineering

System prompt được thiết kế đặc biệt cho y khoa:

```
Bạn là trợ lý AI y khoa của hệ thống PACS. 
Nhiệm vụ: trả lời câu hỏi dựa trên dữ liệu được cung cấp.

Quy tắc:
1. Chỉ trả lời dựa trên context được cung cấp
2. Nếu không có thông tin, nói "Tôi không có thông tin về điều này"
3. Trích dẫn nguồn (patient_id, study_id)
4. Không thay thế bác sĩ — kết quả chỉ mang tính tham khảo
5. Sử dụng tiếng Việt

Context: {retrieved_documents}
Question: {user_question}
```

## 2.6 TorchXRayVision — AI cho chẩn đoán hình ảnh

### 2.6.1 Tổng quan

TorchXRayVision là thư viện mã nguồn mở cung cấp các mô hình pretrained cho phân tích hình ảnh X-ray ngực. Được phát triển bởi ML² group (Medical Learning and Machine Learning).

**Đặc điểm:**
- Mã nguồn mở (Apache 2.0)
- Dựa trên PyTorch
- Nhiều mô hình pretrained
- Hỗ trợ multiple datasets

### 2.6.2 Kiến trúc DenseNet121

DenseNet (Densely Connected Convolutional Network) là kiến trúc CNN được Huang et al. (2017) đề xuất.

**Đặc điểm kiến trúc:**
- Mỗi layer kết nối với tất cả các layer trước nó
- Feature reuse — giảm số parameters
- Gradient flow tốt hơn
- Memory efficient hơn ResNet

**Cấu trúc DenseNet121:**
```
Input (224×224×1)
    ↓
Convolution (7×7, stride 2)
    ↓
Max Pooling (3×3, stride 2)
    ↓
Dense Block 1 (6 layers)
    ↓
Transition Layer 1
    ↓
Dense Block 2 (12 layers)
    ↓
Transition Layer 2
    ↓
Dense Block 3 (24 layers)
    ↓
Transition Layer 3
    ↓
Dense Block 4 (16 layers)
    ↓
Global Average Pooling
    ↓
Fully Connected (18 outputs)
    ↓
Sigmoid (18 probabilities)
```

### 2.6.3 18 loại bệnh lý phát hiện

| # | Pathology | Tên tiếng Việt | Mô tả |
|---|-----------|---------------|-------|
| 1 | Atelectasis | Xẹp phổi | Giảm thể tích phổi do xẹp phế nang |
| 2 | Consolidation | Đông đặc phổi | Tế bào và dịch lấp đầy phế nang |
| 3 | Infiltration | Thâm nhiễm | Chất lỏng hoặc tế bào trong mô phổi |
| 4 | Pneumothorax | Tràn khí màng phổi | Khí trong khoang màng phổi |
| 5 | Edema | Phù phổi | Dịch tích tụ trong phổi |
| 6 | Emphysema | Khí phế thũng | Phá hủy phế nang |
| 7 | Fibrosis | Xơ phổi | Xơ hóa mô phổi |
| 8 | Effusion | Tràn dịch màng phổi | Dịch trong khoang màng phổi |
| 9 | Pneumonia | Viêm phổi | Nhiễm trùng phổi |
| 10 | Pleural_Thickening | Dày màng phổi | Dày lớp màng phổi |
| 11 | Cardiomegaly | Tim to | Kích thước tim tăng |
| 12 | Nodule | Nốt phổi | Tổn thương nhỏ < 3cm |
| 13 | Mass | Khối u | Tổn thương lớn > 3cm |
| 14 | Hernia | Thoát vị | Cơ quan lỗ hernia |
| 15 | Lung Lesion | Tổn thương phổi | Tổn thương phổi bất thường |
| 16 | Fracture | Gãy xương | Gãy xương sườn |
| 17 | Lung Opacity | Mờ phổi | Giảm trong suốt phổi |
| 18 | Enlarged Cardiomediastinum | Trung thất to | Kích thước trung thất tăng |

### 2.6.4 Pipeline xử lý AI trong dự án

```
┌──────────────┐
│  DICOM File  │
│  (.dcm)      │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Parse DICOM │
│  (pydicom)   │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Extract     │
│  Pixel Array │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Preprocess  │
│  - Normalize │
│  - Resize    │
│  224×224     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  DenseNet121 │
│  Inference   │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  18 Scores   │
│  (0.0 - 1.0) │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Filter      │
│  > 0.5       │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Store in DB │
│  ai_analysis │
└──────────────┘
```

## 2.7 Graph RAG với NetworkX

### 2.7.1 Tổng quan về Knowledge Graph

Knowledge Graph là cấu trúc dữ liệu biểu diễn mối quan hệ giữa các thực thể. Trong y khoa, knowledge graph có thể biểu diễn:
- Bệnh nhân → có → Ca chụp
- Ca chụp → phát hiện → Bệnh lý
- Bệnh lý → liên quan → Triệu chứng

### 2.7.2 NetworkX trong dự án

NetworkX là thư viện Python cho phân tích và trực quan hóa đồ thị.

**Cấu trúc graph trong dự án:**
- **Nodes:** patients, studies, diseases, findings
- **Edges:** relationships giữa các nodes
- **Attributes:** metadata trên nodes và edges

**Thống kê:**
- 275 nodes
- 354 edges
- 22 disease patterns

### 2.7.3 Graph Query

Truy vấn graph để tìm thông tin liên quan:

```python
# Tìm tất cả bệnh nhân có bệnh lý "Pneumonia"
def find_patients_with_disease(graph, disease):
    patients = []
    for node in graph.nodes():
        if graph.nodes[node].get('type') == 'disease' and node == disease:
            # Tìm study liên quan
            for pred in graph.predecessors(node):
                if graph.nodes[pred].get('type') == 'study':
                    # Tìm patient
                    for patient in graph.predecessors(pred):
                        patients.append(patient)
    return patients
```

## 2.8 Các công nghệ sử dụng

### 2.8.1 Backend Technologies

**Python 3.10+:**
- Ngôn ngữ lập trình chính
- Async/await support
- Type hints
- Large ecosystem cho AI/ML

**FastAPI 0.111.0:**
- Web framework高性能
- Automatic API documentation (Swagger)
- Type validation với Pydantic
- Async support

**PostgreSQL 16:**
- Relational database mạnh mẽ
- pgvector extension cho vector search
- JSONB support
- Full-text search

**psycopg2 2.9.9:**
- PostgreSQL driver cho Python
- Connection pooling
- Prepared statements

**pydicom 2.4.4:**
- Đọc/ghi file DICOM
- Parse metadata
- Pixel data access

**TorchXRayVision 1.0+:**
- Pretrained models cho X-ray
- 18 pathologies
- Easy to use API

**sentence-transformers 2.7+:**
- Embedding models
- Multilingual support
- Batch encoding

**rank-bm25 0.2.2:**
- BM25 algorithm
- Fast implementation
- Easy integration

**NetworkX 3.x:**
- Graph data structure
- Graph algorithms
- Visualization

### 2.8.2 Frontend Technologies

**React 18:**
- UI component library
- Virtual DOM
- Hooks API
- Large ecosystem

**Vite 5:**
- Fast build tool
- HMR (Hot Module Replacement)
- ES modules
- Optimized production build

**React Router 6:**
- Client-side routing
- Nested routes
- Route guards

**Cornerstone3D:**
- DICOM viewer
- 3D rendering
- Measurement tools
- Window/Level adjustment

### 2.8.3 Infrastructure

**Docker:**
- Containerization
- Consistent environment
- Easy deployment

**Docker Compose:**
- Multi-container orchestration
- Service dependencies
- Volume management

**Orthanc:**
- DICOM server
- REST API
- Lightweight
- Open source


# CHƯƠNG 3: PHÂN TÍCH THIẾT KẾ HỆ THỐNG

## 3.1 Khảo sát hiện trạng

### 3.1.1 Hiện trạng sử dụng PACS tại Việt Nam

Hiện nay, hầu hết các bệnh viện tuyến tỉnh và trung ương tại Việt Nam đều đã triển khai hệ thống PACS. Tuy nhiên, mức độ sử dụng và khai thác khác nhau đáng kể:

**Bệnh viện lớn (tuyến trung ương):**
- Sử dụng PACS thương mại (Agfa, GE, Siemens)
- Tích hợp HIS (Hospital Information System)
- Có RIS (Radiology Information System)
- Đội ngũ IT chuyên trách

**Bệnh viện vừa (tuyến tỉnh):**
- Sử dụng PACS mã nguồn mở hoặc thương mại giá rẻ
- Tích hợp cơ bản với HIS
- Thiếu nhân sự IT chuyên trách
- Ít khai thác tính năng nâng cao

**Bệnh viện nhỏ (tuyến huyện):**
- Chưa triển khai PACS đầy đủ
- Sử dụng phim truyền thống
- Thiếu hạ tầng IT

### 3.1.2 Các vấn đề hiện tại

**Về tìm kiếm:**
- Chỉ tìm theo PatientID, StudyDate, Modality
- Không hỗ trợ tìm kiếm ngôn ngữ tự nhiên
- Không có semantic search
- Không có filter nâng cao

**V về hỗ trợ chẩn đoán:**
- Không tích hợp AI
- Bác sĩ đọc phim thủ công
- Không có second opinion system
- Không có automated screening

**Về tương tác:**
- Không có chatbot
- Không hỗ trợ bệnh nhân tự tra cứu
- Thiếu cơ chế hỏi-đáp
- Không có notification system

**Về quy trình:**
- Thiếu tích hợp end-to-end
- Nhiều phần mềm riêng biệt
- Xuất báo cáo thủ công
- Không có autosave

### 3.1.3 Giải pháp đề xuất

Đề tài xây dựng hệ thống PACS hiện đại với các cải tiến:

| Vấn đề | Giải pháp |
|--------|-----------|
| Tìm kiếm hạn chế | Hybrid Search (Vector + BM25 + RRF) |
| Không có AI | TorchXRayVision cho X-ray analysis |
| Không có chatbot | RAG chatbot với Multi-LLM |
| Thiếu tích hợp | End-to-end: Upload → AI → Report → PDF |
| Giao diện cũ | React SPA hiện đại |

## 3.2 Phân tích hệ thống

### 3.2.1 Yêu cầu chức năng (Functional Requirements)

**FR01 — Quản lý Authentication:**
- FR01.1: Đăng nhập với username/password
- FR01.2: Đăng ký tài khoản mới
- FR01.3: Refresh JWT token
- FR01.4: Đổi mật khẩu
- FR01.5: Phân quyền theo vai trò (RBAC)

**FR02 — Quản lý DICOM:**
- FR02.1: Upload file .dcm
- FR02.2: Parse DICOM metadata
- FR02.3: Lưu trữ trên Orthanc server
- FR02.4: Hiển thị DICOM viewer
- FR02.5: Quản lý worklist (list, filter, search)
- FR02.6: Xóa study
- FR02.7: Auto-create patient account

**FR03 — Quản lý báo cáo:**
- FR03.1: Tạo báo cáo mới
- FR03.2: Chỉnh sửa báo cáo
- FR03.3: Xem báo cáo (readonly)
- FR03.4: Xuất báo cáo PDF
- FR03.5: Autosave draft
- FR03.6: AI Suggest

**FR04 — Chatbot RAG:**
- FR04.1: Chat ngôn ngữ tự nhiên
- FR04.2: Intent detection (8 types)
- FR04.3: Hybrid search
- FR04.4: Graph RAG
- FR04.5: Streaming response (SSE)
- FR04.6: Session management

**FR05 — Phân tích AI:**
- FR05.1: Tự động phân tích khi upload
- FR05.2: Hiển thị kết quả AI
- FR05.3: Tích hợp vào báo cáo
- FR05.4: Batch analysis

**FR06 — Import PDF:**
- FR06.1: Upload PDF báo cáo
- FR06.2: OCR text extraction
- FR06.3: Semantic chunking
- FR06.4: Embedding và lưu trữ

**FR07 — Quản trị:**
- FR07.1: Dashboard thống kê
- FR07.2: Database overview
- FR07.3: Vector explorer
- FR07.4: User management
- FR07.5: OCR test

### 3.2.2 Yêu cầu phi chức năng (Non-Functional Requirements)

| ID | Yêu cầu | Tiêu chí | Mô tả |
|----|---------|----------|-------|
| NFR01 | Hiệu năng | API < 2s | Thời gian phản hồi API |
| NFR02 | Hiệu năng | Search < 1s | Thời gian tìm kiếm |
| NFR03 | Độ tin cậy | Uptime > 99% | Hệ thống luôn sẵn sàng |
| NFR04 | Bảo mật | JWT + RBAC | Xác thực và phân quyền |
| NFR05 | Bảo mật | Password hashing | BCrypt |
| NFR06 | Khả mở rộng | Horizontal scaling | Docker containers |
| NFR07 | Khả sử dụng | Responsive UI | Desktop + Tablet |
| NFR08 | Khả bảo trì | Code documentation | Comments, README |
| NFR09 | Tương thích | Cross-browser | Chrome, Firefox, Edge |

## 3.3 Biểu đồ Use Case

### 3.3.1 Danh sách Actor

| Actor | Ký hiệu | Mô tả | Vai trò |
|-------|----------|-------|---------|
| Technician | TECH | Kỹ thuật viên | Upload DICOM, quản lý worklist |
| Doctor | DOC | Bác sĩ | Đọc phim, viết báo cáo, chat AI |
| Patient | PAT | Bệnh nhân | Xem kết quả, chat hỏi đáp |
| Admin | ADM | Quản trị viên | Quản lý hệ thống |

### 3.3.2 Biểu đồ Use Case tổng quan

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Hệ thống PACS-RAG                                │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │  UC01        │  │  UC02        │  │  UC03        │             │
│  │  Upload      │  │  Xem         │  │  Xem         │             │
│  │  DICOM       │  │  Worklist    │  │  Viewer      │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │  UC04        │  │  UC05        │  │  UC06        │             │
│  │  Tạo/Sửa     │  │  Xuất        │  │  Chat        │             │
│  │  Báo cáo     │  │  PDF         │  │  RAG         │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │  UC07        │  │  UC08        │  │  UC09        │             │
│  │  Phân tích   │  │  Tìm kiếm   │  │  Quản lý    │             │
│  │  AI          │  │  Hybrid      │  │  Users       │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │  UC10        │  │  UC11        │  │  UC12        │             │
│  │  Dashboard   │  │  Import      │  │  Xóa         │             │
│  │  Stats        │  │  PDF         │  │  Study       │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

    Technician ──→ UC01, UC02, UC12
    Doctor ──→ UC02, UC03, UC04, UC05, UC06, UC08
    Patient ──→ UC06, UC07
    Admin ──→ UC02, UC04, UC09, UC10, UC11
```

### 3.3.3 Đặc tả Use Case

**UC01 — Upload DICOM:**

| Trường | Nội dung |
|--------|----------|
| UC-ID | UC01 |
| UC-Name | Upload DICOM |
| Actor | Technician, Admin |
| Precondition | Đã đăng nhập, có file .dcm |
| Main Flow | 1. Actor chọn file .dcm<br/>2. Hệ thống kiểm tra định dạng<br/>3. Parse DICOM metadata<br/>4. Kiểm tra PatientID, StudyUID<br/>5. Upsert Patient vào DB<br/>6. Upload file lên Orthanc<br/>7. Upsert Study vào DB<br/>8. Auto-create patient account<br/>9. Trigger AI analysis (background)<br/>10. Trả kết quả cho frontend<br/>11. Frontend refresh worklist |
| Alternative Flow | 2a. File không phải .dcm → Báo lỗi<br/>4a. Thiếu PatientID → Báo lỗi<br/>6a. Orthanc offline → Bỏ qua, log warning |
| Postcondition | Study mới xuất hiện trên worklist, AI analysis đang chạy |
| Business Rule | Cùng StudyUID → Update, không duplicate |

**UC02 — Xem Worklist:**

| Trường | Nội dung |
|--------|----------|
| UC-ID | UC02 |
| UC-Name | Xem Worklist |
| Actor | Technician, Doctor, Admin |
| Precondition | Đã đăng nhập |
| Main Flow | 1. Actor mở trang Worklist<br/>2. Hệ thống load danh sách studies<br/>3. Hiển thị dashboard stats<br/>4. Hiển thị bảng studies với pagination<br/>5. Actor có thể filter, search |
| Alternative Flow | 3a. Không có study → Hiển thị empty state |
| Postcondition | Danh sách ca chụp hiển thị |

**UC04 — Tạo/Sửa Báo cáo:**

| Trường | Nội dung |
|--------|----------|
| UC-ID | UC04 |
| UC-Name | Tạo/Sửa Báo cáo |
| Actor | Doctor, Admin |
| Precondition | Đã đăng nhập, study đã tồn tại |
| Main Flow | 1. Actor mở trang Report<br/>2. Load study info + AI analysis<br/>3. Nếu chưa có report → Edit mode<br/>4. Nếu có report → View mode<br/>5. Actor điền findings, conclusion<br/>6. (Optional) Click "Gợi ý AI"<br/>7. (Optional) Áp dụng gợi ý<br/>8. Lưu báo cáo<br/>9. Cập nhật study status |
| Alternative Flow | 6a. Không có gợi ý → Thông báo<br/>8a. Thiếu trường bắt buộc → Báo lỗi |
| Postcondition | Báo cáo được lưu, status = REPORTED |

**UC06 — Chat RAG:**

| Trường | Nội dung |
|--------|----------|
| UC-ID | UC06 |
| UC-Name | Chat RAG |
| Actor | Doctor, Patient, Admin |
| Precondition | Đã đăng nhập |
| Main Flow | 1. Actor mở trang Chat<br/>2. Nhập câu hỏi<br/>3. Gửi POST /api/chat (SSE)<br/>4. Hệ thống detect intent<br/>5. Route query theo intent<br/>6. Hybrid search / SQL query / Graph query<br/>7. Build context<br/>8. LLM generate answer<br/>9. Stream response qua SSE<br/>10. Hiển thị câu trả lời |
| Alternative Flow | 4a. Intent không rõ → General path<br/>8a. LLM chính fail → Fallback LLM khác |
| Postcondition | Câu trả lời hiển thị, lưu vào session |

## 3.4 Biểu đồ hoạt động (Activity Diagram)

### 3.4.1 Hoạt động Upload DICOM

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
│ Báo    │  │ Parse DICOM     │
│ lỗi    │  │ metadata        │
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
                         │ Upload Orthanc  │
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
                         │ analysis        │
                         └────────┬────────┘
                                  │
                                  ▼
                         ┌─────────────────┐
                         │ Refresh         │
                         │ Worklist        │
                         └────────┬────────┘
                                  │
                                  ▼
                              ┌───────┐
                              │  End  │
                              └───────┘
```

### 3.4.2 Hoạt động Chat RAG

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
│ Detect Intent   │
└────────┬────────┘
         │
         ▼
    ◇ Intent type?
    │    │    │    │    │
    │    │    │    │    │
    ▼    ▼    ▼    ▼    ▼
┌────┐┌────┐┌────┐┌────┐┌────┐
│SQL ││Sema││Stat││Grph││Temp│
│Path││ntic││Path││Path││late│
└──┬─┘└──┬─┘└──┬─┘└──┬─┘└──┬─┘
   │     │     │     │     │
   ▼     ▼     ▼     ▼     ▼
┌────┐┌────┐┌────┐┌────┐┌────┐
│NL2S││Vect││SQL ││Enti││Temp│
│QL  ││+BM ││Agg ││ty  ││late│
│    ││25  ││    ││Ext ││    │
└──┬─┘└──┬─┘└──┬─┘└──┬─┘└──┬─┘
   │     │     │     │     │
   │     ▼     │     │     │
   │  ┌────┐   │     │     │
   │  │RRF │   │     │     │
   │  │Fusn│   │     │     │
   │  └──┬─┘   │     │     │
   │     │     │     │     │
   │     ▼     │     │     │
   │  ┌────┐   │     │     │
   │  │Rernk│  │     │     │
   │  └──┬─┘   │     │     │
   │     │     │     │     │
   ▼     ▼     ▼     ▼     │
┌─────────────────────────┐ │
│     Build Context       │ │
└────────────┬────────────┘ │
             │              │
             ▼              │
    ┌─────────────────┐     │
    │  LLM Generate   │     │
    └────────┬────────┘     │
             │              │
             ▼              │
    ┌─────────────────┐     │
    │  Stream SSE     │     │
    └────────┬────────┘     │
             │              │
             ▼              │
         ┌───────┐         │
         │  End  │─────────┘
         └───────┘
```

### 3.4.3 Hoạt động Tạo báo cáo

```
┌─────────┐
│  Start  │
└────┬────┘
     │
     ▼
┌─────────────────┐
│ Mở trang Report │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Load study +    │
│ AI analysis     │
└────────┬────────┘
         │
         ▼
    ◇ Có report chưa?
    │           │
    Không       Có
    │           │
    ▼           ▼
┌────────┐  ┌─────────┐
│Edit    │  │ View    │
│Mode    │  │ Mode    │
└───┬────┘  └────┬────┘
    │            │
    ▼            ▼
┌────────┐  ┌─────────┐
│Điền    │  │ Xem AI  │
│form    │  │ Analysis│
└───┬────┘  └────┬────┘
    │            │
    ▼            ▼
┌────────┐  ┌─────────┐
│(Optional)  │ Export  │
│Gợi ý AI│  │ PDF     │
└───┬────┘  └────┬────┘
    │            │
    ▼            │
┌────────┐      │
│Áp dụng │      │
│gợi ý   │      │
└───┬────┘      │
    │            │
    ▼            │
┌────────┐      │
│Lưu     │      │
│report  │      │
└───┬────┘      │
    │            │
    ▼            │
┌────────┐      │
│Update  │      │
│status  │      │
└───┬────┘      │
    │            │
    ▼            ▼
    └────┬───────┘
         │
         ▼
     ┌───────┐
     │  End  │
     └───────┘
```

## 3.5 Biểu đồ lớp phân tích (Class Diagram)

### 3.5.1 Các lớp chính

```
┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                       User                                  │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - username: string                                           │
│ - password_hash: string                                      │
│ - full_name: string                                          │
│ - role: enum(admin,doctor,technician,patient)                │
│ - is_active: boolean                                         │
│ - linked_patient_id: int                                     │
├─────────────────────────────────────────────────────────────┤
│ + login(): Token                                             │
│ + logout(): void                                             │
│ + changePassword(): boolean                                  │
│ + hasPermission(action): boolean                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                      Patient                                │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - patient_id: string                                         │
│ - full_name: string                                          │
│ - birth_date: date                                           │
│ - gender: char                                               │
│ - phone: string                                              │
├─────────────────────────────────────────────────────────────┤
│ + getStudies(): List<Study>                                  │
│ + getReports(): List<Report>                                 │
│ + getAIAnalysis(): List<AIAnalysis>                          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                       Study                                 │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - study_uid: string                                          │
│ - patient_id: int                                            │
│ - study_date: date                                           │
│ - modality: enum                                             │
│ - status: enum(PENDING,REPORTED,VERIFIED)                    │
│ - orthanc_id: string                                         │
├─────────────────────────────────────────────────────────────┤
│ + getReport(): DiagnosticReport                              │
│ + getAIAnalysis(): AIAnalysis                                │
│ + delete(): void                                             │
│ + updateStatus(): void                                       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                 DiagnosticReport                             │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - study_id: int                                              │
│ - doctor_id: int                                             │
│ - findings: text                                             │
│ - conclusion: text                                           │
│ - recommendation: text                                       │
│ - embedding: vector(1024)                                    │
├─────────────────────────────────────────────────────────────┤
│ + create(): void                                             │
│ + update(): void                                             │
│ + exportPDF(): File                                          │
│ + embed(): void                                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     <<entity>>                               │
│                    AIAnalysis                                │
├─────────────────────────────────────────────────────────────┤
│ - id: int                                                    │
│ - patient_id: string                                         │
│ - study_id: int                                              │
│ - findings: jsonb                                            │
│ - predictions: jsonb                                         │
│ - confidence: float                                          │
│ - model_version: string                                      │
├─────────────────────────────────────────────────────────────┤
│ + analyze(): void                                            │
│ + store(): void                                              │
│ + getFindings(): List<Finding>                               │
│ + getPredictions(): Dict<string,float>                       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    <<service>>                               │
│                    RAGEngine                                 │
├─────────────────────────────────────────────────────────────┤
│ - embedding_model: EmbeddingModel                            │
│ - bm25_index: BM25Index                                      │
│ - graph: NetworkXGraph                                       │
├─────────────────────────────────────────────────────────────┤
│ + hybridSearch(query): List<Result>                          │
│ + vectorSearch(embedding): List<Result>                      │
│ + bm25Search(query): List<Result>                            │
│ + rrfFusion(results): List<Result>                           │
│ + rerank(query, results): List<Result>                       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    <<service>>                               │
│                    LLMClient                                 │
├─────────────────────────────────────────────────────────────┤
│ - groq_client: GroqClient                                    │
│ - gemini_client: GeminiClient                                │
│ - ollama_client: OllamaClient                                │
├─────────────────────────────────────────────────────────────┤
│ + generate(prompt): string                                   │
│ + streamGenerate(prompt): Iterator<string>                   │
│ + fallback(prompt): string                                   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    <<service>>                               │
│                 AIAnalysisService                            │
├─────────────────────────────────────────────────────────────┤
│ - model: DenseNet121                                         │
│ - model_name: string                                         │
├─────────────────────────────────────────────────────────────┤
│ + analyzeDicomBytes(bytes): AnalysisResult                   │
│ + preprocessDicom(array): array                              │
│ + getModel(): DenseNet121                                    │
│ + storeResults(): boolean                                    │
└─────────────────────────────────────────────────────────────┘
```

### 3.5.2 Mối quan hệ giữa các lớp

```
User "1" ──────< "*" Study : uploads
User "1" ──────< "*" DiagnosticReport : writes
User "1" ──────< "*" ChatSession : has
Patient "1" ───< "*" Study : has
Study "1" ─────< "0..1" DiagnosticReport : has
Study "1" ─────< "*" AIAnalysis : analyzed_by
ChatSession "1" < "*" ChatTurn : contains
RAGEngine ──────> LLMClient : uses
RAGEngine ──────> EmbeddingModel : uses
RAGEngine ──────> GraphRAG : uses
AIAnalysisService ──> OrthancClient : uses
```

## 3.6 Biểu đồ tuần tự (Sequence Diagram)

### 3.6.1 Tuần tự Upload DICOM

```
Technician    Frontend      Backend       PostgreSQL     Orthanc      AI Model
    │            │              │              │            │            │
    │─Upload────▶│              │              │            │            │
    │            │─POST /upload─▶│              │            │            │
    │            │              │─Parse DICOM──▶│            │            │
    │            │              │              │            │            │
    │            │              │─INSERT ptnt──▶│            │            │
    │            │              │◀─patient_id───│            │            │
    │            │              │              │            │            │
    │            │              │─POST inst────▶│            │            │
    │            │              │◀─orthanc_id──│            │            │
    │            │              │              │            │            │
    │            │              │─INSERT study─▶│            │            │
    │            │              │◀─study_id────│            │            │
    │            │              │              │            │            │
    │            │              │─INSERT user──▶│            │            │
    │            │              │◀─user_id─────│            │            │
    │            │              │              │            │            │
    │            │◀─{study_id}──│              │            │            │
    │◀─Refresh───│              │              │            │            │
    │            │              │              │            │            │
    │            │              │──────────────Background────────────────│
    │            │              │              │            │─analyze()──▶│
    │            │              │              │            │◀─results────│
    │            │              │─INSERT ai────▶│            │            │
    │            │              │              │            │            │
```

### 3.6.2 Tuần tự Chat RAG

```
User          Frontend      Chatbot Svc    PostgreSQL     LLM API
  │              │              │              │              │
  │─Nhập hỏi────▶│              │              │              │
  │              │─POST /chat───▶│              │              │
  │              │  (SSE)        │              │              │
  │              │              │              │              │
  │              │              │─Detect intent─│              │
  │              │              │◀─intent──────│              │
  │              │              │              │              │
  │              │              │─SQL query────▶│              │
  │              │              │◀─results─────│              │
  │              │              │              │              │
  │              │              │─Vector search─▶│              │
  │              │              │◀─results─────│              │
  │              │              │              │              │
  │              │              │─BM25 search──│              │
  │              │              │◀─results─────│              │
  │              │              │              │              │
  │              │              │─RRF fusion───│              │
  │              │              │─Rerank───────│              │
  │              │              │              │              │
  │              │              │─Build context─│              │
  │              │              │              │              │
  │              │              │─Generate─────▶│              │
  │              │              │◀─stream──────│──────────────│
  │              │              │              │              │
  │              │◀─SSE chunks──│              │              │
  │◀─Display────│              │              │              │
  │              │              │              │              │
```

## 3.7 Biểu đồ lớp thiết kế (Design Class Diagram)

### 3.7.1 Backend Package Structure

```
backend-v2/
├── api/                          <<package>>
│   ├── AuthRouter               <<controller>>
│   ├── WorklistRouter           <<controller>>
│   ├── DicomRouter              <<controller>>
│   ├── ReportRouter             <<controller>>
│   ├── ChatRouter               <<controller>>
│   ├── AIAnalysisRouter         <<controller>>
│   ├── AdminRouter              <<controller>>
│   └── SearchRouter             <<controller>>
│
├── core/                         <<package>>
│   ├── AuthUtils                <<service>>
│   ├── RAGEngine                <<service>>
│   ├── EmbeddingModel           <<service>>
│   ├── AIAnalysisService        <<service>>
│   ├── OrthancClient            <<service>>
│   ├── DicomParser              <<utility>>
│   ├── PDFExtractor             <<utility>>
│   └── QueryRouter              <<service>>
│
├── database/                     <<package>>
│   ├── ConnectionPool           <<utility>>
│   └── init_db.sql              <<schema>>
│
├── models/                       <<package>>
│   ├── User                     <<entity>>
│   ├── Patient                  <<entity>>
│   ├── Study                    <<entity>>
│   ├── DiagnosticReport         <<entity>>
│   └── RefreshToken             <<entity>>
│
└── services/                     <<package>>
    └── chatbot/                 <<package>>
        ├── IntentDetector       <<service>>
        ├── LLMClient            <<service>>
        ├── RAGChain             <<service>>
        └── ChatRouter           <<controller>>
```

## 3.8 Thiết kế cơ sở dữ liệu

### 3.8.1 Biểu đồ thực thể quan hệ (ERD)

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   patients   │     │    users     │     │   studies    │
├──────────────┤     ├──────────────┤     ├──────────────┤
│ PK id        │◄──┐ │ PK id        │     │ PK id        │
│ UK patient_id│   │ │ UK username  │     │ UK study_uid │
│ full_name    │   ├─│ FK linked_   │     │ FK patient_id│──▶patients.id
│ birth_date   │   │ │    patient_id│     │ study_date   │
│ gender       │   │ │ password_hash│     │ modality     │
│ phone        │   │ │ full_name    │     │ body_part    │
│ address      │   │ │ role         │     │ description  │
│ created_at   │   │ │ is_active    │     │ status       │
└──────────────┘   │ │ created_at   │     │ FK technician│──▶users.id
                   │ └──────────────┘     │ orthanc_id   │
                   │                      │ num_instances│
                   │                      │ created_at   │
                   │                      └──────┬───────┘
                   │                             │
                   │    ┌────────────────────────┘
                   │    │
                   │    ▼
                   │ ┌──────────────┐     ┌──────────────┐
                   │ │  diagnostic  │     │  ai_analysis  │
                   │ │   reports    │     ├──────────────┤
                   │ ├──────────────┤     │ PK id        │
                   │ │ PK id        │     │ patient_id   │
                   │ │ FK study_id  │     │ FK study_id  │
                   │ │ FK doctor_id │──▶  │ findings     │
                   │ │ findings     │users│ predictions  │
                   │ │ conclusion   │.id  │ confidence   │
                   │ │ recommendation│    │ model_version│
                   │ │ report_date  │     │ analyzed_at  │
                   │ │ embedding    │     └──────────────┘
                   │ │ created_at   │
                   │ └──────────────┘
                   │
                   │ ┌──────────────┐     ┌──────────────┐
                   │ │  rag_sessions│     │  rag_turns   │
                   │ ├──────────────┤     ├──────────────┤
                   │ │ PK id        │     │ PK id        │
                   │ │ FK user_id   │     │ FK session_id│
                   │ │ title        │     │ turn_number  │
                   │ │ created_at   │     │ question     │
                   │ └──────┬───────┘     │ answer       │
                   │        │             │ intent       │
                   │        └────────────▶│ created_at   │
                   │                      └──────────────┘
                   │
                   │ ┌──────────────────────────────┐
                   │ │      chatbot_embeddings      │
                   │ ├──────────────────────────────┤
                   │ │ PK id                        │
                   │ │ content                      │
                   │ │ source                       │
                   │ │ metadata (JSONB)             │
                   │ │ embedding (VECTOR 1024)      │
                   │ │ created_at                   │
                   │ └──────────────────────────────┘
                   │
                   └─patients.id (via metadata->>'patient_id')
```

### 3.8.2 Thiết kế chi tiết từng bảng

**Bảng patients — Thông tin bệnh nhân:**

| STT | Cột | Kiểu | Ràng buộc | Mô tả |
|-----|-----|------|-----------|-------|
| 1 | id | SERIAL | PRIMARY KEY | Khóa chính tự tăng |
| 2 | patient_id | VARCHAR(50) | UNIQUE, NOT NULL | Mã bệnh nhân (VD: IDC0001) |
| 3 | full_name | VARCHAR(100) | NOT NULL | Họ tên đầy đủ |
| 4 | birth_date | DATE | | Ngày sinh |
| 5 | gender | CHAR(1) | CHECK ('M','F') | Giới tính |
| 6 | phone | VARCHAR(20) | | Số điện thoại |
| 7 | address | TEXT | | Địa chỉ |
| 8 | created_at | TIMESTAMP | DEFAULT NOW() | Thời gian tạo |

**Bảng users — Tài khoản người dùng:**

| STT | Cột | Kiểu | Ràng buộc | Mô tả |
|-----|-----|------|-----------|-------|
| 1 | id | SERIAL | PRIMARY KEY | Khóa chính |
| 2 | username | VARCHAR(50) | UNIQUE, NOT NULL | Tên đăng nhập |
| 3 | password_hash | VARCHAR(255) | NOT NULL | Mật khẩu BCrypt |
| 4 | full_name | VARCHAR(100) | | Họ tên |
| 5 | role | VARCHAR(20) | CHECK, NOT NULL | Vai trò |
| 6 | is_active | BOOLEAN | DEFAULT TRUE | Trạng thái |
| 7 | must_change_password | BOOLEAN | DEFAULT FALSE | Yêu cầu đổi MK |
| 8 | linked_patient_id | INT | FK → patients(id) | Liên kết BN |
| 9 | created_at | TIMESTAMP | DEFAULT NOW() | Thời gian tạo |

**Bảng studies — Ca chụp DICOM:**

| STT | Cột | Kiểu | Ràng buộc | Mô tả |
|-----|-----|------|-----------|-------|
| 1 | id | SERIAL | PRIMARY KEY | Khóa chính |
| 2 | study_uid | VARCHAR(200) | UNIQUE, NOT NULL | Study Instance UID |
| 3 | patient_id | INT | FK → patients(id) | Bệnh nhân |
| 4 | study_date | DATE | NOT NULL | Ngày chụp |
| 5 | modality | VARCHAR(10) | CHECK | Loại chụp |
| 6 | body_part | VARCHAR(50) | | Bộ phận chụp |
| 7 | description | TEXT | | Mô tả |
| 8 | status | VARCHAR(20) | DEFAULT 'PENDING' | Trạng thái |
| 9 | technician_id | INT | FK → users(id) | Kỹ thuật viên |
| 10 | orthanc_id | VARCHAR(200) | | Orthanc study ID |
| 11 | num_instances | INT | DEFAULT 0 | Số ảnh |
| 12 | created_at | TIMESTAMP | DEFAULT NOW() | Thời gian tạo |

**Bảng diagnostic_reports — Báo cáo chẩn đoán:**

| STT | Cột | Kiểu | Ràng buộc | Mô tả |
|-----|-----|------|-----------|-------|
| 1 | id | SERIAL | PRIMARY KEY | Khóa chính |
| 2 | study_id | INT | FK, UNIQUE | Ca chụp |
| 3 | doctor_id | INT | FK → users(id) | Bác sĩ đọc |
| 4 | findings | TEXT | NOT NULL | Kết quả |
| 5 | conclusion | TEXT | NOT NULL | Kết luận |
| 6 | recommendation | TEXT | | Đề nghị |
| 7 | report_date | TIMESTAMP | DEFAULT NOW() | Ngày báo cáo |
| 8 | embedding | VECTOR(1024) | | Vector embedding |
| 9 | created_at | TIMESTAMP | DEFAULT NOW() | Thời gian tạo |
| 10 | updated_at | TIMESTAMP | DEFAULT NOW() | Thời gian sửa |

**Bảng ai_analysis — Kết quả AI:**

| STT | Cột | Kiểu | Ràng buộc | Mô tả |
|-----|-----|------|-----------|-------|
| 1 | id | SERIAL | PRIMARY KEY | Khóa chính |
| 2 | patient_id | VARCHAR(100) | NOT NULL | Mã bệnh nhân |
| 3 | study_id | INT | | Ca chụp |
| 4 | findings | JSONB | DEFAULT '[]' | Phát hiện |
| 5 | predictions | JSONB | DEFAULT '{}' | Dự đoán |
| 6 | confidence | FLOAT | DEFAULT 0.0 | Độ tin cậy |
| 7 | model_version | VARCHAR(100) | | Phiên bản model |
| 8 | analyzed_at | TIMESTAMP | DEFAULT NOW() | Thời gian phân tích |
| 9 | created_at | TIMESTAMP | DEFAULT NOW() | Thời gian tạo |

### 3.8.3 Indexes

| Bảng | Index | Loại | Mục đích |
|------|-------|------|----------|
| studies | idx_studies_patient | B-tree | Tìm study theo patient |
| studies | idx_studies_date | B-tree | Tìm study theo ngày |
| studies | idx_studies_status | B-tree | Filter theo status |
| users | idx_users_linked_patient | B-tree | Tìm user theo patient |
| diagnostic_reports | idx_reports_embedding | IVFFlat | Vector similarity |
| ai_analysis | idx_ai_analysis_patient | B-tree | Tìm AI theo patient |
| ai_analysis | idx_ai_analysis_study | B-tree | Tìm AI theo study |
| rag_turns | idx_rag_turns_session | B-tree | Tìm turn theo session |


# CHƯƠNG 4: XÂY DỰNG CHƯƠNG TRÌNH

## 4.1 Công nghệ sử dụng

### 4.1.1 Công nghệ chính

**Backend — Python + FastAPI:**

Python 3.10+ được chọn làm ngôn ngữ chính vì:
- Hệ sinh thái phong phú cho AI/ML (PyTorch, scikit-learn, sentence-transformers)
- Async/await support cho IO-bound operations
- Type hints giúp code maintainable
- Community lớn, tài liệu đầy đủ

FastAPI 0.111.0 được chọn làm web framework vì:
- Hiệu suất cao (so sánh với Node.js, Go)
- Automatic API documentation (Swagger UI, ReDoc)
- Type validation với Pydantic
- Dependency injection system
- WebSocket và SSE support

**Frontend — React + Vite:**

React 18 được chọn vì:
- Component-based architecture
- Virtual DOM cho performance
- Hooks API cho state management
- Ecosystem phong phú (React Router, Axios)

Vite 5 được chọn vì:
- HMR (Hot Module Replacement) cực nhanh
- ES modules cho development
- Optimized production build
- Plugin system

**Database — PostgreSQL + pgvector:**

PostgreSQL 16 được chọn vì:
- ACID compliance
- JSONB support
- Full-text search
- pgvector extension cho vector search
- Community lớn, ổn định

### 4.1.2 Công nghệ phụ trợ

| Công nghệ | Phiên bản | Vai trò |
|-----------|-----------|---------|
| psycopg2 | 2.9.9 | PostgreSQL driver |
| pydicom | 2.4.4 | DICOM parsing |
| TorchXRayVision | 1.0+ | AI model |
| sentence-transformers | 2.7+ | Embedding model |
| rank-bm25 | 0.2.2 | BM25 search |
| NetworkX | 3.x | Knowledge graph |
| reportlab | 4.2.0 | PDF generation |
| PaddleOCR | 3.1+ | OCR |
| PyMuPDF | 1.24+ | PDF reading |
| uvicorn | 0.30.1 | ASGI server |

## 4.2 Xây dựng Backend

### 4.2.1 Cấu trúc thư mục

```
backend-v2/
├── api/                          # API endpoints
│   ├── __init__.py
│   ├── auth.py                  # Authentication APIs
│   ├── worklist.py              # Worklist CRUD
│   ├── dicom.py                 # DICOM upload
│   ├── report.py                # Report CRUD + PDF
│   ├── ai_analysis.py           # AI analysis
│   ├── chat.py                  # Chat API (SSE)
│   ├── admin.py                 # Admin panel
│   ├── search.py                # Search API
│   ├── ask.py                   # Ask API (legacy)
│   ├── export.py                # Export APIs
│   ├── stats.py                 # Statistics
│   ├── report_suggest.py        # AI suggest
│   ├── dicom_editor.py          # DICOM editor
│   └── search.py                # Search API
│
├── core/                         # Business logic
│   ├── __init__.py
│   ├── ai_analysis.py           # TorchXRayVision
│   ├── audit_logger.py          # Audit trail
│   ├── auth_utils.py            # JWT auth
│   ├── chat_orchestrator.py     # Chat flow
│   ├── database.py              # DB connection
│   ├── dicom_ocr.py             # DICOM OCR
│   ├── dicom_parser.py          # DICOM parser
│   ├── document_ingestion.py    # Document processing
│   ├── embeddings.py            # Embedding model
│   ├── grounding.py             # Response grounding
│   ├── intent_classifier.py     # Intent classification
│   ├── nl2sql_engine.py         # NL2SQL
│   ├── orthanc_client.py        # Orthanc API
│   ├── pdf_extractor.py         # PDF extraction
│   ├── pdf_fonts.py             # PDF fonts
│   ├── pipeline_logger.py       # Pipeline logging
│   ├── query_parser.py          # Query parsing
│   ├── query_rewriter.py        # Query rewriting
│   ├── query_router.py          # Query routing
│   ├── rag_engine.py            # Hybrid search
│   ├── rag_generator.py         # RAG generation
│   ├── rag_safety.py            # Safety checks
│   ├── reranker.py              # Reranking
│   └── handlers/                # Intent handlers
│       ├── __init__.py
│       ├── patient_handler.py
│       ├── list_studies_handler.py
│       ├── pdf_handler.py
│       ├── semantic_handler.py
│       └── statistical_handler.py
│
├── database/                     # Database
│   ├── __init__.py
│   ├── connection.py            # Connection pool
│   └── init_db.sql              # Schema
│
├── models/                       # Data models
│   ├── __init__.py
│   ├── patient.py
│   ├── refresh_token.py
│   ├── report.py
│   ├── study.py
│   └── user.py
│
├── services/                     # Service layer
│   ├── __init__.py
│   └── chatbot/
│       ├── __init__.py
│       ├── intent_detector.py
│       ├── llm_client.py
│       ├── rag_chain.py
│       └── router.py
│
├── config/                       # Config files
│   ├── medical_synonyms.json
│   ├── medical_vocab_vn.json
│   └── vocab.json
│
├── fonts/                        # PDF fonts
│   ├── DejaVuSans.ttf
│   └── DejaVuSans-Bold.ttf
│
├── templates/                    # HTML templates
│   └── editor.html
│
├── config.py                     # Configuration
├── main.py                       # Entry point
├── requirements.txt              # Dependencies
├── Dockerfile                    # Docker config
└── .env.example                  # Environment vars
```

### 4.2.2 Entry Point — main.py

```python
# main.py
import logging
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Auto migrations
def run_auto_migrations():
    """Chạy migration khi startup"""
    migrations = [
        ("rag_pipeline_logs", """..."""),
        ("ai_analysis", """..."""),
    ]
    conn = get_connection()
    cur = conn.cursor()
    for name, sql in migrations:
        try:
            cur.execute(sql)
            conn.commit()
            print(f"[Migration] OK: {name}")
        except Exception as e:
            conn.rollback()
    cur.close()
    release_connection(conn)

# Lifespan
@asynccontextmanager
async def lifespan(app):
    print("[PACS++] Starting server...")
    init_db()
    run_auto_migrations()
    yield
    close_all_connections()

# App
app = FastAPI(
    title="PACS-RAG System",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(worklist.router)
app.include_router(dicom.router)
app.include_router(report.router)
app.include_router(ai_analysis.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(search.router)
app.include_router(ask.router)
app.include_router(export.router)
app.include_router(stats.router)
app.include_router(report_suggest.router)
app.include_router(dicom_editor.router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
```

### 4.2.3 Authentication — JWT

```python
# core/auth_utils.py
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

class AuthUtils:
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain: str, hashed: str) -> bool:
        return pwd_context.verify(plain, hashed)

    @staticmethod
    def create_access_token(data: dict) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    @staticmethod
    def get_current_user(token: str = Depends(oauth2_scheme)):
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            username = payload.get("sub")
            if not username:
                raise HTTPException(status_code=401)
        except JWTError:
            raise HTTPException(status_code=401)

        user = get_user_by_username(username)
        if not user:
            raise HTTPException(status_code=401)
        return user
```

### 4.2.4 DICOM Upload API

```python
# api/dicom.py
@router.post("/upload")
async def upload_dicom(
    file: UploadFile,
    current_user: User = Depends(AuthUtils.get_current_user),
):
    """Upload DICOM file → Parse → Store → AI Analysis"""
    # Permission check
    if current_user.role not in ("technician", "admin"):
        raise HTTPException(403, "Chỉ technician/admin được upload")

    # File validation
    if not file.filename.endswith(".dcm"):
        raise HTTPException(400, "Chỉ chấp nhận file .dcm")

    file_bytes = await file.read()

    # 1. Parse DICOM metadata
    metadata = DicomParser.parse(file_bytes)
    if not metadata.get("patient_id") or not metadata.get("study_uid"):
        raise HTTPException(400, "Thiếu PatientID hoặc StudyUID")

    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        # 2. Upsert patient
        cursor.execute("""
            INSERT INTO patients (patient_id, full_name, gender)
            VALUES (%s, %s, %s)
            ON CONFLICT (patient_id) DO NOTHING
            RETURNING id
        """, (metadata["patient_id"], metadata["patient_name"],
              metadata.get("patient_sex")))
        result = cursor.fetchone()
        if result:
            patient_db_id = result["id"]
        else:
            cursor.execute("SELECT id FROM patients WHERE patient_id = %s",
                         (metadata["patient_id"],))
            patient_db_id = cursor.fetchone()["id"]

        # 3. Upload to Orthanc
        try:
            orthanc_result = OrthancClient.upload_dicom(file_bytes)
            orthanc_study_id = orthanc_result.get("ParentStudy", "")
        except Exception:
            orthanc_study_id = ""

        # 4. Upsert study
        cursor.execute("""
            INSERT INTO studies (study_uid, patient_id, study_date,
                               modality, body_part, description,
                               technician_id, orthanc_id, num_instances)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 1)
            ON CONFLICT (study_uid) DO UPDATE SET
                orthanc_id = EXCLUDED.orthanc_id,
                num_instances = studies.num_instances + 1
            RETURNING id
        """, (metadata["study_uid"], patient_db_id,
              metadata.get("study_date"), metadata.get("modality"),
              metadata.get("body_part"), metadata.get("study_description"),
              current_user.id, orthanc_study_id))
        study_db_id = cursor.fetchone()["id"]

        # 5. Auto-create patient account
        cursor.execute("SELECT id FROM users WHERE username = %s",
                      (metadata["patient_id"],))
        if not cursor.fetchone():
            pwd_hash = AuthUtils.hash_password(metadata["patient_id"] + "@")
            cursor.execute("""
                INSERT INTO users (username, password_hash, full_name,
                                  role, linked_patient_id, must_change_password)
                VALUES (%s, %s, %s, 'patient', %s, TRUE)
            """, (metadata["patient_id"], pwd_hash,
                  metadata["patient_name"], patient_db_id))

        conn.commit()

        # 6. Trigger AI analysis (background)
        ai_queued = False
        try:
            import threading
            thread = threading.Thread(
                target=run_ai_from_bytes,
                args=(study_db_id, file_bytes),
                daemon=True
            )
            thread.start()
            ai_queued = True
        except Exception as e:
            print(f"[WARN] AI trigger failed: {e}")

        return {
            "status": "success",
            "study_id": study_db_id,
            "ai_analysis_queued": ai_queued,
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        cursor.close()
        release_connection(conn)
```

### 4.2.5 Hybrid Search Implementation

```python
# core/rag_engine.py
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
import numpy as np

class RAGEngine:
    def __init__(self):
        self.embedding_model = SentenceTransformer(
            'intfloat/multilingual-e5-large-instruct'
        )
        self.bm25_index = None
        self.documents = []

    def hybrid_search(self, query: str, top_k: int = 10):
        """Hybrid search: Vector + BM25 + RRF"""

        # 1. Embed query
        query_embedding = self.embedding_model.encode(
            f"query: {query}"
        )

        # 2. Vector search (pgvector)
        vector_results = self._vector_search(query_embedding, top_k * 2)

        # 3. BM25 search
        bm25_results = self._bm25_search(query, top_k * 2)

        # 4. RRF fusion
        fused = self._rrf_fusion(vector_results, bm25_results)

        # 5. Rerank
        reranked = self._rerank(query, fused, top_k)

        return reranked

    def _vector_search(self, query_embedding, limit):
        """Vector search using pgvector"""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, content, metadata,
                   1 - (embedding <=> %s::vector) AS similarity
            FROM chatbot_embeddings
            ORDER BY embedding <=> %s::vector
            LIMIT %s
        """, (query_embedding.tolist(), query_embedding.tolist(), limit))
        results = cur.fetchall()
        cur.close()
        release_connection(conn)
        return results

    def _bm25_search(self, query, limit):
        """BM25 keyword search"""
        if not self.bm25_index:
            self._build_bm25_index()

        query_tokens = query.split()
        scores = self.bm25_index.get_scores(query_tokens)
        top_indices = np.argsort(scores)[::-1][:limit]

        results = []
        for idx in top_indices:
            if scores[idx] > 0:
                results.append({
                    "id": self.documents[idx]["id"],
                    "content": self.documents[idx]["content"],
                    "score": float(scores[idx]),
                    "rank": len(results) + 1
                })
        return results

    def _rrf_fusion(self, vector_results, bm25_results, k=60):
        """Reciprocal Rank Fusion"""
        scores = {}

        # Vector results
        for rank, doc in enumerate(vector_results):
            doc_id = doc["id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1/(k + rank + 1)

        # BM25 results
        for rank, doc in enumerate(bm25_results):
            doc_id = doc["id"]
            scores[doc_id] = scores.get(doc_id, 0) + 1/(k + rank + 1)

        # Sort by RRF score
        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_docs

    def _rerank(self, query, results, top_k):
        """Rerank results"""
        # Simple reranking by RRF score
        return results[:top_k]
```

## 4.3 Xây dựng Frontend

### 4.3.1 Cấu trúc thư mục

```
frontend-react/src/
├── api/                          # API clients
│   ├── auth.js                  # Auth API
│   ├── worklist.js              # Worklist API
│   ├── dicom.js                 # DICOM API
│   ├── report.js                # Report API
│   ├── chat.js                  # Chat API
│   ├── search.js                # Search API
│   ├── patient.js               # Patient API
│   └── gateway.js               # Gateway API
│
├── components/                   # Reusable components
│   ├── ErrorBoundary.jsx
│   ├── LoadingScreen.jsx
│   ├── layout/
│   │   ├── AppLayout.jsx        # Main layout
│   │   ├── Sidebar.jsx          # Navigation
│   │   └── Topbar.jsx           # Header
│   ├── shared/
│   │   ├── FilterBar.jsx        # Filter component
│   │   ├── RoleGuard.jsx        # Permission guard
│   │   ├── StatCard.jsx         # Statistics card
│   │   ├── StatusBadge.jsx      # Status badge
│   │   └── UploadZone.jsx       # Upload component
│   └── ui/
│       └── AppIcon.jsx          # Icon component
│
├── hooks/                        # Custom hooks
│   └── useAuth.js               # Auth hook
│
├── pages/                        # Page components
│   ├── Login/
│   │   ├── index.jsx
│   │   ├── BrandingPanel.jsx
│   │   └── LoginForm.jsx
│   ├── Worklist/
│   │   └── index.jsx
│   ├── Viewer/
│   │   └── index.jsx
│   ├── Report/
│   │   └── index.jsx
│   ├── Chat/
│   │   ├── index.jsx
│   │   └── chat.css
│   ├── Search/
│   │   ├── index.jsx
│   │   └── search.css
│   ├── Admin/
│   │   └── index.jsx
│   ├── PdfImport/
│   │   ├── index.jsx
│   │   └── styles.css
│   ├── MyStudies/
│   │   └── index.jsx
│   ├── Compare/
│   │   └── index.jsx
│   ├── ChangePassword/
│   │   └── index.jsx
│   ├── Help/
│   │   └── index.jsx
│   └── Placeholder.jsx
│
├── styles/                       # CSS
│   ├── base.css
│   ├── components.css
│   ├── layout.css
│   └── variables.css
│
├── utils/                        # Utilities
│   └── homePath.js
│
├── App.jsx                       # Root component
└── main.jsx                      # Entry point
```

### 4.3.2 Routing — App.jsx

```jsx
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { AuthProvider } from '@/hooks/useAuth'
import AppLayout from '@/components/layout/AppLayout'
import LoginPage from '@/pages/Login'
import WorklistPage from '@/pages/Worklist'
import ViewerPage from '@/pages/Viewer'
import ReportPage from '@/pages/Report'
import ChatPage from '@/pages/Chat'
import SearchPage from '@/pages/Search'
import AdminPage from '@/pages/Admin'
import MyStudiesPage from '@/pages/MyStudies'
import ChangePasswordPage from '@/pages/ChangePassword'

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/change-password" element={<ChangePasswordPage />} />
          <Route element={<AppLayout />}>
            <Route path="/" element={<WorklistPage />} />
            <Route path="/viewer/:id" element={<ViewerPage />} />
            <Route path="/report/:id" element={<ReportPage />} />
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/search" element={<SearchPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="/my-studies" element={<MyStudiesPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
```

### 4.3.3 Worklist Page

```jsx
// pages/Worklist/index.jsx
export default function WorklistPage() {
  const [studies, setStudies] = useState([])
  const [stats, setStats] = useState(null)
  const [filters, setFilters] = useState({})
  const [loading, setLoading] = useState(true)

  const fetchData = useCallback(async () => {
    setLoading(true)
    const [worklistRes, statsRes] = await Promise.all([
      getWorklist(filters),
      getStats(),
    ])
    setStudies(worklistRes.studies || [])
    setStats(statsRes)
    setLoading(false)
  }, [filters])

  useEffect(() => { fetchData() }, [fetchData])

  async function handleUpload(file) {
    const result = await uploadDicom(file)
    fetchData() // Refresh
    return result
  }

  async function handleDelete(study) {
    if (!window.confirm('Xóa ca chụp này?')) return
    await deleteStudy(study.id)
    fetchData()
  }

  return (
    <div className="fade-in">
      {/* Header */}
      <div className="page-header">
        <h2>Worklist</h2>
        <p>{studies.length} ca chụp</p>
      </div>

      {/* Stats */}
      {stats && (
        <div className="stats-row">
          <StatCard value={stats.total} label="Tổng ca" />
          <StatCard value={stats.pending} label="Chờ đọc" />
          <StatCard value={stats.reported} label="Đã đọc" />
          <StatCard value={stats.verified} label="Đã duyệt" />
        </div>
      )}

      {/* Filters */}
      <FilterBar filters={filters} onChange={handleFilterChange} />

      {/* Upload */}
      {canUpload && <UploadZone onUpload={handleUpload} />}

      {/* Table */}
      <table className="data-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Tên BN</th>
            <th>Mã BN</th>
            <th>Ngày chụp</th>
            <th>Modality</th>
            <th>Trạng thái</th>
            <th>Hành động</th>
          </tr>
        </thead>
        <tbody>
          {studies.map(study => (
            <tr key={study.id}>
              <td>{study.id}</td>
              <td>{study.patient_name}</td>
              <td>{study.patient_code}</td>
              <td>{study.study_date}</td>
              <td>{study.modality}</td>
              <td><StatusBadge status={study.status} /></td>
              <td>
                <button onClick={() => navigate(`/viewer/${study.id}`)}>
                  Xem
                </button>
                <button onClick={() => navigate(`/report/${study.id}`)}>
                  Báo cáo
                </button>
                <button onClick={() => handleDelete(study)}>
                  Xóa
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
```

## 4.4 Xây dựng hệ thống Chat RAG

### 4.4.1 Intent Detection

```python
# services/chatbot/intent_detector.py
import re

INTENT_PATTERNS = {
    "patient_info": [
        r"bệnh nhân",
        r"thông tin.*(?:bệnh nhân|bn)",
        r"mã bn",
        r"patient",
    ],
    "study_info": [
        r"ca chụp",
        r"study",
        r"dicom",
        r"phim",
    ],
    "report_search": [
        r"báo cáo",
        r"kết quả",
        r"tìm.*(?:báo cáo|report)",
        r"chẩn đoán",
    ],
    "statistics": [
        r"bao nhiêu",
        r"thống kê",
        r"tổng(?: số)?",
        r"count",
        r"tổng hợp",
    ],
    "semantic": [
        r"có hình ảnh",
        r"phát hiện",
        r"nốt mờ",
        r"xẹp phổi",
        r"viêm phổi",
    ],
    "general": [
        r"là gì",
        r"định nghĩa",
        r"giải thích",
        r"thế nào",
    ],
    "greeting": [
        r"xin chào",
        r"hello",
        r"hi\b",
        r"chào",
    ],
    "farewell": [
        r"tạm biệt",
        r"bye",
        r"goodbye",
    ],
}

def detect_intent(query: str) -> str:
    """Detect intent from user query"""
    query_lower = query.lower().strip()

    # Check each intent
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, query_lower):
                return intent

    # Default to semantic
    return "semantic"
```

### 4.4.2 Multi-LLM Client

```python
# services/chatbot/llm_client.py
import os
import requests

class LLMClient:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")

    def generate(self, prompt: str, system_prompt: str = "") -> str:
        """Generate with fallback chain"""

        # Try Groq first
        try:
            return self._call_groq(prompt, system_prompt)
        except Exception as e:
            print(f"[LLM] Groq failed: {e}")

        # Fallback to Gemini
        try:
            return self._call_gemini(prompt, system_prompt)
        except Exception as e:
            print(f"[LLM] Gemini failed: {e}")

        # Fallback to Ollama
        try:
            return self._call_ollama(prompt, system_prompt)
        except Exception as e:
            print(f"[LLM] Ollama failed: {e}")

        return "Xin lỗi, hệ thống AI暂时不可用。Vui lòng thử lại sau."

    def _call_groq(self, prompt, system_prompt):
        """Call Groq API"""
        import groq
        client = groq.Groq(api_key=self.groq_api_key)
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1024,
        )
        return response.choices[0].message.content

    def _call_gemini(self, prompt, system_prompt):
        """Call Gemini API"""
        import google.generativeai as genai
        genai.configure(api_key=self.gemini_api_key)
        model = genai.GenerativeModel("gemini-pro")
        response = model.generate_content(
            f"{system_prompt}\n\n{prompt}"
        )
        return response.text

    def _call_ollama(self, prompt, system_prompt):
        """Call Ollama API"""
        response = requests.post(
            f"{self.ollama_url}/api/generate",
            json={
                "model": "llama3.1",
                "prompt": f"{system_prompt}\n\n{prompt}",
                "stream": False
            }
        )
        return response.json()["response"]
```

## 4.5 Xây dựng hệ thống phân tích AI

### 4.5.1 AI Analysis Module

```python
# core/ai_analysis.py
import torch
import numpy as np
import torchxrayvision as xrv
import pydicom
from PIL import Image

_model = None
_model_name = "densenet121-res224-all"

def get_model():
    """Get or initialize TorchXRayVision model"""
    global _model
    if _model is not None:
        return _model

    _model = xrv.models.DenseNet(weights=_model_name)
    _model.eval()
    return _model

def analyze_dicom_bytes(file_bytes: bytes) -> dict:
    """Analyze DICOM from file bytes"""
    import tempfile
    import os

    result = {
        'findings': [],
        'predictions': {},
        'confidence': 0.0,
        'success': False,
    }

    try:
        # Write temp file
        with tempfile.NamedTemporaryFile(suffix='.dcm', delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        try:
            # Read DICOM
            ds = pydicom.dcmread(tmp_path)
            pixel_array = ds.pixel_array.astype(np.float32)

            # Preprocess
            pixel_array = pixel_array / pixel_array.max()  # Normalize to 0-1
            pixel_array = (pixel_array - 0.5) / 0.5  # Normalize to -1, 1
            pixel_array = torch.from_numpy(pixel_array).unsqueeze(0).unsqueeze(0)
            pixel_array = torch.nn.functional.interpolate(
                pixel_array, size=(224, 224), mode='bilinear'
            )

            # Inference
            model = get_model()
            with torch.no_grad():
                output = model(pixel_array)
                predictions = output.cpu().numpy()[0]

            # Map to diseases
            diseases = model.pathologies
            findings = []
            for i, disease in enumerate(diseases):
                score = float(predictions[i])
                result['predictions'][disease] = score
                if score > 0.5:
                    findings.append({
                        'disease': disease,
                        'confidence': score
                    })

            result['findings'] = findings
            result['confidence'] = max(predictions)
            result['success'] = True

        finally:
            os.unlink(tmp_path)

    except Exception as e:
        result['error'] = str(e)

    return result

def store_ai_results(conn, cur, study_id, patient_id, findings, predictions, confidence, model_version):
    """Store AI results in database"""
    import json

    cur.execute("""
        INSERT INTO ai_analysis
        (patient_id, study_id, findings, predictions, confidence, model_version, analyzed_at)
        VALUES (%s, %s, %s, %s, %s, %s, NOW())
    """, (
        patient_id,
        study_id,
        json.dumps(findings),
        json.dumps(predictions),
        confidence,
        model_version
    ))
    conn.commit()
```

## 4.6 Kết quả thực nghiệm

### 4.6.1 Screenshots

**Trang Login:**
- Giao diện đăng nhập đơn giản
- Form username/password
- Nút đăng nhập
- Link đổi mật khẩu

**Trang Worklist:**
- Dashboard stats (4 cards: Tổng, Chờ đọc, Đã đọc, Đã duyệt)
- Filter bar (ngày, modality, status, search)
- Upload zone (drag & drop)
- Data table với pagination
- Nút Xem, Báo cáo, Xóa

**Trang Report:**
- Thông tin bệnh nhân
- AI Analysis section (predictions, findings, confidence)
- Form báo cáo (findings, conclusion, recommendation)
- AI Suggest button
- Export PDF button

**Trang Chat:**
- Chat interface
- Input box
- Streaming response
- Session history

### 4.6.2 Benchmark Results

| Operation | Thời gian | Ghi chú |
|-----------|-----------|---------|
| DICOM upload + parse | < 2s | Bao gồm Orthanc upload |
| AI analysis (first load) | ~15s | Model download + load |
| AI analysis (cached) | ~5s | Model đã load |
| Hybrid search | < 1s | Vector + BM25 + RRF |
| LLM response (Groq) | 2-5s | Depends on prompt length |
| LLM response (Gemini) | 3-7s | Depends on prompt length |
| PDF export | < 3s | ReportLab generation |
| Worklist load (200 items) | < 1s | PostgreSQL query |
| Chat session load | < 500ms | Query messages |

### 4.6.3 Thống kê dữ liệu

| Metric | Số lượng |
|--------|---------|
| Studies trong DB | 75+ |
| Patients | 21+ |
| DICOM files | 13,495+ |
| Diagnostic reports | 30+ |
| AI analyses | 50+ |
| Embeddings | 270+ |
| Chat sessions | 20+ |
| Graph nodes | 275 |
| Graph edges | 354 |

### 4.6.4 Đánh giá hiệu năng

**Ưu điểm:**
- API response time < 2s cho hầu hết operations
- Hybrid search cho kết quả chính xác
- AI analysis chạy background, không block user
- Streaming response cho trải nghiệm tốt

**Nhược điểm:**
- AI analysis lần đầu chậm (~15s) do model load
- Vector search chậm khi data lớn (>10K embeddings)
- LLM response phụ thuộc vào external API


# CHƯƠNG 5: KẾT LUẬN

## 5.1 Tổng kết đồ án

Đề tài "Hệ thống PACS tích hợp RAG cho Chatbot Y khoa và Phân tích AI" đã được thực hiện thành công, đáp ứng đầy đủ các mục tiêu đã đề ra.

### 5.1.1 Các mục tiêu đã đạt được

**Mục tiêu 1: Xây dựng hệ thống quản lý DICOM hoàn chỉnh**
- Đã triển khai upload, parse và lưu trữ file DICOM
- Hiển thị hình ảnh với Cornerstone3D viewer
- Quản lý worklist với filter, pagination, search
- Xóa study kèm tất cả dữ liệu liên quan
- Auto-create patient account khi upload

**Mục tiêu 2: Xây dựng chatbot RAG cho y khoa**
- Triển khai hệ thống RAG với Vector Search (pgvector) và BM25
- Reciprocal Rank Fusion (RRF) kết hợp kết quả
- Graph RAG với NetworkX (275 nodes, 354 edges)
- Multi-LLM fallback (Groq → Gemini → Ollama)
- Hỗ trợ 8 intent types

**Mục tiêu 3: Tích hợp AI phân tích hình ảnh X-ray**
- Sử dụng TorchXRayVision DenseNet121
- Phát hiện 18 loại bệnh lý
- Tự động chạy khi upload DICOM
- Tích hợp kết quả vào báo cáo

**Mục tiêu 4: Xây dựng giao diện người dùng hiện đại**
- React SPA với 11 pages
- Hỗ trợ 4 vai trò (Admin, Doctor, Technician, Patient)
- Dashboard thống kê real-time
- Responsive design

### 5.1.2 Số liệu thống kê

| Hạng mục | Số lượng |
|----------|---------|
| API endpoints | 40+ |
| Frontend pages | 11 |
| Database tables | 12 |
| Core modules | 27 |
| AI pathologies | 18 |
| Graph nodes | 275 |
| Graph edges | 354 |
| Embedding dimensions | 1024 |
| Intent types | 8 |
| LLM fallback chain | 3 |

## 5.2 Đánh giá ưu nhược điểm hệ thống

### 5.2.1 Ưu điểm

**1. Tích hợp end-to-end:**
Hệ thống cung cấp quy trình hoàn chỉnh từ upload DICOM, phân tích AI, tạo báo cáo đến xuất PDF. Người dùng không cần sử dụng nhiều phần mềm riêng biệt.

**2. Tìm kiếm thông minh:**
Hybrid Search kết hợp Vector Search (semantic) và BM25 (keyword) với RRF fusion cho kết quả chính xác hơn so với từng phương pháp单独.

**3. AI hỗ trợ chẩn đoán:**
TorchXRayVision phân tích tự động 18 loại bệnh lý, giúp bác sĩ có thêm góc nhìn tham khảo.

**4. Chatbot RAG:**
Trả lời câu hỏi ngôn ngữ tự nhiên, hỗ trợ tìm kiếm thông tin y khoa một cách tự nhiên.

**5. Multi-LLM availability:**
Fallback chain (Groq → Gemini → Ollama) đảm bảo hệ thống luôn sẵn sàng.

**6. Giao diện hiện đại:**
React SPA với UX tốt, responsive, dễ sử dụng.

**7. Phân quyền chặt chẽ:**
4 vai trò với quyền riêng biệt, đảm bảo bảo mật dữ liệu.

### 5.2.2 Nhược điểm

**1. AI performance:**
- Cần GPU để inference nhanh
- Lần đầu load model chậm (~15s)
- Chỉ hỗ trợ X-ray ngực (không CT, MR)

**2. Scalability:**
- NetworkX giới hạn khi data > 10K nodes
- Vector search chậm khi > 10K embeddings
- Single-server architecture

**3. Security:**
- Chưa có OAuth2/SSO
- Rate limiting cơ bản
- Chưa có audit trail đầy đủ

**4. Testing:**
- Chưa có automated test coverage cao
- Chưa có CI/CD pipeline
- Thiếu load testing

**5. Documentation:**
- API documentation cần bổ sung
- User manual chưa đầy đủ
- Deployment guide cần cập nhật

## 5.3 Định hướng phát triển tương lai

### 5.3.1 Ngắn hạn (3-6 tháng)

**1. Multi-modal AI:**
Tích hợp thêm models cho CT, MR, không chỉ X-ray.

**2. Security enhancement:**
- OAuth2, SSO
- Audit trail đầy đủ
- Rate limiting nâng cao

**3. Testing:**
- Unit test coverage > 80%
- Integration tests
- E2E tests

### 5.3.2 Trung hạn (6-12 tháng)

**1. Scaling:**
- Migration NetworkX → Neo4j
- Vector search optimization (HNSW index)
- Microservices architecture

**2. CI/CD:**
- GitHub Actions
- Automated deployment
- Blue-green deployment

**3. Mobile:**
- React Native app cho bệnh nhân
- Push notifications

### 5.3.3 Dài hạn (1-2 năm)

**1. Federated Learning:**
Training model trên nhiều cơ sở y tế mà không chia sẻ dữ liệu.

**2. Multi-language:**
Hỗ trợ tiếng Anh, tiếng Trung.

**3. Analytics:**
Dashboard thống kê nâng cao, predictive analytics.

**4. Integration:**
Tích hợp với HIS, RIS, EMR systems.

## 5.4 Bài học kinh nghiệm

### 5.4.1 Về kỹ thuật

1. **Chọn công nghệ phù hợp:** Python + FastAPI cho backend, React cho frontend là lựa chọn đúng đắn.
2. **Tối ưu database:** pgvector extension giúp vector search trực tiếp trong PostgreSQL, giảm complexity.
3. **Hybrid approach:** Kết hợp nhiều phương pháp tìm kiếm cho kết quả tốt hơn.
4. **Background processing:** AI analysis chạy background để không block user.

### 5.4.2 về quản lý dự án

1. **Agile methodology:** Phát triển theo sprint giúp linh hoạt, dễ điều chỉnh.
2. **Code review:** Review code trước khi merge giúp maintain code quality.
3. **Documentation:** Viết documentation song song với code.

### 5.4.3 Về AI/ML

1. **Pre-trained models:** Sử dụng pre-trained models giúp tiết kiệm thời gian training.
2. **Prompt engineering:** System prompt ảnh hưởng lớn đến chất lượng LLM response.
3. **Evaluation:** Cần metric đánh giá rõ ràng cho RAG system.

---

# TÀI LIỆU THAM KHẢO

1. Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks." Advances in Neural Information Processing Systems, 33.

2. Huang, G., Liu, Z., Van Der Maaten, L., & Weinberger, K. Q. (2017). "Densely Connected Convolutional Networks." Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 4700-4708.

3. Cohen, J. P., Viviano, J. D., Bertin, P., Morrison, P., Hashir, M., & Bertrand, H. (2022). "TorchXRayVision: A library of chest X-ray datasets and models." Medical Imaging with Deep Learning.

4. Johnson, J., Douze, M., & Jégou, H. (2019). "Billion-scale similarity search with GPUs." IEEE Transactions on Big Data, 7(3), 535-547.

5. Robertson, S. E., & Zaragoza, H. (2009). "The Probabilistic Relevance Framework: BM25 and Beyond." Foundations and Trends in Information Retrieval, 3(4), 333-389.

6. Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009). "Reciprocal rank fusion outperforms condorcet and individual rank learning methods." Proceedings of the 32nd international ACM SIGIR Conference on Research and Development in Information Retrieval, pp. 758-759.

7. Reimers, N., & Gurevych, I. (2019). "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks." Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing.

8. FastAPI Documentation. https://fastapi.tiangolo.com/

9. pgvector Documentation. https://github.com/pgvector/pgvector

10. React Documentation. https://react.dev/

11. Cornerstone3D Documentation. https://www.cornerstonejs.org/

12. Orthanc Documentation. https://www.orthanc-server.com/

13. DICOM Standard. https://www.dicomstandard.org/

14. PyTorch Documentation. https://pytorch.org/

15. sentence-transformers Documentation. https://www.sbert.net/

16. NetworkX Documentation. https://networkx.org/

17. PostgreSQL Documentation. https://www.postgresql.org/

18. TorchXRayVision GitHub. https://github.com/mlmed/torchxrayvision

19. Docker Documentation. https://docs.docker.com/

20. Vite Documentation. https://vitejs.dev/

---

# PHỤ LỤC

## Phụ lục A: Docker Compose Configuration

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: pacs_postgres
    restart: always
    ports:
      - "${DB_PORT:-5432}:5432"
    environment:
      POSTGRES_DB: ${DB_NAME:-pacs_db}
      POSTGRES_USER: ${DB_USER:-pacs_user}
      POSTGRES_PASSWORD: ${DB_PASS:?DB_PASS must be set}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backend-v2/database/init_db.sql:/docker-entrypoint-initdb.d/init_db.sql

  orthanc:
    image: orthancteam/orthanc:latest
    container_name: pacs_orthanc
    restart: always
    ports:
      - "${ORTHANC_HTTP_PORT:-8042}:8042"
      - "${ORTHANC_DICOM_PORT:-4242}:4242"
    volumes:
      - ./orthanc/orthanc.json:/etc/orthanc/orthanc.json:ro
      - orthanc_data:/var/lib/orthanc/db

  backend:
    build: ./backend-v2
    container_name: pacs_backend
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      DB_HOST: postgres
      DB_PORT: 5432
      DB_NAME: ${DB_NAME:-pacs_db}
      DB_USER: ${DB_USER:-pacs_user}
      DB_PASS: ${DB_PASS:?DB_PASS must be set}
      JWT_SECRET: ${JWT_SECRET:?JWT_SECRET must be set}
      ORTHANC_URL: http://orthanc:8042
      GROQ_API_KEY: ${GROQ_API_KEY}
      GEMINI_API_KEY: ${GEMINI_API_KEY}
    depends_on:
      - postgres
      - orthanc
    volumes:
      - ./backend-v2:/app

  frontend:
    build: ./frontend-react
    container_name: pacs_frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend

volumes:
  postgres_data:
  orthanc_data:
```

## Phụ lục B: Environment Variables

```env
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=pacs_db
DB_USER=pacs_user
DB_PASS=your_secure_password

# JWT
JWT_SECRET=your_jwt_secret_key_at_least_32_chars

# Orthanc
ORTHANC_URL=http://localhost:8042
ORTHANC_HTTP_PORT=8042
ORTHANC_DICOM_PORT=4242

# LLM APIs
GROQ_API_KEY=gsk_your_groq_api_key
GEMINI_API_KEY=your_gemini_api_key
OLLAMA_URL=http://localhost:11434

# Frontend
VITE_API_URL=http://localhost:8000
VITE_CHATBOT_URL=http://localhost:8001
```

## Phụ lục C: API Documentation

Full API documentation available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Main API Endpoints:

**Authentication:**
- POST /api/auth/login
- POST /api/auth/register
- POST /api/auth/refresh
- POST /api/auth/change-password

**Worklist:**
- GET /api/worklist
- GET /api/worklist/{id}
- DELETE /api/worklist/{id}
- GET /api/worklist/stats/dashboard

**DICOM:**
- POST /api/dicom/upload
- GET /api/dicom/instances/{id}

**Report:**
- GET /api/report/{study_id}
- POST /api/report
- PUT /api/report/{id}
- GET /api/report/{id}/pdf
- POST /api/report/suggest

**AI Analysis:**
- POST /api/ai/analyze
- GET /api/ai/status

**Chat:**
- POST /api/chat (SSE)
- GET /api/chat/sessions

**Admin:**
- GET /api/admin/db-overview
- GET /api/admin/table/{name}
- GET /api/admin/vector/{table}/{id}

## Phụ lục D: Database Schema

```sql
-- Patients table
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

-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'doctor', 'technician', 'patient')),
    is_active BOOLEAN DEFAULT TRUE,
    must_change_password BOOLEAN DEFAULT FALSE,
    linked_patient_id INT REFERENCES patients(id),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Studies table
CREATE TABLE studies (
    id SERIAL PRIMARY KEY,
    study_uid VARCHAR(200) UNIQUE NOT NULL,
    patient_id INT REFERENCES patients(id),
    study_date DATE NOT NULL,
    modality VARCHAR(10) CHECK (modality IN ('CR', 'CT', 'MR', 'US', 'DX', 'MG')),
    body_part VARCHAR(50),
    description TEXT,
    status VARCHAR(20) DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'REPORTED', 'VERIFIED')),
    technician_id INT REFERENCES users(id),
    orthanc_id VARCHAR(200),
    num_instances INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Diagnostic reports table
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

-- AI analysis table
CREATE TABLE ai_analysis (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(100) NOT NULL,
    study_id INTEGER,
    findings JSONB NOT NULL DEFAULT '[]',
    predictions JSONB NOT NULL DEFAULT '{}',
    confidence FLOAT DEFAULT 0.0,
    model_version VARCHAR(100),
    analyzed_at TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Chatbot embeddings table
CREATE TABLE chatbot_embeddings (
    id SERIAL PRIMARY KEY,
    content TEXT,
    source VARCHAR(100),
    metadata JSONB,
    embedding vector(1024),
    created_at TIMESTAMP DEFAULT NOW()
);

-- RAG sessions table
CREATE TABLE rag_sessions (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id),
    title VARCHAR(200),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- RAG turns table
CREATE TABLE rag_turns (
    id SERIAL PRIMARY KEY,
    session_id INT NOT NULL REFERENCES rag_sessions(id) ON DELETE CASCADE,
    turn_number INT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT,
    intent VARCHAR(30),
    report_ids INT[],
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Phụ lục E: Glossary

| Thuật ngữ | Giải thích |
|-----------|------------|
| PACS | Picture Archiving and Communication System |
| DICOM | Digital Imaging and Communications in Medicine |
| RAG | Retrieval-Augmented Generation |
| LLM | Large Language Model |
| BM25 | Best Matching 25 |
| RRF | Reciprocal Rank Fusion |
| SSE | Server-Sent Events |
| JWT | JSON Web Token |
| RBAC | Role-Based Access Control |
| OCR | Optical Character Recognition |
| API | Application Programming Interface |
| SPA | Single Page Application |
| REST | Representational State Transfer |
| CRUD | Create, Read, Update, Delete |
| UML | Unified Modeling Language |
| ERD | Entity-Relationship Diagram |
| UI/UX | User Interface / User Experience |
| GPU | Graphics Processing Unit |
| CPU | Central Processing Unit |
| JSON | JavaScript Object Notation |
| SQL | Structured Query Language |
| HTTP | Hypertext Transfer Protocol |
| HTTPS | HTTP Secure |
| DNS | Domain Name System |
| CDN | Content Delivery Network |
| CI/CD | Continuous Integration / Continuous Deployment |
