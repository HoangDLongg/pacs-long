#!/usr/bin/env python3
"""Sinh 12 file .drawio biểu đồ lớp thiết kế ECB (Hình 3.29–3.40) — kiểu UML hình chữ nhật."""

from __future__ import annotations

import html
import sys
from pathlib import Path

from ecb_design_data import UC_DESIGN, DesignClass, UcDesignSpec

OUT = Path(__file__).parent

ACTOR_STYLE = (
    "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;"
    "html=1;outlineConnect=0;"
)
CLASS_STYLE = (
    "whiteSpace=wrap;overflow=fill;align=left;verticalAlign=top;"
    "spacingLeft=6;spacingTop=4;spacingRight=6;fontFamily=Helvetica;fontSize=11;"
    "rounded=0;strokeWidth=1;html=0;"
)
EDGE_STYLE = "endArrow=none;html=1;rounded=0;strokeWidth=1;"
CAP_STYLE = (
    "text;html=1;strokeColor=none;fillColor=none;align=center;"
    "verticalAlign=middle;fontSize=11;"
)

BOX_W = 210
COL_GAP = 250
ROW_GAP = 22
MARGIN_TOP = 50
MARGIN_LEFT = 50


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


SEP = "--------------------"


def _class_value(cls: DesignClass) -> str:
    """Text thuần (html=0) — tránh draw.io nuốt tên stereotype trong <<>>."""
    parts: list[str] = [f"&lt;&lt;{cls.stereotype}&gt;&gt;", _esc(cls.name)]
    if cls.attributes:
        parts.append(SEP)
        parts.extend(_esc(a) for a in cls.attributes)
    if cls.methods:
        parts.append(SEP)
        parts.extend(_esc(m) for m in cls.methods)
    return "&#10;".join(parts)


def _class_height(cls: DesignClass) -> float:
    rows = 2 + len(cls.attributes) + len(cls.methods)
    if cls.attributes:
        rows += 1
    if cls.methods:
        rows += 1
    return max(70.0, rows * 18.0 + 16.0)


def _layout(spec: UcDesignSpec) -> dict[str, tuple[float, float, float]]:
    """Trả về name → (x, y, height)."""
    boundaries = [c for c in spec.classes if c.stereotype == "boundary"]
    controls = [c for c in spec.classes if c.stereotype == "control"]
    tail = [c for c in spec.classes if c.stereotype in ("entity", "service")]

    positions: dict[str, tuple[float, float, float]] = {}
    x = MARGIN_LEFT + 40  # chừa actor

    if boundaries:
        h = _class_height(boundaries[0])
        positions[boundaries[0].name] = (x + 50, MARGIN_TOP + 40, h)
        x += 50 + BOX_W + COL_GAP - 50

    ctrl_heights = [_class_height(c) for c in controls]
    ctrl_block_h = sum(ctrl_heights) + max(0, len(controls) - 1) * ROW_GAP
    ctrl_y = MARGIN_TOP + max(0, (sum(_class_height(c) for c in tail) - ctrl_block_h) / 2)

    for ctrl, ch in zip(controls, ctrl_heights):
        positions[ctrl.name] = (x, ctrl_y, ch)
        ctrl_y += ch + ROW_GAP
    x += BOX_W + COL_GAP

    tail_heights = [_class_height(c) for c in tail]
    total_tail = sum(tail_heights) + max(0, len(tail) - 1) * ROW_GAP
    ty = MARGIN_TOP + max(20, (ctrl_block_h - total_tail) / 2 + 20)
    for ent, eh in zip(tail, tail_heights):
        positions[ent.name] = (x, ty, eh)
        ty += eh + ROW_GAP

    return positions


def _page_size(positions: dict[str, tuple[float, float, float]]) -> tuple[float, float]:
    max_x = max(x + BOX_W for x, _, _ in positions.values()) + 40
    max_y = max(y + h for _, y, h in positions.values()) + 70
    return max(900, max_x), max(420, max_y)


def _vertex(cid: str, value: str, x: float, y: float, w: float, h: float) -> str:
    return (
        f'        <mxCell id="{cid}" value="{value}" style="{CLASS_STYLE}" '
        f'parent="1" vertex="1">\n'
        f'          <mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry" />\n'
        f"        </mxCell>"
    )


def _edge(eid: str, src: str, tgt: str) -> str:
    return (
        f'        <mxCell id="{eid}" style="{EDGE_STYLE}" edge="1" parent="1" '
        f'source="{src}" target="{tgt}">\n'
        f'          <mxGeometry relative="1" as="geometry" />\n'
        f"        </mxCell>"
    )


def build_drawio(spec: UcDesignSpec) -> str:
    positions = _layout(spec)
    page_w, page_h = _page_size(positions)

    cells: list[str] = [
        '        <mxCell id="0" />',
        '        <mxCell id="1" parent="0" />',
    ]
    edges: list[str] = []

    has_form = any(c.stereotype == "boundary" for c in spec.classes)
    if has_form:
        ay = MARGIN_TOP + 60
    else:
        first_ctrl = next(c for c in spec.classes if c.stereotype == "control")
        ay = positions[first_ctrl.name][1] + positions[first_ctrl.name][2] / 2 - 10
    cells.append(
        f'        <mxCell id="actor" value="{_esc(spec.actor)}" style="{ACTOR_STYLE}" '
        f'parent="1" vertex="1">\n'
        f'          <mxGeometry x="{MARGIN_LEFT}" y="{ay:.0f}" width="30" height="60" as="geometry" />\n'
        f"        </mxCell>"
    )

    name_to_id: dict[str, str] = {"actor": "actor"}
    for i, cls in enumerate(spec.classes):
        cid = f"c{i}"
        name_to_id[cls.name] = cid
        x, y, h = positions[cls.name]
        cells.append(_vertex(cid, _class_value(cls), x, y, BOX_W, h))

    for i, (src, tgt) in enumerate(spec.deps):
        sid = name_to_id.get(src)
        tid = name_to_id.get(tgt)
        if sid and tid:
            edges.append(_edge(f"e{i}", sid, tid))

    if has_form:
        form_name = next(c.name for c in spec.classes if c.stereotype == "boundary")
        edges.insert(0, _edge("e_actor", "actor", name_to_id[form_name]))
    else:
        first_ctrl = next(c for c in spec.classes if c.stereotype == "control")
        edges.insert(0, _edge("e_actor", "actor", name_to_id[first_ctrl.name]))

    cap = f"Hình 3.{spec.fig} — Biểu đồ lớp thiết kế: {spec.title_vn} (UC{spec.uc})"
    cells.append(
        f'        <mxCell id="caption" value="{_esc(cap)}" style="{CAP_STYLE}" '
        f'parent="1" vertex="1">\n'
        f'          <mxGeometry x="40" y="{page_h - 40:.0f}" width="{page_w - 80:.0f}" height="28" as="geometry" />\n'
        f"        </mxCell>"
    )

    diag_name = f"Hình 3.{spec.fig} - UC{spec.uc} {spec.title_vn}"
    body = "\n".join(cells + edges)
    return f"""<mxfile host="app.diagrams.net" agent="PACS-DATN-ECB" version="24.7.0">
  <diagram name="{_esc(diag_name)}" id="uc{spec.uc}-ecb">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{page_w:.0f}" pageHeight="{page_h:.0f}" math="0" shadow="0">
      <root>
{body}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""


def render(key: str) -> Path:
    spec = UC_DESIGN[key]
    out = OUT / f"Hinh_3.{spec.fig}_UC{spec.uc}_{spec.slug}_ecb.drawio"
    out.write_text(build_drawio(spec), encoding="utf-8")
    return out


def main() -> None:
    args = sys.argv[1:]
    keys = sorted(UC_DESIGN) if not args or args[0] == "--all" else [a.lower() for a in args]
    for k in keys:
        if k not in UC_DESIGN:
            print(f"Skip: {k}")
            continue
        print(f"Written: {render(k)}")


if __name__ == "__main__":
    main()
