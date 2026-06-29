#!/usr/bin/env python3
"""Sinh PNG phân rã Use Case (Hình 3.2–3.4) — theo UC00–UC13, Bảng 3.1 & Hình 3.1 báo cáo."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle

OUT = Path(__file__).parent

plt.rcParams.update({
    "font.family": "Segoe UI",
    "font.size": 9,
    "axes.unicode_minus": False,
})


@dataclass
class DiagramSpec:
    title: str
    filename: str
    actor: str
    system_name: str = "Hệ thống PACS RAG"
    actor_links: list[str] = field(default_factory=list)
    includes: list[tuple[str, str]] = field(default_factory=list)
    extends: list[tuple[str, str]] = field(default_factory=list)
    generalizations: list[tuple[str, str]] = field(default_factory=list)
    positions: dict[str, tuple[float, float]] = field(default_factory=dict)
    figsize: tuple[float, float] = (11.0, 8.5)
    canvas: tuple[int, int] = (920, 620)


def _border(cx: float, cy: float, w: float, h: float, tx: float, ty: float) -> tuple[float, float]:
    dx, dy = tx - cx, ty - cy
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return cx, cy
    t = math.atan2(dy / (h / 2), dx / (w / 2))
    return cx + (w / 2) * math.cos(t), cy + (h / 2) * math.sin(t)


def _uc_size(name: str) -> tuple[float, float]:
    lines = name.count("\n") + 1
    w = 132 if lines <= 2 else 150
    h = 36 + lines * 14
    return w, h


def _draw_actor(ax, x: float, y: float, name: str) -> None:
    head = mpatches.Circle((x, y + 18), 7, fill=False, linewidth=1.4, edgecolor="black")
    ax.add_patch(head)
    ax.plot([x, x], [y + 11, y - 8], "k-", linewidth=1.4)
    ax.plot([x - 10, x + 10], [y + 4, y + 4], "k-", linewidth=1.4)
    ax.plot([x, x - 8], [y - 8, y - 22], "k-", linewidth=1.4)
    ax.plot([x, x + 8], [y - 8, y - 22], "k-", linewidth=1.4)
    ax.text(x, y - 32, name, ha="center", va="top", fontsize=10, fontweight="bold")


def _draw_usecase(ax, cx: float, cy: float, name: str) -> tuple[float, float, float, float]:
    w, h = _uc_size(name)
    ell = Ellipse((cx, cy), w, h, facecolor="white", edgecolor="black", linewidth=1.2, zorder=2)
    ax.add_patch(ell)
    ax.text(cx, cy, name, ha="center", va="center", fontsize=8, zorder=3, linespacing=1.15)
    return cx, cy, w, h


def _arrow(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    dashed: bool = False,
    label: str | None = None,
    gen: bool = False,
) -> None:
    style = "->"
    if gen:
        style = "-|>"
    ls = (0, (5, 3)) if dashed else "-"
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=style,
        mutation_scale=12,
        linewidth=1.1,
        linestyle=ls,
        color="black",
        shrinkA=0,
        shrinkB=0,
        zorder=1,
    )
    if gen:
        arr.set_linestyle("-")
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        nx, ny = -dy, dx
        norm = math.hypot(nx, ny) or 1.0
        mx += 8 * nx / norm
        my += 8 * ny / norm
        ax.text(mx, my, label, ha="center", va="center", fontsize=7.5, style="italic", color="#333")


def _connect_uc(
    ax,
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    *,
    dashed: bool = False,
    label: str | None = None,
    gen: bool = False,
) -> None:
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    x1, y1 = _border(ax1, ay1, aw, ah, bx1, by1)
    x2, y2 = _border(bx1, by1, bw, bh, ax1, ay1)
    _arrow(ax, x1, y1, x2, y2, dashed=dashed, label=label, gen=gen)


def render(spec: DiagramSpec) -> Path:
    fig, ax = plt.subplots(figsize=spec.figsize, dpi=150)
    w, h = spec.canvas
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    ax.set_facecolor("white")

    box_h = h - 80
    box = Rectangle((130, 40), w - 170, box_h, fill=False, linewidth=1.6, edgecolor="black")
    ax.add_patch(box)
    ax.text(w / 2 + 15, h - 35, spec.system_name, ha="center", va="center", fontsize=11, fontweight="bold")

    actor_y = box_h / 2 + 40
    _draw_actor(ax, 55, actor_y, spec.actor)

    uc_geom: dict[str, tuple[float, float, float, float]] = {}
    for name, (x, y) in spec.positions.items():
        uc_geom[name] = _draw_usecase(ax, x, y, name)

    for name in spec.actor_links:
        if name not in uc_geom:
            continue
        g = uc_geom[name]
        x1, y1 = _border(55, actor_y, 1, 1, g[0], g[1])
        x2, y2 = _border(g[0], g[1], g[2], g[3], 55, actor_y)
        ax.plot([x1, x2], [y1, y2], "k-", linewidth=1.1, zorder=1)

    for a, b in spec.includes:
        if a in uc_geom and b in uc_geom:
            _connect_uc(ax, uc_geom[a], uc_geom[b], dashed=True, label="<<include>>")

    for ext, base in spec.extends:
        if ext in uc_geom and base in uc_geom:
            _connect_uc(ax, uc_geom[ext], uc_geom[base], dashed=True, label="<<extend>>")

    for child, parent in spec.generalizations:
        if child in uc_geom and parent in uc_geom:
            _connect_uc(ax, uc_geom[child], uc_geom[parent], gen=True)

    ax.text(w / 2, 10, spec.title, ha="center", va="bottom", fontsize=10, color="#444")

    out = OUT / spec.filename
    fig.savefig(out, bbox_inches="tight", facecolor="white", pad_inches=0.25)
    plt.close(fig)
    return out


ADMIN = DiagramSpec(
    title="Hình 3.2 — Phân rã Use Case Admin (Bảng 3.1)",
    filename="Hinh_3.2_Phan_ra_Admin_final.png",
    actor="Admin",
    actor_links=[
        "UC01\nUpload DICOM",
        "UC02\nXóa Study",
        "UC03\nImport PDF",
        "UC04\nDashboard thống kê",
        "UC05\nQuản trị hệ thống",
        "UC00\nĐăng nhập",
    ],
    includes=[
        ("UC01\nUpload DICOM", "UC12\nPhân tích AI"),
    ],
    extends=[("UC00b\nĐổi mật khẩu", "UC00\nĐăng nhập")],
    positions={
        "UC01\nUpload DICOM": (280, 470),
        "UC12\nPhân tích AI": (620, 470),
        "UC02\nXóa Study": (280, 390),
        "UC03\nImport PDF": (280, 310),
        "UC04\nDashboard thống kê": (280, 230),
        "UC05\nQuản trị hệ thống": (280, 150),
        "UC00\nĐăng nhập": (280, 70),
        "UC00b\nĐổi mật khẩu": (620, 70),
    },
)

DOCTOR = DiagramSpec(
    title="Hình 3.3 — Phân rã Use Case Bác sĩ (Bảng 3.1)",
    filename="Hinh_3.3_Phan_ra_Bac_si_final.png",
    actor="Bác sĩ",
    figsize=(12.0, 10.5),
    canvas=(960, 700),
    actor_links=[
        "UC06\nXem Worklist",
        "UC07\nXem Viewer",
        "UC08\nXem báo cáo",
        "UC09\nTạo/Sửa báo cáo",
        "UC10\nXuất PDF",
        "UC11\nChat RAG",
        "UC12\nPhân tích AI",
        "UC13\nTìm kiếm",
        "UC00\nĐăng nhập",
    ],
    extends=[
        ("UC09\nTạo/Sửa báo cáo", "UC08\nXem báo cáo"),
        ("UC00b\nĐổi mật khẩu", "UC00\nĐăng nhập"),
    ],
    generalizations=[
        ("Tìm theo từ khóa", "UC13\nTìm kiếm"),
        ("Tìm dense", "UC13\nTìm kiếm"),
        ("Tìm hybrid", "UC13\nTìm kiếm"),
    ],
    positions={
        "UC06\nXem Worklist": (260, 620),
        "UC07\nXem Viewer": (260, 555),
        "UC08\nXem báo cáo": (260, 490),
        "UC09\nTạo/Sửa báo cáo": (260, 425),
        "UC10\nXuất PDF": (260, 360),
        "UC11\nChat RAG": (260, 295),
        "UC12\nPhân tích AI": (260, 230),
        "UC13\nTìm kiếm": (260, 165),
        "Tìm theo từ khóa": (620, 195),
        "Tìm dense": (620, 155),
        "Tìm hybrid": (620, 115),
        "UC00\nĐăng nhập": (260, 75),
        "UC00b\nĐổi mật khẩu": (620, 75),
    },
)

PATIENT = DiagramSpec(
    title="Hình 3.4 — Phân rã Use Case Bệnh nhân (Bảng 3.1)",
    filename="Hinh_3.4_Phan_ra_Benh_nhan_final.png",
    actor="Bệnh nhân",
    figsize=(10.0, 7.0),
    canvas=(860, 520),
    actor_links=[
        "UC07\nXem Viewer",
        "UC08\nXem báo cáo",
        "UC00\nĐăng nhập",
    ],
    extends=[("UC00b\nĐổi mật khẩu", "UC00\nĐăng nhập")],
    positions={
        "UC07\nXem Viewer": (290, 360),
        "UC08\nXem báo cáo": (290, 250),
        "UC00\nĐăng nhập": (290, 140),
        "UC00b\nĐổi mật khẩu": (580, 140),
    },
)


def main() -> None:
    for spec in (ADMIN, DOCTOR, PATIENT):
        path = render(spec)
        print(f"Written: {path}")


if __name__ == "__main__":
    main()
