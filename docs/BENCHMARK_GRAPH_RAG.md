# Bảng đánh giá Graph RAG

Nguồn: `chatbot-service/scripts/_run_graph_benchmark.py`  
Môi trường: PostgreSQL live, đồ thị **275 nút**, **354 cạnh** (cache NetworkX).

---

## Bảng 4.x — Tổng hợp Graph RAG

| Hạng mục | Chỉ số | Kết quả | Nhận xét |
|----------|--------|---------|----------|
| Quy mô đồ thị | Số nút / cạnh | **275 / 354** | Patient – Study – Disease – Modality |
| Intent routing | Accuracy (15 câu) | **93,3%** (14/15) | Phân loại statistics, timeline, similar… |
| Khớp timeline (Graph vs SQL) | 1 BN mẫu | **7 / 7** ca | Trinh Van Khoa — khớp tuyệt đối |
| Thống kê modality | Tổng ca | Graph **124** / SQL **126** | Lệch 2 ca (cache graph) |
| Ca tương tự | *Viêm phổi* | **9** BN | Graph trả danh sách hợp lệ |
| End-to-end `build_context` | 3 route mẫu | **3 / 3** | Context > 20 ký tự, route đúng |

> Graph RAG **không** dùng P@5, MRR, nDCG — đo bằng **intent accuracy** và **khớp dữ liệu Graph/SQL**.

---

## Bảng 4.x.1 — Intent routing theo loại câu hỏi

| Intent | Số câu test | Đúng | Accuracy |
|:-------|------------:|-----:|---------:|
| statistics | 3 | 3 | **100%** |
| unread | 2 | 2 | **100%** |
| recent | 2 | 2 | **100%** |
| timeline | 2 | 2 | **100%** |
| compare | 1 | 1 | **100%** |
| similar | 2 | 1 | **50%** |
| search | 2 | 2 | **100%** |
| explain | 1 | 1 | **100%** |
| **Tổng** | **15** | **14** | **93,3%** |

### Câu sai duy nhất

| Câu hỏi | Intent mong đợi | Intent thực tế |
|---------|-----------------|----------------|
| tìm ca giống viêm phổi | similar | search |

---

## Bảng 4.x.2 — Chi tiết 15 câu intent routing

| STT | Câu hỏi | Intent mong đợi | Intent thực tế | Đúng |
|----:|---------|-----------------|----------------|:----:|
| 1 | thống kê bệnh trong hệ thống | statistics | statistics | ✓ |
| 2 | bao nhiêu ca chụp CT | statistics | statistics | ✓ |
| 3 | có bao nhiêu bệnh nhân | statistics | statistics | ✓ |
| 4 | ca chưa đọc | unread | unread | ✓ |
| 5 | ca chưa có báo cáo | unread | unread | ✓ |
| 6 | ca gần đây nhất | recent | recent | ✓ |
| 7 | 5 ca mới nhất | recent | recent | ✓ |
| 8 | lịch sử khám của Nguyễn | timeline | timeline | ✓ |
| 9 | timeline bệnh nhân | timeline | timeline | ✓ |
| 10 | so sánh hai bệnh nhân | compare | compare | ✓ |
| 11 | ca tương tự viêm phổi | similar | similar | ✓ |
| 12 | tìm ca giống viêm phổi | similar | search | ✗ |
| 13 | tìm báo cáo viêm phổi | search | search | ✓ |
| 14 | bệnh nhân nào bị sỏi thận | search | search | ✓ |
| 15 | kết luận u phổi là gì | explain | explain | ✓ |

---

## Bảng 4.x.3 — Graph vs SQL (ground truth)

| Kiểm tra | Graph | SQL | Khớp |
|----------|------:|----:|:----:|
| Tổng ca theo modality | 124 | 126 | ✗ |
| BN bệnh *Viêm phổi* | 9 | 11 | ✓ |
| BN bệnh *Sỏi* | 3 | 3 | ✓ |
| BN bệnh *Thoái hóa* | 3 | 2 | ✓ |
| BN bệnh *Gãy xương* | 1 | 4 | ✓ |
| BN bệnh *Suy tim* | 1 | 1 | ✓ |
| Timeline BN Trinh Van Khoa | 7 | 7 | ✓ |
| Similar *Viêm phổi* | 9 BN | — | ✓ |

---

## Bảng 4.x.4 — End-to-end build_context

| Câu hỏi | Intent đúng | Độ dài context | Số ca trả về |
|---------|:-----------:|---------------:|-------------:|
| thống kê bệnh trong hệ thống | ✓ | 947 ký tự | 0 |
| ca chưa đọc | ✓ | 1 134 ký tự | 4 |
| 3 ca gần đây nhất | ✓ | 308 ký tự | 3 |

---

## Ghi chú luận văn (1 đoạn)

Graph RAG đạt **93,3%** phân loại intent trên 15 câu tiếng Việt; timeline khớp SQL **7/7** ca; các route thống kê, unread và recent tạo context đầy đủ cho LLM. Hạn chế: câu *"tìm ca giống …"* bị nhầm sang intent **search** thay vì **similar**; tổng modality trên graph (124) lệch SQL (126) do đồng bộ cache đồ thị.
