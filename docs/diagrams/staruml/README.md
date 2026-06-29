# StarUML — Biểu đồ UML Chương 3

## Phân rã Use Case (§3.3) — Hình 3.2–3.4

**Kiểu đồ án:** UC **cha** (actor nối vào cha) → `<<include>>` UC **con**; tìm kiếm dùng **generalization** (mũi tên rỗng).

### 3.2 Admin
```
Admin ── Quản lý ca chụp DICOM ──include──► Upload DICOM ──include──► Phân tích AI
      │                              └──include──► Xóa Study
      ├── Quản lý kho tri thức RAG ──include──► Import PDF
      ├── Dashboard thống kê
      ├── Quản trị hệ thống
      └── Đăng nhập ◄──extend── Đổi mật khẩu
```

### 3.3 Bác sĩ
```
Bác sĩ ── Quản lý Worklist ──include──► Xem danh sách ca, Lọc ca chụp
       ├── Xem hình ảnh DICOM
       ├── Quản lý báo cáo ──include──► Xem / Tạo-Sửa / Xuất PDF
       │                      Tạo-Sửa ──extend──► Xem báo cáo
       ├── Chat hỏi đáp AI
       ├── Tìm kiếm hồ sơ ◄── Tìm từ khóa, Tìm kiếm lai (generalization)
       ├── Xem kết quả phân tích AI
       └── Đăng nhập ◄──extend── Đổi mật khẩu
```

### 3.4 Bệnh nhân
```
Bệnh nhân ── Quản lý ca cá nhân ──include──► Xem Viewer
          ├── Xem báo cáo chẩn đoán
          ├── Đăng nhập ◄──extend── Đổi mật khẩu
          └── Đăng xuất
```

| File | Hình |
|------|------|
| `Hinh_3.2_Phan_ra_Admin.mdj` | 3.2 |
| `Hinh_3.3_Phan_ra_Bac_si.mdj` | 3.3 |
| `Hinh_3.4_Phan_ra_Benh_nhan.mdj` | 3.4 |

```bash
python docs/diagrams/staruml/generate_usecase_decomposition.py --all
```

**StarUML:** Nếu thiếu mũi tên Include/Generalization → kéo từ toolbox (Include, Extend, Generalization).

---

| Mục | Loại diagram | Giai đoạn | Hình | Số lượng |
|-----|--------------|-----------|------|----------|
| **§3.4** | Biểu đồ **hoạt động** | Phân tích | 3.2 – 3.14 | 13 UC |
| **§3.5** | Biểu đồ lớp **phân tích** | Phân tích | **3.15** | 1 (tổng quát entity + service) |
| **§3.6** | Biểu đồ **tuần tự** | Phân tích | 3.16 – 3.28 | 13 UC |
| **§3.7** | Biểu đồ lớp **thiết kế** (ECB) | **Thiết kế** | **3.29 – 3.40** | 12 UC |
| **§3.8** | Package + **ERD** | Thiết kế | 3.41 – 3.43 | 3 |

**Không thay §3.5** bằng 12 diagram ECB — §3.5 giữ **1 sơ đồ tổng quát**; 12 diagram ECB nằm ở **§3.7**.

### ECB (§3.7) — mỗi UC một diagram

- `<<boundary>>` Form_* — React UI
- `<<control>>` Ctrl_* — FastAPI handler
- `<<entity>>` — bảng DB
- Nối bằng **Dependency** (nét đứt), **không** dùng Association

## File StarUML (.mdj)

```bash
python docs/diagrams/staruml/generate_ecb_mdj.py --all
python docs/diagrams/staruml/generate_ecb_mdj.py uc01   # một UC
python docs/diagrams/staruml/generate_ecb_mdj.py --list
```

Mở: **StarUML → File → Open → `*.mdj`**

## Ánh xạ Hình ↔ UC (§3.7)

| File | Hình | UC |
|------|------|-----|
| Hinh_3.29_UC01_Upload_DICOM.mdj | 3.29 | UC01 |
| Hinh_3.30_UC02_Xoa_Study.mdj | 3.30 | UC02 |
| Hinh_3.31_UC03_Import_PDF.mdj | 3.31 | UC03 |
| Hinh_3.32_UC05_Quan_tri.mdj | 3.32 | UC05 |
| Hinh_3.33_UC06_Worklist.mdj | 3.33 | UC06 |
| Hinh_3.34_UC07_Viewer.mdj | 3.34 | UC07 |
| Hinh_3.35_UC08_Xem_bao_cao.mdj | 3.35 | UC08 |
| Hinh_3.36_UC09_Tao_Sua_bao_cao.mdj | 3.36 | UC09 |
| Hinh_3.37_UC10_Xuat_PDF.mdj | 3.37 | UC10 |
| Hinh_3.38_UC11_Chat_RAG.mdj | 3.38 | UC11 |
| Hinh_3.39_UC12_Phan_tich_AI.mdj | 3.39 | UC12 |
| Hinh_3.40_UC13_Tim_kiem.mdj | 3.40 | UC13 |

*(Bỏ UC04 Dashboard — chỉ xem thống kê, không có lớp thiết kế ECB riêng.)*

## Package + ERD (§3.8)

| Hình | Nội dung |
|------|----------|
| 3.41 | Cấu trúc package Backend |
| 3.42 | Cấu trúc Chatbot Service |
| 3.43 | ERD |

*(Trong báo cáo hiện tại vẫn là 3.29–3.31 — cần đánh số lại khi cập nhật `DATN_FULL_REPORT.md`.)*
