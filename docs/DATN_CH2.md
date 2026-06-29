## **CHƯƠNG 2. CƠ SỞ LÝ THUYẾT**

## **2.1. PACS và DICOM**

**PACS** (Picture Archiving and Communication System) là hệ thống lưu trữ, truyền tải và hiển thị hình ảnh y khoa số. Kiến trúc điển hình gồm thiết bị chụp (modalities), máy chủ DICOM, worklist/viewer và hệ thống báo cáo; thường liên kết HIS/RIS. PACS cổ điển chủ yếu tra cứu theo metadata — hạn chế khai thác ngữ nghĩa trong báo cáo, là động lực bổ sung RAG và AI (triển khai tại Chương 3–4).

**DICOM** (Digital Imaging and Communications in Medicine) quy định định dạng và trao đổi ảnh y khoa. File DICOM gồm **metadata** và **pixel data**.

*Bảng 2.1 — Các tag DICOM thường dùng*

| Tag | Tên | Mô tả |
| --- | --- | --- |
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

## **2.2. Retrieval-Augmented Generation**

### **2.2.1. RAG**

**RAG** (Retrieval-Augmented Generation) kết hợp **truy hồi** thông tin với **sinh văn bản** của mô hình ngôn ngữ lớn (LLM) [1], nhằm giảm hallucination và hạn chế knowledge cutoff. Quy trình tổng quát gồm bốn bước: (1) xử lý truy vấn, (2) retrieval — tìm tài liệu liên quan trong corpus, (3) augmentation — ghép ngữ cảnh vào prompt, (4) generation — LLM sinh câu trả lời bám nguồn.

*Bảng 2.2 — Các biến thể kiến trúc RAG*

| Kiến trúc | Đặc điểm | Khi nào dùng |
| --------- | -------- | ------------ |
| **Naive RAG** | Vector search → top-k chunks → LLM | Prototype nhanh |
| **Advanced RAG** | Hybrid search, rerank, query rewriting, metadata filtering | Hệ thống production thông thường |
| **Graph RAG** | Xây Knowledge Graph, truy vấn theo thực thể và quan hệ trước khi sinh | Dữ liệu có nhiều mối liên hệ phức tạp |
| **Agentic RAG** | Agent tự quyết định tìm kiếm gì, gọi công cụ nào, lặp nhiều bước | Tác vụ reasoning phức tạp |
| **Modular RAG** | Mọi thành phần tách rời (Retriever, Reranker, KG, Agent, Validator…) | Doanh nghiệp lớn, dễ mở rộng |
| **Adaptive RAG** | Tự chọn chiến lược retrieval theo từng câu hỏi | Tối ưu chi phí và độ chính xác |

Trong y khoa, RAG trả lời dựa trên **corpus nội bộ** (báo cáo, hồ sơ ca chụp), phù hợp yêu cầu truy nguồn và kiểm chứng. Đề tài cần vừa tìm kiếm ngữ nghĩa trên văn bản báo cáo, vừa truy vấn theo quan hệ bệnh nhân–ca chụp–bệnh lý (timeline, thống kê, ca tương tự). Bảng 2.3 so sánh hai hướng phù hợp nhất với bài toán này.

*Bảng 2.3 — So sánh kiến trúc RAG theo tiêu chí đề tài*

| Tiêu chí | Advanced RAG | Graph RAG |
| -------- | ------------ | --------- |
| Tìm kiếm metadata (ngày, modality, tên BN) | ✓ (SQL / filter) | ✓ (truy vấn đồ thị) |
| Tìm kiếm ngữ nghĩa (findings, conclusion) | ✓ (dense + BM25 + hybrid) | Hạn chế nếu chỉ dùng graph |
| Khai thác quan hệ thực thể (timeline, liên kết bệnh) | ✗ | ✓ |
| Thống kê tổng hợp ("bao nhiêu ca viêm phổi tháng 3?") | Khó chỉ bằng vector | ✓ |
| Độ phức tạp triển khai | Trung bình | Cao hơn (xây và duy trì KG) |
| Phù hợp quy mô đồ án | ✓ | ✓ (khi dùng thư viện đồ thị nhẹ) |

**Kết luận:** Đề tài chọn **Advanced RAG** làm nền (hybrid search, rerank, LLM) và **bổ sung Graph RAG** cho các intent cấu trúc (timeline, statistics, similar, compare) — không dùng Graph RAG thay thế hoàn toàn vector search. Chi tiết triển khai tại Chương 3–4.

### **2.2.2. Embedding**

**Vector embedding** (dense retrieval) chuyển văn bản thành vector số có chiều cố định trong không gian nhiều chiều. Hai đoạn văn **gần về ngữ nghĩa** sẽ có vector **gần nhau** khi đo bằng độ tương đồng cosine — tức góc giữa hai vector nhỏ. Ví dụ: *"xẹp phổi"* và *"atelectasis"* thường được xếp gần nhau, trong khi tìm kiếm từ khóa đơn thuần chỉ khớp khi trùng chữ.

**Bi-encoder** mã hóa câu hỏi và tài liệu **riêng biệt**, nên vector báo cáo có thể **lưu trước** khi lập chỉ mục; khi người dùng hỏi, hệ thống chỉ cần mã hóa truy vấn rồi so khớp nhanh trên toàn corpus — phù hợp kho báo cáo PACS có hàng trăm đến hàng nghìn bản ghi. Mô hình embedding đa ngôn ngữ thường phân biệt vai trò truy vấn và tài liệu (prefix *query* / *passage*) để mô hình học cách **so khớp** câu hỏi với đoạn báo cáo, không chỉ biểu diễn nghĩa từng câu đứng một mình.

*Bảng 2.4 — So sánh các họ mô hình embedding đa ngôn ngữ (tham khảo)*

| Tiêu chí | BGE-M3 | multilingual-e5-large | GTE-multilingual |
| -------- | ------ | --------------------- | ---------------- |
| Hỗ trợ tiếng Việt | Tốt | Tốt | Tốt |
| Prefix query/passage | Có | Có | Có (một số biến thể) |
| Điểm mạnh retrieval đa ngôn ngữ | Dense + sparse tích hợp | Ổn định trên benchmark MTEB | Cạnh tranh nhưng ít tài liệu miền y khoa VN |
| Phù hợp hybrid với BM25 riêng | Trùng vai trò sparse | Bổ sung tốt cho BM25 | Khả thi |

**Lập luận lý thuyết:** Với báo cáo chủ yếu tiếng Việt xen thuật ngữ Anh, cần mô hình **đa ngôn ngữ**, hỗ trợ **phân biệt truy vấn–tài liệu**, và vector đủ chi tiết để phân biệt findings tương tự. Đề tài chọn họ **e5** vì thỏa các tiêu chí trên và phối hợp tốt với BM25 trong kiến trúc hybrid (lý do kỹ thuật và tham số tại **mục 3.9**, Chương 4).

### **2.2.3. BM25**

**BM25** (Best Matching 25) thuộc họ **sparse retrieval** — truy hồi dựa trên **từ khóa** và tần suất xuất hiện, không dùng vector ngữ nghĩa [2]. Mỗi tài liệu được xem như tập từ có trọng số; truy vấn gồm các từ khóa, hệ thống cộng điểm theo mức độ khớp.

**Nguyên lý cốt lõi:**

- **TF (Term Frequency):** từ xuất hiện nhiều lần trong một báo cáo thường gợi ý liên quan hơn, nhưng cần giảm ảnh hưởng của báo cáo quá dài (tránh “điểm cao chỉ vì dài”).
- **IDF (Inverse Document Frequency):** từ xuất hiện ở hầu hết mọi báo cáo (ví dụ *"bệnh nhân"*) mang ít giá trị phân biệt; từ hiếm hoặc chuyên ngành (tên bệnh, mã ICD) được **ưu tiên** hơn.
- **BM25** kết hợp TF và IDF, đồng thời **chuẩn hóa độ dài** tài liệu — là biến thể cải tiến của mô hình TF-IDF, được dùng rộng rãi trong tìm kiếm văn bản.

**Ưu điểm trong miền y khoa:** khớp chính xác mã bệnh nhân, tên thuốc, viết tắt lâm sàng (*"TB phổi"*, *"XN COVID"*) khi người dùng gõ đúng hình thức từ — trường hợp tìm kiếm ngữ nghĩa đôi khi trả về ca “giống nghĩa” nhưng sai đối tượng. **Hạn chế:** không hiểu đồng nghĩa sâu (*"xẹp phổi"* vs *"atelectasis"*) nếu không bổ sung expansion. Vì vậy BM25 được dùng **cùng** embedding trong hybrid search (mục 2.2.4).

### **2.2.4. Hybrid Search**

**Tìm kiếm lai** chạy **song song** hai hướng truy hồi trên cùng corpus:

- **Dense search** (mục 2.2.2): tìm theo ngữ nghĩa, mô tả lâm sàng, diễn đạt lại câu hỏi.
- **Sparse search** (mục 2.2.3): tìm theo từ khóa, mã, thuật ngữ viết đúng chính tả.

Hai kênh **bù trừ** điểm mạnh — điểm yếu của nhau. Trong PACS-RAG, corpus vừa có đoạn findings dài vừa có metadata và mã định danh ngắn; hybrid là hướng tự nhiên trước khi gộp kết quả bằng RRF.

### **2.2.5. RRF**

**Reciprocal Rank Fusion (RRF)** là phương pháp **trộn thứ hạng** từ nhiều danh sách kết quả [3]. Thay vì cộng trực tiếp điểm dense và điểm BM25 (hai thang đo khác nhau, khó so sánh công bằng), RRF xem mỗi tài liệu **đứng thứ mấy** trong từng danh sách rồi cộng điểm theo quy tắc “càng xếp cao càng có điểm, nhưng giảm dần khi hạ hạng”.

Ý nghĩa thực tiễn: báo cáo xuất hiện **cao trên cả hai kênh** (vừa khớp nghĩa, vừa khớp từ khóa) được đẩy lên đầu. Tham số trộn có thể điều chỉnh theo loại câu hỏi — câu ngắn, nhiều mã hoặc tên riêng thì tăng vai trò sparse. Chi tiết cài đặt tại Chương 4.

### **2.2.6. Reranking**

Sau hybrid và RRF, danh sách đầu vẫn có thể chứa đoạn **liên quan một phần** vì bi-encoder chỉ mã hóa truy vấn và tài liệu **tách rời**, chưa đọc chung ngữ cảnh cặp (câu hỏi, đoạn báo cáo).

**Reranking** bổ sung bước **xếp hạng lại** bằng **cross-encoder**: đưa cả câu hỏi và từng đoạn văn vào cùng một mô hình, chấm điểm mức liên quan trực tiếp — chính xác hơn bi-encoder nhưng tốn thời gian hơn, nên chỉ áp dụng trên tập nhỏ đã lọc sơ bộ [6].

Luồng lý thuyết trong pipeline RAG:

```
Câu hỏi → Truy hồi (Hybrid + RRF) → Top ~50 đoạn
        → Rerank (Cross-Encoder)  → Top ~5 đoạn
        → LLM sinh câu trả lời
```

Bước rerank **thu hẹp ngữ cảnh** trước khi đưa vào LLM: giảm nhiễu, tiết kiệm context window, tăng khả năng câu trả lời bám đúng báo cáo. Mô hình và ngưỡng cụ thể trình bày tại Chương 4.

### **2.2.7. LLM**

**Mô hình ngôn ngữ lớn** (LLM) dựa trên kiến trúc **Transformer** [11]: xử lý văn bản thành chuỗi token, qua nhiều lớp **self-attention** để mỗi token “nhìn” ngữ cảnh xung quanh, từ đó học cách **dự đoán từ tiếp theo** và sinh câu trả lời mạch lạc.

**Self-attention** là nền tảng khả năng tổng hợp thông tin trong câu dài và trả lời câu hỏi mở. Tuy nhiên mỗi mô hình có **context window** giới hạn — số token tối đa xử lý trong một lần. Chatbot PACS phải chứa câu hỏi, hướng dẫn hệ thống và các đoạn báo cáo truy hồi; vì vậy cần reranking (mục 2.2.6) để chỉ giữ vài đoạn liên quan nhất.

**Hallucination** (ảo giác) là khi LLM sinh nội dung **nghe hợp lý nhưng không có căn cứ** — đặc biệt nguy hiểm trong y khoa (bịa tên bệnh, số liệu, kết luận). Nguyên nhân: mô hình được huấn luyện để luôn cố trả lời; kiến thức “nhớ trong tham số” có thể lỗi thời hoặc không đúng dữ liệu nội bộ bệnh viện.

**Mối liên hệ RAG — LLM:** RAG không thay thế LLM mà **bổ sung nguồn tri thức bên ngoài**. Hệ thống truy hồi báo cáo và metadata thật, ghép vào prompt (**grounding**), yêu cầu LLM trả lời dựa trên ngữ cảnh đó; có thể thêm bước **validation** kiểm tra câu trả lời có được nguồn hỗ trợ hay không. Đây là lý do chatbot — trung tâm đồ án — được xây trên pipeline RAG thay vì gọi LLM trực tiếp không có truy hồi. Lựa chọn nhà cung cấp LLM thuộc tầng triển khai (**mục 3.9**, Chương 4).

### **2.2.8. Graph RAG**

**Knowledge Graph (KG)** biểu diễn thực thể và quan hệ có hướng: nút (node) là đối tượng miền, cạnh (edge) là liên kết ngữ nghĩa. Trong PACS-RAG, đồ thị mô hình hóa chuỗi chẩn đoán hình ảnh:

```
Patient → Study → Series → Report → Disease
   │         │                             
   └─ HAS_STUDY ─┘    REPORT_MENTIONS ─────┘
```

- **Patient:** bệnh nhân (định danh, giới tính).
- **Study:** ca chụp (ngày, modality, trạng thái báo cáo).
- **Series:** tập ảnh trong ca (mô tả series).
- **Report:** báo cáo chẩn đoán (findings, conclusion).
- **Disease:** nhãn bệnh lý trích từ báo cáo hoặc AI.

**Graph retrieval** khác **vector retrieval** ở chỗ truy vấn theo **cấu trúc và điều kiện logic**, không chỉ độ tương đồng ngữ nghĩa:

| Loại truy vấn | Vector retrieval | Graph retrieval |
| ------------- | ---------------- | --------------- |
| *"bệnh nhân viêm phổi"* | Tìm báo cáo có ngữ nghĩa gần "viêm phổi" | Có thể làm được, tương tự vector |
| *"các bệnh nhân từng chụp CT sau khi có XQ bất thường"* | Khó: cần hiểu quan hệ thời gian và modality | Duyệt Study(XQ) → Study(CT) theo Patient, lọc điều kiện |
| *"tháng 3 có bao nhiêu ca tràn dịch?"* | Dễ trôi sang đoạn mô tả, khó đếm chính xác | Đếm nút Disease/Effusion gắn Study trong khoảng thời gian |
| *"ca tương tự bệnh nhân A"* | So sánh embedding báo cáo | Kết hợp neighbor theo Disease + modality |

Graph RAG **không thay thế** hybrid search trên văn bản tự do, mà **bổ sung** cho các câu hỏi có cấu trúc (timeline, thống kê, so sánh, ca tương tự). Kết quả đánh giá truy hồi trình bày tại **Chương 4**.

## **2.3. AI phân tích ảnh X-quang**

Ngoài chatbot hỗ trợ tra cứu thông tin trên báo cáo và metadata, hệ thống còn tích hợp **mô hình AI hỗ trợ phân tích ảnh X-quang ngực** ngay trên viewer — gợi ý nhãn bệnh lý tham khảo khi bác sĩ đọc phim. Vì vậy, sau phần RAG (xử lý ngôn ngữ), đề tài cần trình bày cơ sở lý thuyết về **CNN** và các mô hình học sâu dùng trong chẩn đoán hình ảnh; phần dưới tập trung vào pipeline inference pretrained, không đi sâu huấn luyện từ đầu.

### **2.3.1. CNN**

**Mạng nơ-ron tích chập (CNN)** trích xuất đặc trưng không gian từ ảnh qua các lớp convolution và pooling, phù hợp bài toán phân loại và phát hiện trên ảnh y tế.

### **2.3.2. DenseNet**

**DenseNet** (Densely Connected Convolutional Networks) [4] kết nối dày đặc giữa các lớp, tái sử dụng đặc trưng và cải thiện luồng gradient. **DenseNet121** thường dùng cho phân loại **đa nhãn** (multi-label) trên X-quang ngực: một ảnh có thể mang nhiều dấu hiệu bất thường đồng thời. **Transfer learning** từ dataset lớn (CheXpert, NIH ChestX-ray…) cho phép inference pretrained khi dữ liệu gán nhãn khan hiếm.

### **2.3.3. TorchXRayVision**

**TorchXRayVision** cung cấp mô hình pretrained trên corpus X-quang công khai [5][12]. Mô hình `densenet121-res224-all` đầu ra **18 xác suất** bệnh lý; ngưỡng thường dùng 0,5. Kết quả **chỉ tham khảo**; bác sĩ quyết định chẩn đoán cuối.

*Bảng 2.5 — 18 nhãn bệnh lý (TorchXRayVision)*

| STT | Nhãn (EN) | Mô tả (VI) | Nhóm |
| --- | --------- | ---------- | ---- |
| 1 | Atelectasis | Xẹp phổi | Nhu mô phổi |
| 2 | Consolidation | Đông đặc phổi | Nhu mô phổi |
| 3 | Infiltration | Thâm nhiễm phổi | Nhu mô phổi |
| 4 | Lung Opacity | Mờ phổi | Nhu mô phổi |
| 5 | Lung Lesion | Tổn thương phổi | Nhu mô phổi |
| 6 | Pneumonia | Viêm phổi | Nhu mô phổi |
| 7 | Emphysema | Khí phế thũng | Nhu mô phổi |
| 8 | Fibrosis | Xơ phổi | Nhu mô phổi |
| 9 | Edema | Phù phổi | Nhu mô phổi |
| 10 | Mass | Khối u | Focal |
| 11 | Nodule | Nốt phổi | Focal |
| 12 | Effusion | Tràn dịch màng phổi | Màng phổi |
| 13 | Pleural Thickening | Dày màng phổi | Màng phổi |
| 14 | Pneumothorax | Tràn khí màng phổi | Màng phổi |
| 15 | Cardiomegaly | Tim to | Tim–trung thất |
| 16 | Enlarged Cardiomediastinum | Trung thất to | Tim–trung thất |
| 17 | Hernia | Thoát vị lồng ngực | Khác |
| 18 | Fracture | Gãy xương | Khác |

## **2.4. OOAD và UML**

Đề tài áp dụng **Phân tích và Thiết kế Hướng đối tượng** (OOAD), sử dụng **UML**: Use Case, Activity, Sequence, Class; kèm **ERD** cho thiết kế cơ sở dữ liệu. Chi tiết biểu đồ tại **Chương 3**.

## **2.5. Tổng kết chương**

Chương 2 trình bày **cơ sở lý thuyết** — không đi vào framework hay công cụ triển khai. Ba trụ cột nội dung:

1. **PACS/DICOM** (§2.1): chuẩn lưu trữ và trao đổi ảnh y khoa.
2. **RAG** (§2.2): từ embedding và BM25 → hybrid, RRF, reranking → LLM (Transformer, hallucination) → Graph RAG; kèm lập luận chọn Advanced + Graph và so sánh mô hình embedding e5.
3. **AI X-quang** (§2.3): CNN, DenseNet, TorchXRayVision — bổ trợ đọc phim, tách biệt với chatbot ngôn ngữ.

Phương pháp **OOAD/UML** (§2.4) là khung mô hình hóa thiết kế. Toàn bộ lựa chọn công nghệ (FastAPI, React, PostgreSQL, pgvector, Orthanc, Cornerstone, Docker Compose…) và kiến trúc triển khai nằm tại **mục 3.9 Chương 3**; hiện thực hóa và benchmark tại **Chương 4**.
