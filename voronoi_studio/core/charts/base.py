"""Chart-type registry.

Every chart declares the columns it needs, so the data table in the app can rebuild
itself when the user switches type. That keeps data entry honest: you only ever see
the fields the current chart actually consumes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from ..config import ChartConfig
from ..palettes import THEMES
from ..textutil import fmt_number, shape

TEXT = "text"
NUMBER = "number"


@dataclass
class Column:
    key: str
    label_en: str
    label_fa: str
    kind: str = NUMBER
    required: bool = False
    width: int = 110

    def label(self, language: str) -> str:
        return self.label_fa if language == "fa" else self.label_en


@dataclass
class ChartType:
    key: str
    label_en: str
    label_fa: str
    hint_en: str
    hint_fa: str
    columns: list[Column]
    sample: list[dict]
    render: Callable
    supports_3d: bool = False
    supports_groups: bool = False
    default_size: tuple[float, float] = (12.4, 8.4)

    def label(self, language: str) -> str:
        return self.label_fa if language == "fa" else self.label_en

    def hint(self, language: str) -> str:
        return self.hint_fa if language == "fa" else self.hint_en


REGISTRY: dict[str, ChartType] = {}


def register(chart: ChartType) -> ChartType:
    REGISTRY[chart.key] = chart
    return chart


# --------------------------------------------------------------- helpers ---
def num(row: dict, key: str, default: float = 0.0) -> float:
    """Read a numeric cell tolerantly: blanks, commas and Persian digits all work."""
    raw = row.get(key, "")
    if raw is None or raw == "":
        return default
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).strip().replace(",", "").replace("\u066c", "")
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٫", "0123456789."))
    try:
        return float(text)
    except ValueError:
        return default


def text_of(row: dict, key: str) -> str:
    value = row.get(key, "")
    return "" if value is None else str(value).strip()


def usable_rows(rows: list[dict], required: list[str]) -> list[dict]:
    out = []
    for row in rows:
        if not text_of(row, "name"):
            continue
        if any(text_of(row, k) == "" for k in required):
            continue
        out.append(row)
    return out


def frame(fig, cfg: ChartConfig, fonts, rect=(0.085, 0.135, 0.875, 0.655),
          grid_axis="y"):
    """Shared editorial frame: background, spines, titles, footer."""
    theme = THEMES[cfg.theme]
    fig.patch.set_facecolor(theme.background)
    ax = fig.add_axes(rect)
    ax.set_facecolor(theme.panel if cfg.theme != "midnight" else "#1B2027")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(theme.grid)
    ax.tick_params(colors=theme.muted, labelsize=10)
    if grid_axis:
        ax.grid(axis=grid_axis, color=theme.grid, lw=1)
        ax.set_axisbelow(True)

    if cfg.title:
        fig.text(0.5, 0.945, shape(cfg.title), ha="center", va="center",
                 fontproperties=fonts["black"], fontsize=24, color=theme.ink)
    if cfg.subtitle:
        fig.text(0.5, 0.890, shape(cfg.subtitle), ha="center", va="center",
                 fontproperties=fonts["regular"], fontsize=12.5, color=theme.muted)
    if cfg.highlight:
        fig.text(0.5, 0.850, shape(cfg.highlight), ha="center", va="center",
                 fontproperties=fonts["bold"], fontsize=11.5, color=theme.groups[0])
    if cfg.footer:
        fig.text(0.5, 0.032, shape(cfg.footer), ha="center", va="center",
                 fontproperties=fonts["regular"], fontsize=10, color=theme.muted)
    return ax


def axis_labels(ax, cfg: ChartConfig, fonts, xlabel="", ylabel=""):
    theme = THEMES[cfg.theme]
    if xlabel:
        ax.set_xlabel(shape(xlabel), fontproperties=fonts["bold"], fontsize=11.5,
                      color=theme.muted, labelpad=8)
    if ylabel:
        ax.set_ylabel(shape(ylabel), fontproperties=fonts["bold"], fontsize=11.5,
                      color=theme.muted, labelpad=8)


def localise_ticks(ax, cfg: ChartConfig, fonts, axis="y", decimals=0):
    theme = THEMES[cfg.theme]
    getter = ax.get_yticks if axis == "y" else ax.get_xticks
    ticks = list(getter())
    # Pin the locator first: matplotlib warns (rightly) when labels are set against a
    # locator that could still move the ticks under them.
    (ax.set_yticks if axis == "y" else ax.set_xticks)(ticks)
    labels = [fmt_number(t, cfg.label_language, decimals=decimals) for t in ticks]
    (ax.set_yticklabels if axis == "y" else ax.set_xticklabels)(
        labels, fontproperties=fonts["regular"], fontsize=10, color=theme.muted)


def series_colors(cfg: ChartConfig, count: int) -> list[str]:
    groups = THEMES[cfg.theme].groups
    return [groups[i % len(groups)] for i in range(count)]
