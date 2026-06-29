#!/usr/bin/env python3
"""Sinh Hình 4.1 — Sơ đồ hoạt động Hybrid Search (StarUML .mdj).

StarUML dùng UMLActionView + UMLControlNodeView (KHÔNG dùng UMLOpaqueActionView / UMLForkNodeView).
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).parent / "Hinh_4.1_Hybrid_Search_activity.mdj"


def _id(n: int) -> str:
    return f"PACS410{n:04d}="


def flow(model: str, n: int, src: str, tgt: str, guard: str = "") -> dict:
    d: dict = {
        "_type": "UMLControlFlow",
        "_id": _id(n),
        "_parent": {"$ref": model},
        "source": {"$ref": src},
        "target": {"$ref": tgt},
    }
    if guard:
        d["guard"] = guard
    return d


def action(model: str, n: int, name: str) -> dict:
    return {
        "_type": "UMLOpaqueAction",
        "_id": _id(n),
        "_parent": {"$ref": model},
        "name": name,
    }


def ctrl(model: str, n: int, typ: str) -> dict:
    return {"_type": typ, "_id": _id(n), "_parent": {"$ref": model}}


def action_view(diagram: str, n: int, model: str, left: int, top: int, w: int, h: int) -> dict:
    return {
        "_type": "UMLActionView",
        "_id": _id(5000 + n),
        "_parent": {"$ref": diagram},
        "model": {"$ref": model},
        "visible": True,
        "enabled": True,
        "lineColor": "#000000",
        "fillColor": "#FFFFFF",
        "fontColor": "#000000",
        "font": "Arial;13;0",
        "parentStyle": False,
        "showShadow": True,
        "containerChangeable": True,
        "left": left,
        "top": top,
        "width": w,
        "height": h,
        "autoResize": True,
    }


def ctrl_view(diagram: str, n: int, model: str, left: int, top: int, w: int, h: int) -> dict:
    return {
        "_type": "UMLControlNodeView",
        "_id": _id(5000 + n),
        "_parent": {"$ref": diagram},
        "model": {"$ref": model},
        "visible": True,
        "enabled": True,
        "lineColor": "#000000",
        "fillColor": "#FFFFFF",
        "fontColor": "#000000",
        "font": "Arial;13;0",
        "parentStyle": False,
        "showShadow": True,
        "left": left,
        "top": top,
        "width": w,
        "height": h,
    }


def flow_view(diagram: str, n: int, model: str, tail: str, head: str) -> dict:
    return {
        "_type": "UMLControlFlowView",
        "_id": _id(6000 + n),
        "_parent": {"$ref": diagram},
        "model": {"$ref": model},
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
    }


def build() -> dict:
    pid, mid, did = _id(1), _id(2), _id(3)

    init, fin = _id(10), _id(11)
    a1, a2 = _id(12), _id(13)
    fork, join = _id(14), _id(15)
    dense, sparse = _id(16), _id(17)
    rrf, wgt, filt, sort = _id(18), _id(19), _id(20), _id(21)
    dec, rerank, ret = _id(22), _id(23), _id(24)

    CX = 320
    AW, AH = 260, 52

    flows_model = [
        flow(mid, 100, init, a1),
        flow(mid, 101, a1, a2),
        flow(mid, 102, a2, fork),
        flow(mid, 103, fork, dense),
        flow(mid, 104, fork, sparse),
        flow(mid, 105, dense, join),
        flow(mid, 106, sparse, join),
        flow(mid, 107, join, rrf),
        flow(mid, 108, rrf, wgt),
        flow(mid, 109, wgt, filt),
        flow(mid, 110, filt, sort),
        flow(mid, 111, sort, dec),
        flow(mid, 112, dec, rerank, "có"),
        flow(mid, 113, dec, ret, "không"),
        flow(mid, 114, rerank, ret),
        flow(mid, 115, ret, fin),
    ]

    # Model phẳng (diagram + nodes + flows) — giống class diagram Book.mdj
    model_elements = [
        ctrl(mid, 10, "UMLInitialNode"),
        ctrl(mid, 11, "UMLActivityFinalNode"),
        action(mid, 12, "Nhận truy vấn q, top_k"),
        action(mid, 13, "Chuẩn hoá trọng số\n(query ≤ 3 từ → 0.5 / 0.5)"),
        ctrl(mid, 14, "UMLForkNode"),
        ctrl(mid, 15, "UMLJoinNode"),
        action(mid, 16, "dense_search\ne5-large · pgvector cosine"),
        action(mid, 17, "sparse_search\nBM25Okapi · tokenize tiếng Việt"),
        action(mid, 18, "RRF fusion (k = 60)\nscore = sum(w / (k + rank + 1))"),
        action(mid, 19, "Weighted score\n= dense×0.6 + sparse×0.4"),
        action(mid, 20, "Lọc bỏ kết quả kém\n(dense < 0.40 VÀ sparse < 0.15)"),
        action(mid, 21, "Sắp xếp theo score giảm dần, lấy top_k"),
        ctrl(mid, 22, "UMLDecisionNode"),
        action(mid, 23, "Cross-encoder rerank\nms-marco-MiniLM-L-6-v2"),
        action(mid, 24, "Trả danh sách kết quả\n(method = hybrid)"),
        *flows_model,
    ]

    def av(n, m, top, h=AH, left=None, w=AW):
        x = left if left is not None else CX - w // 2
        return action_view(did, n, m, x, top, w, h)

    views = [
        ctrl_view(did, 0, init, CX - 12, 24, 24, 24),
        av(1, a1, 64, 40),
        av(2, a2, 120, 56),
        ctrl_view(did, 3, fork, CX - AW // 2, 196, AW, 12),
        av(4, dense, 230, 64, left=60, w=200),
        av(5, sparse, 230, 64, left=420, w=200),
        ctrl_view(did, 6, join, CX - AW // 2, 320, AW, 12),
        av(7, rrf, 350, 56),
        av(8, wgt, 420, 56),
        av(9, filt, 490, 56),
        av(10, sort, 560, 48),
        ctrl_view(did, 11, dec, CX - 60, 630, 120, 70),
        av(12, rerank, 640, 56, left=500, w=220),
        av(13, ret, 730, 56),
        ctrl_view(did, 14, fin, CX - 18, 820, 36, 36),
    ]

    vmap = {
        init: views[0]["_id"], a1: views[1]["_id"], a2: views[2]["_id"],
        fork: views[3]["_id"], dense: views[4]["_id"], sparse: views[5]["_id"],
        join: views[6]["_id"], rrf: views[7]["_id"], wgt: views[8]["_id"],
        filt: views[9]["_id"], sort: views[10]["_id"], dec: views[11]["_id"],
        rerank: views[12]["_id"], ret: views[13]["_id"], fin: views[14]["_id"],
    }

    fviews = [
        flow_view(did, i, f["_id"], vmap[f["source"]["$ref"]], vmap[f["target"]["$ref"]])
        for i, f in enumerate(flows_model)
    ]

    diagram = {
        "_type": "UMLActivityDiagram",
        "_id": did,
        "_parent": {"$ref": mid},
        "name": "Main",
        "defaultDiagram": True,
        "visible": True,
        "ownedViews": views + fviews,
    }

    model = {
        "_type": "UMLModel",
        "_id": mid,
        "_parent": {"$ref": pid},
        "name": "Hinh 4.1 Hybrid Search",
        "ownedElements": [diagram, *model_elements],
    }

    return {
        "_type": "Project",
        "_id": pid,
        "name": "Hinh 4.1 - Thuat toan tim kiem lai (Hybrid Search)",
        "ownedElements": [model],
    }


def main():
    OUT.write_text(json.dumps(build(), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT.name}")


if __name__ == "__main__":
    main()
