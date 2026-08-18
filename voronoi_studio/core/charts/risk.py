"""Risk bubble matrix — probability, impact and money exposure on one canvas."""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Polygon as MplPoly, Rectangle

from ..config import ChartConfig
from ..palettes import THEMES, shade
from ..textutil import fmt_number, shape
from .base import (Column, ChartType, NUMBER, TEXT, axis_labels, frame,
                   localise_ticks, num, register, text_of, usable_rows)

COLUMNS = [
    Column("name", "Risk", "ریسک", TEXT, required=True, width=210),
    Column("probability", "Probability 0–1", "احتمال ۰ تا ۱", NUMBER, required=True),
    Column("impact", "Impact 0–1", "شدت اثر ۰ تا ۱", NUMBER, required=True),
    Column("exposure", "Exposure (money)", "مواجهه (پول)", NUMBER, required=True),
    Column("owner", "Owner", "مسئول", TEXT, width=130),
]

SAMPLE = [
    dict(name="Export licence withdrawn", probability=0.72, impact=0.88, exposure=46, owner=""),
    dict(name="Price falls below $16k/t", probability=0.55, impact=0.80, exposure=38, owner=""),
    dict(name="Smelter equipment delay", probability=0.60, impact=0.55, exposure=22, owner=""),
    dict(name="Head grade decline", probability=0.45, impact=0.62, exposure=26, owner=""),
    dict(name="Process water shortage", probability=0.38, impact=0.50, exposure=14, owner=""),
    dict(name="Community opposition", probability=0.30, impact=0.72, exposure=18, owner=""),
    dict(name="FX volatility", probability=0.68, impact=0.35, exposure=12, owner=""),
    dict(name="Safety incident", probability=0.22, impact=0.90, exposure=20, owner=""),
    dict(name="Environmental rule change", probability=0.35, impact=0.42, exposure=9, owner=""),
]


def render(rows, cfg: ChartConfig, fig, fonts):
    theme = THEMES[cfg.theme]
    data = usable_rows(rows, ["probability", "impact", "exposure"])
    entries = [(text_of(r, "name"), num(r, "probability"), num(r, "impact"),
                max(num(r, "exposure"), 0.0)) for r in data]
    if not entries:
        frame(fig, cfg, fonts)
        return

    ax = frame(fig, cfg, fonts, rect=(0.085, 0.135, 0.875, 0.655), grid_axis=None)
    dark = cfg.theme == "midnight"
    calm = shade(theme.groups[2], 1.55 if not dark else 0.55)
    watch = shade(theme.groups[1], 1.62 if not dark else 0.55)
    hot = shade(theme.groups[0], 1.62 if not dark else 0.55)

    ax.add_patch(Rectangle((0, 0), 1, 1, facecolor=calm, zorder=1))
    ax.add_patch(MplPoly([(0, 0.5), (0.5, 0), (1, 0), (1, 1), (0, 1)], closed=True,
                         facecolor=watch, zorder=1))
    ax.add_patch(MplPoly([(0.42, 1), (1, 0.42), (1, 1)], closed=True,
                         facecolor=hot, zorder=1))
    ax.grid(color=theme.grid, lw=1, zorder=2)

    zone_low = "Acceptable" if cfg.label_language == "en" else "ناحیه قابل پذیرش"
    zone_high = "Critical" if cfg.label_language == "en" else "ناحیه بحرانی"
    ax.text(0.13, 0.11, shape(zone_low), fontproperties=fonts["bold"], fontsize=10.5,
            color=theme.groups[2], zorder=3)
    ax.text(0.86, 0.955, shape(zone_high), ha="center", fontproperties=fonts["bold"],
            fontsize=10.5, color=theme.groups[0], zorder=3)

    biggest = max(e[3] for e in entries) or 1.0
    for name, p, impact, money in entries:
        severity = p * impact
        color = (theme.groups[0] if severity >= 0.42 else
                 theme.groups[1] if severity >= 0.20 else theme.groups[2])
        size = 220 + 5200 * (money / biggest)
        radius_axes = np.sqrt(size / np.pi) / 620.0
        ax.scatter(p, impact, s=size, color=color, alpha=0.58, edgecolor=theme.panel,
                   linewidth=1.8, zorder=6)
        if cfg.show_values:
            ax.text(p, impact, fmt_number(money, cfg.label_language,
                                          compact=cfg.compact_numbers),
                    ha="center", va="center", fontproperties=fonts["black"],
                    fontsize=9.4, color="#FFFFFF", zorder=8)
        ax.text(p, impact - radius_axes - 0.035, shape(name), ha="center", va="top",
                fontproperties=fonts["bold"], fontsize=9.2, color=theme.ink, zorder=9)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks(np.arange(0, 1.01, 0.2))
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    localise_ticks(ax, cfg, fonts, "x", decimals=1)
    localise_ticks(ax, cfg, fonts, "y", decimals=1)
    xlabel = "Probability" if cfg.label_language == "en" else "احتمال وقوع"
    ylabel = "Impact" if cfg.label_language == "en" else "شدت اثر"
    axis_labels(ax, cfg, fonts, xlabel=xlabel, ylabel=ylabel)
    if cfg.unit:
        ax.text(0.985, 0.025, shape(cfg.unit), ha="right", va="bottom",
                fontproperties=fonts["regular"], fontsize=9.4, color=theme.muted, zorder=9)


register(ChartType(
    key="risk",
    label_en="Risk bubble matrix",
    label_fa="ماتریس ریسک حباب‌دار",
    hint_en="Probability against impact, with the bubble sized by money at risk — the "
            "thing a plain colour matrix never tells you. One row per risk.",
    hint_fa="احتمال در برابر شدت اثر، و اندازه حباب برابر پول در معرض خطر — همان چیزی که "
            "ماتریس رنگی معمولی نمی‌گوید. هر ردیف یک ریسک.",
    columns=COLUMNS,
    sample=SAMPLE,
    render=render,
    default_size=(12.4, 8.6),
))
