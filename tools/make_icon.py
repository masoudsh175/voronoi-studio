"""Render the application icon: a small Voronoi treemap in the editorial palette.

    python tools/make_icon.py

Writes assets/icon.ico (multi-resolution) and assets/icon.png.
"""
from __future__ import annotations

import os
import sys

import matplotlib
matplotlib.use("Agg")
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Polygon as MplPoly
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from voronoi_studio.core.treemap import circle_domain, layout           # noqa: E402
from voronoi_studio.core.palettes import THEMES, tints                  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def build(size_px: int = 512) -> Image.Image:
    theme = THEMES["editorial"]
    values = [40, 26, 15, 9, 5, 3, 2]
    cells = layout(circle_domain(0, 0, 100), values, iterations=200, seed=4)

    fig = Figure(figsize=(size_px / 100, size_px / 100), dpi=100)
    fig.patch.set_alpha(0.0)
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.94])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-108, 108)
    ax.set_ylim(-108, 108)

    palette = tints(theme.groups[0], 4) + tints(theme.groups[1], 3)
    for cell, color in zip(cells, palette):
        if cell.is_empty:
            continue
        ax.add_patch(MplPoly(np.array(cell.exterior.coords), closed=True,
                             facecolor=color, edgecolor=theme.background,
                             linewidth=size_px / 110, zorder=2))

    canvas_path = os.path.join(OUT_DIR, "icon.png")
    fig.savefig(canvas_path, transparent=True, dpi=100)
    return Image.open(canvas_path).convert("RGBA")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    base = build(512)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base.save(os.path.join(OUT_DIR, "icon.ico"), sizes=sizes)
    print("wrote", os.path.join(OUT_DIR, "icon.ico"))


if __name__ == "__main__":
    main()
