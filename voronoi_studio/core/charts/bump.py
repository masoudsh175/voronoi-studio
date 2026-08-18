"""Bump chart — how a ranking moves across periods."""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle

from ..config import ChartConfig
from ..palettes import THEMES
from ..textutil import fmt_number, shape
from .base import (Column, ChartType, NUMBER, TEXT, axis_labels, frame, num,
                   register, series_colors, text_of)

PERIODS = 6

COLUMNS = [Column("name", "Name", "نام", TEXT, required=True, width=170)] + [
    Column(f"p{i + 1}", f"Period {i + 1}", f"دوره {i + 1}", NUMBER, width=90)
    for i in range(PERIODS)
] + [Column("color", "Colour", "رنگ", TEXT, width=90)]

SAMPLE = [
    dict(name="China", p1=40000, p2=40000, p3=40000, p4=40000, p5=40000, color=""),
    dict(name="Russia", p1=22000, p2=23000, p3=25000, p4=30000, p5=32000, color=""),
    dict(name="Tajikistan", p1=28000, p2=26000, p3=21000, p4=21000, p5=22000, color=""),
    dict(name="Bolivia", p1=3000, p2=4200, p3=4600, p4=4800, p5=5000, color=""),
    dict(name="Myanmar", p1=4500, p2=3900, p3=4000, p4=3600, p5=4500, color=""),
    dict(name="Türkiye", p1=2400, p2=2600, p3=2800, p4=4000, p5=3000, color=""),
    dict(name="Australia", p1=900, p2=1000, p3=1100, p4=1200, p5=1300, color=""),
]

PERIOD_LABELS = ["2021", "2022", "2023", "2024", "2025", ""]


def _period_keys(rows) -> list[str]:
    keys = []
    for i in range(PERIODS):
        key = f"p{i + 1}"
        if any(text_of(r, key) != "" for r in rows):
            keys.append(key)
    return keys


def render(rows, cfg: ChartConfig, fig, fonts):
    theme = THEMES[cfg.theme]
    data = [r for r in rows if text_of(r, "name")]
    keys = _period_keys(data)
    if not data or len(keys) < 2:
        frame(fig, cfg, fonts)
        return

    values = {text_of(r, "name"): [num(r, k, float("nan")) for k in keys] for r in data}
    names = list(values)

    # rank per period, largest value = rank 1; blanks keep the previous rank
    ranks = {n: [] for n in names}
    for j in range(len(keys)):
        column = [(n, values[n][j]) for n in names if not np.isnan(values[n][j])]
        column.sort(key=lambda kv: -kv[1])
        order = {n: i + 1 for i, (n, _) in enumerate(column)}
        for n in names:
            ranks[n].append(order.get(n, np.nan))

    depth = max((max(r for r in rk if not np.isnan(r)) for rk in ranks.values()
                 if any(not np.isnan(r) for r in rk)), default=len(names))
    colors = series_colors(cfg, len(names))
    overrides = {text_of(r, "name"): text_of(r, "color") for r in data}

    ax = frame(fig, cfg, fonts, rect=(0.16, 0.135, 0.70, 0.655), grid_axis="y")
    x = np.arange(len(keys), dtype=float)
    for i, name in enumerate(names):
        color = overrides.get(name) or colors[i]
        series = np.array(ranks[name], dtype=float)
        ax.plot(x, series, color=color, lw=3.0, marker="o", ms=11, mfc=theme.panel,
                mew=2.8, zorder=5, solid_capstyle="round")
        first = int(np.nanargmin(np.where(np.isnan(series), np.inf, x)))
        last = len(series) - 1
        ax.text(x[first] - 0.16, series[first], shape(name), ha="right", va="center",
                fontproperties=fonts["bold"], fontsize=10.5, color=color, zorder=6)
        ax.text(x[last] + 0.16, series[last], shape(name), ha="left", va="center",
                fontproperties=fonts["bold"], fontsize=10.5, color=color, zorder=6)
        if cfg.show_values:
            for xi, rk in zip(x, series):
                if not np.isnan(rk):
                    ax.text(xi, rk, fmt_number(int(rk), cfg.label_language),
                            ha="center", va="center", fontproperties=fonts["black"],
                            fontsize=8.4, color=color, zorder=7)

    labels = [PERIOD_LABELS[i] if i < len(PERIOD_LABELS) and PERIOD_LABELS[i]
              else str(i + 1) for i in range(len(keys))]
    ax.set_xlim(-0.75, len(keys) - 0.25)
    ax.set_ylim(depth + 0.6, 0.4)
    ax.set_xticks(x)
    ax.set_xticklabels([shape(t) for t in labels], fontproperties=fonts["regular"],
                       fontsize=11, color=theme.muted)
    ax.set_yticks(range(1, int(depth) + 1))
    ax.set_yticklabels([fmt_number(v, cfg.label_language) for v in range(1, int(depth) + 1)],
                       fontproperties=fonts["regular"], fontsize=10, color=theme.muted)
    axis_labels(ax, cfg, fonts, ylabel=cfg.unit or "Rank")


register(ChartType(
    key="bump",
    label_en="Bump — rank over time",
    label_fa="پله‌ای رتبه — جابه‌جایی در زمان",
    hint_en="Turns values into a ranking per period and traces who climbs and who slips. "
            "One row per name, one column per period. Blank periods are skipped.",
    hint_fa="مقادیر هر دوره را به رتبه تبدیل می‌کند و مسیر صعود و افت را نشان می‌دهد. "
            "هر ردیف یک نام، هر ستون یک دوره. دوره‌های خالی نادیده گرفته می‌شوند.",
    columns=COLUMNS,
    sample=SAMPLE,
    render=render,
    default_size=(12.4, 8.0),
))
