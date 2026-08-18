"""Isometric renderer: every cell becomes an extruded prism.

The projection is a standard isometric one,
    X = (x - y) * cos(a),   Y = (x + y) * sin(a) + z
so depth is simply x + y: cells with a larger sum sit further back and are painted
first. Side walls are culled against the view direction, which keeps the silhouette
clean and roughly halves the number of polygons.

A pre-pass projects everything once to learn the true extent of the drawing, so the
axes box can be sized to that extent instead of letterboxing a wide solid inside a
tall figure.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon as MplPoly
from shapely.geometry import Polygon

from .config import ChartConfig
from .flags import draw_flag
from .palettes import THEMES, readable_text, shade
from .render2d import (assign_colors, badge, draw_background, draw_titles,
                       group_label_text, inner_point, rank_badge)
from .textutil import fmt_number, shape
from .treemap import LayoutResult

VIEW = np.array([-1.0, -1.0]) / np.sqrt(2.0)     # from the scene toward the camera

TOP_MARGIN = 0.815      # space reserved for the titles
BOTTOM_MARGIN = 0.055   # space reserved for the footer


def project(x, y, z, ca, sa):
    return (x - y) * ca, (x + y) * sa + z


def heights(result: LayoutResult, cfg: ChartConfig) -> dict[int, float]:
    vals = np.array([p.item.value for p in result.placed], dtype=float)
    custom = np.array([(p.item.height if p.item.height is not None else np.nan)
                       for p in result.placed], dtype=float)
    mode = cfg.height_mode
    if mode == "column" and not np.all(np.isnan(custom)):
        base = np.where(np.isnan(custom), np.nanmin(custom), custom)
    elif mode == "value":
        base = vals
    elif mode == "sqrt":
        base = np.sqrt(np.maximum(vals, 0))
    else:
        return {i: cfg.max_height * 0.42 for i in range(len(result.placed))}

    lo, hi = float(np.min(base)), float(np.max(base))
    rng = hi - lo if hi > lo else 1.0
    norm = 0.22 + 0.78 * (base - lo) / rng
    return {i: float(cfg.max_height * v) for i, v in enumerate(norm)}


def render(result: LayoutResult, cfg: ChartConfig, fig, fonts) -> None:
    theme = THEMES[cfg.theme]
    assign_colors(result, cfg)
    fig.patch.set_facecolor(theme.background)
    draw_background(fig, cfg)

    a = np.radians(np.clip(cfg.elevation, 10.0, 60.0))
    ca, sa = np.cos(a), np.sin(a)
    hmap = heights(result, cfg)

    entries = []
    for i, pl in enumerate(result.placed):
        if pl.polygon.is_empty or pl.polygon.area <= 0:
            continue
        cen = pl.polygon.centroid
        entries.append((i, pl, hmap[i], cen.x + cen.y))
    if not entries:
        draw_titles(fig, cfg, theme, fonts)
        return
    entries.sort(key=lambda e: -e[3])                 # far to near

    span = max(result.domain.bounds[2] - result.domain.bounds[0],
               result.domain.bounds[3] - result.domain.bounds[1])

    # ---- pre-pass: how much room does the solid actually need? ----------
    px, py = [], []
    for _, pl, h, _ in entries:
        coords = np.array(pl.polygon.exterior.coords)
        for zz in (0.0, h):
            X, Y = project(coords[:, 0], coords[:, 1], zz, ca, sa)
            px += list(X)
            py += list(Y)
    px_lo, px_hi, py_lo, py_hi = min(px), max(px), min(py), max(py)
    pspan = max(px_hi - px_lo, py_hi - py_lo)

    side_room = 0.0
    if cfg.show_leaders:
        side_room += pspan * 0.20
    if cfg.show_group_labels and len(result.group_cells) > 1:
        # Group plates are centred on the margin, so half a plate has to fit
        # outside the solid or the longest name gets clipped by the axes.
        side_room += pspan * 0.30
    x0, x1 = px_lo - side_room, px_hi + side_room
    y0 = py_lo - pspan * (0.10 if cfg.show_shadow else 0.06)
    y1 = py_hi + pspan * 0.10

    # ---- size the axes box to that extent -------------------------------
    fw, fh = fig.get_size_inches()
    avail_w, avail_h = 0.96, TOP_MARGIN - BOTTOM_MARGIN
    aspect = (y1 - y0) / (x1 - x0)
    box_w = avail_w
    box_h = box_w * (fw / fh) * aspect
    if box_h > avail_h:
        box_h = avail_h
        box_w = box_h * (fh / fw) / aspect
    rect = [(1 - box_w) / 2, BOTTOM_MARGIN + (avail_h - box_h) / 2, box_w, box_h]

    ax = fig.add_axes(rect)
    ax.set_facecolor("none" if cfg.background_image else theme.background)
    ax.patch.set_alpha(0.0 if cfg.background_image else 1.0)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)

    # ---- ground shadow --------------------------------------------------
    if cfg.show_shadow:
        coords = np.array(result.domain.exterior.coords)
        sx, sy = project(coords[:, 0], coords[:, 1], 0.0, ca, sa)
        ax.add_patch(MplPoly(np.c_[sx, sy - pspan * 0.018], closed=True,
                             facecolor=shade(theme.background, 0.88), edgecolor="none",
                             alpha=0.55, zorder=1))

    # ---- prisms ---------------------------------------------------------
    z = 3
    for _, pl, h, _ in entries:
        coords = np.array(pl.polygon.exterior.coords)[:-1]
        n = len(coords)
        top = np.array(project(coords[:, 0], coords[:, 1], h, ca, sa)).T
        bot = np.array(project(coords[:, 0], coords[:, 1], 0.0, ca, sa)).T
        for k in range(n):
            p0, p1 = coords[k], coords[(k + 1) % n]
            edge = p1 - p0
            length = float(np.linalg.norm(edge))
            if length < 1e-9:
                continue
            normal = np.array([edge[1], -edge[0]]) / length     # outward for a CCW ring
            if float(normal @ VIEW) <= 0:
                continue
            tone = 0.80 + 0.16 * float(normal @ np.array([1.0, 0.0]))
            ax.add_patch(MplPoly([bot[k], bot[(k + 1) % n], top[(k + 1) % n], top[k]],
                                 closed=True,
                                 facecolor=shade(pl.color, cfg.side_shade * tone),
                                 edgecolor=shade(pl.color, cfg.side_shade * 0.82),
                                 linewidth=0.6, zorder=z))
        ax.add_patch(MplPoly(top, closed=True, facecolor=pl.color,
                             edgecolor=theme.background, linewidth=cfg.cell_gap * 0.8,
                             zorder=z + 1))
        z += 2

    # ---- labels on the top faces ----------------------------------------
    ordered = sorted(entries, key=lambda e: -e[1].item.value)
    small = []
    for rank, (_, pl, h, _) in enumerate(ordered):
        pt, rin = inner_point(pl.polygon)
        if pt is None:
            continue
        rel = rin / span
        lx, ly = project(pt.x, pt.y, h, ca, sa)
        if rel < 0.058:
            small.append((pl, lx, ly))
            continue
        tc = cfg.text_color or readable_text(pl.color, dark=theme.ink)
        name = pl.item.label(cfg.item_language)
        value = fmt_number(pl.item.value, cfg.label_language, compact=cfg.compact_numbers)
        hero = cfg.hero_first and rank == 0 and rel > 0.10
        fs = 22 if hero else float(np.clip(rel * span * 0.58, 8.0, 14.0))
        step = rin * sa
        if cfg.show_flags and (pl.item.iso or pl.item.flag_image) and rel > 0.085:
            badge(ax, lx, ly + step * 0.72, rin * sa * 0.30, pl.item, lw=1.2)
            ny = ly + step * 0.16
        else:
            ny = ly + step * 0.30
        if cfg.show_rank and rel > 0.085:
            rank_badge(ax, lx - rin * 0.55, ly + step * 0.62, rin * sa * 0.26,
                       rank + 1, cfg, fonts)
        ax.text(lx, ny, shape(name), ha="center", va="center",
                fontproperties=fonts["bold"], fontsize=fs, color=tc, zorder=z + 5)
        if cfg.show_values:
            ax.text(lx, ny - step * 0.52, shape(value), ha="center", va="center",
                    fontproperties=fonts["black"], fontsize=fs * (1.26 if hero else 1.02),
                    color=tc, zorder=z + 5)

    # ---- leader lines for cells too small to carry a label --------------
    if cfg.show_leaders and small:
        mid_x = (px_lo + px_hi) / 2
        lanes = {1: [], -1: []}
        for pl, lx, ly in small:
            lanes[1 if lx >= mid_x else -1].append([pl, lx, ly])
        gap = pspan * 0.045
        for side, rows in lanes.items():
            rows.sort(key=lambda r: r[2])
            for k in range(1, len(rows)):
                if rows[k][2] - rows[k - 1][2] < gap:
                    rows[k][2] = rows[k - 1][2] + gap
            for pl, lx, ly in rows:
                tx = (px_hi + pspan * 0.035) if side > 0 else (px_lo - pspan * 0.035)
                ax.plot([lx, tx], [ly, ly], color=theme.muted, lw=0.8, zorder=z + 6,
                        solid_capstyle="round")
                off = pspan * 0.020
                if cfg.show_flags and (pl.item.iso or pl.item.flag_image):
                    badge(ax, tx + side * off, ly, pspan * 0.014, pl.item,
                          ring=theme.background, lw=0.8)
                    off += pspan * 0.034
                label = pl.item.label(cfg.item_language).replace("\n", " ")
                if cfg.show_values:
                    label += " " + fmt_number(pl.item.value, cfg.label_language,
                                              compact=cfg.compact_numbers)
                ax.text(tx + side * off, ly, shape(label),
                        ha="left" if side > 0 else "right", va="center",
                        fontproperties=fonts["bold"], fontsize=8.6, color=theme.ink,
                        zorder=z + 7)

    # ---- group name plates, kept clear of the solid ---------------------
    if cfg.show_group_labels and len(result.group_cells) > 1:
        dcen = result.domain.centroid
        plates = []
        for gi, (gname, gcell, gshare) in enumerate(result.group_cells):
            if gcell.is_empty or not gname:
                continue
            cen = gcell.centroid
            vx, vy = cen.x - dcen.x, cen.y - dcen.y
            norm = (vx * vx + vy * vy) ** 0.5 or 1.0
            gx, gy = project(dcen.x + vx / norm * span * 0.80,
                             dcen.y + vy / norm * span * 0.80,
                             cfg.max_height * 0.9, ca, sa)
            plates.append([gi, group_label_text(result, gi, gname, cfg), gshare, gx, gy])

        mid_x = (px_lo + px_hi) / 2
        for side in (1, -1):
            rows = [p for p in plates if (p[3] >= mid_x) == (side > 0)]
            rows.sort(key=lambda r: r[4])
            gap = pspan * 0.058
            for k in range(1, len(rows)):
                if rows[k][4] - rows[k - 1][4] < gap:
                    rows[k][4] = rows[k - 1][4] + gap
            for r in rows:
                r[3] = x1 - pspan * 0.14 if side > 0 else x0 + pspan * 0.14

        for gi, gname, gshare, gx, gy in plates:
            color = theme.groups[gi % len(theme.groups)]
            pct = fmt_number(gshare, cfg.label_language, decimals=0)
            txt = f"{gname} | {pct}" + ("٪" if cfg.label_language == "fa" else "%")
            ax.text(gx, gy, shape(txt), ha="center", va="center",
                    fontproperties=fonts["bold"], fontsize=10.5, color=color, zorder=z + 9,
                    bbox=dict(boxstyle="round,pad=0.30", facecolor=theme.panel,
                              edgecolor=color, linewidth=1.0, alpha=0.94))

    draw_titles(fig, cfg, theme, fonts)
