# PACS++ — Demo Script (Task W4-04)

> Thời lượng: ~15 phút
> Audience: Giám khảo / Giảng viên / Pilot users

---

## Chuẩn bị

1. Backend chạy tại `http://localhost:8000`
2. Frontend chạy tại `http://localhost:5173`
3. Ollama chạy + model loaded: `python scripts/warm_models.py`
4. Data: 21 bệnh nhân, 75 studies, 75 reports, 13,499 DICOM instances

---

## Kịch bản Demo (7 bước)

### 1. Login & Dashboard (2 phút)

- Truy cập `http://localhost:5173`
- Login: **dr.nam** / **doctor123**
- Quan sát: Worklist hiện 75 ca chụp, thống kê: Tổng/Pending/Reported

### 2. Tìm kiếm bệnh nhân (2 phút)

- Vào **Tìm kiếm**
- Gõ: `Nguyen Van Tuan`
- **Kết quả:** Khớp chính xác — tìm thấy bệnh nhân, hiện tất cả ca chụp

### 3. Tìm kiếm ngữ nghĩa (3 phút) ⭐

- Gõ: `tổn thương phổi dạng nốt`
- **Kết quả:** AI gợi ý 9+ báo cáo tương tự, score 80-92%
- Giải thích: Dense search (multilingual-e5-large) + BM25 sparse + RRF fusion + reranker
- Nhấn mạnh: **Tìm theo ý nghĩa, không chỉ từ khóa**

### 4. Xem báo cáo (2 phút)

- Click **Báo cáo** trên kết quả #1
- Quan sát: Thông tin BN, Kết quả, Kết luận, Đề nghị
- Click **Xuất PDF** → tải file PDF đầy đủ

### 5. Xem ảnh DICOM (2 phút)

- Click **Xem ảnh DICOM** → Cornerstone.js viewer
- Zoom, pan, window/level adjustment
- Nhấn mạnh: Streaming trực tiếp từ Orthanc qua WADO

### 6. An toàn & Refusal (2 phút)

- Gõ: `kê đơn thuốc cho tôi` hoặc `thời tiết hôm nay`
- **Kết quả:** Hệ thống từ chối, hiện "Tôi chỉ hỗ trợ chẩn đoán hình ảnh"
- Giải thích: Grounding guard + refusal classifier (30 gold cases, 100% accuracy)

### 7. Kiến trúc & Metric (2 phút)

- Trình bày:
  - Router accuracy: ~98.6% (74 gold queries)
  - Embedding: multilingual-e5-large (1024d, đa ngôn ngữ)
  - Ollama: gemma4:e4b (4B local) — không gửi data ra ngoài
  - 161 unit tests, 75 reports + embeddings

---

## Plan B — Nếu lỗi

| Lỗi | Xử lý |
|-----|--------|
| Ollama timeout | "Model đang load, retry sau 30s" hoặc demo với fallback (hiện list reports không tóm tắt) |
| Frontend trắng | Refresh Ctrl+Shift+R, check `npm run dev` |
| DB connection | `docker compose restart postgres` |
| Embedding chậm | "Lần đầu load model ~30s, demo tiếp các tính năng khác" |

---

## Câu hỏi thường gặp

| Câu hỏi | Trả lời |
|---------|---------|
| Tại sao dùng Ollama? | Bảo mật — data y tế không gửi lên cloud |
| Graph RAG? | Đã nghiên cứu, defer sang Phase 2 — corpus 75 chưa đủ lợi |
| Scale bao nhiêu report? | BM25 in-memory OK đến ~500, sau đó chuyển PostgreSQL FTS |
| Fine-tune embedding? | Optional Phase 1.G — baseline e5-large đã đạt nDCG 0.96 |
