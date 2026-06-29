#!/usr/bin/env python3
"""Generate StarUML .mdj ECB design class diagrams (Hình 3.29–3.40, §3.7).

Dữ liệu lớp/attribute/method lấy từ ecb_design_data.py (bám backend-v2).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ecb_design_data import UC_DESIGN, DesignClass, UcDesignSpec  # noqa: E402

OUT_DIR = Path(__file__).parent

_ATTR = re.compile(r"^\+?\s*(.+?):\s*(.+)$")
_OP = re.compile(r"^\+?\s*(.+?)\(\)\s*$")


def _id(n: int) -> str:
    return f"PACSUC{n:04d}AAAA="


def _parse_attr(line: str) -> tuple[str, str]:
    m = _ATTR.match(line.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return line.strip(), "String"


def _parse_op(line: str) -> str:
    s = line.strip()
    m = _OP.match(s)
    if m:
        return m.group(1).strip()
    if s.startswith("+ "):
        s = s[2:]
    return s.replace("()", "").strip()


def attr(parent: str, n: int, name: str, typ: str = "String", vis: str = "public") -> dict:
    return {
        "_type": "UMLAttribute",
        "_id": _id(n),
        "_parent": {"$ref": parent},
        "name": name,
        "visibility": vis,
        "isStatic": False,
        "isLeaf": False,
        "type": typ,
        "isReadOnly": False,
        "isOrdered": False,
        "isUnique": False,
        "isDerived": False,
        "aggregation": "none",
        "isID": False,
    }


def op(parent: str, n: int, name: str, vis: str = "public") -> dict:
    return {
        "_type": "UMLOperation",
        "_id": _id(n),
        "_parent": {"$ref": parent},
        "name": name,
        "visibility": vis,
        "isStatic": False,
        "isLeaf": False,
        "isAbstract": False,
        "concurrency": "sequential",
        "isQuery": False,
        "parameters": [],
        "isOrdered": False,
        "isUnique": False,
        "lower": 1,
        "upper": 1,
    }


def uml_class(model_id: str, n: int, dc: DesignClass) -> dict:
    cid = _id(n)
    attrs = [_parse_attr(a) for a in dc.attributes]
    ops = [_parse_op(m) for m in dc.methods]
    return {
        "_type": "UMLClass",
        "_id": cid,
        "_parent": {"$ref": model_id},
        "name": dc.name,
        "stereotype": dc.stereotype,
        "visibility": "public",
        "isAbstract": False,
        "isFinalSpecialization": False,
        "isLeaf": False,
        "isActive": False,
        "attributes": [attr(cid, 1000 + n * 10 + i, a, t) for i, (a, t) in enumerate(attrs)],
        "operations": [op(cid, 2000 + n * 10 + i, m) for i, m in enumerate(ops)],
    }


def dep(model_id: str, n: int, client: str, supplier: str) -> dict:
    return {
        "_type": "UMLDependency",
        "_id": _id(n),
        "_parent": {"$ref": model_id},
        "client": {"$ref": client},
        "supplier": {"$ref": supplier},
        "visibility": "public",
        "isStatic": False,
        "isLeaf": False,
    }


def class_view(diagram_id: str, n: int, model_ref: str, left: int, top: int) -> dict:
    return {
        "_type": "UMLClassView",
        "_id": _id(5000 + n),
        "_parent": {"$ref": diagram_id},
        "model": {"$ref": model_ref},
        "visible": True,
        "enabled": True,
        "lineColor": "#000000",
        "fillColor": "#FFFFFF",
        "fontColor": "#000000",
        "font": "Arial;13;0",
        "parentStyle": False,
        "showShadow": True,
        "containerChangeable": True,
        "containerExtending": False,
        "left": left,
        "top": top,
        "width": 200,
        "height": 120,
        "autoResize": True,
        "stereotypeDisplay": "label",
        "showVisibility": True,
        "showNamespace": False,
        "showProperty": False,
        "showOperationSignature": True,
    }


def dep_view(diagram_id: str, n: int, model_ref: str, tail: str, head: str) -> dict:
    return {
        "_type": "UMLDependencyView",
        "_id": _id(6000 + n),
        "_parent": {"$ref": diagram_id},
        "model": {"$ref": model_ref},
        "visible": True,
        "enabled": True,
        "lineColor": "#000000",
        "fontColor": "#000000",
        "font": "Arial;13;0",
        "parentStyle": False,
        "head": {"$ref": head},
        "tail": {"$ref": tail},
        "points": "",
        "showVisibility": True,
        "showProperty": False,
        "showStereotype": True,
    }


def auto_layout(classes: list[DesignClass]) -> list[tuple[int, int, int]]:
    """(class_index, left, top) — Form | ctrl | Ent theo cột."""
    boundaries = [i for i, c in enumerate(classes) if c.stereotype == "boundary"]
    controls = [i for i, c in enumerate(classes) if c.stereotype == "control"]
    tail = [i for i, c in enumerate(classes) if c.stereotype in ("entity", "service")]

    col_form = 40
    col_ctrl = 300
    col_ent = 580
    if not boundaries:
        col_ctrl = 80
        col_ent = 400

    layout: list[tuple[int, int, int]] = []
    for i in boundaries:
        layout.append((i, col_form, 80))

    ctrl_span = max(140, 130 + max((len(classes[j].methods) + len(classes[j].attributes) for j in controls), default=0) * 8)
    for j, i in enumerate(controls):
        layout.append((i, col_ctrl, 60 + j * (ctrl_span + 24)))

    row_h = 130
    for j, i in enumerate(tail):
        extra = len(classes[i].attributes) + len(classes[i].methods)
        layout.append((i, col_ent, 20 + j * (row_h + extra * 4)))

    return layout


def build_project(design: UcDesignSpec) -> dict:
    project_id, model_id, diagram_id = _id(1), _id(2), _id(3)
    classes = [uml_class(model_id, 10 + i, dc) for i, dc in enumerate(design.classes)]

    name_to_idx = {dc.name: i for i, dc in enumerate(design.classes)}
    dep_pairs: list[tuple[int, int]] = []
    for src, tgt in design.deps:
        if src in name_to_idx and tgt in name_to_idx:
            dep_pairs.append((name_to_idx[src], name_to_idx[tgt]))

    deps = [
        dep(model_id, 100 + j, _id(10 + a), _id(10 + b))
        for j, (a, b) in enumerate(dep_pairs)
    ]

    layout = auto_layout(design.classes)
    views, vmap = [], {}
    for i, (idx, left, top) in enumerate(layout):
        ref = _id(10 + idx)
        v = class_view(diagram_id, i, ref, left, top)
        views.append(v)
        vmap[ref] = v["_id"]

    dviews = []
    for j, d in enumerate(deps):
        c, s = d["client"]["$ref"], d["supplier"]["$ref"]
        if c in vmap and s in vmap:
            dviews.append(dep_view(diagram_id, j, d["_id"], vmap[c], vmap[s]))

    title = f"Hinh 3.{design.fig} - {design.uc} {design.slug.replace('_', ' ')}"
    diagram = {
        "_type": "UMLClassDiagram",
        "_id": diagram_id,
        "_parent": {"$ref": model_id},
        "name": "Main",
        "visible": True,
        "defaultDiagram": True,
        "ownedViews": views + dviews,
    }
    model = {
        "_type": "UMLModel",
        "_id": model_id,
        "_parent": {"$ref": project_id},
        "name": f"{design.uc} {design.title_vn}",
        "ownedElements": [diagram] + classes + deps,
    }
    return {"_type": "Project", "_id": project_id, "name": title, "ownedElements": [model]}


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        print("Keys:", ", ".join(sorted(UC_DESIGN)))
        return

    keys = sorted(UC_DESIGN) if args[0] == "--all" else [a.lower() for a in args]
    for key in keys:
        if key not in UC_DESIGN:
            print(f"Skip unknown: {key}")
            continue
        design = UC_DESIGN[key]
        out = OUT_DIR / f"Hinh_3.{design.fig}_UC{design.uc}_{design.slug}.mdj"
        out.write_text(
            json.dumps(build_project(design), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"Written: {out}")


if __name__ == "__main__":
    main()
