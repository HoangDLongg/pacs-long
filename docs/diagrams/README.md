# Sơ đồ DATN — `docs/diagrams/`

Mở file `.drawio` bằng [diagrams.net](https://app.diagrams.net) hoặc VS Code extension **Draw.io Integration**.

## Quy trình (đọc trước — làm sau)

| Bước | Mục báo cáo | Nguồn sự thật | Script |
|------|-------------|---------------|--------|
| 1 | §3.5 Hình 3.15 — phân tích chung (1 sơ đồ) | Một lớp tổng quan | vẽ tay / StarUML |
| 2 | §3.6 Hình 3.16–3.28 — tuần tự | **Cùng lifeline với ECB** + luồng `backend-v2` | `generate_sequence_drawio.py` |
| 3 | §3.7 Hình 3.29–3.40 — lớp thiết kế ECB | `ecb_design_data.py` (bám `backend-v2`) | **StarUML** `staruml/generate_ecb_mdj.py` (khuyến nghị) |
| 4 | §3.8.1 Hình 3.43 — ERD (14 bảng) | `init_db.sql` + migrations + chatbot-service | `generate_erd_png.py` |
| 5 | §3.9 Package | Cấu trúc thư mục | vẽ tay |

**Quan trọng:** Tuần tự và lớp thiết kế phải dùng **cùng tên** `Form_*` → `ctrl_*` → `Ent_*`. Script tuần tự import `ecb_participants()` từ ECB — không tự đặt tên lifeline riêng.

**Lưu ý:** `DATN_FULL_REPORT.md` §3.7 hiện vẫn ghi Hình 3.29 = Package Backend (cũ). Số hình đúng theo script: **3.29–3.40 = ECB từng UC**, Package/ERD cần đánh số lại (3.41+) khi cập nhật Word.

## ECB lớp thiết kế (StarUML) — Hình 3.29–3.40 — **khuyến nghị**

Format đúng đồ án: hộp UML 3 ngăn, `<<boundary>>` / `<<control>>` / `<<entity>>` / `<<service>>`, `+ attribute`, `+ method()`.

```bash
python docs/diagrams/staruml/generate_ecb_mdj.py --all
```

Mở file `.mdj` trong **StarUML** → chỉnh layout nếu cần → Export PNG/PDF cho Word.

| Hình | File StarUML | UC |
|------|--------------|-----|
| 3.29 | `staruml/Hinh_3.29_UC01_Upload_DICOM.mdj` | UC01 |
| 3.30 | UC02 Xóa Study | UC02 |
| 3.31 | UC03 Import PDF | UC03 |
| 3.32 | UC05 Quản trị | UC05 |
| 3.33 | UC06 Worklist | UC06 |
| 3.34 | UC07 Viewer | UC07 |
| 3.35 | UC08 Xem báo cáo | UC08 |
| 3.36 | UC09 Tạo/Sửa BC | UC09 |
| 3.37 | UC10 Xuất PDF | UC10 |
| 3.38 | UC11 Chat RAG | UC11 |
| 3.39 | UC12 Phân tích AI | UC12 |
| 3.40 | UC13 Tìm kiếm | UC13 |

Dữ liệu lớp dùng chung: `docs/diagrams/ecb_design_data.py`.

## ECB draw.io / PNG (tùy chọn)

```bash
python docs/diagrams/generate_ecb_robustness_png.py --all
python docs/diagrams/generate_ecb_drawio.py --all
```

*(Bỏ UC04 Dashboard — không có ECB riêng.)*

Chi tiết lớp (attribute/operation): `staruml/generate_ecb_mdj.py` → mở bằng StarUML.

Export PNG từ draw.io: **File → Export as → PNG** (300 DPI).

## Biểu đồ tuần tự (draw.io) — Hình 3.16–3.28

```bash
python docs/diagrams/generate_sequence_drawio.py --all
```

Mũi tên **đơn giản** (block / dashed return) — tự đổi sang UML Message trong draw.io nếu cần.

| File | Hình | UC |
|------|------|-----|
| `Hinh_3.16_UC01_Upload_DICOM_seq.drawio` | 3.16 | UC01 |
| … | … | … |
| `Hinh_3.28_UC02_Xoa_Study_seq.drawio` | 3.28 | UC02 |

## Activity (draw.io mẫu)

| File | UC |
|------|-----|
| `Hinh_3.2_UC01_Upload_DICOM.drawio` | UC01 |
| `Hinh_3.5_UC08_Xem_bao_cao.drawio` | UC08 |
| `Hinh_3.11_UC05_Quan_tri.drawio` | UC05 |

Duplicate tab trong draw.io → chỉnh cho các UC còn lại.

## Chương 4 — Sơ đồ hoạt động (StarUML) — Hình 4.1–4.3

Format UML Activity: InitialNode, Action, Decision, Fork/Join, ControlFlow.

```bash
python docs/diagrams/staruml/generate_ch4_fig41_mdj.py
```

| Hình | File StarUML | Nội dung |
|------|--------------|----------|
| 4.1 | `staruml/Hinh_4.1_Hybrid_Search_activity.mdj` | Hybrid Search |
| 4.2 | (sắp có) | Pipeline RAG |
| 4.3 | (sắp có) | Phân tích AI |

Mở `.mdj` trong **StarUML** → Export PNG cho Word.
