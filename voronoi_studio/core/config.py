"""Chart configuration shared by the renderers and the GUI."""
from __future__ import annotations

from dataclasses import dataclass, asdict, field


@dataclass
class ChartConfig:
    # what to draw
    chart_type: str = "voronoi"     # voronoi | tornado | marimekko | bump | dumbbell | risk

    # text
    title: str = "Chart title"
    subtitle: str = "Subtitle — unit and year"
    highlight: str = ""
    footer: str = "Source: ..."
    unit: str = ""

    # data semantics
    value_label: str = "Value"
    height_label: str = "Second metric"
    item_language: str = "auto"     # auto | en | fa | both — which item name to draw

    # layout
    domain: str = "circle"          # circle | rounded | rect | hexagon
    quality: str = "normal"         # draft | normal | high | ultra
    seed: int = 0

    # style
    theme: str = "editorial"
    mode: str = "2d"                # 2d | 3d
    show_flags: bool = True
    show_values: bool = True
    show_shares: bool = False
    show_group_labels: bool = True
    show_leaders: bool = True
    show_rank: bool = False         # numbered badge in each cell
    rank_badge_color: str = "#1A1A1A"
    group_label_style: str = "banner"   # banner | arc
    group_label_radius: float = 1.16    # multiple of the frame radius
    max_cells: int = 60             # soft cap; the app warns past this
    label_language: str = "en"      # en | fa  (numerals used in chart labels)
    compact_numbers: bool = False
    hero_first: bool = True         # give the largest item an oversized label
    cell_gap: float = 1.6           # white gap between cells
    group_gap: float = 3.4
    border_color: str = ""          # empty = use the theme background
    text_color: str = ""            # empty = pick automatically per cell
    background_image: str = ""      # optional image drawn behind the chart
    background_image_alpha: float = 0.45

    # 3d
    elevation: float = 30.0         # isometric vertical squash, degrees
    height_mode: str = "uniform"    # uniform | value | sqrt | column
    max_height: float = 26.0
    side_shade: float = 0.72
    show_shadow: bool = True

    # output
    width_in: float = 12.6
    height_in: float = 11.2
    dpi: int = 200

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "ChartConfig":
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in known})
