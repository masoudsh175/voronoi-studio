"""Tornado chart — sensitivity of a single headline figure to each driver."""
from __future__ import annotations

import numpy as np

from ..config import ChartConfig
from ..palettes import THEMES
from ..textutil import fmt_number, shape
from .base import (Column, ChartType, NUMBER, TEXT, axis_labels, frame,
                   localise_ticks, num, register, text_of, usable_rows)

COLUMNS = [
    Column("name", "Driver", "متغیر", TEXT, required=True, width=210),
    Column("low", "Downside effect", "اثر نامطلوب", NUMBER, required=True),
    Column("high", "Upside effect", "اثر مطلوب", NUMBER, required=True),
    Column("note", "Note", "یادداشت", TEXT, width=160),
]

SAMPLE = [
    dict(name="Antimony price ±30%", low=-168, high=196, note=""),
    dict(name="Head grade ±15%", low=-92, high=104, note=""),
    dict(name="Metallurgical recovery ±8%", low=-74, high=78, note=""),
    dict(name="Capital cost ±20%", low=-66, high=58, note=""),
    dict(name="Operating cost ±15%", low=-54, high=51, note=""),
    dict(name="Discount rate 8–16%", low=-47, high=39, note=""),
    dict(name="Exchange rate ±10%", low=-28, high=26, note=""),
    dict(name="12-month start-up delay", low=-35, high=0, note=""),
]


def render(rows, cfg: ChartConfig, fig, fonts):
    theme = THEMES[cfg.theme]
    data = usable_rows(rows, ["low", "high"])
    entries = [(text_of(r, "name"), num(r, "low"), num(r, "high")) for r in data]
    entries.sort(key=lambda e: -(abs(e[1]) + abs(e[2])))
    if not entries:
        frame(fig, cfg, fonts)
        return

    ax = frame(fig, cfg, fonts, rect=(0.30, 0.135, 0.665, 0.655), grid_axis="x")
    y = np.arange(len(entries))[::-1]
    down, up = theme.groups[0], theme.groups[4 % len(theme.groups)]

    for i, (name, lo, hi) in enumerate(entries):
        yy = y[i]
        if lo:
            ax.barh(yy, lo, height=0.62, color=down, edgecolor=theme.background,
                    linewidth=1.2, zorder=4)
        if hi:
            ax.barh(yy, hi, height=0.62, color=up, edgecolor=theme.background,
                    linewidth=1.2, zorder=4)
        if cfg.show_values:
            span = max(abs(v) for e in entries for v in e[1:]) or 1.0
            pad = span * 0.028
            if lo:
                ax.text(lo - pad, yy, fmt_number(lo, cfg.label_language), ha="right",
                        va="center", fontproperties=fonts["black"], fontsize=9.8,
                        color=down, zorder=6)
            if hi:
                ax.text(hi + pad, yy, "+" + fmt_number(hi, cfg.label_language), ha="left",
                        va="center", fontproperties=fonts["black"], fontsize=9.8,
                        color=up, zorder=6)

    ax.axvline(0, color=theme.ink, lw=1.6, zorder=5)
    ax.set_yticks(y)
    ax.set_yticklabels([shape(e[0]) for e in entries], fontproperties=fonts["bold"],
                       fontsize=10.5, color=theme.ink)
    limit = max(abs(v) for e in entries for v in e[1:]) * 1.28 or 1.0
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-0.8, len(entries) - 0.05)
    axis_labels(ax, cfg, fonts, xlabel=cfg.unit or "Change in outcome")
    localise_ticks(ax, cfg, fonts, "x")

    ax.text(-limit * 0.78, len(entries) - 0.45, shape("Downside" if cfg.label_language
                                                     == "en" else "سناریوی نامطلوب"),
            ha="center", va="center", fontproperties=fonts["bold"], fontsize=10.5, color=down)
    ax.text(limit * 0.78, len(entries) - 0.45, shape("Upside" if cfg.label_language
                                                     == "en" else "سناریوی مطلوب"),
            ha="center", va="center", fontproperties=fonts["bold"], fontsize=10.5, color=up)


register(ChartType(
    key="tornado",
    label_en="Tornado — sensitivity",
    label_fa="تورنادو — تحلیل حساسیت",
    hint_en="Ranks the drivers of one headline number (NPV, IRR, cost) by how far each "
            "moves it. One row per driver, with its downside and upside effect.",
    hint_fa="متغیرها را بر پایه اثرشان بر یک عدد کلیدی (NPV، IRR، هزینه) مرتب می‌کند. "
            "هر ردیف یک متغیر، با اثر نامطلوب و مطلوب آن.",
    columns=COLUMNS,
    sample=SAMPLE,
    render=render,
    default_size=(12.4, 8.0),
))
