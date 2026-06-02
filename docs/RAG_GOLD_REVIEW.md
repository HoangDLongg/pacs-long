# RAG Gold — Review Document

Tổng: 25 queries. Mục tiêu: với mỗi query, đánh dấu (✅) các report ID **thực sự liên quan**.

**Cách dùng:**
1. Đọc query + full content mỗi candidate.
2. Quyết định ID nào đúng → ghi vào cột **Decision** dưới mỗi query (hoặc trong chat).
3. Nếu không có ID đúng → đánh dấu `no_corpus_match: true`.

---

## RAG001 — `tổn thương phổi dạng nốt`

- **tags**: medical_vn, anatomy_lung
- **auto-curated `relevant_report_ids`**: [420, 487, 493]
- **candidates** (10): [420, 487, 493, 444, 490, 484, 426, 462, 433, 456]

### Report #420 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to
- Nốt mờ đậm dạng vôi hóa rải rác phần thành ngực hai bên
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ.
- Bóng mờ tim to.

### Report #487 — MG — Phan Van Long ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #493 — MG — To Van Binh ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #444 — CR — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực mất cân đối cong vẹo cột sống
- Phổi hai bên kém sáng nốt mờ vị trí sát màng phổi phải
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to quai động mạch chủ vồng vôi hóa thành.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ nốt mờ vị trí sát màng phổi phải.
- Quai động mạch chủ vồng vôi hóa thành.
- Cong vẹo cột sống.

### Report #490 — MG — Vu Thi Ha

**Findings:**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```

**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #484 — MG — Huynh Thi Tam

**Findings:**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```

**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #426 — CT — Dinh Van Son

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #462 — CR — Le Hoang Minh

**Findings:**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #433 — CT — Trinh Van Khoa

**Findings:**

```
- Phổi hai bên kém sáng. Dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #456 — CR — Nguyen Van Tuan

**Findings:**

```
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG002 — `viêm phổi`

- **tags**: medical_vn, pneumonia
- **auto-curated `relevant_report_ids`**: [469, 473, 477]
- **candidates** (10): [469, 473, 477, 426, 445, 434, 462, 466, 433, 438]

### Report #469 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #473 — CT — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #477 — CT — Cao Van Phuc ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #426 — CT — Dinh Van Son

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #445 — CR — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác 2 phổi dày màng phổi đỉnh 2 bên rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ 2 bên.

### Report #434 — - — Trinh Van Khoa

**Findings:**

```
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.

### Report #462 — CR — Le Hoang Minh

**Findings:**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #466 — CT — Hoang Thi Nga

**Findings:**

```
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.

### Report #433 — CT — Trinh Van Khoa

**Findings:**

```
- Phổi hai bên kém sáng. Dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #438 — CT — Dinh Van Son

**Findings:**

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

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG003 — `tràn dịch màng phổi`

- **tags**: medical_vn, pleural_effusion
- **auto-curated `relevant_report_ids`**: [426]
- **candidates** (4): [426, 438, 444, 445]

### Report #426 — CT — Dinh Van Son ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #438 — CT — Dinh Van Son

**Findings:**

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

### Report #444 — CR — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực mất cân đối cong vẹo cột sống
- Phổi hai bên kém sáng nốt mờ vị trí sát màng phổi phải
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to quai động mạch chủ vồng vôi hóa thành.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ nốt mờ vị trí sát màng phổi phải.
- Quai động mạch chủ vồng vôi hóa thành.
- Cong vẹo cột sống.

### Report #445 — CR — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác 2 phổi dày màng phổi đỉnh 2 bên rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ 2 bên.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG004 — `u gan`

- **tags**: medical_vn, liver_mass
- **auto-curated `relevant_report_ids`**: [468, 472, 476, 477, 473, 469, 474, 470]
- **candidates** (10): [468, 472, 476, 477, 473, 469, 474, 470, 467, 475]

### Report #468 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #472 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #476 — CT — Vo Van Duc ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #477 — CT — Cao Van Phuc ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #473 — CT — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #469 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #474 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #470 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #467 — CT — Ngo Van Thanh

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #475 — CT — Dang Van Hai

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG005 — `nhồi máu não`

- **tags**: medical_vn, stroke
- **auto-curated `relevant_report_ids`**: [488, 482]
- **candidates** (2): [488, 482]

### Report #488 — MG — Vu Thi Ha ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```

**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

### Report #482 — MG — Huynh Thi Tam ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```

**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG006 — `gãy xương đùi`

- **tags**: medical_vn, fracture
- **auto-curated `relevant_report_ids`**: [479]
- **candidates** (2): [443, 479]

### Report #443 — CR — Nguyen Van Tuan

**Findings:**

```
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- Góc sườn hoành hai bên nhọn.
- Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
- Hình ảnh theo dõi gãy cũ cung bên xương sườn VI bên trái.
- Hiện tại chưa thấy đường gãy xương/ trật khớp mới điển hình trên phim.
```

**Conclusion:** - Hình ảnh theo dõi gãy cũ cung bên xương sườn VI bên trái.

### Report #479 — CT — Mai Thi Dung ⭐ AUTO

**Findings:**

```
- Giảm chiều cao thân đốt sống L1, gãy lún khoảng 40%.
- Thoái hóa đĩa đệm L4-L5, L5-S1, giảm tín hiệu đĩa đệm.
- Phồng đĩa đệm L4-L5 chèn ép nhẹ bao cùng.
- Hẹp ống sống L4-L5.
- Các cấu trúc khác bình thường.
```

**Conclusion:** - Gãy lún đốt sống L1.
- Thoái hóa đĩa đệm đa tầng L4-S1 kèm phồng đĩa đệm L4-L5.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG007 — `hẹp động mạch vành`

- **tags**: medical_vn, coronary
- **auto-curated `relevant_report_ids`**: [449, 480, 422, 441, 481]
- **candidates** (10): [449, 452, 458, 480, 432, 422, 441, 481, 425, 447]

### Report #449 — DX — Nguyen Van Tuan ⭐ AUTO

**Findings:**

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

### Report #452 — CR — Nguyen Van Tuan

**Findings:**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm rộng
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to. Quai động mạch chủ vồng. Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Quai động mạch chủ vồng.
- Vôi hóa thành quai động mạch chủ.

### Report #458 — DX — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to. Quai động mạch chủ vồng. Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Bóng mờ tim to.
- Quai động mạch chủ vồng.
- Vôi hóa thành quai động mạch chủ.

### Report #480 — CT — Luong Thi Yen ⭐ AUTO

**Findings:**

```
- Thoát vị đĩa đệm trung tâm-cạnh bên trái L5-S1, kích thước khoảng 8mm, chèn ép rễ S1 trái.
- Hẹp lỗ liên hợp L5-S1 bên trái.
- Các tầng đĩa đệm khác bình thường.
- Không ghi nhận tổn thương xương.
```

**Conclusion:** - Thoát vị đĩa đệm L5-S1 trái chèn ép rễ S1 trái.

### Report #432 — CT — Duong Thi Lien

**Findings:**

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

### Report #422 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to. Quai động mạch chủ vồng.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Quai động mạch chủ vồng.

### Report #441 — DX — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to. Quai động mạch chủ vồng.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Bóng tim to.
- Quai động mạch chủ vồng.

### Report #481 — CT — Ho Van Tai ⭐ AUTO

**Findings:**

```
- Cong vẹo cột sống ngực-thắt lưng, lồi bên phải.
- Gai xương thân đốt sống đa tầng.
- Vôi hóa dây chằng dọc trước.
- Hẹp khoang đĩa đệm L3-L4, L4-L5.
- Không ghi nhận thoát vị đĩa đệm rõ.
```

**Conclusion:** - Thoái hóa cột sống đa tầng.
- Cong vẹo cột sống.

### Report #425 — CT — Dinh Van Son

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to quai động mạch chủ vồng.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ quai động mạch chủ vồng.

### Report #447 — CR — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to. Quai động mạch chủ vồng.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Quai động mạch chủ vồng.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG008 — `xuất huyết não`

- **tags**: medical_vn, hemorrhage
- **auto-curated `relevant_report_ids`**: []
- **candidates** (0): []

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG009 — `di căn xương`

- **tags**: medical_vn, bone_met
- **auto-curated `relevant_report_ids`**: []
- **candidates** (2): [492, 486]

### Report #492 — MG — To Van Binh

**Findings:**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```

**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

### Report #486 — MG — Phan Van Long

**Findings:**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```

**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG010 — `sỏi thận`

- **tags**: medical_vn, renal_calculus
- **auto-curated `relevant_report_ids`**: [478, 474, 470, 475, 471, 467, 477, 469, 473]
- **candidates** (9): [478, 474, 470, 475, 471, 467, 477, 469, 473]

### Report #478 — MR — Bui Thi Huong ⭐ AUTO

**Findings:**

```
- Hai thận kích thước bình thường, bờ đều.
- Nang đơn thuần cực dưới thận trái kích thước 22mm.
- Không ghi nhận khối u đặc hay sỏi.
- Tuyến thượng thận hai bên bình thường.
- Hệ thống đài bể thận không giãn.
```

**Conclusion:** - Nang đơn thuần thận trái (Bosniak I).

### Report #474 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #470 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #475 — CT — Dang Van Hai ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #471 — CT — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #467 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #477 — CT — Cao Van Phuc ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #469 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #473 — CT — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG011 — `xẹp phổi`

- **tags**: medical_vn, atelectasis
- **auto-curated `relevant_report_ids`**: [426, 445, 462, 466, 433, 434, 438, 461, 437, 440]
- **candidates** (10): [426, 445, 462, 466, 433, 434, 438, 461, 437, 440]

### Report #426 — CT — Dinh Van Son ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #445 — CR — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác 2 phổi dày màng phổi đỉnh 2 bên rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ 2 bên.

### Report #462 — CR — Le Hoang Minh ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #466 — CT — Hoang Thi Nga ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.

### Report #433 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng. Dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #434 — - — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.

### Report #438 — CT — Dinh Van Son ⭐ AUTO

**Findings:**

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

### Report #461 — CR — Le Hoang Minh ⭐ AUTO

**Findings:**

```
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành phải lên cao.
- Góc sườn hoành hai bên nhọn.
- Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.
- Bờ vòm hoành phải lên cao.

### Report #437 — CT — Ly Thi Phuong ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #440 — CR — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng, mờ kính rải rác, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG012 — `đau ngực`

- **tags**: symptom, chest
- **auto-curated `relevant_report_ids`**: [420, 455, 465, 453, 431, 432, 454, 459, 442, 428]
- **candidates** (10): [420, 455, 465, 453, 431, 432, 454, 459, 442, 428]

### Report #420 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to
- Nốt mờ đậm dạng vôi hóa rải rác phần thành ngực hai bên
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ.
- Bóng mờ tim to.

### Report #455 — CR — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- Góc sườn hoành hai bên nhọn.
- Bóng tim to.
```

**Conclusion:** - Hình ảnh bóng tim to.

### Report #465 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- Góc sườn hoành hai bên nhọn.
- Bóng tim to nhẹ.
```

**Conclusion:** - Hình ảnh bóng tim to nhẹ.

### Report #453 — CR — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Dày tổ chức kẽ kèm mờ kính rải rác hai phổi
- Bờ vòm hoành hai bên đều. Góc sườn hoành hai bên nhọn
- Bóng tim không to. Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ.

### Report #431 — - — Duong Thi Lien ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #432 — CT — Duong Thi Lien ⭐ AUTO

**Findings:**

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

### Report #454 — CR — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #459 — CR — Tran Thi Mai ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Bóng mờ tim to.

### Report #442 — DX — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #428 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Bóng mờ tim to.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG013 — `u tuyến tiền liệt`

- **tags**: medical_vn, prostate
- **auto-curated `relevant_report_ids`**: [488, 482, 489, 483, 478]
- **candidates** (10): [488, 482, 489, 483, 478, 491, 485, 487, 493, 484]

### Report #488 — MG — Vu Thi Ha ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```

**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

### Report #482 — MG — Huynh Thi Tam ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C (theo BI-RADS).
- Không thấy hình ảnh nốt đặc hay calci hóa nghi ngờ.
- Các cấu trúc mạch máu và mô mỡ bình thường.
- Hạch nách hai bên không to.
```

**Conclusion:** - Tuyến vú hai bên không ghi nhận bất thường.
- BI-RADS 1: Bình thường.

### Report #489 — MG — Vu Thi Ha ⭐ AUTO

**Findings:**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```

**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #483 — MG — Huynh Thi Tam ⭐ AUTO

**Findings:**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```

**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #478 — MR — Bui Thi Huong ⭐ AUTO

**Findings:**

```
- Hai thận kích thước bình thường, bờ đều.
- Nang đơn thuần cực dưới thận trái kích thước 22mm.
- Không ghi nhận khối u đặc hay sỏi.
- Tuyến thượng thận hai bên bình thường.
- Hệ thống đài bể thận không giãn.
```

**Conclusion:** - Nang đơn thuần thận trái (Bosniak I).

### Report #491 — MG — To Van Binh

**Findings:**

```
- Tuyến vú hai bên mật độ type B.
- Vú phải: nang đơn thuần kích thước 8mm vùng 1/4 dưới trong.
- Vú trái: nang đơn thuần kích thước 5mm.
- Không ghi nhận calci hóa nghi ngờ hay tổn thương khối đặc.
- Da và núm vú hai bên bình thường.
```

**Conclusion:** - Nang đơn thuần vú hai bên.
- BI-RADS 2: Lành tính.

### Report #485 — MG — Phan Van Long

**Findings:**

```
- Tuyến vú hai bên mật độ type B.
- Vú phải: nang đơn thuần kích thước 8mm vùng 1/4 dưới trong.
- Vú trái: nang đơn thuần kích thước 5mm.
- Không ghi nhận calci hóa nghi ngờ hay tổn thương khối đặc.
- Da và núm vú hai bên bình thường.
```

**Conclusion:** - Nang đơn thuần vú hai bên.
- BI-RADS 2: Lành tính.

### Report #487 — MG — Phan Van Long

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #493 — MG — To Van Binh

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #484 — MG — Huynh Thi Tam

**Findings:**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```

**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG014 — `nodule lung`

- **tags**: medical_en, lung
- **auto-curated `relevant_report_ids`**: []
- **candidates** (0): []

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG015 — `chest pneumonia`

- **tags**: medical_en, lung
- **auto-curated `relevant_report_ids`**: []
- **candidates** (0): []

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG016 — `hemorrhage brain`

- **tags**: medical_en, brain
- **auto-curated `relevant_report_ids`**: []
- **candidates** (0): []

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG017 — `lesion liver`

- **tags**: medical_en, liver
- **auto-curated `relevant_report_ids`**: []
- **candidates** (0): []

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG018 — `chẩn đoán xơ gan`

- **tags**: medical_vn, cirrhosis
- **auto-curated `relevant_report_ids`**: [468, 472, 476]
- **candidates** (10): [468, 472, 476, 477, 473, 469, 474, 470, 467, 475]

### Report #468 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #472 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #476 — CT — Vo Van Duc ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #477 — CT — Cao Van Phuc

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #473 — CT — Pham Thi Lan

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #469 — CT — Trinh Van Khoa

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #474 — CR — Pham Thi Lan

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #470 — CT — Ngo Van Thanh

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #467 — CT — Ngo Van Thanh

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #475 — CT — Dang Van Hai

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG019 — `ca tương tự viêm phổi`

- **tags**: similar, pneumonia
- **auto-curated `relevant_report_ids`**: []
- **candidates** (10): [469, 473, 477, 475, 471, 467, 426, 445, 462, 434]

### Report #469 — CT — Trinh Van Khoa

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #473 — CT — Pham Thi Lan

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #477 — CT — Cao Van Phuc

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #475 — CT — Dang Van Hai

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #471 — CT — Pham Thi Lan

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #467 — CT — Ngo Van Thanh

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #426 — CT — Dinh Van Son

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #445 — CR — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác 2 phổi dày màng phổi đỉnh 2 bên rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ 2 bên.

### Report #462 — CR — Le Hoang Minh

**Findings:**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #434 — - — Trinh Van Khoa

**Findings:**

```
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG020 — `nốt phổi nghi ác tính`

- **tags**: medical_vn, malignant
- **auto-curated `relevant_report_ids`**: []
- **candidates** (10): [490, 484, 492, 486, 489, 483, 493, 487, 491, 485]

### Report #490 — MG — Vu Thi Ha

**Findings:**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```

**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #484 — MG — Huynh Thi Tam

**Findings:**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```

**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #492 — MG — To Van Binh

**Findings:**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```

**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

### Report #486 — MG — Phan Van Long

**Findings:**

```
- Tuyến vú trái: khối đặc bờ không đều, kích thước 25x18mm vùng 1/4 trên ngoài, co kéo tổ chức xung quanh.
- Dày da vùng trên ngoài vú trái.
- Hạch nách trái to, hình tròn, mất cấu trúc rốn mỡ, kích thước 18mm.
- Vú phải: không ghi nhận bất thường.
```

**Conclusion:** - Khối đặc vú trái nghi ngờ ác tính kèm hạch nách trái nghi di căn.
- BI-RADS 5: Rất nghi ngờ ác tính.

### Report #489 — MG — Vu Thi Ha

**Findings:**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```

**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #483 — MG — Huynh Thi Tam

**Findings:**

```
- Tuyến vú phải: nốt đặc bờ rõ, kích thước khoảng 12x10mm vùng 1/4 trên ngoài, mật độ trung bình.
- Tuyến vú trái: không ghi nhận bất thường.
- Không thấy vi vôi hóa nghi ngờ.
- Hạch nách phải kích thước bình thường.
```

**Conclusion:** - Nốt đặc vú phải vùng 1/4 trên ngoài.
- BI-RADS 3: Có thể lành tính, cần theo dõi.

### Report #493 — MG — To Van Binh

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #487 — MG — Phan Van Long

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #491 — MG — To Van Binh

**Findings:**

```
- Tuyến vú hai bên mật độ type B.
- Vú phải: nang đơn thuần kích thước 8mm vùng 1/4 dưới trong.
- Vú trái: nang đơn thuần kích thước 5mm.
- Không ghi nhận calci hóa nghi ngờ hay tổn thương khối đặc.
- Da và núm vú hai bên bình thường.
```

**Conclusion:** - Nang đơn thuần vú hai bên.
- BI-RADS 2: Lành tính.

### Report #485 — MG — Phan Van Long

**Findings:**

```
- Tuyến vú hai bên mật độ type B.
- Vú phải: nang đơn thuần kích thước 8mm vùng 1/4 dưới trong.
- Vú trái: nang đơn thuần kích thước 5mm.
- Không ghi nhận calci hóa nghi ngờ hay tổn thương khối đặc.
- Da và núm vú hai bên bình thường.
```

**Conclusion:** - Nang đơn thuần vú hai bên.
- BI-RADS 2: Lành tính.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG021 — `tổn thương gan dạng nốt`

- **tags**: medical_vn, liver
- **auto-curated `relevant_report_ids`**: [476, 468, 472, 493, 487, 490, 484]
- **candidates** (10): [420, 476, 468, 472, 493, 487, 490, 484, 475, 467]

### Report #420 — CT — Trinh Van Khoa

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to
- Nốt mờ đậm dạng vôi hóa rải rác phần thành ngực hai bên
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ.
- Bóng mờ tim to.

### Report #476 — CT — Vo Van Duc ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #468 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #472 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Gan to, nhu mô không đồng nhất, nốt giảm tỉ trọng thùy phải kích thước 35x30mm, bắt thuốc mạnh thì động mạch, thải thuốc thì tĩnh mạch cửa.
- Tĩnh mạch cửa 14mm, lách to 15cm.
- Không dịch ổ bụng.
- Các cơ quan khác bình thường.
```

**Conclusion:** - Nốt gan phải nghi HCC (ung thư biểu mô tế bào gan) trên nền xơ gan.
- Lách to, tăng áp tĩnh mạch cửa.

### Report #493 — MG — To Van Binh ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #487 — MG — Phan Van Long ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ không đồng nhất type C.
- Vú phải: hai nốt đặc bờ rõ, đều, kích thước 7mm và 5mm vùng sau núm vú.
- Vú trái: bình thường.
- Calci hóa lành tính dạng vỏ trứng rải rác.
- Hạch nách hai bên bình thường.
```

**Conclusion:** - Nốt đặc vú phải, hướng lành tính (fibroadenoma?).
- BI-RADS 3: Có thể lành tính.

### Report #490 — MG — Vu Thi Ha ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```

**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #484 — MG — Huynh Thi Tam ⭐ AUTO

**Findings:**

```
- Tuyến vú hai bên mật độ type D (rất đặc).
- Vú trái: đám vi vôi hóa dạng đa hình vùng 1/4 trên trong, phân bố nhóm, kéo dài khoảng 15mm.
- Vú phải: không ghi nhận tổn thương.
- Hạch nách hai bên không to bất thường.
```

**Conclusion:** - Vi vôi hóa nghi ngờ ác tính vùng 1/4 trên trong vú trái.
- BI-RADS 4B: Nghi ngờ ác tính.

### Report #475 — CT — Dang Van Hai

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #467 — CT — Ngo Van Thanh

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG022 — `phù phổi cấp`

- **tags**: medical_vn, pulmonary_edema
- **auto-curated `relevant_report_ids`**: [426, 445, 462, 466, 433, 434, 438, 461, 437, 440]
- **candidates** (10): [426, 445, 462, 466, 433, 434, 438, 461, 437, 440]

### Report #426 — CT — Dinh Van Son ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối, không thấy bất thường xương.
- Hình ảnh vài nốt mờ phổi hai bên.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành hai bên đều.
- mờ tù góc sườn hoành phải và đáy phổi phải Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh vài nốt mờ phổi hai bên + tràn dịch màng phổi phải.

### Report #445 — CR — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác 2 phổi dày màng phổi đỉnh 2 bên rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh tổn thương phổi kẽ 2 bên.

### Report #462 — CR — Le Hoang Minh ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #466 — CT — Hoang Thi Nga ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.

### Report #433 — CT — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng. Dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #434 — - — Trinh Van Khoa ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng, dày tổ chức kẽ rải rác hai phổi, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.

### Report #438 — CT — Dinh Van Son ⭐ AUTO

**Findings:**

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

### Report #461 — CR — Le Hoang Minh ⭐ AUTO

**Findings:**

```
- Phổi hai bên sáng đều.
- Rốn phổi hai bên không thấy bất thường.
- Bờ vòm hoành phải lên cao.
- Góc sườn hoành hai bên nhọn.
- Bóng tim không to.
- Các bờ trung thất trong giới hạn bình thường.
```

**Conclusion:** - Hình ảnh dày tổ chức kẽ rải rác hai phổi.
- Bờ vòm hoành phải lên cao.

### Report #437 — CT — Ly Thi Phuong ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

### Report #440 — CR — Nguyen Van Tuan ⭐ AUTO

**Findings:**

```
- Phổi hai bên kém sáng, mờ kính rải rác, rốn phổi tăng đậm nhẹ.
- Bờ vòm hoành hai bên đều, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, các cung tim trong giới hạn sinh lý.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG023 — `dày thành bàng quang`

- **tags**: medical_vn, bladder
- **auto-curated `relevant_report_ids`**: [470, 474]
- **candidates** (2): [470, 474]

### Report #470 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #474 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG024 — `vôi hóa động mạch chủ`

- **tags**: medical_vn, calcification
- **auto-curated `relevant_report_ids`**: [449]
- **candidates** (10): [449, 452, 432, 458, 419, 451, 423, 439, 438, 444]

### Report #449 — DX — Nguyen Van Tuan ⭐ AUTO

**Findings:**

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

### Report #452 — CR — Nguyen Van Tuan

**Findings:**

```
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm rộng
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to. Quai động mạch chủ vồng. Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Quai động mạch chủ vồng.
- Vôi hóa thành quai động mạch chủ.

### Report #432 — CT — Duong Thi Lien

**Findings:**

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

### Report #458 — DX — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng dày tổ chức kẽ rải rác hai phổi rốn phổi tăng đậm
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim to. Quai động mạch chủ vồng. Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Bóng mờ tim to.
- Quai động mạch chủ vồng.
- Vôi hóa thành quai động mạch chủ.

### Report #419 — CT — Ngo Van Thanh

**Findings:**

```
- Phổi hai bên quá sáng hai đáy, mờ kính rải rác.
- Bờ vòm hoành hai bên thấp, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, hình tim treo, các cung tim trong giới hạn sinh lý.
- Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến khí phế thũng.
- Vôi hóa thành quai động mạch chủ.

### Report #451 — CR — Nguyen Van Tuan

**Findings:**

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

### Report #423 — CT — Ly Thi Phuong

**Findings:**

```
- Lồng ngực cân đối không thấy bất thường xương
- Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên thấp hai góc sườn hoành nhọn
- Bóng mờ tim không to. Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Vôi hóa thành quai động mạch chủ.

### Report #439 — CT — Dinh Van Son

**Findings:**

```
- Bệnh nhân chụp tư thế nằm hạn chế đánh giá sơ bộ: Phổi hai bên kém sáng mờ kính rải rác rốn phổi tăng đậm nhẹ
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim bè ngang. Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ.
- Vôi hóa thành quai động mạch chủ.

### Report #438 — CT — Dinh Van Son

**Findings:**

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

### Report #444 — CR — Nguyen Van Tuan

**Findings:**

```
- Lồng ngực mất cân đối cong vẹo cột sống
- Phổi hai bên kém sáng nốt mờ vị trí sát màng phổi phải
- Bờ vòm hoành hai bên đều hai góc sườn hoành nhọn
- Bóng mờ tim không to quai động mạch chủ vồng vôi hóa thành.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến tổn thương phổi kẽ nốt mờ vị trí sát màng phổi phải.
- Quai động mạch chủ vồng vôi hóa thành.
- Cong vẹo cột sống.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---

## RAG025 — `giãn phế quản`

- **tags**: medical_vn, bronchiectasis
- **auto-curated `relevant_report_ids`**: [470, 474]
- **candidates** (10): [470, 474, 419, 477, 473, 469, 478, 475, 471, 467]

### Report #470 — CT — Ngo Van Thanh ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #474 — CR — Pham Thi Lan ⭐ AUTO

**Findings:**

```
- Thận phải: sỏi bể thận kích thước 18mm, giãn đài bể thận và niệu quản đoạn trên phải.
- Thận trái: bình thường.
- Bàng quang dịch tốt, thành mỏng.
- Gan, lách, tụy bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi bể thận phải kèm ứ nước thận phải độ II.

### Report #419 — CT — Ngo Van Thanh

**Findings:**

```
- Phổi hai bên quá sáng hai đáy, mờ kính rải rác.
- Bờ vòm hoành hai bên thấp, hai góc sườn hoành nhọn.
- Bóng mờ tim không to, hình tim treo, các cung tim trong giới hạn sinh lý.
- Vôi hóa thành quai động mạch chủ.
```

**Conclusion:** - Hình ảnh nghĩ nhiều đến khí phế thũng.
- Vôi hóa thành quai động mạch chủ.

### Report #477 — CT — Cao Van Phuc

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #473 — CT — Pham Thi Lan

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #469 — CT — Trinh Van Khoa

**Findings:**

```
- Gan kích thước bình thường.
- Sỏi túi mật đường kính khoảng 12mm, thành túi mật dày nhẹ.
- Ống mật chủ 5mm không giãn.
- Tụy, lách, hai thận bình thường.
- Không dịch ổ bụng.
```

**Conclusion:** - Sỏi túi mật kèm viêm túi mật mạn.

### Report #478 — MR — Bui Thi Huong

**Findings:**

```
- Hai thận kích thước bình thường, bờ đều.
- Nang đơn thuần cực dưới thận trái kích thước 22mm.
- Không ghi nhận khối u đặc hay sỏi.
- Tuyến thượng thận hai bên bình thường.
- Hệ thống đài bể thận không giãn.
```

**Conclusion:** - Nang đơn thuần thận trái (Bosniak I).

### Report #475 — CT — Dang Van Hai

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #471 — CT — Pham Thi Lan

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

### Report #467 — CT — Ngo Van Thanh

**Findings:**

```
- Gan kích thước bình thường, nhu mô đồng nhất, không ghi nhận nốt hay khối bất thường.
- Túi mật căng, thành mỏng, không sỏi.
- Lách kích thước bình thường.
- Tụy hình thái bình thường.
- Hai thận kích thước bình thường, không sỏi, không giãn đài bể thận.
- Không dịch tự do ổ bụng.
```

**Conclusion:** - Không ghi nhận bất thường cơ quan trong ổ bụng.

**Decision (điền vào):**

- Relevant IDs: `[ ]`  ← bạn điền
- `no_corpus_match`: false

---
