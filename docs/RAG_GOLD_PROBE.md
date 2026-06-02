# RAG Gold — ILIKE Corpus Probe

Mục đích: với mỗi query, probe ILIKE corpus để biết report nào **thật sự chứa** keyword (gap thực tế vs gap annotation).

Corpus: 75 reports (id 419-493).

---

## RAG001 — `tổn thương phổi dạng nốt`

- **`ILIKE %nốt mờ phổi%`** → 1 reports: [426]
- **`ILIKE %nốt phổi%`** → 0 reports: []
- **`ILIKE %nốt đặc%`** → 6 reports: [482, 483, 487, 488, 489, 493]
- **`ILIKE %nodule%`** → 0 reports: []

**Union 7 candidates** (top 10 chi tiết):

### Report #426 — CT

**Findings (250 chars):**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới
```
**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #482 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```
**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

### Report #483 — MG

**Findings (250 chars):**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```
**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #487 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```
**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #488 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```
**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

### Report #489 — MG

**Findings (250 chars):**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```
**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #493 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```
**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

---

## RAG002 — `viêm phổi`

- **`ILIKE %viêm phổi%`** → 0 reports: []
- **`ILIKE %đông đặc%`** → 0 reports: []
- **`ILIKE %pneumonia%`** → 0 reports: []
- **`ILIKE %consolidation%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG003 — `tràn dịch màng phổi`

- **`ILIKE %tràn dịch%`** → 1 reports: [426]
- **`ILIKE %màng phổi%`** → 4 reports: [426, 438, 444, 445]
- **`ILIKE %pleural effusion%`** → 0 reports: []

**Union 4 candidates** (top 10 chi tiết):

### Report #426 — CT

**Findings (250 chars):**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới
```
**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #438 — CT

**Findings (250 chars):**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to. Vôi hóa thành quai động mạch chủ
- Dày màng phổi đỉnh hai bên.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Bóng mờ tim to.
- Vôi hóa thành quai động mạch chủ.
- Dày màng phổi đỉnh hai bên.

### Report #444 — CR

**Findings (250 chars):**

```
- Lồng ngực mất cân đối cong vẹo cột sống
- Phổi hai bên kém sáng nốt mờ vị trí sát màng phổi phải
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to quai động mạch chủ vồng vôi hóa thành.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ nốt mờ vị trí sát màng phổi phải.
- Quai động mạch chủ vồng vôi hóa thành.
- Cong vẹo cột sống.

### Report #445 — CR

**Findings (250 chars):**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác 2 phổi dày màng phổi đỉnh 2 bên rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh l
```
**Conclusion:** - Hình ảnh tổn thương phổi kẽ 2 bên.

---

## RAG004 — `u gan`

- **`ILIKE %nốt gan%`** → 3 reports: [468, 472, 476]
- **`ILIKE %khối gan%`** → 0 reports: []
- **`ILIKE %u gan%`** → 0 reports: []
- **`ILIKE %gan to%`** → 3 reports: [468, 472, 476]
- **`ILIKE %tổn thương gan%`** → 0 reports: []
- **`ILIKE %liver mass%`** → 0 reports: []
- **`ILIKE %hcc%`** → 3 reports: [468, 472, 476]

**Union 3 candidates** (top 10 chi tiết):

### Report #468 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #472 — CR

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #476 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

---

## RAG005 — `nhồi máu não`

- **`ILIKE %nhồi máu%`** → 0 reports: []
- **`ILIKE %nhũn não%`** → 0 reports: []
- **`ILIKE %infarct%`** → 0 reports: []
- **`ILIKE %stroke%`** → 0 reports: []
- **`ILIKE %đột quỵ%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG006 — `gãy xương đùi`

- **`ILIKE %gãy%`** → 2 reports: [443, 479]
- **`ILIKE %fracture%`** → 0 reports: []
- **`ILIKE %xương đùi%`** → 0 reports: []
- **`ILIKE %femur%`** → 0 reports: []
- **`ILIKE %femoral%`** → 0 reports: []

**Union 2 candidates** (top 10 chi tiết):

### Report #443 — CR

**Findings (250 chars):**

```
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- Góc sườn hoành hai bên nhọn.
- Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
- Hình ảnh theo dõi gãy cũ cung bên xương sườn VI bên t
```
**Conclusion:** - Hình ảnh theo dõi gãy cũ cung bên xương sườn VI bên trái.

### Report #479 — CT

**Findings (250 chars):**

```
- Giảm chiều cao thân đốt sống L1, gãy lún khoảng 40%.
- Thoái hóa đĩa đệm L4-L5, L5-S1, giảm tín hiệu đĩa đệm.
- Phồng đĩa đệm L4-L5 chèn ép nhẹ bao cùng.
- Hẹp ống sống L4-L5.
- Các cấu trúc khác bình thường.
```
**Conclusion:** - Gãy lún đốt sống L1.
- Thoái hóa đĩa đệm đa tầng L4-S1 kèm phồng đĩa đệm L4-L5.

---

## RAG007 — `hẹp động mạch vành`

- **`ILIKE %động mạch vành%`** → 0 reports: []
- **`ILIKE %coronary%`** → 0 reports: []
- **`ILIKE %hẹp mạch vành%`** → 0 reports: []
- **`ILIKE %stenosis vành%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG008 — `xuất huyết não`

- **`ILIKE %xuất huyết não%`** → 0 reports: []
- **`ILIKE %tụ máu%`** → 0 reports: []
- **`ILIKE %hematoma%`** → 0 reports: []
- **`ILIKE %hemorrhage%`** → 0 reports: []
- **`ILIKE %nội sọ%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG009 — `di căn xương`

- **`ILIKE %di căn%`** → 2 reports: [486, 492]
- **`ILIKE %metastasis%`** → 0 reports: []
- **`ILIKE %thay thế tủy%`** → 0 reports: []
- **`ILIKE %bone met%`** → 0 reports: []

**Union 2 candidates** (top 10 chi tiết):

### Report #486 — MG

**Findings (250 chars):**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```
**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

### Report #492 — MG

**Findings (250 chars):**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```
**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

---

## RAG010 — `sỏi thận`

- **`ILIKE %sỏi thận%`** → 0 reports: []
- **`ILIKE %sỏi bể thận%`** → 2 reports: [470, 474]
- **`ILIKE %renal calculus%`** → 0 reports: []
- **`ILIKE %kidney stone%`** → 0 reports: []
- **`ILIKE %nephrolithiasis%`** → 0 reports: []

**Union 2 candidates** (top 10 chi tiết):

### Report #470 — CT

**Findings (250 chars):**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```
**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #474 — CR

**Findings (250 chars):**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```
**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

---

## RAG011 — `xẹp phổi`

- **`ILIKE %xẹp phổi%`** → 0 reports: []
- **`ILIKE %atelectasis%`** → 0 reports: []
- **`ILIKE %atelectatic%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG012 — `đau ngực`

- **`ILIKE %đau ngực%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG013 — `u tuyến tiền liệt`

- **`ILIKE %tiền liệt%`** → 0 reports: []
- **`ILIKE %prostate%`** → 0 reports: []
- **`ILIKE %BPH%`** → 0 reports: []
- **`ILIKE %tuyến tiền liệt%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG014 — `nodule lung`

- **`ILIKE %nodule%`** → 0 reports: []
- **`ILIKE %pulmonary nodule%`** → 0 reports: []
- **`ILIKE %nốt phổi%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG015 — `chest pneumonia`

- **`ILIKE %pneumonia%`** → 0 reports: []
- **`ILIKE %viêm phổi%`** → 0 reports: []
- **`ILIKE %consolidation%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG016 — `hemorrhage brain`

- **`ILIKE %hemorrhage%`** → 0 reports: []
- **`ILIKE %intracranial%`** → 0 reports: []
- **`ILIKE %xuất huyết não%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG017 — `lesion liver`

- **`ILIKE %liver lesion%`** → 0 reports: []
- **`ILIKE %hepatic lesion%`** → 0 reports: []
- **`ILIKE %tổn thương gan%`** → 0 reports: []
- **`ILIKE %nốt gan%`** → 3 reports: [468, 472, 476]

**Union 3 candidates** (top 10 chi tiết):

### Report #468 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #472 — CR

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #476 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

---

## RAG018 — `chẩn đoán xơ gan`

- **`ILIKE %xơ gan%`** → 3 reports: [468, 472, 476]
- **`ILIKE %cirrhosis%`** → 0 reports: []
- **`ILIKE %gan to%`** → 3 reports: [468, 472, 476]
- **`ILIKE %hepatic fibrosis%`** → 0 reports: []

**Union 3 candidates** (top 10 chi tiết):

### Report #468 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #472 — CR

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #476 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

---

## RAG019 — `ca tương tự viêm phổi`

- **`ILIKE %viêm phổi%`** → 0 reports: []
- **`ILIKE %đông đặc%`** → 0 reports: []
- **`ILIKE %consolidation%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG020 — `nốt phổi nghi ác tính`

- **`ILIKE %nốt phổi%`** → 0 reports: []
- **`ILIKE %ác tính%`** → 4 reports: [484, 486, 490, 492]
- **`ILIKE %nghi ngờ%`** → 10 reports: [482, 483, 484, 485, 486, 488, 489, 490, 491, 492]
- **`ILIKE %spiculated%`** → 0 reports: []
- **`ILIKE %irregular margin%`** → 0 reports: []

**Union 10 candidates** (top 10 chi tiết):

### Report #484 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```
**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #486 — MG

**Findings (250 chars):**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```
**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

### Report #490 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```
**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #492 — MG

**Findings (250 chars):**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```
**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

### Report #482 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```
**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

### Report #483 — MG

**Findings (250 chars):**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```
**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #485 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ type B.
- Vú phải: nang đơn thuần kích thước 8mm vùng 1/4 dưới trong.
- Vú trái: nang đơn thuần kích thước 5mm.
- Không ghi nhận calci hóa nghi ngờ hay tổn thương khối đặc.
- Da và núm vú hai bên bình thường.
```
**Conclusion:** - Nang đơn thuần vú hai bên.
- BI-RADS 2: Lành tính.

### Report #488 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```
**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

### Report #489 — MG

**Findings (250 chars):**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```
**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #491 — MG

**Findings (250 chars):**

```
- Tuyến vú hai bên mật độ type B.
- Vú phải: nang đơn thuần kích thước 8mm vùng 1/4 dưới trong.
- Vú trái: nang đơn thuần kích thước 5mm.
- Không ghi nhận calci hóa nghi ngờ hay tổn thương khối đặc.
- Da và núm vú hai bên bình thường.
```
**Conclusion:** - Nang đơn thuần vú hai bên.
- BI-RADS 2: Lành tính.

---

## RAG021 — `tổn thương gan dạng nốt`

- **`ILIKE %nốt gan%`** → 3 reports: [468, 472, 476]
- **`ILIKE %tổn thương gan%`** → 0 reports: []
- **`ILIKE %khối gan%`** → 0 reports: []
- **`ILIKE %gan to%`** → 3 reports: [468, 472, 476]

**Union 3 candidates** (top 10 chi tiết):

### Report #468 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #472 — CR

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #476 — CT

**Findings (250 chars):**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```
**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

---

## RAG022 — `phù phổi cấp`

- **`ILIKE %phù phổi%`** → 0 reports: []
- **`ILIKE %pulmonary edema%`** → 0 reports: []
- **`ILIKE %phổi cấp%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---

## RAG023 — `dày thành bàng quang`

- **`ILIKE %bàng quang%`** → 2 reports: [470, 474]
- **`ILIKE %thành dày%`** → 0 reports: []
- **`ILIKE %bladder wall thickening%`** → 0 reports: []

**Union 2 candidates** (top 10 chi tiết):

### Report #470 — CT

**Findings (250 chars):**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```
**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #474 — CR

**Findings (250 chars):**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```
**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

---

## RAG024 — `vôi hóa động mạch chủ`

- **`ILIKE %vôi hóa%`** → 16 reports: [419, 420, 423, 432, 438, 439, 444, 449, 451, 452, 458, 481, 483, 484, 489, 490]
- **`ILIKE %calcification%`** → 0 reports: []
- **`ILIKE %động mạch chủ%`** → 15 reports: [419, 422, 423, 425, 432, 438, 439, 441, 444, 447, 449, 451, 452, 457, 458]
- **`ILIKE %aortic calcification%`** → 0 reports: []
- **`ILIKE %quai động mạch chủ%`** → 15 reports: [419, 422, 423, 425, 432, 438, 439, 441, 444, 447, 449, 451, 452, 457, 458]

**Union 21 candidates** (top 10 chi tiết):

### Report #419 — CT

**Findings (250 chars):**

```
- Phổi hai bên quá sáng hai đáy, mờ kính rải rác.
- Bờ vòm hoành hai bên thấp, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, hình tim treo, các cung tim trong giới hạn sinh lý.
- Vôi hóa thành quai động mạch chủ.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến khí phế thũng.
- Vôi hóa thành quai động mạch chủ.

### Report #420 — CT

**Findings (250 chars):**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to
- Nốt mờ đậm dạng vôi hóa rải rác phần thành ngực hai bên
```
**Conclusion:** - Hình ảnh tổn thương phổi kẽ.
- Bóng mờ tim to.

### Report #423 — CT

**Findings (250 chars):**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên thấp hai góc sườn hoành nhọn
- Bóng mờ tim không to. Vôi hóa thành quai động mạch chủ.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Vôi hóa thành quai động mạch chủ.

### Report #432 — CT

**Findings (250 chars):**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- Góc sườn hoành hai bên nhọn.
- Bóng tim không to.
- Vôi hóa thành quai động mạch chủ.
```
**Conclusion:** - Hình ảnh vôi hóa thành quai động mạch chủ.

### Report #438 — CT

**Findings (250 chars):**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to. Vôi hóa thành quai động mạch chủ
- Dày màng phổi đỉnh hai bên.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Bóng mờ tim to.
- Vôi hóa thành quai động mạch chủ.
- Dày màng phổi đỉnh hai bên.

### Report #439 — CT

**Findings (250 chars):**

```
- Bệnh nhân chụp tư thế nằm hạn chế đánh giá sơ bộ: Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim bè ngang. Vôi hóa thành quai động mạch chủ.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Vôi hóa thành quai động mạch chủ.

### Report #444 — CR

**Findings (250 chars):**

```
- Lồng ngực mất cân đối cong vẹo cột sống
- Phổi hai bên kém sáng nốt mờ vị trí sát màng phổi phải
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to quai động mạch chủ vồng vôi hóa thành.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ nốt mờ vị trí sát màng phổi phải.
- Quai động mạch chủ vồng vôi hóa thành.
- Cong vẹo cột sống.

### Report #449 — DX

**Findings (250 chars):**

```
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- Góc sườn hoành hai bên nhọn.
- Bóng tim không to.
- Quai động mạch chủ vồng.
- Vôi hóa thành quai động mạch chủ.
```
**Conclusion:** - Hình ảnh quai động mạch chủ vồng.
- Vôi hóa thành quai động mạch chủ.

### Report #451 — CR

**Findings (250 chars):**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Mờ kính+ dày tổ chức kẽ rải rác hai đáy phổi.
- Bờ vòm hoành hai bên đều.
- Góc sườn hoành hai bên nhọn.
- Bóng tim to.
- Vôi hóa thành quai động mạch chủ.
```
**Conclusion:** - Hình ảnh Bóng tim to.
- Vôi hóa thành quai động mạch chủ.
- Tổn thương kẽ hai đáy phổi.

### Report #452 — CR

**Findings (250 chars):**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm rộng
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to. Quai động mạch chủ vồng. Vôi hóa thành quai động mạch chủ.
```
**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Quai động mạch chủ vồng.
- Vôi hóa thành quai động mạch chủ.

---

## RAG025 — `giãn phế quản`

- **`ILIKE %giãn phế quản%`** → 0 reports: []
- **`ILIKE %bronchiectasis%`** → 0 reports: []
- **`ILIKE %phế quản giãn%`** → 0 reports: []

> **NO_CORPUS_MATCH** — không report nào chứa keyword.

---
