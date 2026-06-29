#!/usr/bin/env python3
"""Thay §3.8 mới + đảo thứ tự 3.8 trước 3.9 trong DATN_CH3.md và DATN_FULL_REPORT.md."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent / "docs"
NEW_38 = (ROOT / "_db_section_tmp.md").read_text(encoding="utf-8").rstrip() + "\n\n"

TARGETS = {
    "DATN_CH3.md": None,                       # 3.8 kéo đến hết file
    "DATN_FULL_REPORT.md": "# CHƯƠNG 4",       # 3.8 kéo đến chương 4
}

for fname, end_marker in TARGETS.items():
    p = ROOT / fname
    t = p.read_text(encoding="utf-8")

    i39 = t.index("## 3.9 Kiến trúc package")
    i38 = t.index("## 3.8 Thiết kế cơ sở dữ liệu", i39)
    if end_marker and end_marker in t[i38:]:
        end = t.index(end_marker, i38)
    else:
        end = len(t)

    block_39 = t[i39:i38].rstrip() + "\n\n"
    new_block = NEW_38 + block_39
    t = t[:i39] + new_block + t[end:]
    p.write_text(t, encoding="utf-8")
    print(f"Patched {fname}: 3.8 -> 3.9 reordered")
