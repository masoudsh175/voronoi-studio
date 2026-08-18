"""Marimekko — column width and segment height carry two different variables."""
from __future__ import annotations

import matplotlib.patches as mpatches
import numpy as np
from matplotlib.patches import Rectangle

from ..config import ChartConfig
from ..palettes import THEMES, readable_text, tints
from ..textutil import fmt_number, shape
from .base import (Column, ChartType, NUMBER, TEXT, axis_labels, frame,
                   localise_ticks, num, register, text_of, usable_rows)

COLUMNS = [
    Column("group", "Column (e.g. country)", "ستون (مثلاً کشور)", TEXT, required=True, width=170),
    Column("name", "Segment", "بخش", TEXT, required=True, width=170),
    Column("value", "Value", "مقدار", NUMBER, required=True),
    Column("color", "Colour", "رنگ", TEXT, width=90),
]

SAMPLE = [
    dict(group="China", name="Flame retardants", value=15200, color=""),
    dict(group="China", name="Batteries", value=8800, color=""),
    dict(group="China", name="Alloys", value=9600, color=""),
    dict(group="China", name="Glass & other", value=6400, color=""),
    dict(group="Russia", name="Flame retardants", value=6400, color=""),
    dict(group="Russia", name="Batteries", value=5760, color=""),
    dict(group="Russia", name="Alloys", value=14720, color=""),
    dict(group="Russia", name="Glass & other", value=5120, color=""),
    dict(group="Tajikistan", name="Flame retardants", value=3080, color=""),
    dict(group="Tajikistan", name="Batteries", value=2640, color=""),
    dict(group="Tajikistan", name="Alloys", value=12760, color=""),
    dict(group="Tajikistan", name="Glass & other", value=3520, color=""),
    dict(group="Bolivia", name="Flame retardants", value=1500, color=""),
    dict(group="Bolivia", name="Batteries", value=1300, color=""),
    dict(group="Bolivia", name="Alloys", value=1400, color=""),
    dict(group="Bolivia", name="Glass & other", value=800, color=""),
    dict(group="Türkiye", name="Flame retardants", value=1020, color=""),
    dict(group="Türkiye", name="Batteries", value=600, color=""),
    dict(group="Türkiye", name="Alloys", value=900, color=""),
    dict(group="Türkiye", name="Glass & other", value=480, color=""),
]


def render(rows, cfg: ChartConfig, fig, fonts):
    theme = THEMES[cfg.theme]
    data = [r for r in usable_rows(rows, ["value"]) if num(r, "value") > 0]
    if not data:
        frame(fig, cfg, fonts)
        return

    columns: list[str] = []
    segments: list[str] = []
    for row in data:
        col, seg = text_of(row, "group") or "—", text_of(row, "name")
        if col not in columns:
            columns.append(col)
        if seg not in segments:
            segments.append(seg)

    palette = {}
    base_colors = [theme.groups[i % len(theme.groups)] for i in range(len(segments))]
    for seg, col in zip(segments, base_colors):
        override = next((text_of(r, "color") for r in data
                         if text_of(r, "name") == seg and text_of(r, "color")), "")
        palette[seg] = override or col

    totals = {c: sum(num(r, "value") for r in data if (text_of(r, "group") or "—") == c)
              for c in columns}
    grand = sum(totals.values()) or 1.0
    columns.sort(key=lambda c: -totals[c])

    ax = frame(fig, cfg, fonts, rect=(0.075, 0.185, 0.90, 0.605), grid_axis="y")
    x = 0.0
    for col in columns:
        width = totals[col] / grand * 100
        members = [(text_of(r, "name"), num(r, "value")) for r in data
                   if (text_of(r, "group") or "—") == col]
        members.sort(key=lambda m: segments.index(m[0]))
        y = 0.0
        for seg, value in members:
            height = value / totals[col] * 100
            face = palette[seg]
            ax.add_patch(Rectangle((x, y), width, height, facecolor=face,
                                   edgecolor=theme.background, lw=1.6, zorder=3))
            if cfg.show_values and width > 6.5 and height > 11:
                ax.text(x + width / 2, y + height / 2,
                        fmt_number(height, cfg.label_language, decimals=0)
                        + ("٪" if cfg.label_language == "fa" else "%"),
                        ha="center", va="center", fontproperties=fonts["black"],
                        fontsize=10, color=readable_text(face, dark=theme.ink), zorder=5)
            y += height
        narrow = width < 7.0
        ax.text(x + width / 2, 102.5, shape(col), ha="center", va="bottom",
                rotation=68 if narrow else 0, rotation_mode="anchor",
                fontproperties=fonts["bold"], fontsize=9.5 if narrow else 10.5,
                color=theme.ink)
        ax.text(x + width / 2, -5.5, fmt_number(totals[col], cfg.label_language,
                                                compact=cfg.compact_numbers),
                ha="center", va="center", fontproperties=fonts["regular"],
                fontsize=9.4, color=theme.muted)
        x += width

    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xticks([])
    axis_labels(ax, cfg, fonts, ylabel=cfg.unit or "Share within column (%)")
    localise_ticks(ax, cfg, fonts, "y")

    handles = [mpatches.Patch(facecolor=palette[s], label=shape(s)) for s in segments]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.09),
              ncol=min(len(segments), 5), prop=fonts["regular"], fontsize=10,
              frameon=False, labelcolor=theme.ink)


register(ChartType(
    key="marimekko",
    label_en="Marimekko — market structure",
    label_fa="ماریمکو — ساختار بازار",
    hint_en="Column width shows each column's total; segment height shows its internal "
            "mix. Every rectangle's area equals its value. One row per column-segment pair.",
    hint_fa="عرض هر ستون سهم کل آن را نشان می‌دهد و ارتفاع هر بخش ترکیب داخلی را. "
            "مساحت هر مستطیل برابر مقدار آن است. هر ردیف یک جفت ستون-بخش.",
    columns=COLUMNS,
    sample=SAMPLE,
    render=render,
    supports_groups=True,
    default_size=(12.4, 8.4),
))
