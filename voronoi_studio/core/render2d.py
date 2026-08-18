"""Flat renderer: the editorial 'data-journalism' look.

Cells are filled with a tint of their group colour, the largest item gets an oversized
label, mid-sized cells carry name plus value, and anything too small to hold text is
pushed outside the domain on a leader line.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon as MplPoly
from shapely.geometry import Polygon
from shapely.ops import polylabel

import os

import matplotlib.image as mpimg
from matplotlib.patches import Arc, Circle

from .config import ChartConfig
from .flags import draw_flag, draw_flag_image
from .palettes import THEMES, readable_text, shade, tints
from .textutil import fmt_number, shape
from .treemap import LayoutResult


def inner_point(poly: Polygon):
    """Pole of inaccessibility and the radius of the largest inscribed circle."""
    if poly.is_empty or poly.area <= 0:
        return None, 0.0
    try:
        p = polylabel(poly, tolerance=max(poly.area ** 0.5 / 120, 1e-6))
    except Exception:
        p = poly.representative_point()
    return p, poly.exterior.distance(p)


def assign_colors(result: LayoutResult, cfg: ChartConfig) -> None:
    theme = THEMES[cfg.theme]
    dark = cfg.theme == "midnight"
    by_group: dict[int, list] = {}
    for pl in result.placed:
        by_group.setdefault(pl.group_index, []).append(pl)
    for gi, members in by_group.items():
        base = theme.groups[gi % len(theme.groups)]
        members.sort(key=lambda p: -p.item.value)
        palette = tints(base, len(members), dark_theme=dark)
        for pl, col in zip(members, palette):
            if not pl.item.color:
                pl.color = col


def render(result: LayoutResult, cfg: ChartConfig, fig, fonts) -> None:
    theme = THEMES[cfg.theme]
    assign_colors(result, cfg)

    fig.patch.set_facecolor(theme.background)
    draw_background(fig, cfg)
    ax = fig.add_axes([0.02, 0.055, 0.96, 0.755])
    ax.set_facecolor("none" if cfg.background_image else theme.background)
    ax.patch.set_alpha(0.0 if cfg.background_image else 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    minx, miny, maxx, maxy = result.domain.bounds
    span = max(maxx - minx, maxy - miny)
    pad = span * 0.20
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    ax.set_xlim(cx - span / 2 - pad, cx + span / 2 + pad)
    ax.set_ylim(cy - span / 2 - pad * 0.55, cy + span / 2 + pad * 0.55)

    # ---- cells ----
    border = cfg.border_color or theme.background
    for pl in result.placed:
        if pl.polygon.is_empty:
            continue
        ax.add_patch(MplPoly(np.array(pl.polygon.exterior.coords), closed=True,
                             facecolor=pl.color, edgecolor=border,
                             linewidth=cfg.cell_gap, zorder=2))

    if cfg.show_group_labels:
        for _, gcell, _ in result.group_cells:
            if gcell.is_empty:
                continue
            ax.add_patch(MplPoly(np.array(gcell.exterior.coords), closed=True,
                                 facecolor="none", edgecolor=border,
                                 linewidth=cfg.group_gap, zorder=4))

    ax.add_patch(MplPoly(np.array(result.domain.exterior.coords), closed=True,
                         facecolor="none", edgecolor=shade(theme.background, 0.90),
                         linewidth=2.0, zorder=6))

    # ---- labels ----
    outside = []
    ordered = sorted(result.placed, key=lambda p: -p.item.value)
    for idx, pl in enumerate(ordered):
        if pl.polygon.is_empty:
            continue
        pt, rin = inner_point(pl.polygon)
        if pt is None:
            continue
        rel = rin / span
        tc = cfg.text_color or readable_text(pl.color, dark=theme.ink)
        name = pl.item.label(cfg.item_language)
        value = fmt_number(pl.item.value, cfg.label_language, compact=cfg.compact_numbers)
        share = fmt_number(pl.share, cfg.label_language, decimals=1) + ("٪" if cfg.label_language == "fa" else "%")

        hero = cfg.hero_first and idx == 0 and rel > 0.10
        if hero:
            ax.text(pt.x, pt.y + rin * 0.30, shape(name), ha="center", va="center",
                    fontproperties=fonts["bold"], fontsize=25, color=tc, zorder=9)
            if cfg.show_values:
                ax.text(pt.x, pt.y - rin * 0.16, shape(value), ha="center", va="center",
                        fontproperties=fonts["black"], fontsize=34, color=tc, zorder=9)
            sub = cfg.unit if cfg.unit else (share if cfg.show_shares else "")
            if sub:
                ax.text(pt.x, pt.y - rin * 0.46, shape(sub), ha="center", va="center",
                        fontproperties=fonts["regular"], fontsize=11, color=tc, alpha=0.88, zorder=9)
            if cfg.show_flags and (pl.item.iso or pl.item.flag_image):
                badge(ax, pt.x, pt.y + rin * 0.62, rin * 0.16, pl.item, lw=1.6)
            if cfg.show_rank:
                rank_badge(ax, pt.x - rin * 0.62, pt.y + rin * 0.62, rin * 0.13,
                           idx + 1, cfg, fonts)
        elif rel > 0.052:
            fs = float(np.clip(rel * span * 0.62, 8.0, 15.0))
            if cfg.show_flags and (pl.item.iso or pl.item.flag_image):
                badge(ax, pt.x, pt.y + rin * 0.50, min(rin * 0.22, span * 0.030), pl.item, lw=1.0)
                ny = pt.y + rin * 0.06
            else:
                ny = pt.y + rin * 0.20
            if cfg.show_rank and rin > span * 0.075:
                rank_badge(ax, pt.x - rin * 0.60, pt.y + rin * 0.55,
                           min(rin * 0.17, span * 0.022), idx + 1, cfg, fonts)
            ax.text(pt.x, ny, shape(name), ha="center", va="center",
                    fontproperties=fonts["bold"], fontsize=fs, color=tc, zorder=9)
            if cfg.show_values:
                ax.text(pt.x, ny - rin * 0.36, shape(value), ha="center", va="center",
                        fontproperties=fonts["black"], fontsize=fs * 1.05, color=tc, zorder=9)
            if cfg.show_shares:
                ax.text(pt.x, ny - rin * 0.62, shape(share), ha="center", va="center",
                        fontproperties=fonts["regular"], fontsize=fs * 0.78, color=tc,
                        alpha=0.85, zorder=9)
        elif rel > 0.031:
            fs = float(np.clip(rel * span * 0.85, 7.0, 10.5))
            ax.text(pt.x, pt.y + rin * 0.28, shape(name), ha="center", va="center",
                    fontproperties=fonts["bold"], fontsize=fs, color=tc, zorder=9)
            if cfg.show_values:
                ax.text(pt.x, pt.y - rin * 0.34, shape(value), ha="center", va="center",
                        fontproperties=fonts["black"], fontsize=fs, color=tc, zorder=9)
        else:
            outside.append((pl, pt))

    # ---- leader lines for the cells that are too small to hold text ----
    if cfg.show_leaders and outside:
        radius = span / 2
        lanes = {1: [], -1: []}
        for pl, pt in outside:
            ang = np.arctan2(pt.y - cy, pt.x - cx)
            ex = cx + radius * 1.05 * np.cos(ang)
            ey = cy + radius * 1.05 * np.sin(ang)
            lanes[1 if ex >= cx else -1].append([pl, pt, ex, ey])
        gap = span * 0.040
        for side, rows in lanes.items():
            rows.sort(key=lambda r: r[3])
            for k in range(1, len(rows)):
                if rows[k][3] - rows[k - 1][3] < gap:
                    rows[k][3] = rows[k - 1][3] + gap
            for pl, pt, ex, ey in rows:
                tx = cx + side * radius * 1.115
                ax.plot([pt.x, ex, tx], [pt.y, ey, ey], color=theme.muted, lw=0.8,
                        zorder=8, solid_capstyle="round")
                off = span * 0.030
                if cfg.show_flags and (pl.item.iso or pl.item.flag_image):
                    badge(ax, tx + side * off, ey, span * 0.013, pl.item,
                          ring=theme.background, lw=0.8)
                    off += span * 0.036
                label = pl.item.label(cfg.item_language).replace("\n", " ")
                if cfg.show_values:
                    label += " " + fmt_number(pl.item.value, cfg.label_language,
                                              compact=cfg.compact_numbers)
                ax.text(tx + side * off, ey, shape(label),
                        ha="left" if side > 0 else "right", va="center",
                        fontproperties=fonts["bold"], fontsize=8.6, color=theme.ink, zorder=10)

    # ---- group banners ----
    if cfg.show_group_labels and len(result.group_cells) > 1:
        radius = span / 2
        banners = []
        for gi, (gname, gcell, gshare) in enumerate(result.group_cells):
            if gcell.is_empty or not gname:
                continue
            cen = gcell.centroid
            banners.append([gi, group_label_text(result, gi, gname, cfg), gshare,
                            np.arctan2(cen.y - cy, cen.x - cx)])
        banners.sort(key=lambda b: b[3])
        min_gap = np.radians(26.0)
        for k in range(1, len(banners)):
            if banners[k][3] - banners[k - 1][3] < min_gap:
                banners[k][3] = banners[k - 1][3] + min_gap
        if len(banners) > 1:
            wrap = banners[0][3] + 2 * np.pi - banners[-1][3]
            if wrap < min_gap:
                shift = (min_gap - wrap) / 2
                for b in banners:
                    b[3] -= shift * 0.5

        if cfg.group_label_style == "arc":
            draw_group_arcs(ax, banners, result, cfg, fonts, cx, cy, radius)
            banners = []

        for gi, gname, gshare, ang in banners:
            x = cx + radius * cfg.group_label_radius * np.cos(ang)
            y = cy + radius * cfg.group_label_radius * np.sin(ang)
            pct = fmt_number(gshare, cfg.label_language, decimals=0)
            txt = f"{gname} | {pct}" + ("٪" if cfg.label_language == "fa" else "%")
            rot = np.degrees(ang) - 90
            rot = rot + 180 if rot < -90 else (rot - 180 if rot > 90 else rot)
            color = THEMES[cfg.theme].groups[gi % len(THEMES[cfg.theme].groups)]
            ax.text(x, y, shape(txt), ha="center", va="center", rotation=rot,
                    rotation_mode="anchor", fontproperties=fonts["bold"], fontsize=11.5,
                    color=color, zorder=11,
                    bbox=dict(boxstyle="round,pad=0.34", facecolor=theme.panel,
                              edgecolor=color, linewidth=1.1, alpha=0.96))

    draw_titles(fig, cfg, theme, fonts)


def draw_titles(fig, cfg: ChartConfig, theme, fonts) -> None:
    if cfg.title:
        fig.text(0.5, 0.955, shape(cfg.title), ha="center", va="center",
                 fontproperties=fonts["black"], fontsize=31, color=theme.ink)
    if cfg.subtitle:
        fig.text(0.5, 0.906, shape(cfg.subtitle), ha="center", va="center",
                 fontproperties=fonts["regular"], fontsize=14.5, color=theme.muted)
    if cfg.highlight:
        fig.text(0.5, 0.868, shape(cfg.highlight), ha="center", va="center",
                 fontproperties=fonts["bold"], fontsize=13, color=theme.groups[0])
    if cfg.footer:
        fig.text(0.5, 0.022, shape(cfg.footer), ha="center", va="center",
                 fontproperties=fonts["regular"], fontsize=10.2, color=theme.muted)

# --------------------------------------------------------------- helpers ---
def draw_background(fig, cfg: ChartConfig) -> None:
    """Optional photographic or textured backdrop behind the whole figure."""
    if not cfg.background_image or not os.path.exists(cfg.background_image):
        return
    try:
        img = mpimg.imread(cfg.background_image)
    except Exception:
        return
    bg = fig.add_axes([0, 0, 1, 1], zorder=-10)
    bg.axis("off")
    bg.imshow(img, aspect="auto", extent=[0, 1, 0, 1],
              alpha=float(np.clip(cfg.background_image_alpha, 0.0, 1.0)))
    bg.set_xlim(0, 1)
    bg.set_ylim(0, 1)


def badge(ax, x, y, r, item, ring="#FFFFFF", lw=1.2, z=20) -> None:
    """A real flag image when the row supplies one, otherwise the drawn badge."""
    if getattr(item, "flag_image", "") and os.path.exists(item.flag_image):
        if draw_flag_image(ax, x, y, r, item.flag_image, ring=ring, lw=lw, z=z):
            return
    if item.iso:
        draw_flag(ax, x, y, r, item.iso, ring=ring, lw=lw, z=z)


def rank_badge(ax, x, y, r, rank: int, cfg: ChartConfig, fonts) -> None:
    """The numbered disc used by the reference infographics."""
    ax.add_patch(Circle((x, y), r, facecolor=cfg.rank_badge_color, edgecolor="#FFFFFF",
                        linewidth=max(0.8, r * 0.12), zorder=30))
    ax.text(x, y, shape(fmt_number(rank, cfg.label_language)), ha="center", va="center",
            fontproperties=fonts["black"], fontsize=max(6.0, r * 1.05),
            color="#FFFFFF", zorder=31)


def group_label_text(result: LayoutResult, group_index: int, fallback: str,
                     cfg: ChartConfig) -> str:
    """Prefer the Persian group name when the chart is set to Persian."""
    for pl in result.placed:
        if pl.group_index == group_index:
            return pl.item.group_label(cfg.item_language) or fallback
    return fallback


def draw_group_arcs(ax, banners, result: LayoutResult, cfg: ChartConfig, fonts,
                    cx, cy, radius) -> None:
    """Curved group labels riding an arc outside the frame.

    The arc a group gets is proportional to its share, clamped so a 1% group is
    still legible and a 60% group does not wrap the whole circle.
    """
    theme = THEMES[cfg.theme]
    rr = radius * cfg.group_label_radius
    for gi, gname, gshare, ang in banners:
        text = f"{gname} | {fmt_number(gshare, cfg.label_language, decimals=0)}" \
               + ("\u066a" if cfg.label_language == "fa" else "%")
        color = theme.groups[gi % len(theme.groups)]

        # Shape once, then walk the presentation forms: shaping per character would
        # break Arabic joining and undo the bidi reordering.
        glyphs = list(shape(text))
        if not glyphs:
            continue

        # Angular width of one glyph, derived from the figure scale rather than the
        # group's share, so short names stay tight and long ones stay legible.
        char_arc = (0.019 * radius) / rr
        span = char_arc * len(glyphs)
        max_span = np.radians(float(np.clip(gshare / 100.0 * 360.0, 34.0, 110.0)))
        if span > max_span:
            char_arc *= max_span / span
            span = max_span

        # On the top of the circle a left-to-right run advances clockwise (decreasing
        # angle) and the glyph baseline points inward; on the bottom both flip, which
        # is what keeps the text upright all the way round.
        is_top = np.sin(ang) >= 0
        step_signed = -char_arc if is_top else char_arc
        rot_offset = -90.0 if is_top else 90.0
        start = ang - step_signed * (len(glyphs) - 1) / 2

        ax.add_patch(Arc((cx, cy), 2 * rr * 1.10, 2 * rr * 1.10,
                         theta1=np.degrees(ang - span / 2 - char_arc),
                         theta2=np.degrees(ang + span / 2 + char_arc),
                         edgecolor=color, linewidth=1.3, alpha=0.45, zorder=9))

        for i, ch in enumerate(glyphs):
            a = start + step_signed * i
            gx, gy = cx + rr * np.cos(a), cy + rr * np.sin(a)
            rot = np.degrees(a) + rot_offset
            ax.text(gx, gy, ch, ha="center", va="center", rotation=rot,
                    rotation_mode="anchor", fontproperties=fonts["bold"], fontsize=11.5,
                    color=color, zorder=11)
