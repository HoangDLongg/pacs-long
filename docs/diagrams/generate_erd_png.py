#!/usr/bin/env python3
"""Sinh Hình 3.43 — ERD chuyên nghiệp (PNG) từ schema thật."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

sys.path.insert(0, str(Path(__file__).parent))
from erd_schema_data import GROUPS, RELATIONS, ROW_H, TABLE_W, HEADER_H, PAD, TABLES, Table

OUT = Path(__file__).parent

# Trắng–đen (in báo cáo / Word)
C_BLACK = "#000000"
C_DARK = "#333333"
C_MID = "#666666"
C_LIGHT = "#cccccc"
C_ZONE = "#f5f5f5"
C_WHITE = "#ffffff"


def table_height(tbl: Table) -> float:
    return HEADER_H + len(tbl.columns) * ROW_H + PAD


def table_center(tbl: Table) -> tuple[float, float]:
    h = table_height(tbl)
    return tbl.x + TABLE_W / 2, tbl.y + h / 2


def edge_point(tbl: Table, toward: tuple[float, float]) -> tuple[float, float]:
    cx, cy = table_center(tbl)
    tx, ty = toward
    h = table_height(tbl)
    dx, dy = tx - cx, ty - cy
    if abs(dx) > abs(dy):
        ex = tbl.x + TABLE_W if dx > 0 else tbl.x
        ey = cy
    else:
        ex = cx
        ey = tbl.y + h if dy > 0 else tbl.y
    return ex, ey


def draw_table(ax, tbl: Table):
    h = table_height(tbl)
    body = FancyBboxPatch(
        (tbl.x, tbl.y), TABLE_W, h,
        boxstyle="round,pad=0.02,rounding_size=4",
        linewidth=1.2, edgecolor=C_BLACK, facecolor=C_WHITE, zorder=3,
    )
    ax.add_patch(body)
    header = FancyBboxPatch(
        (tbl.x, tbl.y + h - HEADER_H), TABLE_W, HEADER_H,
        boxstyle="round,pad=0.02,rounding_size=4",
        linewidth=0, facecolor=C_BLACK, zorder=4,
    )
    ax.add_patch(header)
    ax.text(tbl.x + TABLE_W / 2, tbl.y + h - HEADER_H / 2, tbl.name,
            ha="center", va="center", fontsize=10, fontweight="bold", color=C_WHITE, zorder=5)
    y = tbl.y + h - HEADER_H - ROW_H / 2 - 2
    for col in tbl.columns:
        mark = ""
        if "PK" in col.note:
            mark += "[PK] "
        if "FK" in col.note:
            mark += "[FK] "
        if "UK" in col.note:
            mark += "[UK] "
        note = f"  ({col.note.replace('FK*', 'FK logic')})" if col.note else ""
        txt = f"{mark}{col.name}: {col.dtype}{note}"
        ax.text(tbl.x + 8, y, txt, ha="left", va="center", fontsize=7.5,
                family="monospace", color=C_DARK, zorder=5)
        y -= ROW_H


def draw_relation(ax, rel):
    src, dst = TABLES[rel.src], TABLES[rel.dst]
    sc = table_center(src)
    dc = table_center(dst)
    p1 = edge_point(src, dc)
    p2 = edge_point(dst, sc)
    style = "dashed" if rel.dashed else "solid"
    color = C_MID if rel.dashed else C_BLACK
    arrow = FancyArrowPatch(
        p1, p2, arrowstyle="-", linestyle=style, linewidth=1.0,
        color=color, mutation_scale=10, zorder=2,
    )
    ax.add_patch(arrow)
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ax.text(mx, my + 6, f"{rel.label_src}:{rel.label_dst}", fontsize=7,
            ha="center", va="bottom", color=color,
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85), zorder=6)


def draw_group_labels(ax):
    zones = [
        ("pacs", 80, 820, 820, 280),
        ("rag", 60, 200, 860, 60),
        ("document", 960, 820, 260, 420),
        ("chatbot", 960, 380, 260, 200),
    ]
    for key, x, y, w, h in zones:
        g = GROUPS[key]
        rect = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=8",
            linewidth=0.8, edgecolor=C_LIGHT, facecolor=C_ZONE,
            linestyle="dashed", zorder=0,
        )
        ax.add_patch(rect)
        ax.text(x + 8, y + h - 12, g["label"], fontsize=9, fontweight="bold",
                color=C_DARK, va="top", zorder=1)


def main():
    fig, ax = plt.subplots(figsize=(16, 10))
    ax.set_xlim(0, 1280)
    ax.set_ylim(0, 900)
    ax.axis("off")
    ax.set_title("Hình 3.43 — Biểu đồ thực thể quan hệ (ERD) — PostgreSQL 16 + pgvector (14 bảng)",
                 fontsize=13, fontweight="bold", pad=16, color=C_BLACK)

    draw_group_labels(ax)
    for rel in RELATIONS:
        draw_relation(ax, rel)
    for tbl in TABLES.values():
        draw_table(ax, tbl)

    legend = [
        mpatches.Patch(facecolor=C_WHITE, edgecolor=C_BLACK, label="— FK (ràng buộc trong DB)"),
        mpatches.Patch(facecolor=C_WHITE, edgecolor=C_MID, linestyle="--",
                       label="- - FK logic (study_id, không REFERENCES)"),
    ]
    ax.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, 0.01),
              ncol=2, fontsize=8, framealpha=1, edgecolor=C_LIGHT)
    ax.text(640, 8, "[PK] khoá chính    [FK] khoá ngoại    [UK] unique",
            fontsize=8, ha="center", va="bottom", color=C_DARK)

    out_png = OUT / "Hinh_3.43_ERD_final.png"
    fig.savefig(out_png, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"wrote {out_png.name}")


if __name__ == "__main__":
    main()
