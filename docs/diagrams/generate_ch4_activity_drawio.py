"""Sinh 3 sơ đồ hoạt động (activity diagram) cho các thuật toán cốt lõi Chương 4.

Style bám đúng các sơ đồ hoạt động Chương 3 (rounded action #dae8fc,
rhombus decision #ffe6cc, terminal ellipse, fork/join bar đen).

Hình 4.1 — Thuật toán tìm kiếm lai (Hybrid Search)
Hình 4.2 — Pipeline RAG (Retrieval-Augmented Generation)
Hình 4.3 — Phân tích ảnh y tế bằng AI (TorchXRayVision)
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent

ACT = "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;"
DEC = "rhombus;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;"
ERR = "rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;"
ALT = "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;"
BAR = "rounded=0;whiteSpace=wrap;html=1;fillColor=#000000;strokeColor=#000000;"
START = "ellipse;fillColor=#000000;strokeColor=none;html=1;"
END_IN = "ellipse;fillColor=#000000;strokeColor=#000000;strokeWidth=2;html=1;"
END_OUT = "ellipse;fillColor=none;strokeColor=#000000;strokeWidth=2;html=1;"
EDGE = "edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;html=1;"


def node(nid, value, style, x, y, w, h):
    v = escape(value).replace("\n", "&#xa;")
    return (f'<mxCell id="{nid}" value="{v}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def edge(eid, src, tgt, label=""):
    v = escape(label)
    return (f'<mxCell id="{eid}" value="{v}" style="{EDGE}" edge="1" parent="1" '
            f'source="{src}" target="{tgt}"><mxGeometry relative="1" as="geometry"/></mxCell>')


def terminal_end(prefix, x, y):
    return (node(f"{prefix}_o", "", END_OUT, x, y, 36, 36)
            + node(f"{prefix}_i", "", END_IN, x + 6, y + 6, 24, 24))


def build(name, title, cells):
    body = "\n        ".join(cells)
    return f"""<mxfile host="app.diagrams.net" agent="PACS-DATN" version="24.7.0">
  <diagram name="{title}" id="{name}">
    <mxGraphModel dx="1200" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="850" pageHeight="1169" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        {body}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""


# ---------------- Hình 4.1 — Hybrid Search ----------------
def fig41():
    c = []
    c.append(node("s", "", START, 313, 20, 24, 24))
    c.append(node("a1", "Nhận truy vấn q, top_k", ACT, 185, 64, 280, 36))
    c.append(node("a2", "Chuẩn hoá trọng số\n(query ≤ 3 từ → 0.5 / 0.5)", ACT, 185, 124, 280, 44))
    c.append(node("fork", "", BAR, 185, 196, 280, 8))
    c.append(node("bL", "dense_search\ne5-large encode →\npgvector cosine\n1 - (embedding <=> q)", ACT, 70, 232, 220, 84))
    c.append(node("bR", "sparse_search\nBM25Okapi +\ntokenize tiếng Việt", ACT, 360, 232, 220, 84))
    c.append(node("join", "", BAR, 185, 344, 280, 8))
    c.append(node("c1", "RRF fusion (k = 60)\nscore = Σ w / (k + rank + 1)", ACT, 155, 380, 340, 44))
    c.append(node("c2", "Weighted score =\ndense·0.6 + sparse·0.4", ACT, 155, 448, 340, 44))
    c.append(node("d1", "dense < 0.40\nVÀ sparse < 0.15 ?", DEC, 245, 516, 160, 86))
    c.append(node("err", "Loại kết quả\n(không đủ liên quan)", ERR, 470, 538, 150, 44))
    c.append(node("c3", "Sắp xếp theo score giảm dần,\nlấy top_k", ACT, 155, 632, 340, 44))
    c.append(node("d2", "use_reranker ?", DEC, 245, 700, 160, 78))
    c.append(node("rr", "Cross-encoder rerank\nms-marco-MiniLM-L-6-v2", ALT, 470, 712, 170, 54))
    c.append(node("c4", "Trả danh sách kết quả\n(method = hybrid)", ACT, 155, 808, 340, 44))
    c.append(terminal_end("e", 307, 880))

    c.append(edge("e0", "s", "a1"))
    c.append(edge("e1", "a1", "a2"))
    c.append(edge("e2", "a2", "fork"))
    c.append(edge("e3", "fork", "bL"))
    c.append(edge("e4", "fork", "bR"))
    c.append(edge("e5", "bL", "join"))
    c.append(edge("e6", "bR", "join"))
    c.append(edge("e7", "join", "c1"))
    c.append(edge("e8", "c1", "c2"))
    c.append(edge("e9", "c2", "d1"))
    c.append(edge("e10", "d1", "err", "có"))
    c.append(edge("e11", "d1", "c3", "không"))
    c.append(edge("e12", "c3", "d2"))
    c.append(edge("e13", "d2", "rr", "có"))
    c.append(edge("e14", "d2", "c4", "không"))
    c.append(edge("e15", "rr", "c4"))
    c.append(edge("e16", "c4", "e_o"))
    return build("ch4-hybrid", "Hinh 4.1 - Thuat toan tim kiem lai", c)


# ---------------- Hình 4.2 — RAG pipeline ----------------
def fig42():
    c = []
    c.append(node("s", "", START, 313, 20, 24, 24))
    c.append(node("a1", "Người dùng gửi câu hỏi\n(POST /sessions/{sid}/messages)", ACT, 175, 64, 300, 44))
    c.append(node("a2", "Lưu câu hỏi vào chatbot_messages\n(role = user)", ACT, 175, 132, 300, 44))
    c.append(node("a3", "process_query(): phân loại intent\n+ trích entity (regex + từ điển)", ACT, 175, 200, 300, 44))
    c.append(node("a4", "Định tuyến theo intent\n(unread / statistics / recent / compare /\ntimeline / similar / search / default)", DEC, 205, 272, 240, 96))
    c.append(node("a5", "build_context(): gộp SQL + Graph +\nVector/BM25 + AI → ngữ cảnh (≤ 8000 ký tự)", ACT, 155, 392, 340, 48))
    c.append(node("a6", "Gửi SSE metadata (studies)", ACT, 175, 464, 300, 36))
    c.append(node("a7", "ask_llm_stream()\nGroq → Gemini → Ollama", ACT, 175, 524, 300, 44))
    c.append(node("a8", "Bỏ thẻ <think>, cắt mẩu 20 ký tự\n→ SSE chunk (hiệu ứng gõ chữ)", ACT, 175, 592, 300, 44))
    c.append(node("a9", "validate_answer(): 5 kiểm tra\nchống bịa → validation_score", ACT, 175, 660, 300, 44))
    c.append(node("a10", "Lưu câu trả lời (role = assistant)\n+ SSE done", ACT, 175, 728, 300, 44))
    c.append(terminal_end("e", 307, 800))

    c.append(edge("e0", "s", "a1"))
    c.append(edge("e1", "a1", "a2"))
    c.append(edge("e2", "a2", "a3"))
    c.append(edge("e3", "a3", "a4"))
    c.append(edge("e4", "a4", "a5"))
    c.append(edge("e5", "a5", "a6"))
    c.append(edge("e6", "a6", "a7"))
    c.append(edge("e7", "a7", "a8"))
    c.append(edge("e8", "a8", "a9"))
    c.append(edge("e9", "a9", "a10"))
    c.append(edge("e10", "a10", "e_o"))
    return build("ch4-rag", "Hinh 4.2 - Pipeline RAG", c)


# ---------------- Hình 4.3 — AI analysis ----------------
def fig43():
    c = []
    c.append(node("s", "", START, 313, 20, 24, 24))
    c.append(node("a1", "Nhận file DICOM\n(luồng nền background)", ACT, 175, 64, 300, 44))
    c.append(node("a2", "preprocess_dicom():\nđọc pixel · đảo MONOCHROME1 ·\nresize 224×224 · chuẩn hoá [-1024, 1024]", ACT, 155, 132, 340, 60))
    c.append(node("a3", "get_model(): DenseNet121\n(densenet121-res224-all, lazy-load)", ACT, 175, 216, 300, 44))
    c.append(node("a4", "Forward: model(tensor)\n→ 18 điểm xác suất bệnh lý", ACT, 175, 284, 300, 44))
    c.append(node("loop", "Duyệt từng nhãn trong 18 bệnh lý", ACT, 175, 352, 300, 36))
    c.append(node("d1", "score > 0.5 ?", DEC, 245, 412, 160, 78))
    c.append(node("add", "Thêm vào findings\n{disease, confidence}", ALT, 470, 424, 160, 54))
    c.append(node("a5", "Sắp xếp findings theo confidence ↓;\nconfidence = max(findings)", ACT, 155, 524, 340, 48))
    c.append(node("a6", "Lưu bảng ai_analysis\n(findings, predictions JSONB)", ACT, 175, 596, 300, 44))
    c.append(terminal_end("e", 307, 668))

    c.append(edge("e0", "s", "a1"))
    c.append(edge("e1", "a1", "a2"))
    c.append(edge("e2", "a2", "a3"))
    c.append(edge("e3", "a3", "a4"))
    c.append(edge("e4", "a4", "loop"))
    c.append(edge("e5", "loop", "d1"))
    c.append(edge("e6", "d1", "add", "có"))
    c.append(edge("e7", "d1", "a5", "không / hết nhãn"))
    c.append(edge("e8", "add", "a5"))
    c.append(edge("e9", "a5", "a6"))
    c.append(edge("e10", "a6", "e_o"))
    return build("ch4-ai", "Hinh 4.3 - Phan tich anh AI", c)


def main():
    files = {
        "Hinh_4.1_Hybrid_Search_activity.drawio": fig41(),
        "Hinh_4.2_RAG_Pipeline_activity.drawio": fig42(),
        "Hinh_4.3_AI_Analysis_activity.drawio": fig43(),
    }
    for fname, content in files.items():
        (OUT / fname).write_text(content, encoding="utf-8")
        print(f"wrote {fname}")


if __name__ == "__main__":
    main()
