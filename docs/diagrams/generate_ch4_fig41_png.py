#!/usr/bin/env python3
"""Sinh Hình 4.1 — Sơ đồ hoạt động Hybrid Search (PNG trắng–đen)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon

OUT = Path(__file__).parent
CX = 300
W_MAIN = 280
W_SIDE = 200
H_ACT = 40
H_ACT2 = 52
H_DIA = 64
GAP = 22

C_BLACK = "#000000"
C_DARK = "#333333"
C_MID = "#666666"
C_WHITE = "#ffffff"


def act(ax, cy, text, w=W_MAIN, h=H_ACT, fs=9):
    x = CX - w / 2
    ax.add_patch(FancyBboxPatch(
        (x, cy - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=5",
        linewidth=1.2, edgecolor=C_BLACK, facecolor=C_WHITE, zorder=3,
    ))
    ax.text(CX, cy, text, ha="center", va="center", fontsize=fs, color=C_DARK, zorder=4)
    return cy - h / 2, cy + h / 2


def dia(ax, cy, text, w=200, h=H_DIA, fs=8.5):
    pts = [(CX, cy + h / 2), (CX + w / 2, cy), (CX, cy - h / 2), (CX - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, linewidth=1.2, edgecolor=C_BLACK, facecolor=C_WHITE, zorder=3))
    ax.text(CX, cy, text, ha="center", va="center", fontsize=fs, color=C_DARK, zorder=4)
    return cy - h / 2, cy + h / 2


def bar(ax, cy, w=W_MAIN, h=8):
    ax.add_patch(FancyBboxPatch(
        (CX - w / 2, cy - h / 2), w, h, boxstyle="square,pad=0",
        linewidth=0, facecolor=C_BLACK, zorder=3,
    ))
    return cy - h / 2, cy + h / 2


def arr(ax, y_from, y_to, x_from=CX, x_to=CX, label="", dy=0):
    ax.add_patch(FancyArrowPatch(
        (x_from, y_from), (x_to, y_to), arrowstyle="-|>", mutation_scale=11,
        linewidth=1.0, color=C_BLACK, zorder=2,
    ))
    if label:
        ax.text((x_from + x_to) / 2 + 10, (y_from + y_to) / 2 + dy, label,
                fontsize=8, color=C_DARK, va="center")


def main():
    fig, ax = plt.subplots(figsize=(8.5, 13))
    ax.set_xlim(0, 600)
    ax.set_ylim(40, 920)
    ax.axis("off")
    ax.set_title(
        'Hình 4.1 — Sơ đồ hoạt động "Thuật toán tìm kiếm lai (Hybrid Search)"',
        fontsize=12, fontweight="bold", pad=12, color=C_BLACK,
    )

    y = 880

    # Start
    ax.add_patch(Circle((CX, y), 10, color=C_BLACK, zorder=3))
    y -= 30

    # 1
    btm, top = act(ax, y, "Nhận truy vấn q, top_k")
    arr(ax, y + 30, top)
    y = btm - GAP

    # 2
    btm2, top2 = act(ax, y, "Chuẩn hoá trọng số\n(query ≤ 3 từ → 0.5 / 0.5)", h=H_ACT2)
    arr(ax, btm + GAP, top2)
    y = btm2 - GAP

    # Fork
    _, fork_top = bar(ax, y)
    arr(ax, btm2, fork_top)
    fork_y = y
    y -= 30

    # Parallel
    ly, ry = 120, 480
    par_cy = y - 50
    lh = 78
    for px, txt in [(ly, "dense_search\ne5-large encode\npgvector cosine"),
                    (ry, "sparse_search\nBM25Okapi\ntokenize tiếng Việt")]:
        ax.add_patch(FancyBboxPatch(
            (px - W_SIDE / 2, par_cy - lh / 2), W_SIDE, lh,
            boxstyle="round,pad=0.02,rounding_size=5",
            linewidth=1.2, edgecolor=C_BLACK, facecolor=C_WHITE, zorder=3,
        ))
        ax.text(px, par_cy, txt, ha="center", va="center", fontsize=8.5, color=C_DARK, zorder=4)

    arr(ax, fork_y - 4, par_cy + lh / 2, x_from=CX, x_to=ly)
    arr(ax, fork_y - 4, par_cy + lh / 2, x_from=CX, x_to=ry)

    y = par_cy - lh / 2 - GAP
    _, join_top = bar(ax, y)
    arr(ax, par_cy - lh / 2, join_top, x_from=ly, x_to=CX)
    arr(ax, par_cy - lh / 2, join_top, x_from=ry, x_to=CX)
    y -= GAP

    steps = [
        "RRF fusion (k = 60)\nscore = sum(w / (k + rank + 1))",
        "Weighted score =\ndense × 0.6 + sparse × 0.4",
        "Lọc bỏ kết quả kém\n(dense < 0.40 VÀ sparse < 0.15)",
        "Sắp xếp theo score giảm dần, lấy top_k",
    ]
    prev_btm = y + 4
    for i, txt in enumerate(steps):
        h = H_ACT2 if "\n" in txt else H_ACT
        cy = prev_btm - GAP - h / 2
        btm, top = act(ax, cy, txt, h=h)
        arr(ax, prev_btm, top)
        prev_btm = btm

    y = prev_btm - GAP
    btm_d, top_d = dia(ax, y - H_DIA / 2, "use_reranker\n= true ?")
    arr(ax, prev_btm, top_d)
    d_cy = y - H_DIA / 2

    # Rerank side
    rr_x, rr_cy = 490, d_cy
    ax.add_patch(FancyBboxPatch(
        (rr_x - 90, rr_cy - 26), 180, 52, boxstyle="round,pad=0.02,rounding_size=5",
        linewidth=1.2, edgecolor=C_BLACK, facecolor=C_WHITE, zorder=3,
    ))
    ax.text(rr_x, rr_cy, "Cross-encoder rerank\nms-marco-MiniLM-L-6-v2",
            ha="center", va="center", fontsize=8, color=C_DARK, zorder=4)
    arr(ax, d_cy, rr_cy + 26, x_from=CX + 100, x_to=rr_x - 90, label="có")

    y = btm_d - GAP - H_ACT2 / 2
    btm_f, top_f = act(ax, y, "Trả danh sách kết quả\n(method = hybrid)", h=H_ACT2)
    arr(ax, btm_d, top_f, label="không", dy=4)
    arr(ax, rr_cy - 26, top_f, x_from=rr_x, x_to=CX + W_MAIN / 2)

    # End
    end_y = btm_f - 35
    ax.add_patch(Circle((CX, end_y), 14, fill=False, linewidth=2, edgecolor=C_BLACK, zorder=3))
    ax.add_patch(Circle((CX, end_y), 8, color=C_BLACK, zorder=4))
    arr(ax, btm_f, end_y + 14)

    ax.text(CX, 55, "Nguồn: hybrid_search() — backend-v2/core/rag_engine.py",
            ha="center", fontsize=8, color=C_MID, style="italic")

    out = OUT / "Hinh_4.1_Hybrid_Search_final.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"wrote {out.name}")


if __name__ == "__main__":
    main()
