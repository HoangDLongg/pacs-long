#!/usr/bin/env python3
"""Sinh markdown §3.7 ECB cho DATN — chạy: python docs/diagrams/_gen_datn_ecb_md.py"""
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "_ecb_section_tmp.md"

sys.path.insert(0, str(Path(__file__).parent))
from ecb_design_data import UC_DESIGN  # noqa: E402

lines: list[str] = [
    "## 3.7 Biểu đồ lớp thiết kế (Design Class Diagram — ECB)",
    "",
    "Mô hình **Entity–Control–Boundary**: mỗi Use Case có biểu đồ lớp thiết kế riêng "
    "(`<<boundary>> Form_*`, `<<control>> ctrl_*`, `<<entity>>` / `<<service>> Ent_*`). "
    "Attribute/method bám `backend-v2` + `frontend-react` (`docs/diagrams/ecb_design_data.py`).",
    "",
    "**Làm hình:** mở `.mdj` trong StarUML → Export PNG → chèn Word.",
    "",
    "**Regenerate:** `python docs/diagrams/staruml/generate_ecb_mdj.py --all`",
    "",
    "### Bảng 3.2 — Ánh xạ Hình 3.29–3.40 ↔ UC ↔ File StarUML",
    "",
    "| Hình | UC | Tên | File StarUML |",
    "|------|-----|-----|--------------|",
]

for key in sorted(UC_DESIGN):
    d = UC_DESIGN[key]
    p = f"docs/diagrams/staruml/Hinh_3.{d.fig}_UC{d.uc}_{d.slug}.mdj"
    lines.append(f"| 3.{d.fig} | UC{d.uc} | {d.title_vn} | `{p}` |")

lines += [
    "",
    "### Quy ước đặt tên lớp (đồng bộ biểu đồ tuần tự §3.6)",
    "",
    "| Stereotype | Tiền tố | Ví dụ | Mã nguồn |",
    "|------------|---------|-------|----------|",
    "| boundary | Form_ | Form_Chat | frontend-react/src/pages/* |",
    "| control | ctrl_ | ctrl_ChatRAG | backend-v2/api/*.py |",
    "| control | ctrl_ | ctrl_ChatOrchestrator | backend-v2/core/chat_orchestrator.py |",
    "| entity | Ent_ | Ent_RagSession | PostgreSQL |",
    "| service | Ent_ | Ent_RAGEngine | backend-v2/core/*.py |",
    "",
]

sections: list[str] = []
for key in sorted(UC_DESIGN, key=lambda k: int(UC_DESIGN[k].uc)):
    d = UC_DESIGN[key]
    sections += [
        f"### 3.7.{int(d.uc)} UC{d.uc} — {d.title_vn} (Hình 3.{d.fig})",
        "",
        f"**Hình 3.{d.fig} — Biểu đồ lớp thiết kế: {d.title_vn} (UC{d.uc})**",
        "",
        f"File: `docs/diagrams/staruml/Hinh_3.{d.fig}_UC{d.uc}_{d.slug}.mdj`",
        "",
        "| Lớp | Stereotype | Thuộc tính | Phương thức |",
        "|-----|------------|------------|-------------|",
    ]
    for c in d.classes:
        attrs = " / ".join(c.attributes) if c.attributes else "—"
        ops = " / ".join(c.methods) if c.methods else "—"
        sections.append(f"| {c.name} | <<{c.stereotype}>> | {attrs} | {ops} |")
    deps = ", ".join(f"{a} → {b}" for a, b in d.deps)
    sections += ["", f"Quan hệ: {deps}.", ""]

    if d.uc == "03":
        sections += [
            "### 3.7.4 UC04 — Dashboard thống kê",
            "",
            "**Không có Hình trong dải 3.29–3.40.** UC04 gom thống kê trên trang Admin; "
            "không tách lớp Form/ctrl/Ent riêng mà tái sử dụng thiết kế quản trị và worklist.",
            "",
            "| Thành phần | Stereotype | Mã nguồn / API |",
            "|------------|------------|----------------|",
            "| Form_QuanTri (tab Dashboard) | <<boundary>> | `frontend-react/src/pages/Admin/index.jsx` |",
            "| ctrl_Worklist | <<control>> | `get_dashboard_stats()` — `GET /api/worklist/stats/dashboard` |",
            "| ctrl_QuanTri | <<control>> | `GET /api/stats/summary`, `GET /api/stats/by-modality` |",
            "| Ent_Study, Ent_Patient, Ent_DiagnosticReport | <<entity>> | Truy vấn COUNT / GROUP BY trên PostgreSQL |",
            "",
            "Tham chiếu luồng: **Hình 3.12** (Activity), **Hình 3.26** (Sequence).",
            "",
        ]

lines += sections

OUT.write_text("\n".join(lines), encoding="utf-8")
print(f"Written: {OUT}")
