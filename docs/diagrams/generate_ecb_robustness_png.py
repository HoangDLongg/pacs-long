#!/usr/bin/env python3
"""
Sinh PNG biểu đồ lớp thiết kế ECB kiểu đồ án (hình tròn BCE):
  Actor → Form_* → ctrl_* → Ent_*
Hình 3.29–3.40 (12 UC, bỏ UC04).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Arc, Circle

OUT = Path(__file__).parent

plt.rcParams.update({
    "font.family": "Segoe UI",
    "font.size": 9,
    "axes.unicode_minus": False,
})


@dataclass
class EcbSpec:
    fig: int
    uc: str
    slug: str
    title_vn: str
    actor: str
    form: str | None
    ctrl: str
    entities: list[str]
    actor_y: float | None = None


def _ent(name: str) -> str:
    if name.startswith("Ent_"):
        return name
    return f"Ent_{name}"


def _ctrl(name: str) -> str:
    if name.startswith("ctrl_"):
        return name
    base = name.replace("Ctrl_", "").replace("Form_", "")
    return f"ctrl_{base}"


def _draw_actor(ax, x: float, y: float, name: str) -> tuple[float, float]:
    head = Circle((x, y + 16), 6.5, fill=False, linewidth=1.3, edgecolor="black")
    ax.add_patch(head)
    ax.plot([x, x], [y + 9, y - 6], "k-", linewidth=1.3)
    ax.plot([x - 9, x + 9], [y + 2, y + 2], "k-", linewidth=1.3)
    ax.plot([x, x - 7], [y - 6, y - 18], "k-", linewidth=1.3)
    ax.plot([x, x + 7], [y - 6, y - 18], "k-", linewidth=1.3)
    ax.text(x, y - 28, name, ha="center", va="top", fontsize=9, fontweight="bold")
    return x + 8, y + 2


def _label(ax, cx: float, cy: float, r: float, text: str) -> None:
    ax.text(cx, cy - r - 14, text, ha="center", va="top", fontsize=8.5)


def _draw_boundary(ax, cx: float, cy: float, r: float, label: str) -> tuple[float, float]:
    ax.add_patch(Circle((cx, cy), r, fill=False, linewidth=1.4, edgecolor="black"))
    ax.plot([cx - r * 0.62, cx - r * 0.62], [cy - r * 0.72, cy + r * 0.72], "k-", linewidth=1.4)
    _label(ax, cx, cy, r, label)
    return cx + r, cy


def _draw_control(ax, cx: float, cy: float, r: float, label: str) -> tuple[float, float]:
    ax.add_patch(Circle((cx, cy), r, fill=False, linewidth=1.4, edgecolor="black"))
    ax.add_patch(Arc((cx, cy + r * 0.15), r * 1.05, r * 0.75, angle=0, theta1=210, theta2=330, linewidth=1.4, edgecolor="black"))
    ax.annotate("", xy=(cx + r * 0.35, cy + r * 0.95), xytext=(cx + r * 0.15, cy + r * 0.78),
                arrowprops=dict(arrowstyle="-|>", lw=1.0, color="black"))
    _label(ax, cx, cy, r, label)
    return cx + r, cy


def _draw_entity(ax, cx: float, cy: float, r: float, label: str) -> tuple[float, float]:
    ax.add_patch(Circle((cx, cy), r, fill=False, linewidth=1.4, edgecolor="black"))
    ax.plot([cx - r * 0.55, cx + r * 0.55], [cy - r * 0.58, cy - r * 0.58], "k-", linewidth=1.4)
    _label(ax, cx, cy, r, label)
    return cx - r, cy


def _line(ax, x1: float, y1: float, x2: float, y2: float) -> None:
    ax.plot([x1, x2], [y1, y2], "k-", linewidth=1.2, zorder=0)


def render(spec: EcbSpec) -> Path:
    n_ent = len(spec.entities)
    height = max(220, 70 + n_ent * 72)
    width = 820

    fig, ax = plt.subplots(figsize=(width / 100, height / 100), dpi=150)
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    ax.set_facecolor("white")

    r = 26
    actor_y = spec.actor_y if spec.actor_y is not None else height / 2
    ax1, ay1 = _draw_actor(ax, 55, actor_y, spec.actor)

    if spec.form:
        fx, fy = 210, actor_y
        bx, by = _draw_boundary(ax, fx, fy, r, spec.form)
        cx, cy = 370, actor_y
        ox, oy = _draw_control(ax, cx, cy, r, spec.ctrl)
        _line(ax, ax1, ay1, fx - r, fy)
        _line(ax, bx, by, cx - r, cy)
    else:
        cx, cy = 280, actor_y
        ox, oy = _draw_control(ax, cx, cy, r, spec.ctrl)
        _line(ax, ax1, ay1, cx - r, cy)

    ex = 560
    if n_ent == 1:
        ys = [actor_y]
    else:
        span = min(height - 80, (n_ent - 1) * 68)
        y0 = actor_y + span / 2
        ys = [y0 - i * (span / max(n_ent - 1, 1)) for i in range(n_ent)]

    for ent, ey in zip(spec.entities, ys):
        _draw_entity(ax, ex, ey, r, ent)
        _line(ax, ox, oy, ex - r, ey)

    cap = f"Hình 3.{spec.fig} — Biểu đồ lớp thiết kế: {spec.title_vn} (UC{spec.uc})"
    ax.text(width / 2, 12, cap, ha="center", va="bottom", fontsize=9.5, color="#333")

    out = OUT / f"Hinh_3.{spec.fig}_UC{spec.uc}_{spec.slug}_ecb_final.png"
    fig.savefig(out, bbox_inches="tight", facecolor="white", pad_inches=0.2)
    plt.close(fig)
    return out


def ecb_participants(spec: EcbSpec) -> list[str]:
    """Danh sách lifeline cho biểu đồ tuần tự — cùng thứ tự với ECB thiết kế."""
    from ecb_design_data import UC_DESIGN, entity_names

    key = f"uc{spec.uc}"
    if key in UC_DESIGN:
        d = UC_DESIGN[key]
        parts = [spec.actor]
        for cls in d.classes:
            if cls.stereotype in ("boundary", "control"):
                parts.append(cls.name)
        parts.extend(entity_names(key))
        return parts

    parts = [spec.actor]
    if spec.form:
        parts.append(spec.form)
    parts.append(spec.ctrl)
    parts.extend(spec.entities)
    return parts


def _spec_from_design(key: str) -> EcbSpec:
    from ecb_design_data import UC_DESIGN, entity_names, form_and_ctrl

    d = UC_DESIGN[key]
    form, ctrl = form_and_ctrl(key)
    return EcbSpec(
        d.fig, d.uc, d.slug, d.title_vn, d.actor, form, ctrl, entity_names(key),
    )


SPECS: dict[str, EcbSpec] = {k: _spec_from_design(k) for k in (
    "uc01", "uc02", "uc03", "uc05", "uc06", "uc07", "uc08", "uc09", "uc10", "uc11", "uc12", "uc13",
)}


def main() -> None:
    args = sys.argv[1:]
    keys = sorted(SPECS) if not args or args[0] == "--all" else [a.lower() for a in args]
    for k in keys:
        if k not in SPECS:
            print(f"Skip: {k}")
            continue
        path = render(SPECS[k])
        print(f"Written: {path}")


if __name__ == "__main__":
    main()
