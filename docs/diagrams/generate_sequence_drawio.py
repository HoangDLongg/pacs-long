#!/usr/bin/env python3
"""
Biểu đồ tuần tự draw.io (Hình 3.16–3.28).
Kiểu đồ án: Actor → Form_* → ctrl_* → Ent_* + khung frame + alt.
Mũi tên đơn giản (block / dashed return) — tự chỉnh UML trong draw.io.
Bám ECB (generate_ecb_robustness_png.py) và luồng backend-v2.
"""

from __future__ import annotations

import html
import sys
from dataclasses import dataclass, field
from pathlib import Path

from generate_ecb_robustness_png import SPECS as ECB_SPECS, ecb_participants

OUT = Path(__file__).parent

ACTOR = "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;"
LIFELINE = (
    "shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;"
    "container=1;collapsible=0;recursiveResize=0;outlineConnect=0;"
)
FRAME = (
    "shape=umlFrame;whiteSpace=wrap;html=1;width=120;height=30;"
    "boundedLbl=1;verticalAlign=top;align=left;spacingLeft=5;"
)
ALT_FRAME = (
    "shape=umlFrame;whiteSpace=wrap;html=1;width=80;height=30;"
    "boundedLbl=1;verticalAlign=top;align=left;spacingLeft=5;"
)
COND = "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontSize=10;"
SEP = "line;strokeWidth=1;dashed=1;html=1;"
CAP = "text;html=1;strokeColor=none;fillColor=none;align=center;fontSize=11;"
SYNC = "html=1;verticalAlign=bottom;endArrow=block;rounded=0;strokeWidth=1;"
RET = "html=1;verticalAlign=bottom;endArrow=open;dashed=1;rounded=0;strokeWidth=1;"
ASYNC = "html=1;verticalAlign=bottom;endArrow=block;dashed=1;rounded=0;strokeWidth=1;"
SELF = "html=1;verticalAlign=bottom;endArrow=block;rounded=0;strokeWidth=1;"


@dataclass
class Msg:
    frm: str
    to: str
    label: str
    kind: str = "sync"  # sync | return | async | self


@dataclass
class SeqSpec:
    fig: int
    uc: str
    slug: str
    title: str
    participants: list[str]
    preamble: list[Msg] = field(default_factory=list)
    alt: list[tuple[str, list[Msg]]] = field(default_factory=list)
    postamble: list[Msg] = field(default_factory=list)


def _esc(t: str) -> str:
    return html.escape(t, quote=True)


def _is_actor(name: str) -> bool:
    return not (name.startswith("Form_") or name.startswith("ctrl_") or name.startswith("Ent_"))


def _flatten(spec: SeqSpec) -> list[tuple[str, Msg | str | None]]:
    rows: list[tuple[str, Msg | str | None]] = []
    for m in spec.preamble:
        rows.append(("msg", m))
    if spec.alt:
        rows.append(("alt_begin", None))
        for cond, msgs in spec.alt:
            rows.append(("alt_cond", cond))
            for m in msgs:
                rows.append(("msg", m))
        rows.append(("alt_end", None))
    for m in spec.postamble:
        rows.append(("msg", m))
    return rows


def _msg_edge(eid: str, m: Msg, centers: dict[str, float], y: float) -> str:
    x1, x2 = centers[m.frm], centers[m.to]
    style = {"sync": SYNC, "return": RET, "async": ASYNC, "self": SELF}[m.kind]
    val = _esc(m.label)
    if m.kind == "self" or m.frm == m.to:
        ox = x1 + 34
        return (
            f'        <mxCell id="{eid}" value="{val}" style="{SELF}" edge="1" parent="1">\n'
            f'          <mxGeometry relative="1" as="geometry">\n'
            f'            <mxPoint x="{x1}" y="{y}" as="sourcePoint" />\n'
            f'            <mxPoint x="{x1}" y="{y + 20}" as="targetPoint" />\n'
            f'            <Array as="points"><mxPoint x="{ox}" y="{y}" /><mxPoint x="{ox}" y="{y + 20}" /></Array>\n'
            f"          </mxGeometry>\n        </mxCell>"
        )
    return (
        f'        <mxCell id="{eid}" value="{val}" style="{style}" edge="1" parent="1">\n'
        f'          <mxGeometry relative="1" as="geometry">\n'
        f'            <mxPoint x="{x1}" y="{y}" as="sourcePoint" />\n'
        f'            <mxPoint x="{x2}" y="{y}" as="targetPoint" />\n'
        f"          </mxGeometry>\n        </mxCell>"
    )


def build(spec: SeqSpec) -> str:
    rows = _flatten(spec)
    x0, xstep, pw = 40, 145, 115
    y0, ystep = 95, 32
    n_p = len(spec.participants)

    msg_ys: list[float] = []
    alt_begin_y: float | None = None
    alt_end_y: float | None = None
    alt_divs: list[tuple[float, str]] = []

    y = y0
    for kind, payload in rows:
        if kind == "alt_begin":
            alt_begin_y = y - 8
            y += 6
            continue
        if kind == "alt_cond":
            if payload:
                alt_divs.append((y - 6 if alt_divs else (alt_begin_y or y), str(payload)))
            y += 4
            continue
        if kind == "alt_end":
            alt_end_y = y + 8
            continue
        msg_ys.append(y)
        y += ystep

    page_w = max(820, x0 + n_p * xstep + 50)
    page_h = y + 90
    frame_top, frame_h = 28, page_h - 55

    cells: list[str] = ['        <mxCell id="0" />', '        <mxCell id="1" parent="0" />']
    edges: list[str] = []

    cells.append(
        f'        <mxCell id="outer" value="frame" style="{FRAME}" parent="1" vertex="1">\n'
        f'          <mxGeometry x="15" y="{frame_top}" width="{page_w - 30}" height="{frame_h}" as="geometry" />\n'
        f"        </mxCell>"
    )

    if alt_begin_y is not None and alt_end_y is not None:
        ah = alt_end_y - alt_begin_y + 16
        cells.append(
            f'        <mxCell id="altbox" value="alt" style="{ALT_FRAME}" parent="1" vertex="1">\n'
            f'          <mxGeometry x="28" y="{alt_begin_y}" width="{page_w - 56}" height="{ah}" as="geometry" />\n'
            f"        </mxCell>"
        )
        for idx, (dy, cond) in enumerate(alt_divs):
            if idx == 0:
                cells.append(
                    f'        <mxCell id="ac0" value="{_esc("[" + cond + "]")}" style="{COND}" parent="1" vertex="1">\n'
                    f'          <mxGeometry x="36" y="{alt_begin_y + 4}" width="240" height="18" as="geometry" />\n'
                    f"        </mxCell>"
                )
            else:
                cells.append(
                    f'        <mxCell id="sep{idx}" value="" style="{SEP}" parent="1" vertex="1">\n'
                    f'          <mxGeometry x="32" y="{dy}" width="{page_w - 64}" height="1" as="geometry" />\n'
                    f"        </mxCell>"
                )
                cells.append(
                    f'        <mxCell id="ac{idx}" value="{_esc("[" + cond + "]")}" style="{COND}" parent="1" vertex="1">\n'
                    f'          <mxGeometry x="36" y="{dy + 4}" width="240" height="18" as="geometry" />\n'
                    f"        </mxCell>"
                )

    centers: dict[str, float] = {}
    lh = page_h - 65
    for i, name in enumerate(spec.participants):
        x = x0 + i * xstep
        centers[name] = x + pw / 2
        style = ACTOR if _is_actor(name) else LIFELINE
        h = 60 if _is_actor(name) else lh
        cells.append(
            f'        <mxCell id="p{i}" value="{_esc(name)}" style="{style}" parent="1" vertex="1">\n'
            f'          <mxGeometry x="{x}" y="42" width="{pw if not _is_actor(name) else 30}" '
            f'height="{h}" as="geometry" />\n'
            f"        </mxCell>"
        )

    mi = yi = 0
    for kind, payload in rows:
        if kind != "msg" or not isinstance(payload, Msg):
            continue
        edges.append(_msg_edge(f"m{mi}", payload, centers, msg_ys[yi]))
        mi += 1
        yi += 1

    cap = f"Hình 3.{spec.fig} — Biểu đồ tuần tự: {spec.title} (UC{spec.uc})"
    cells.append(
        f'        <mxCell id="cap" value="{_esc(cap)}" style="{CAP}" parent="1" vertex="1">\n'
        f'          <mxGeometry x="30" y="{page_h - 32}" width="{page_w - 60}" height="24" as="geometry" />\n'
        f"        </mxCell>"
    )

    dname = f"Hình 3.{spec.fig} - UC{spec.uc} {spec.title}"
    return f"""<mxfile host="app.diagrams.net" agent="PACS-DATN-SEQ-v3" version="24.7.0">
  <diagram name="{_esc(dname)}" id="uc{spec.uc}-seq">
    <mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{page_w}" pageHeight="{page_h}" math="0" shadow="0">
      <root>
{chr(10).join(cells + edges)}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""


def M(frm: str, to: str, label: str, kind: str = "sync") -> Msg:
    return Msg(frm, to, label, kind)


# ── 13 UC — bám ECB + backend-v2 ───────────────────────────────
SPECS: dict[str, SeqSpec] = {
    "uc01": SeqSpec(16, "01", "Upload_DICOM", "Upload DICOM",
        ecb_participants(ECB_SPECS["uc01"]), [
        M("Admin", "Form_UploadDicom", "Chọn / kéo thả file .dcm"),
        M("Form_UploadDicom", "ctrl_UploadDicom", "POST /api/dicom/upload"),
        M("ctrl_UploadDicom", "Ent_DicomParser", "parse()"),
        M("Ent_DicomParser", "ctrl_UploadDicom", "metadata", "return"),
    ], [
        ("File hợp lệ", [
            M("ctrl_UploadDicom", "Ent_Patient", "UPSERT patient"),
            M("Ent_Patient", "ctrl_UploadDicom", "patient_id", "return"),
            M("ctrl_UploadDicom", "Ent_OrthancClient", "upload_dicom()"),
            M("Ent_OrthancClient", "ctrl_UploadDicom", "orthanc_id", "return"),
            M("ctrl_UploadDicom", "Ent_Study", "INSERT study"),
            M("Ent_Study", "ctrl_UploadDicom", "study_id", "return"),
            M("ctrl_UploadDicom", "Ent_User", "taoTaiKhoanBN()"),
            M("ctrl_UploadDicom", "Form_UploadDicom", "trả study_id"),
            M("Form_UploadDicom", "Admin", "Refresh Worklist"),
            M("ctrl_UploadDicom", "ctrl_UploadDicom", "«async» analyze_dicom_bytes()", "async"),
        ]),
        ("Thiếu PatientID / StudyUID", [
            M("ctrl_UploadDicom", "Form_UploadDicom", "HTTP 400"),
            M("Form_UploadDicom", "Admin", "Hiển thị lỗi metadata"),
        ]),
    ]),
    "uc02": SeqSpec(28, "02", "Xoa_Study", "Xóa Study",
        ecb_participants(ECB_SPECS["uc02"]), [
        M("Admin", "Form_Worklist", "Click Xóa ca chụp"),
        M("Form_Worklist", "ctrl_XoaStudy", "DELETE /api/worklist/{study_id}"),
    ], [
        ("Đồng ý xóa", [
            M("ctrl_XoaStudy", "Ent_DiagnosticReport", "DELETE reports"),
            M("ctrl_XoaStudy", "Ent_AIAnalysis", "DELETE ai_analysis"),
            M("ctrl_XoaStudy", "Ent_Study", "DELETE study + embeddings"),
            M("Ent_Study", "ctrl_XoaStudy", "OK", "return"),
            M("ctrl_XoaStudy", "Ent_OrthancClient", "delete_study()"),
            M("Ent_OrthancClient", "ctrl_XoaStudy", "ok/404", "return"),
            M("ctrl_XoaStudy", "Form_Worklist", "trả deleted detail"),
            M("Form_Worklist", "Admin", "Refresh Worklist"),
        ]),
        ("Hủy", [
            M("Form_Worklist", "Admin", "Đóng dialog, không xóa"),
        ]),
    ]),
    "uc03": SeqSpec(27, "03", "Import_PDF", "Import PDF",
        ecb_participants(ECB_SPECS["uc03"]), [
        M("Admin", "Form_ImportPDF", "Chọn file PDF"),
        M("Form_ImportPDF", "ctrl_ImportPDF", "POST /api/chat/sessions/{id}/upload"),
        M("ctrl_ImportPDF", "ctrl_ImportPDF", "extract text + chunk 512/64", "self"),
        M("ctrl_ImportPDF", "ctrl_ImportPDF", "embed e5-large", "self"),
        M("ctrl_ImportPDF", "Ent_ChatbotEmbedding", "INSERT rag_documents + chunks"),
        M("Ent_ChatbotEmbedding", "ctrl_ImportPDF", "document_id, total_chunks", "return"),
        M("ctrl_ImportPDF", "Form_ImportPDF", "trả summary import"),
        M("Form_ImportPDF", "Admin", "Hiển thị kết quả"),
    ]),
    "uc04": SeqSpec(26, "04", "Dashboard", "Dashboard thống kê",
        ["Admin", "Form_Worklist", "ctrl_Worklist", "Ent_Study"], [
        M("Admin", "Form_Worklist", "Mở tab Dashboard"),
        M("Form_Worklist", "ctrl_Worklist", "GET /api/worklist/stats/dashboard"),
        M("ctrl_Worklist", "Ent_Study", "COUNT pending/reported/total, GROUP BY modality"),
        M("Ent_Study", "ctrl_Worklist", "stats JSON", "return"),
        M("ctrl_Worklist", "Form_Worklist", "capNhatStatCards()"),
        M("Form_Worklist", "Admin", "Hiển thị Dashboard"),
    ]),
    "uc05": SeqSpec(25, "05", "Quan_tri", "Quản trị hệ thống",
        ecb_participants(ECB_SPECS["uc05"]), [
        M("Admin", "Form_QuanTri", "Mở tab Quản trị"),
        M("Form_QuanTri", "ctrl_QuanTri", "GET /api/admin/users"),
        M("ctrl_QuanTri", "Ent_User", "SELECT users"),
        M("Ent_User", "ctrl_QuanTri", "users[]", "return"),
        M("ctrl_QuanTri", "Form_QuanTri", "hienThiBang users"),
        M("Form_QuanTri", "ctrl_QuanTri", "GET /api/admin/rag-pipeline"),
        M("ctrl_QuanTri", "Ent_RagPipelineLog", "pipeline stats + intent distribution"),
        M("Ent_RagPipelineLog", "ctrl_QuanTri", "pipeline status", "return"),
        M("ctrl_QuanTri", "Form_QuanTri", "capNhatDashboard RAG"),
        M("Form_QuanTri", "Admin", "Hiển thị users + pipeline"),
    ]),
    "uc06": SeqSpec(17, "06", "Worklist", "Xem Worklist",
        ecb_participants(ECB_SPECS["uc06"]), [
        M("Bác sĩ", "Form_Worklist", "Mở Worklist + filter"),
        M("Form_Worklist", "ctrl_Worklist", "GET /api/worklist?filters"),
        M("ctrl_Worklist", "Ent_Study", "JOIN Ent_Patient, paginate"),
        M("Ent_Study", "ctrl_Worklist", "studies[], total", "return"),
        M("ctrl_Worklist", "ctrl_Worklist", "kiemTraDanhSach()", "self"),
    ], [
        ("Có ca chụp", [
            M("ctrl_Worklist", "Form_Worklist", "hienThiBang(ca[])"),
            M("Form_Worklist", "Bác sĩ", "Hiển thị Worklist"),
        ]),
        ("Danh sách rỗng", [
            M("ctrl_Worklist", "Form_Worklist", "Hiển thị 'Không có ca'"),
        ]),
    ]),
    "uc07": SeqSpec(18, "07", "Viewer", "Xem Viewer",
        ecb_participants(ECB_SPECS["uc07"]), [
        M("Người dùng", "Form_Viewer", "Click Xem ảnh (study_id)"),
        M("Form_Viewer", "ctrl_Viewer", "GET /api/dicom/instances/{study_id}"),
        M("ctrl_Viewer", "Ent_Study", "load study + patient isolation"),
        M("Ent_Study", "ctrl_Viewer", "study metadata", "return"),
        M("ctrl_Viewer", "Ent_OrthancClient", "find_study + get_instances()"),
    ], [
        ("Tải ảnh thành công", [
            M("Ent_OrthancClient", "ctrl_Viewer", "instance_ids[]", "return"),
            M("ctrl_Viewer", "Form_Viewer", "instance_ids + WADO URL"),
            M("Form_Viewer", "Ent_OrthancClient", "GET /api/dicom/wado?objectId"),
            M("Form_Viewer", "Form_Viewer", "Cornerstone3D render", "self"),
            M("Form_Viewer", "Người dùng", "Hiển thị ảnh DICOM"),
        ]),
        ("Lỗi Orthanc / WADO", [
            M("Ent_OrthancClient", "ctrl_Viewer", "error", "return"),
            M("ctrl_Viewer", "Form_Viewer", "Hiển thị lỗi tải ảnh"),
        ]),
    ]),
    "uc08": SeqSpec(19, "08", "Xem_bao_cao", "Xem báo cáo",
        ecb_participants(ECB_SPECS["uc08"]), [
        M("Người dùng", "Form_XemBaoCao", "Mở /report/{study_id}"),
        M("Form_XemBaoCao", "ctrl_XemBaoCao", "GET /api/report/{study_id}"),
        M("ctrl_XemBaoCao", "Ent_DiagnosticReport", "SELECT report JOIN study/patient"),
        M("Ent_DiagnosticReport", "ctrl_XemBaoCao", "report | null", "return"),
        M("ctrl_XemBaoCao", "Ent_AIAnalysis", "SELECT ai_analysis latest"),
        M("Ent_AIAnalysis", "ctrl_XemBaoCao", "ai JSON | null", "return"),
        M("ctrl_XemBaoCao", "ctrl_XemBaoCao", "Kiểm tra dữ liệu", "self"),
    ], [
        ("Có báo cáo", [
            M("ctrl_XemBaoCao", "Form_XemBaoCao", "report + ai_analysis JSON"),
            M("Form_XemBaoCao", "Người dùng", "Readonly (BN) / Edit (BS)"),
        ]),
        ("Chưa có báo cáo", [
            M("ctrl_XemBaoCao", "Form_XemBaoCao", "report=null, hiển thị AI nếu có"),
            M("Form_XemBaoCao", "Người dùng", "Đang chờ kết quả bác sĩ"),
        ]),
    ]),
    "uc09": SeqSpec(20, "09", "Tao_Sua_bao_cao", "Tạo/Sửa báo cáo",
        ecb_participants(ECB_SPECS["uc09"]), [
        M("Bác sĩ", "Form_TaoSuaBaoCao", "Nhập findings/conclusion"),
        M("Form_TaoSuaBaoCao", "ctrl_TaoSuaBaoCao", "POST/PUT /api/report"),
        M("ctrl_TaoSuaBaoCao", "ctrl_TaoSuaBaoCao", "AI gợi ý nội dung", "self"),
        M("ctrl_TaoSuaBaoCao", "Form_TaoSuaBaoCao", "gợi ý", "return"),
        M("Bác sĩ", "Form_TaoSuaBaoCao", "Click Lưu"),
        M("Form_TaoSuaBaoCao", "ctrl_TaoSuaBaoCao", "POST hoặc PUT /api/report"),
    ], [
        ("Tạo mới", [
            M("ctrl_TaoSuaBaoCao", "Ent_DiagnosticReport", "INSERT report + embed 1024d"),
            M("Ent_DiagnosticReport", "ctrl_TaoSuaBaoCao", "report_id", "return"),
            M("ctrl_TaoSuaBaoCao", "Ent_Study", "UPDATE status=REPORTED"),
        ]),
        ("Cập nhật", [
            M("ctrl_TaoSuaBaoCao", "Ent_DiagnosticReport", "UPDATE report + re-embed"),
            M("Ent_DiagnosticReport", "ctrl_TaoSuaBaoCao", "OK", "return"),
        ]),
    ], [
        M("ctrl_TaoSuaBaoCao", "Form_TaoSuaBaoCao", "hienThiDaLuu()"),
        M("Form_TaoSuaBaoCao", "Bác sĩ", "Hiển thị báo cáo đã lưu"),
    ]),
    "uc10": SeqSpec(21, "10", "Xuat_PDF", "Xuất PDF",
        ecb_participants(ECB_SPECS["uc10"]), [
        M("Bác sĩ", "Form_XuatPDF", "Click Xuất PDF"),
        M("Form_XuatPDF", "ctrl_XuatPDF", "GET /api/report/{study_id}/pdf"),
        M("ctrl_XuatPDF", "Ent_DiagnosticReport", "load report + patient + AI"),
    ], [
        ("Có báo cáo", [
            M("Ent_DiagnosticReport", "ctrl_XuatPDF", "report data", "return"),
            M("ctrl_XuatPDF", "ctrl_XuatPDF", "ReportLab render PDF", "self"),
            M("ctrl_XuatPDF", "Form_XuatPDF", "application/pdf stream"),
            M("Form_XuatPDF", "Bác sĩ", "Download file"),
        ]),
        ("Không có báo cáo", [
            M("Ent_DiagnosticReport", "ctrl_XuatPDF", "null", "return"),
            M("ctrl_XuatPDF", "Form_XuatPDF", "HTTP 404"),
        ]),
    ]),
    "uc11": SeqSpec(22, "11", "Chat_RAG", "Chat RAG",
        ecb_participants(ECB_SPECS["uc11"]), [
        M("Bác sĩ", "Form_Chat", "Nhập câu hỏi"),
        M("Form_Chat", "ctrl_ChatRAG", "POST /api/chat/sessions/{id}/messages"),
        M("ctrl_ChatRAG", "Ent_RagSession", "verify session"),
        M("Ent_RagSession", "ctrl_ChatRAG", "OK", "return"),
        M("ctrl_ChatRAG", "Ent_RagTurn", "SELECT past turns"),
        M("Ent_RagTurn", "ctrl_ChatRAG", "history", "return"),
        M("ctrl_ChatRAG", "ctrl_ChatRAG", "rewriteQuery()", "self"),
        M("ctrl_ChatRAG", "ctrl_ChatRAG", "classifyIntent() 6 intents", "self"),
    ], [
        ("Intent SEMANTIC", [
            M("ctrl_ChatRAG", "Ent_RAGEngine", "hybrid_search + rerank"),
            M("Ent_RAGEngine", "ctrl_ChatRAG", "top reports", "return"),
            M("ctrl_ChatRAG", "ctrl_ChatRAG", "summarize() + grounding_guard()", "self"),
        ]),
        ("Intent PATIENT / STAT / LIST", [
            M("ctrl_ChatRAG", "Ent_RAGEngine", "handler SQL / NL2SQL"),
            M("Ent_RAGEngine", "ctrl_ChatRAG", "answer + studies", "return"),
        ]),
        ("Intent GENERAL", [
            M("ctrl_ChatRAG", "ctrl_ChatRAG", "handle_general() template", "self"),
        ]),
    ], [
        M("ctrl_ChatRAG", "Ent_RagTurn", "INSERT rag_turns"),
        M("ctrl_ChatRAG", "Ent_RagSession", "UPDATE updated_at"),
        M("ctrl_ChatRAG", "Form_Chat", "SSE metadata + chunks"),
        M("Form_Chat", "Bác sĩ", "Hiển thị answer + worklist"),
    ]),
    "uc12": SeqSpec(23, "12", "Phan_tich_AI", "Phân tích AI",
        ecb_participants(ECB_SPECS["uc12"]), [
        M("Hệ thống", "ctrl_PhanTichAI", "Trigger sau UC01 upload"),
        M("ctrl_PhanTichAI", "Ent_Study", "load DICOM bytes / orthanc_id"),
        M("Ent_Study", "ctrl_PhanTichAI", "bytes", "return"),
    ], [
        ("Model sẵn sàng", [
            M("ctrl_PhanTichAI", "Ent_AIAnalysisService", "analyze_dicom_bytes()"),
            M("Ent_AIAnalysisService", "ctrl_PhanTichAI", "predictions", "return"),
            M("ctrl_PhanTichAI", "ctrl_PhanTichAI", "filter>0.5 + translate", "self"),
            M("ctrl_PhanTichAI", "Ent_AIAnalysis", "INSERT ai_analysis"),
            M("Ent_AIAnalysis", "ctrl_PhanTichAI", "OK", "return"),
        ]),
        ("Model chưa cài", [
            M("ctrl_PhanTichAI", "ctrl_PhanTichAI", "skip — log warning", "self"),
        ]),
    ]),
    "uc13": SeqSpec(24, "13", "Tim_kiem", "Tìm kiếm",
        ecb_participants(ECB_SPECS["uc13"]), [
        M("Bác sĩ", "Form_TimKiem", "Nhập query"),
        M("Form_TimKiem", "ctrl_TimKiem", "POST /api/search method=hybrid"),
        M("ctrl_TimKiem", "Ent_RAGEngine", "encode query 1024d"),
        M("ctrl_TimKiem", "Ent_DiagnosticReport", "keywordSearch()"),
        M("Ent_DiagnosticReport", "ctrl_TimKiem", "keyword hits", "return"),
    ], [
        ("Hybrid OK", [
            M("ctrl_TimKiem", "Ent_RAGEngine", "dense + BM25 + RRF rerank"),
            M("Ent_RAGEngine", "ctrl_TimKiem", "ranked results", "return"),
            M("ctrl_TimKiem", "Form_TimKiem", "hienThiKetQua + score"),
            M("Form_TimKiem", "Bác sĩ", "Hiển thị danh sách"),
        ]),
        ("Embedding chưa load", [
            M("ctrl_TimKiem", "Ent_DiagnosticReport", "fallback keyword only"),
            M("ctrl_TimKiem", "Form_TimKiem", "Hiển thị kết quả keyword"),
        ]),
    ]),
}


def render(spec: SeqSpec) -> Path:
    out = OUT / f"Hinh_3.{spec.fig}_UC{spec.uc}_{spec.slug}_seq.drawio"
    out.write_text(build(spec), encoding="utf-8")
    return out


def main() -> None:
    args = sys.argv[1:]
    keys = sorted(SPECS, key=lambda k: SPECS[k].fig) if not args or args[0] == "--all" else [a.lower() for a in args]
    for k in keys:
        if k not in SPECS:
            print(f"Skip: {k}")
            continue
        print(f"Written: {render(SPECS[k])}")


if __name__ == "__main__":
    main()
