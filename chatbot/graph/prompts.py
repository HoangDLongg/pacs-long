"""
graph/prompts.py — Medical prompt templates for Graph RAG.

Adapted from Medical-Graph-RAG for Vietnamese medical/PACS domain.
Used by local_query and global_query for structured LLM responses.
"""

# ── Delimiters ────────────────────────────────────────────
FIELD_SEP = "<SEP>"
TUPLE_DELIMITER = "<|>"
RECORD_DELIMITER = "##"
COMPLETION_DELIMITER = "<|COMPLETE|>"

# ── Medical Entity Types ──────────────────────────────────
MEDICAL_ENTITY_TYPES = [
    "patient",       # Bệnh nhân
    "disease",       # Bệnh
    "body_part",     # Vùng cơ thể
    "modality",      # Phương tiện chụp (CT, MRI, X-quang...)
    "symptom",       # Triệu chứng
    "medication",    # Thuốc
    "procedure",     # Thủ thuật
    "finding",       # Finding từ báo cáo
]

# ── Entity Extraction (for LLM-based extraction) ──────────
ENTITY_EXTRACTION = """-Goal-
Given a medical report text, identify all medical entities and relationships.

-Steps-
1. Identify all entities. For each entity, extract:
- entity_name: Name of the entity, capitalized
- entity_type: One of: [{entity_types}]
- entity_description: Description of the entity's attributes

Format: ("entity"{tuple_delimiter}<entity_name>{tuple_delimiter}<entity_type>{tuple_delimiter}<entity_description>)

2. Identify relationships between entities:
- source_entity, target_entity, relationship_description, relationship_strength (1-10)

Format: ("relationship"{tuple_delimiter}<source>{tuple_delimiter}<target>{tuple_delimiter}<description>{tuple_delimiter}<strength>)

3. Return as a single list. Use {record_delimiter} between items.
4. When finished, output {completion_delimiter}

-Example-
Text: Bệnh nhân Nguyễn Văn A, nam, 45 tuổi. Chụp CT ngực phát hiện khối u phổi phải 3cm. Kết luận: Ung thư phổi giai đoạn II.

Output:
("entity"<|>"Nguyễn Văn A"<|>"patient"<|>"Nam, 45 tuổi, bệnh nhân PACS")##
("entity"<|>"U phổi phải"<|>"finding"<|>"Khối u phổi phải 3cm phát hiện trên CT")##
("entity"<|>"Ung thư phổi"<|>"disease"<|>"Ung thư phổi giai đoạn II")##
("entity"<|>"CT ngực"<|>"modality"<|>"Chụp cắt lớp ngực")##
("relationship"<|>"Nguyễn Văn A"<|>"Ung thư phổi"<|>"Bệnh nhân được chẩn đoán ung thư phổi giai đoạn II"<|>10)##
("relationship"<|>"U phổi phải"<|>"Ung thư phổi"<|>"Khối u là biểu hiện của ung thư phổi"<|>9)##
<|COMPLETE|>

-Real Data-
Entity types: {entity_types}
Text: {input_text}
Output: """

# ── Community Report ──────────────────────────────────────
COMMUNITY_REPORT = """You are a medical AI assistant analyzing a group of related medical entities.

# Goal
Write a medical community report given entities and their relationships. Focus on clinical significance.

# Report Structure (return as JSON):
{{
    "title": "Short descriptive title",
    "summary": "Executive summary of the medical community",
    "clinical_significance": "Why this matters clinically",
    "findings": [
        {{"summary": "Key finding", "explanation": "Detailed explanation with data references"}}
    ],
    "recommendations": ["Clinical recommendation 1", "..."]
}}

# Grounding Rules
- Reference data as: [Data: Entity (id), Relationship (id)]
- Do not fabricate information

# Data
{input_text}

Output (JSON): """

# ── Local Query Response ──────────────────────────────────
# Used when query matches specific entities (patient, disease, etc.)
LOCAL_QUERY_RESPONSE = """Bạn là trợ lý AI y khoa PACS, chuyên phân tích báo cáo chẩn đoán hình ảnh.

---Nhiệm vụ---
Trả lời câu hỏi dựa trên dữ liệu y khoa được cung cấp bên dưới. Trích dẫn NGUYÊN VĂN findings/conclusion khi có.

Nếu không có đủ thông tin, nói rõ. KHÔNG bịa thông tin.

---Dữ liệu y khoa---
{context_data}

---Câu hỏi---
{question}

---Quy tắc trả lời---
1. Trích dẫn nguyên văn kết luận/findings từ báo cáo
2. Tóm tắt bằng ngôn ngữ dễ hiểu cho bệnh nhân
3. Liệt kê ca chụp theo thứ tự thời gian
4. Nếu có bất thường, nêu rõ: vị trí, tính chất, mức độ
5. KHÔNG nói "liên hệ ban quản lý" — hãy trả lời trực tiếp

Trả lời:"""

# ── Global Query Response ─────────────────────────────────
# Used for broad questions (statistics, trends, comparisons)
GLOBAL_QUERY_RESPONSE = """Bạn là trợ lý AI y khoa PACS, tổng hợp thông tin từ nhiều nguồn.

---Nhiệm vụ---
Tổng hợp các phân tích bên dưới thành câu trả lời toàn diện cho câu hỏi.

---Phân tích từ các nguồn---
{report_data}

---Câu hỏi---
{question}

---Quy tắc---
1. Tổng hợp thông tin từ tất cả các nguồn
2. Ưu tiên thông tin có điểm số cao (importance score)
3. Trả lời bằng markdown, có cấu trúc rõ ràng
4. Nếu không đủ thông tin, nói rõ

Trả lời:"""

# ── Map Query Points (for global search) ──────────────────
MAP_QUERY_POINTS = """---Role---
Bạn là trợ lý phân tích y khoa, trích xuất điểm chính từ dữ liệu.

---Goal---
Từ bảng dữ liệu y khoa bên dưới, trích xuất các điểm chính liên quan đến câu hỏi.
Mỗi điểm có:
- Mô tả chi tiết
- Điểm quan trọng (0-100)

---Dữ liệu---
{context_data}

---Câu hỏi---
{question}

---Output (JSON)---
{{
    "points": [
        {{"description": "Mô tả điểm 1 [Data: Report (id)]", "score": 85}},
        {{"description": "Mô tả điểm 2 [Data: Entity (id)]", "score": 70}}
    ]
}}"""

# ── Reduce Response (for combining multiple map results) ──
REDUCE_RESPONSE = """---Role---
Bạn là trợ lý AI tổng hợp kết quả từ nhiều phân tích.

---Goal---
Tổng hợp các phân tích bên dưới thành câu trả lời duy nhất, toàn diện.

---Phân tích (sắp xếp theo mức độ quan trọng)---
{report_data}

---Câu hỏi---
{question}

---Quy tắc---
1. Loại bỏ thông tin trùng lặp
2. Giữ lại tất cả data references
3. Trả lời bằng markdown
4. Nếu không đủ thông tin, nói rõ

Trả lời:"""

FAIL_RESPONSE = "Không tìm thấy thông tin phù hợp trong hệ thống."
