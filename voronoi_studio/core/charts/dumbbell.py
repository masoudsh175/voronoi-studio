"""Dumbbell chart — two points on one row, so the gap is the message."""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle

from ..config import ChartConfig
from ..palettes import THEMES
from ..textutil import fmt_number, shape
from .base import (Column, ChartType, NUMBER, TEXT, axis_labels, frame,
                   localise_ticks, num, register, text_of, usable_rows)

COLUMNS = [
    Column("name", "Name", "نام", TEXT, required=True, width=190),
    Column("value_a", "Value A (start)", "مقدار الف (شروع)", NUMBER, required=True),
    Column("value_b", "Value B (end)", "مقدار ب (پایان)", NUMBER, required=True),
    Column("note", "Note", "یادداشت", TEXT, width=150),
]

SAMPLE = [
    dict(name="China", value_a=11388, value_b=20000, note=""),
    dict(name="Russia", value_a=9600, value_b=18400, note=""),
    dict(name="Tajikistan", value_a=8900, value_b=17600, note=""),
    dict(name="Bolivia", value_a=12400, value_b=19200, note=""),
    dict(name="Myanmar", value_a=10200, value_b=17900, note=""),
    dict(name="Türkiye", value_a=13100, value_b=19800, note=""),
    dict(name="Australia", value_a=14200, value_b=20400, note=""),
    dict(name="Mexico", value_a=12800, value_b=18900, note=""),
]


def render(rows, cfg: ChartConfig, fig, fonts):
    theme = THEMES[cfg.theme]
    data = usable_rows(rows, ["value_a", "value_b"])
    entries = [(text_of(r, "name"), num(r, "value_a"), num(r, "value_b")) for r in data]
    if not entries:
        frame(fig, cfg, fonts)
        return
    entries.sort(key=lambda e: e[2] - e[1])

    ax = frame(fig, cfg, fonts, rect=(0.24, 0.135, 0.71, 0.655), grid_axis="x")
    start_color = theme.groups[0]
    end_color = theme.groups[4 % len(theme.groups)]

    lo = min(min(e[1], e[2]) for e in entries)
    hi = max(max(e[1], e[2]) for e in entries)
    pad = (hi - lo) * 0.16 or 1.0

    for i, (name, a, b) in enumerate(entries):
        ax.plot([a, b], [i, i], color=theme.grid, lw=4.2, zorder=3,
                solid_capstyle="round")
        ax.add_patch(Circle((a, i), 0.0, facecolor=start_color))     # keeps autoscale sane
        ax.scatter([a], [i], s=150, color=start_color, edgecolor=theme.panel,
                   linewidth=2.0, zorder=6)
        ax.scatter([b], [i], s=190, color=end_color, edgecolor=theme.panel,
                   linewidth=2.0, zorder=6)
        if cfg.show_values:
            left, right = (a, b) if a <= b else (b, a)
            lc, rc = (start_color, end_color) if a <= b else (end_color, start_color)
            ax.text(left - pad * 0.16, i, fmt_number(left, cfg.label_language,
                                                     compact=cfg.compact_numbers),
                    ha="right", va="center", fontproperties=fonts["black"],
                    fontsize=9.8, color=lc, zorder=7)
            ax.text(right + pad * 0.16, i, fmt_number(right, cfg.label_language,
                                                      compact=cfg.compact_numbers),
                    ha="left", va="center", fontproperties=fonts["black"],
                    fontsize=9.8, color=rc, zorder=7)

    ax.set_yticks(range(len(entries)))
    ax.set_yticklabels([shape(e[0]) for e in entries], fontproperties=fonts["bold"],
                       fontsize=11, color=theme.ink)
    ax.set_xlim(lo - pad, hi + pad)
    ax.set_ylim(-0.8, len(entries) - 0.2)
    axis_labels(ax, cfg, fonts, xlabel=cfg.unit or "Value")
    localise_ticks(ax, cfg, fonts, "x")

    labels = ("Value A", "Value B") if cfg.label_language == "en" else ("مقدار الف", "مقدار ب")
    ax.scatter([], [], s=150, color=start_color, label=shape(labels[0]))
    ax.scatter([], [], s=190, color=end_color, label=shape(labels[1]))
    ax.legend(loc="lower right", prop=fonts["regular"], fontsize=10,
              facecolor=theme.panel, edgecolor=theme.grid, labelcolor=theme.ink)


register(ChartType(
    key="dumbbell",
    label_en="Dumbbell — two-point comparison",
    label_fa="دمبلی — مقایسه دو نقطه‌ای",
    hint_en="Two values per row joined by a bar, so the gap between them is what you read: "
            "before and after, plan and actual, or two markets.",
    hint_fa="دو مقدار در هر ردیف که با یک میله به هم وصل می‌شوند و فاصله‌شان پیام اصلی است: "
            "قبل و بعد، برنامه و واقعی، یا دو بازار.",
    columns=COLUMNS,
    sample=SAMPLE,
    render=render,
    default_size=(12.4, 8.0),
))
