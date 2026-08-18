"""Render the showcase images used by the README.

    python tools/make_showcase.py

Writes PNGs into docs/images/. Everything comes from the app's own engine and the
built-in sample data, so the pictures always match what a new user sees on first run.
"""
from __future__ import annotations

import os
import sys

import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from voronoi_studio.core import charts as registry          # noqa: E402
from voronoi_studio.core.config import ChartConfig          # noqa: E402
from voronoi_studio.core.dataio import draw_chart           # noqa: E402
from voronoi_studio.core.presets import apply_preset        # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "images")

PERSIAN_SAMPLE = [
    dict(group="Asia", group_fa="آسیا", name="China", name_fa="چین", value=40000,
         iso="CN", height=36.4, color=""),
    dict(group="Asia", group_fa="آسیا", name="Tajikistan", name_fa="تاجیکستان",
         value=22000, iso="TJ", height=20.0, color=""),
    dict(group="Asia", group_fa="آسیا", name="Myanmar", name_fa="میانمار", value=4500,
         iso="MM", height=4.1, color=""),
    dict(group="Asia", group_fa="آسیا", name="Kazakhstan", name_fa="قزاقستان",
         value=800, iso="KZ", height=0.7, color=""),
    dict(group="Russia & Eurasia", group_fa="روسیه و اوراسیا", name="Russia",
         name_fa="روسیه", value=32000, iso="RU", height=29.1, color=""),
    dict(group="Americas", group_fa="آمریکا", name="Bolivia", name_fa="بولیوی",
         value=5000, iso="BO", height=4.5, color=""),
    dict(group="Americas", group_fa="آمریکا", name="Mexico", name_fa="مکزیک",
         value=600, iso="MX", height=0.5, color=""),
    dict(group="Middle East", group_fa="خاورمیانه", name="Türkiye", name_fa="ترکیه",
         value=3000, iso="TR", height=2.7, color=""),
    dict(group="Middle East", group_fa="خاورمیانه", name="Iran", name_fa="ایران",
         value=90, iso="IR", height=0.1, color=""),
    dict(group="Oceania", group_fa="اقیانوسیه", name="Australia", name_fa="استرالیا",
         value=1300, iso="AU", height=1.2, color=""),
]

SHOTS = [
    dict(file="voronoi-2d.png", chart="voronoi", preset="global_editorial",
         title="Global Antimony Mine Production",
         subtitle="2025 estimate — tonnes of contained metal",
         highlight="World total 110,000 t", unit="tonnes, 2025",
         footer="Source: USGS Mineral Commodity Summaries 2026"),
    dict(file="voronoi-ranked.png", chart="voronoi", preset="global_ranked",
         title="Global Antimony Mine Production",
         subtitle="Ranked, with arc group labels",
         highlight="Top three hold 85% of world output", unit="tonnes, 2025",
         footer="Source: USGS Mineral Commodity Summaries 2026"),
    dict(file="voronoi-3d.png", chart="voronoi", preset="isometric_light",
         title="Production and Reserve Life",
         subtitle="Area = 2025 production · Height = second metric",
         highlight="Two variables in one chart", unit="tonnes, 2025",
         footer="Isometric mode with the height taken from a second column"),
    dict(file="voronoi-persian.png", chart="voronoi", preset="global_editorial",
         rows=PERSIAN_SAMPLE, language="fa", item_language="fa",
         title="تولید معدنی آنتیموان جهان",
         subtitle="برآورد سال ۲۰۲۵ — تن محتوای فلز",
         highlight="جمع جهانی ۱۱۰٬۰۰۰ تن", unit="تن در سال ۲۰۲۵",
         footer="منبع: USGS Mineral Commodity Summaries 2026"),
    dict(file="tornado.png", chart="tornado",
         title="NPV Sensitivity", subtitle="Effect of each driver on a $240M base case",
         unit="Change in NPV (US$ million)",
         footer="The three drivers worth studying further sit at the top"),
    dict(file="marimekko.png", chart="marimekko",
         title="Antimony Demand by Producer and End Use",
         subtitle="Column width = output · Segment height = internal mix",
         unit="Share within column (%)",
         footer="Every rectangle's area equals its value"),
    dict(file="bump.png", chart="bump",
         title="Producer Ranking, 2021–2025",
         subtitle="Who climbed and who slipped", unit="World rank",
         footer="Values are converted to a rank for each period"),
    dict(file="dumbbell.png", chart="dumbbell",
         title="China Domestic vs European Price",
         subtitle="Antimony ingot 99.65%, US$ per tonne", unit="US$ per tonne",
         footer="The gap is the message: a structural spread, not a blip"),
    dict(file="risk.png", chart="risk",
         title="Project Risk Register",
         subtitle="Probability × impact, bubble sized by money at risk",
         unit="Bubble value: US$ million exposed",
         footer="What a plain colour matrix never tells you"),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    for shot in SHOTS:
        chart = registry.get(shot["chart"])
        cfg = ChartConfig(chart_type=chart.key, quality="high",
                          label_language=shot.get("language", "en"),
                          item_language=shot.get("item_language", "auto"))
        if shot.get("preset"):
            apply_preset(cfg, shot["preset"])
            cfg.quality = "high"
        cfg.title = shot["title"]
        cfg.subtitle = shot["subtitle"]
        cfg.highlight = shot.get("highlight", "")
        cfg.footer = shot["footer"]
        cfg.unit = shot.get("unit", "")
        cfg.label_language = shot.get("language", "en")
        cfg.item_language = shot.get("item_language", "auto")
        if chart.key != "voronoi":
            cfg.width_in, cfg.height_in = chart.default_size
        cfg.dpi = 150

        rows = shot.get("rows") or chart.sample
        fig, _ = draw_chart(rows, cfg)
        path = os.path.join(OUT, shot["file"])
        fig.savefig(path, facecolor=fig.get_facecolor(), dpi=cfg.dpi)
        print("wrote", os.path.relpath(path))


if __name__ == "__main__":
    main()
