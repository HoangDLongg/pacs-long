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
