"""Colour themes for the charts."""
from __future__ import annotations

import colorsys

import matplotlib.colors as mcolors


class Theme:
    def __init__(self, key, label, background, ink, muted, grid, groups, panel="#FFFFFF"):
        self.key = key
        self.label = label
        self.background = background
        self.ink = ink
        self.muted = muted
        self.grid = grid
        self.groups = groups
        self.panel = panel


THEMES = {
    "editorial": Theme(
        "editorial", "کاغذی — سبک نشریات داده‌ای", "#F4EFE4", "#2B2B28", "#6E675C", "#E4DBC8",
        ["#C8452F", "#D9A21B", "#4E7C59", "#7A5C9E", "#2E6E8E", "#B4693C", "#5C6B4A", "#8C3A57"]),
    "midnight": Theme(
        "midnight", "شب — زمینه تیره", "#161A1F", "#F2EFE9", "#A7A093", "#2A3038",
        ["#E4572E", "#F4C22B", "#4FA37A", "#9B7EDE", "#3FA7D6", "#D97A56", "#7FB069", "#E0577E"],
        panel="#1F252C"),
    "slate": Theme(
        "slate", "سنگی — خاکستری روشن", "#F2F3F5", "#1F2933", "#66707A", "#DFE3E8",
        ["#B23A48", "#C98B2E", "#3F7D58", "#5C5D8D", "#2F6C8F", "#8A5A44", "#5B7553", "#9C4368"]),
    "mineral": Theme(
        "mineral", "معدنی — خاکی و گرم", "#F6F1E7", "#2E2A24", "#7A6E5D", "#E6DCC8",
        ["#A6432B", "#C08A2E", "#4F6B4A", "#6B5B8F", "#33697F", "#93542F", "#6E7B4B", "#7C3B52"]),
    "corporate": Theme(
        "corporate", "شرکتی — آبی و خنثی", "#FFFFFF", "#1B2A38", "#5E6E7D", "#E3E8ED",
        ["#1F4E79", "#C0392B", "#2E8B77", "#8E6C3F", "#5B6BA8", "#7A8B99", "#0F6F6C", "#A34A6A"]),
}


def tints(base: str, n: int, lo: float = 0.72, hi: float = 1.34, dark_theme: bool = False):
    """n tints of a base colour, from deep to light (or the reverse on dark themes)."""
    r, g, b = mcolors.to_rgb(base)
    h, light, s = colorsys.rgb_to_hls(r, g, b)
    out = []
    for i in range(n):
        f = lo + (hi - lo) * (i / max(1, n - 1))
        if dark_theme:
            f = hi - (hi - lo) * (i / max(1, n - 1)) * 0.55
        ll = min(0.92, max(0.16, light * f))
        ss = s * (1.0 - 0.20 * i / max(1, n - 1))
        out.append(mcolors.to_hex(colorsys.hls_to_rgb(h, ll, ss)))
    return out


def shade(color: str, factor: float) -> str:
    """Lighten (factor > 1) or darken (factor < 1) a colour."""
    r, g, b = mcolors.to_rgb(color)
    h, light, s = colorsys.rgb_to_hls(r, g, b)
    return mcolors.to_hex(colorsys.hls_to_rgb(h, min(0.97, max(0.03, light * factor)), s))


def readable_text(background: str, dark="#22201C", light="#FFFFFF") -> str:
    r, g, b = mcolors.to_rgb(background)
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return light if luminance < 0.52 else dark
