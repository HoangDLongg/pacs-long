# Chat Feature — Hướng dẫn Test

## Cài đặt dependencies

### Backend (Python)
```bash
cd backend-v2
pip install -r requirements.txt
```

### Frontend (Node.js)
```bash
cd frontend-react
npm install
```

## Chạy hệ thống

### 1. Start Database
```bash
docker-compose up -d postgres
```

### 2. Start Backend
```bash
cd backend-v2
python main.py
```

### 3. Start Frontend
```bash
cd frontend-react
npm run dev
```

## Test Cases

### 1. Test Patient Lookup
- Mở Chat page (`/chat`)
- Nhập: "Bệnh nhân Nguyễn Văn A"
- Mong đợi: Hiển thị thông tin bệnh nhân và danh sách ca chụp

### 2. Test Statistical Query
- Nhập: "Tháng 5 có bao nhiêu ca CT?"
- Mong đợi: Hiển thị số lượng ca CT trong tháng 5

### 3. Test Semantic Search
- Nhập: "Tìm báo cáo về bệnh phổi"
- Mong đợi: Hiển thị danh sách báo cáo liên quan

### 4. Test PDF Upload
- Click nút 📎 để upload file PDF
- Nhập câu hỏi về nội dung PDF
- Mong đợi: Trả lời dựa trên nội dung PDF

### 5. Test Multi-turn Conversation
- Tạo session mới
- Nhập nhiều câu hỏi liên quan
- Mong đợi: Hệ thống duy trì context giữa các câu hỏi

## API Endpoints

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| POST | `/api/chat/sessions` | Tạo session mới |
| GET | `/api/chat/sessions` | Liệt kê sessions |
| GET | `/api/chat/sessions/{id}` | Lấy session chi tiết |
| DELETE | `/api/chat/sessions/{id}` | Xóa session |
| POST | `/api/chat/sessions/{id}/messages` | Gửi message (SSE) |
| POST | `/api/chat/sessions/{id}/upload` | Upload PDF |

## Intent Types

| Intent | Trigger | Handler |
|--------|---------|---------|
| PATIENT_LOOKUP | Tên bệnh nhân, mã BN | Tìm trong database |
| STATISTICAL | "bao nhiêu", "thống kê" | NL2SQL → PostgreSQL |
| SEMANTIC | "tìm kiếm", "liên quan" | RAG hybrid search |
| PDF_QUERY | Khi có PDF text | LLM phân tích PDF |
| GENERAL | Mặc định | LLM trả lời chung |

## Troubleshooting

### Lỗi "Module not found"
```bash
pip install pymupdf pytesseract Pillow httpx
```

### Lỗi "Tesseract not found"
- Windows: Tải từ https://github.com/UB-Mannheim/tesseract/wiki
- Linux: `sudo apt install tesseract-ocr tesseract-ocr-vie`

### Lỗi "Ollama not running"
```bash
ollama serve
ollama pull qwen2.5-coder:7b
```

### Lỗi CORS
Kiểm tra `main.py` có thêm domain frontend vào `allow_origins`
