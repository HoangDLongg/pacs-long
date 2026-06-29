#!/usr/bin/env python3
"""
Dữ liệu biểu đồ lớp thiết kế ECB (§3.7) — bám backend-v2 + frontend-react.

Nguồn chính:
  backend-v2/api/*.py, backend-v2/core/*.py, backend-v2/database/init_db.sql
  frontend-react/src/pages/* (Form_* methods)
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DesignClass:
    name: str
    stereotype: str  # boundary | control | entity | service
    attributes: list[str] = field(default_factory=list)
    methods: list[str] = field(default_factory=list)


@dataclass
class UcDesignSpec:
    fig: int
    uc: str
    slug: str
    title_vn: str
    actor: str
    classes: list[DesignClass]
    deps: list[tuple[str, str]]


def _fmt_attrs(*pairs: tuple[str, str]) -> list[str]:
    return [f"+ {name}: {typ}" for name, typ in pairs]


def _fmt_ops(*names: str) -> list[str]:
    return [f"+ {name}()" for name in names]


UC_DESIGN: dict[str, UcDesignSpec] = {
    "uc01": UcDesignSpec(
        29, "01", "Upload_DICOM", "Upload DICOM", "Admin",
        classes=[
            DesignClass(
                "Form_UploadDicom", "boundary",
                _fmt_attrs(("file", "File")),
                _fmt_ops("handleUpload", "handleFile"),
            ),
            DesignClass(
                "ctrl_UploadDicom", "control", [],
                _fmt_ops("upload_dicom"),
            ),
            DesignClass(
                "Ent_Patient", "entity",
                _fmt_attrs(
                    ("id", "int"), ("patient_id", "String"), ("full_name", "String"),
                    ("birth_date", "Date"), ("gender", "char"),
                ),
            ),
            DesignClass(
                "Ent_Study", "entity",
                _fmt_attrs(
                    ("id", "int"), ("study_uid", "String"), ("patient_id", "int"),
                    ("modality", "String"), ("status", "String"), ("orthanc_id", "String"),
                ),
            ),
            DesignClass(
                "Ent_User", "entity",
                _fmt_attrs(
                    ("id", "int"), ("username", "String"), ("role", "String"),
                    ("linked_patient_id", "int"),
                ),
            ),
            DesignClass(
                "Ent_DicomParser", "service", [],
                _fmt_ops("parse", "extract_report_text"),
            ),
            DesignClass(
                "Ent_OrthancClient", "service", [],
                _fmt_ops("upload_dicom", "find_study_by_uid"),
            ),
        ],
        deps=[
            ("Form_UploadDicom", "ctrl_UploadDicom"),
            ("ctrl_UploadDicom", "Ent_Patient"),
            ("ctrl_UploadDicom", "Ent_Study"),
            ("ctrl_UploadDicom", "Ent_User"),
            ("ctrl_UploadDicom", "Ent_DicomParser"),
            ("ctrl_UploadDicom", "Ent_OrthancClient"),
        ],
    ),
    "uc02": UcDesignSpec(
        30, "02", "Xoa_Study", "Xóa Study", "Admin",
        classes=[
            DesignClass(
                "Form_Worklist", "boundary",
                _fmt_attrs(("study_id", "int")),
                _fmt_ops("handleDelete"),
            ),
            DesignClass("ctrl_XoaStudy", "control", [], _fmt_ops("delete_study")),
            DesignClass(
                "Ent_Study", "entity",
                _fmt_attrs(("id", "int"), ("study_uid", "String"), ("orthanc_id", "String")),
            ),
            DesignClass(
                "Ent_DiagnosticReport", "entity",
                _fmt_attrs(("id", "int"), ("study_id", "int")),
            ),
            DesignClass(
                "Ent_AIAnalysis", "entity",
                _fmt_attrs(("id", "int"), ("study_id", "int"), ("findings", "JSONB")),
            ),
            DesignClass("Ent_OrthancClient", "service", [], _fmt_ops("delete_study")),
        ],
        deps=[
            ("Form_Worklist", "ctrl_XoaStudy"),
            ("ctrl_XoaStudy", "Ent_Study"),
            ("ctrl_XoaStudy", "Ent_DiagnosticReport"),
            ("ctrl_XoaStudy", "Ent_AIAnalysis"),
            ("ctrl_XoaStudy", "Ent_OrthancClient"),
        ],
    ),
    "uc03": UcDesignSpec(
        31, "03", "Import_PDF", "Import PDF", "Admin",
        classes=[
            DesignClass(
                "Form_ImportPDF", "boundary",
                _fmt_attrs(("file", "File"), ("session_id", "int")),
                _fmt_ops("handleUploadPDF"),
            ),
            DesignClass("ctrl_ImportPDF", "control", [], _fmt_ops("upload_file")),
            DesignClass(
                "Ent_RagDocument", "entity",
                _fmt_attrs(
                    ("id", "int"), ("filename", "String"), ("file_type", "String"),
                    ("user_id", "int"), ("session_id", "int"), ("total_chunks", "int"),
                ),
            ),
            DesignClass(
                "Ent_RagDocumentChunk", "entity",
                _fmt_attrs(
                    ("id", "int"), ("document_id", "int"), ("chunk_index", "int"),
                    ("embedding", "vector(1024)"),
                ),
            ),
            DesignClass(
                "Ent_DocumentIngestion", "service", [],
                _fmt_ops("ingest_document", "_extract_text", "_chunk_text", "_store_document"),
            ),
        ],
        deps=[
            ("Form_ImportPDF", "ctrl_ImportPDF"),
            ("ctrl_ImportPDF", "Ent_DocumentIngestion"),
            ("Ent_DocumentIngestion", "Ent_RagDocument"),
            ("Ent_DocumentIngestion", "Ent_RagDocumentChunk"),
        ],
    ),
    "uc05": UcDesignSpec(
        32, "05", "Quan_tri", "Quản trị hệ thống", "Admin",
        classes=[
            DesignClass(
                "Form_QuanTri", "boundary",
                _fmt_attrs(("activeTab", "String")),
                _fmt_ops("handleUpload"),
            ),
            DesignClass(
                "ctrl_QuanTri", "control", [],
                _fmt_ops(
                    "get_users", "get_system_info", "get_rag_pipeline",
                    "get_pipeline_logs", "get_db_overview", "run_migration_endpoint",
                ),
            ),
            DesignClass(
                "Ent_User", "entity",
                _fmt_attrs(
                    ("id", "int"), ("username", "String"), ("role", "String"),
                    ("is_active", "bool"),
                ),
            ),
            DesignClass(
                "Ent_RagPipelineLog", "entity",
                _fmt_attrs(
                    ("id", "int"), ("action", "String"), ("status", "String"),
                    ("user_id", "int"), ("duration_ms", "int"),
                ),
            ),
            DesignClass(
                "Ent_PipelineLogger", "service", [],
                _fmt_ops("log_pipeline", "get_pipeline_logs"),
            ),
        ],
        deps=[
            ("Form_QuanTri", "ctrl_QuanTri"),
            ("ctrl_QuanTri", "Ent_User"),
            ("ctrl_QuanTri", "Ent_RagPipelineLog"),
            ("ctrl_QuanTri", "Ent_PipelineLogger"),
        ],
    ),
    "uc06": UcDesignSpec(
        33, "06", "Worklist", "Xem Worklist", "Bác sĩ",
        classes=[
            DesignClass(
                "Form_Worklist", "boundary",
                _fmt_attrs(
                    ("date", "String"), ("modality", "String"), ("status", "String"),
                    ("patient_search", "String"), ("page", "int"),
                ),
                _fmt_ops("fetchData"),
            ),
            DesignClass(
                "ctrl_Worklist", "control", [],
                _fmt_ops("get_worklist", "get_dashboard_stats", "get_study_detail"),
            ),
            DesignClass(
                "Ent_Study", "entity",
                _fmt_attrs(
                    ("id", "int"), ("modality", "String"), ("status", "String"),
                    ("study_date", "Date"), ("patient_id", "int"),
                ),
            ),
            DesignClass(
                "Ent_Patient", "entity",
                _fmt_attrs(("id", "int"), ("patient_id", "String"), ("full_name", "String")),
            ),
        ],
        deps=[
            ("Form_Worklist", "ctrl_Worklist"),
            ("ctrl_Worklist", "Ent_Study"),
            ("ctrl_Worklist", "Ent_Patient"),
        ],
    ),
    "uc07": UcDesignSpec(
        34, "07", "Viewer", "Xem Viewer", "Người dùng",
        classes=[
            DesignClass(
                "Form_Viewer", "boundary",
                _fmt_attrs(("study_id", "int"), ("instances", "String[]"), ("currentIdx", "int")),
                _fmt_ops("initCornerstone", "activateTool", "applyWlPreset"),
            ),
            DesignClass(
                "ctrl_Viewer", "control", [],
                _fmt_ops("get_study_instances", "get_wado"),
            ),
            DesignClass(
                "Ent_Study", "entity",
                _fmt_attrs(("id", "int"), ("orthanc_id", "String"), ("num_instances", "int")),
            ),
            DesignClass(
                "Ent_OrthancClient", "service", [],
                _fmt_ops("get_study_instances", "get_instance_file", "get_instance_parent_study"),
            ),
        ],
        deps=[
            ("Form_Viewer", "ctrl_Viewer"),
            ("ctrl_Viewer", "Ent_Study"),
            ("ctrl_Viewer", "Ent_OrthancClient"),
        ],
    ),
    "uc08": UcDesignSpec(
        35, "08", "Xem_bao_cao", "Xem báo cáo", "Người dùng",
        classes=[
            DesignClass(
                "Form_XemBaoCao", "boundary",
                _fmt_attrs(
                    ("study_id", "int"), ("findings", "String"), ("conclusion", "String"),
                ),
            ),
            DesignClass("ctrl_XemBaoCao", "control", [], _fmt_ops("get_report")),
            DesignClass(
                "Ent_DiagnosticReport", "entity",
                _fmt_attrs(
                    ("id", "int"), ("study_id", "int"), ("findings", "Text"),
                    ("conclusion", "Text"), ("recommendation", "Text"),
                ),
            ),
            DesignClass(
                "Ent_AIAnalysis", "entity",
                _fmt_attrs(
                    ("findings", "JSONB"), ("predictions", "JSONB"),
                    ("confidence", "float"), ("model_version", "String"),
                ),
            ),
        ],
        deps=[
            ("Form_XemBaoCao", "ctrl_XemBaoCao"),
            ("ctrl_XemBaoCao", "Ent_DiagnosticReport"),
            ("ctrl_XemBaoCao", "Ent_AIAnalysis"),
        ],
    ),
    "uc09": UcDesignSpec(
        36, "09", "Tao_Sua_bao_cao", "Tạo/Sửa báo cáo", "Bác sĩ",
        classes=[
            DesignClass(
                "Form_TaoSuaBaoCao", "boundary",
                _fmt_attrs(
                    ("study_id", "int"), ("findings", "String"), ("conclusion", "String"),
                    ("recommendation", "String"), ("reportId", "int"),
                ),
                _fmt_ops("handleSave"),
            ),
            DesignClass(
                "ctrl_TaoSuaBaoCao", "control",
                _fmt_attrs(("body", "ReportRequest")),
                _fmt_ops("create_report", "update_report"),
            ),
            DesignClass(
                "Ent_DiagnosticReport", "entity",
                _fmt_attrs(
                    ("id", "int"), ("study_id", "int"), ("embedding", "vector(1024)"),
                ),
            ),
            DesignClass(
                "Ent_Study", "entity",
                _fmt_attrs(("id", "int"), ("status", "String")),
            ),
            DesignClass(
                "Ent_EmbeddingModel", "service", [],
                _fmt_ops("encode", "make_report_text"),
            ),
        ],
        deps=[
            ("Form_TaoSuaBaoCao", "ctrl_TaoSuaBaoCao"),
            ("ctrl_TaoSuaBaoCao", "Ent_DiagnosticReport"),
            ("ctrl_TaoSuaBaoCao", "Ent_Study"),
            ("ctrl_TaoSuaBaoCao", "Ent_EmbeddingModel"),
        ],
    ),
    "uc10": UcDesignSpec(
        37, "10", "Xuat_PDF", "Xuất PDF", "Bác sĩ",
        classes=[
            DesignClass(
                "Form_XuatPDF", "boundary",
                _fmt_attrs(("study_id", "int")),
                _fmt_ops("handleExportPdf"),
            ),
            DesignClass("ctrl_XuatPDF", "control", [], _fmt_ops("export_pdf")),
            DesignClass(
                "Ent_DiagnosticReport", "entity",
                _fmt_attrs(
                    ("findings", "Text"), ("conclusion", "Text"),
                    ("recommendation", "Text"), ("report_date", "Timestamp"),
                ),
            ),
        ],
        deps=[
            ("Form_XuatPDF", "ctrl_XuatPDF"),
            ("ctrl_XuatPDF", "Ent_DiagnosticReport"),
        ],
    ),
    "uc11": UcDesignSpec(
        38, "11", "Chat_RAG", "Chat RAG", "Bác sĩ",
        classes=[
            DesignClass(
                "Form_Chat", "boundary",
                _fmt_attrs(("message", "String"), ("session_id", "int"), ("pdf_text", "String")),
                _fmt_ops("handleSendMessage", "handleNewSession", "handleUploadPDF"),
            ),
            DesignClass(
                "ctrl_ChatRAG", "control", [],
                _fmt_ops(
                    "create_session", "list_sessions", "send_message", "upload_file",
                ),
            ),
            DesignClass(
                "ctrl_ChatOrchestrator", "control",
                _fmt_attrs(("classifier", "IntentClassifier")),
                _fmt_ops("process_message", "_rewrite_query", "_route_to_handler", "_save_turn"),
            ),
            DesignClass(
                "Ent_RagSession", "entity",
                _fmt_attrs(("id", "int"), ("user_id", "int"), ("title", "String")),
            ),
            DesignClass(
                "Ent_RagTurn", "entity",
                _fmt_attrs(
                    ("session_id", "int"), ("turn_number", "int"), ("question", "Text"),
                    ("answer", "Text"), ("intent", "String"), ("report_ids", "int[]"),
                ),
            ),
            DesignClass(
                "Ent_RAGEngine", "service", [],
                _fmt_ops("keyword_search", "dense_search", "hybrid_search"),
            ),
        ],
        deps=[
            ("Form_Chat", "ctrl_ChatRAG"),
            ("ctrl_ChatRAG", "ctrl_ChatOrchestrator"),
            ("ctrl_ChatOrchestrator", "Ent_RagSession"),
            ("ctrl_ChatOrchestrator", "Ent_RagTurn"),
            ("ctrl_ChatOrchestrator", "Ent_RAGEngine"),
        ],
    ),
    "uc12": UcDesignSpec(
        39, "12", "Phan_tich_AI", "Phân tích AI", "Hệ thống",
        classes=[
            DesignClass(
                "ctrl_PhanTichAI", "control", [],
                _fmt_ops(
                    "ai_status", "analyze_study", "analyze_batch",
                    "get_ai_results", "run_ai_analysis_task",
                ),
            ),
            DesignClass(
                "Ent_AIAnalysis", "entity",
                _fmt_attrs(
                    ("id", "int"), ("patient_id", "String"), ("study_id", "int"),
                    ("findings", "JSONB"), ("predictions", "JSONB"), ("confidence", "float"),
                ),
            ),
            DesignClass(
                "Ent_Study", "entity",
                _fmt_attrs(("id", "int"), ("orthanc_id", "String"), ("modality", "String")),
            ),
            DesignClass(
                "Ent_AIAnalysisService", "service", [],
                _fmt_ops("analyze_dicom_bytes", "analyze_dicom_series", "store_ai_results"),
            ),
            DesignClass(
                "Ent_OrthancClient", "service", [],
                _fmt_ops("get_study_instances", "get_instance_file"),
            ),
        ],
        deps=[
            ("ctrl_PhanTichAI", "Ent_AIAnalysis"),
            ("ctrl_PhanTichAI", "Ent_Study"),
            ("ctrl_PhanTichAI", "Ent_AIAnalysisService"),
            ("Ent_AIAnalysisService", "Ent_OrthancClient"),
        ],
    ),
    "uc13": UcDesignSpec(
        40, "13", "Tim_kiem", "Tìm kiếm", "Bác sĩ",
        classes=[
            DesignClass(
                "Form_TimKiem", "boundary",
                _fmt_attrs(("query", "String")),
                _fmt_ops("handleSearch"),
            ),
            DesignClass(
                "ctrl_TimKiem", "control",
                _fmt_attrs(("body", "SearchRequest")),
                _fmt_ops("search_keyword", "search_reports"),
            ),
            DesignClass(
                "Ent_DiagnosticReport", "entity",
                _fmt_attrs(
                    ("id", "int"), ("findings", "Text"), ("conclusion", "Text"),
                    ("embedding", "vector(1024)"),
                ),
            ),
            DesignClass(
                "Ent_RAGEngine", "service", [],
                _fmt_ops("keyword_search", "dense_search", "hybrid_search"),
            ),
        ],
        deps=[
            ("Form_TimKiem", "ctrl_TimKiem"),
            ("ctrl_TimKiem", "Ent_DiagnosticReport"),
            ("ctrl_TimKiem", "Ent_RAGEngine"),
        ],
    ),
}


def entity_names(key: str) -> list[str]:
    """Tên lớp entity/service (không gồm Form/ctrl) — dùng cho robustness/sequence."""
    spec = UC_DESIGN[key]
    return [c.name for c in spec.classes if c.stereotype in ("entity", "service")]


def form_and_ctrl(key: str) -> tuple[str | None, str]:
    spec = UC_DESIGN[key]
    form = next((c.name for c in spec.classes if c.stereotype == "boundary"), None)
    ctrl = next(c.name for c in spec.classes if c.stereotype == "control")
    return form, ctrl
