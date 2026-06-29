#!/usr/bin/env python3
"""
Phân rã Use Case kiểu đồ án: UC cha (cột trái) + <<include>> con (cột phải).
Hình 3.2 Admin | 3.3 Bác sĩ | 3.4 Bệnh nhân
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

OUT = Path(__file__).parent


class Id:
    def __init__(self, seed: int = 0):
        self.v = seed

    def __call__(self) -> str:
        self.v += 1
        return f"PACSUCD{self.v:05d}="


@dataclass
class Spec:
    title: str
    filename: str
    actor: str
    use_cases: list[str]
    actor_links: list[str]
    includes: list[tuple[str, str]] = field(default_factory=list)
    extends: list[tuple[str, str]] = field(default_factory=list)
    generalizations: list[tuple[str, str]] = field(default_factory=list)  # (con, cha)
    positions: dict[str, tuple[int, int]] = field(default_factory=dict)
    subject_box: tuple[int, int, int, int] = (160, 30, 580, 520)


def edge_view(
    g: Id,
    diagram_id: str,
    view_type: str,
    model_id: str,
    tail_view: str,
    head_view: str,
) -> dict:
    return {
        "_type": view_type,
        "_id": g(),
        "_parent": {"$ref": diagram_id},
        "model": {"$ref": model_id},
        "visible": True,
        "enabled": True,
        "lineColor": "#000000",
        "fontColor": "#000000",
        "font": "Arial;13;0",
        "parentStyle": False,
        "head": {"$ref": head_view},
        "tail": {"$ref": tail_view},
        "points": "",
        "showStereotype": True,
    }


def build(spec: Spec, seed: int) -> dict:
    g = Id(seed)
    pid, mid, sid, did = g(), g(), g(), g()

    subject = {
        "_type": "UMLUseCaseSubject",
        "_id": sid,
        "_parent": {"$ref": mid},
        "name": "Hệ thống PACS RAG",
    }
    act = {"_type": "UMLActor", "_id": g(), "_parent": {"$ref": mid}, "name": spec.actor}
    act_id = act["_id"]

    ucs = []
    name_id: dict[str, str] = {}
    for name in spec.use_cases:
        uid = g()
        name_id[name] = uid
        ucs.append({"_type": "UMLUseCase", "_id": uid, "_parent": {"$ref": sid}, "name": name})

    assocs, rels = [], []
    assoc_model: dict[str, str] = {}
    include_model: dict[tuple[str, str], str] = {}
    extend_model: dict[tuple[str, str], str] = {}
    gen_model: dict[tuple[str, str], str] = {}

    for name in spec.actor_links:
        if name not in name_id:
            continue
        aid = g()
        assoc_model[name] = aid
        assocs.append({
            "_type": "UMLAssociation",
            "_id": aid,
            "_parent": {"$ref": mid},
            "end1": {
                "_type": "UMLAssociationEnd",
                "_id": g(),
                "_parent": {"$ref": aid},
                "reference": {"$ref": act_id},
                "aggregation": "none",
            },
            "end2": {
                "_type": "UMLAssociationEnd",
                "_id": g(),
                "_parent": {"$ref": aid},
                "reference": {"$ref": name_id[name]},
                "aggregation": "none",
            },
        })

    for a, b in spec.includes:
        if a not in name_id or b not in name_id:
            continue
        iid = g()
        include_model[(a, b)] = iid
        rels.append({
            "_type": "UMLInclude",
            "_id": iid,
            "_parent": {"$ref": name_id[a]},
            "addition": {"$ref": name_id[b]},
        })

    for ext, base in spec.extends:
        if ext not in name_id or base not in name_id:
            continue
        eid = g()
        extend_model[(ext, base)] = eid
        rels.append({
            "_type": "UMLExtend",
            "_id": eid,
            "_parent": {"$ref": name_id[ext]},
            "extendedCase": {"$ref": name_id[base]},
        })

    for child, parent in spec.generalizations:
        if child not in name_id or parent not in name_id:
            continue
        gid = g()
        gen_model[(child, parent)] = gid
        rels.append({
            "_type": "UMLGeneralization",
            "_id": gid,
            "_parent": {"$ref": mid},
            "source": {"$ref": name_id[child]},
            "target": {"$ref": name_id[parent]},
        })

    views: list[dict] = []
    act_view_id = g()
    views.append({
        "_type": "UMLActorView",
        "_id": act_view_id,
        "_parent": {"$ref": did},
        "model": {"$ref": act_id},
        "left": 30,
        "top": 220,
        "width": 30,
        "height": 60,
        "visible": True,
    })

    sleft, stop, sw, sh = spec.subject_box
    views.append({
        "_type": "UMLUseCaseSubjectView",
        "_id": g(),
        "_parent": {"$ref": did},
        "model": {"$ref": sid},
        "left": sleft,
        "top": stop,
        "width": sw,
        "height": sh,
        "visible": True,
    })

    uc_view: dict[str, str] = {}
    for name in spec.use_cases:
        if name not in spec.positions:
            continue
        left, top = spec.positions[name]
        vid = g()
        uc_view[name] = vid
        views.append({
            "_type": "UMLUseCaseView",
            "_id": vid,
            "_parent": {"$ref": did},
            "model": {"$ref": name_id[name]},
            "left": left,
            "top": top,
            "width": 170,
            "height": 50,
            "visible": True,
            "autoResize": True,
        })

    for name, mid_ in assoc_model.items():
        if name in uc_view:
            views.append(edge_view(g, did, "UMLAssociationView", mid_, act_view_id, uc_view[name]))

    for (a, b), mid_ in include_model.items():
        if a in uc_view and b in uc_view:
            views.append(edge_view(g, did, "UMLIncludeView", mid_, uc_view[a], uc_view[b]))

    for (ext, base), mid_ in extend_model.items():
        if ext in uc_view and base in uc_view:
            views.append(edge_view(g, did, "UMLExtendView", mid_, uc_view[ext], uc_view[base]))

    for (child, parent), mid_ in gen_model.items():
        if child in uc_view and parent in uc_view:
            views.append(edge_view(g, did, "UMLGeneralizationView", mid_, uc_view[child], uc_view[parent]))

    diagram = {
        "_type": "UMLUseCaseDiagram",
        "_id": did,
        "_parent": {"$ref": mid},
        "name": "Main",
        "defaultDiagram": True,
        "visible": True,
        "ownedViews": views,
    }
    model = {
        "_type": "UMLModel",
        "_id": mid,
        "_parent": {"$ref": pid},
        "name": spec.title,
        "ownedElements": [diagram, subject, act] + ucs + assocs + rels,
    }
    return {"_type": "Project", "_id": pid, "name": spec.title, "ownedElements": [model]}


# ── Hình 3.2 Admin ─────────────────────────────────────────────
ADMIN = Spec(
    title="Hình 3.2 - Phân rã Use Case Admin",
    filename="Hinh_3.2_Phan_ra_Admin.mdj",
    actor="Admin",
    use_cases=[
        "Quản lý ca chụp DICOM",
        "Upload DICOM",
        "Xóa Study",
        "Phân tích AI (tự động)",
        "Quản lý kho tri thức RAG",
        "Import PDF",
        "Dashboard thống kê",
        "Quản trị hệ thống",
        "Đăng nhập",
        "Đổi mật khẩu",
    ],
    actor_links=[
        "Quản lý ca chụp DICOM",
        "Quản lý kho tri thức RAG",
        "Dashboard thống kê",
        "Quản trị hệ thống",
        "Đăng nhập",
    ],
    includes=[
        ("Quản lý ca chụp DICOM", "Upload DICOM"),
        ("Quản lý ca chụp DICOM", "Xóa Study"),
        ("Upload DICOM", "Phân tích AI (tự động)"),
        ("Quản lý kho tri thức RAG", "Import PDF"),
    ],
    extends=[("Đổi mật khẩu", "Đăng nhập")],
    positions={
        "Quản lý ca chụp DICOM": (200, 50),
        "Upload DICOM": (450, 30),
        "Xóa Study": (450, 85),
        "Phân tích AI (tự động)": (450, 140),
        "Quản lý kho tri thức RAG": (200, 210),
        "Import PDF": (450, 210),
        "Dashboard thống kê": (200, 280),
        "Quản trị hệ thống": (200, 340),
        "Đăng nhập": (200, 410),
        "Đổi mật khẩu": (450, 410),
    },
)

# ── Hình 3.3 Bác sĩ ────────────────────────────────────────────
DOCTOR = Spec(
    title="Hình 3.3 - Phân rã Use Case Bác sĩ",
    filename="Hinh_3.3_Phan_ra_Bac_si.mdj",
    actor="Bác sĩ",
    use_cases=[
        "Quản lý Worklist",
        "Xem danh sách ca",
        "Lọc ca chụp",
        "Xem hình ảnh DICOM",
        "Quản lý báo cáo chẩn đoán",
        "Xem báo cáo",
        "Tạo/Sửa báo cáo",
        "Xuất PDF",
        "Chat hỏi đáp AI",
        "Tìm kiếm hồ sơ",
        "Tìm theo từ khóa",
        "Tìm kiếm lai",
        "Xem kết quả phân tích AI",
        "Đăng nhập",
        "Đổi mật khẩu",
    ],
    actor_links=[
        "Quản lý Worklist",
        "Xem hình ảnh DICOM",
        "Quản lý báo cáo chẩn đoán",
        "Chat hỏi đáp AI",
        "Tìm kiếm hồ sơ",
        "Xem kết quả phân tích AI",
        "Đăng nhập",
    ],
    includes=[
        ("Quản lý Worklist", "Xem danh sách ca"),
        ("Quản lý Worklist", "Lọc ca chụp"),
        ("Quản lý báo cáo chẩn đoán", "Xem báo cáo"),
        ("Quản lý báo cáo chẩn đoán", "Tạo/Sửa báo cáo"),
        ("Quản lý báo cáo chẩn đoán", "Xuất PDF"),
    ],
    extends=[("Tạo/Sửa báo cáo", "Xem báo cáo"), ("Đổi mật khẩu", "Đăng nhập")],
    generalizations=[
        ("Tìm theo từ khóa", "Tìm kiếm hồ sơ"),
        ("Tìm kiếm lai", "Tìm kiếm hồ sơ"),
    ],
    positions={
        "Quản lý Worklist": (200, 40),
        "Xem danh sách ca": (430, 25),
        "Lọc ca chụp": (430, 75),
        "Xem hình ảnh DICOM": (200, 120),
        "Quản lý báo cáo chẩn đoán": (200, 190),
        "Xem báo cáo": (430, 170),
        "Tạo/Sửa báo cáo": (430, 225),
        "Xuất PDF": (430, 280),
        "Chat hỏi đáp AI": (200, 260),
        "Tìm kiếm hồ sơ": (200, 330),
        "Tìm theo từ khóa": (430, 320),
        "Tìm kiếm lai": (430, 375),
        "Xem kết quả phân tích AI": (200, 410),
        "Đăng nhập": (200, 470),
        "Đổi mật khẩu": (430, 470),
    },
    subject_box=(160, 30, 580, 540),
)

# ── Hình 3.4 Bệnh nhân ─────────────────────────────────────────
PATIENT = Spec(
    title="Hình 3.4 - Phân rã Use Case Bệnh nhân",
    filename="Hinh_3.4_Phan_ra_Benh_nhan.mdj",
    actor="Bệnh nhân",
    use_cases=[
        "Quản lý ca cá nhân",
        "Xem hình ảnh (Viewer)",
        "Xem báo cáo chẩn đoán",
        "Đăng nhập",
        "Đổi mật khẩu",
        "Đăng xuất",
    ],
    actor_links=[
        "Quản lý ca cá nhân",
        "Xem báo cáo chẩn đoán",
        "Đăng nhập",
        "Đăng xuất",
    ],
    includes=[("Quản lý ca cá nhân", "Xem hình ảnh (Viewer)")],
    extends=[("Đổi mật khẩu", "Đăng nhập")],
    positions={
        "Quản lý ca cá nhân": (220, 80),
        "Xem hình ảnh (Viewer)": (450, 80),
        "Xem báo cáo chẩn đoán": (220, 180),
        "Đăng nhập": (220, 280),
        "Đổi mật khẩu": (450, 280),
        "Đăng xuất": (220, 360),
    },
    subject_box=(160, 30, 520, 420),
)

SPECS = {"admin": ADMIN, "bacsi": DOCTOR, "benhnhan": PATIENT}


def main() -> None:
    args = sys.argv[1:]
    keys = list(SPECS) if not args or args[0] == "--all" else [a.lower() for a in args]
    for i, k in enumerate(keys):
        if k not in SPECS:
            print(f"Unknown: {k}")
            continue
        sp = SPECS[k]
        path = OUT / sp.filename
        path.write_text(json.dumps(build(sp, seed=i * 1000), indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Written: {path}")


if __name__ == "__main__":
    main()
