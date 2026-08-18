"""Chart registry. Importing this module registers every available chart type."""
from __future__ import annotations

from ..config import ChartConfig
from .base import REGISTRY, ChartType, Column, NUMBER, TEXT, num, register, text_of

VORONOI_COLUMNS = [
    Column("group", "Group / region", "گروه / منطقه", TEXT, width=150),
    Column("group_fa", "Group (Persian)", "گروه (فارسی)", TEXT, width=150),
    Column("name", "Name", "نام", TEXT, required=True, width=150),
    Column("name_fa", "Name (Persian)", "نام (فارسی)", TEXT, width=150),
    Column("value", "Value", "مقدار", NUMBER, required=True),
    Column("iso", "Flag code", "کد پرچم", TEXT, width=90),
    Column("height", "Second metric", "شاخص دوم", NUMBER),
    Column("color", "Colour", "رنگ", TEXT, width=90),
]

VORONOI_SAMPLE = [
    dict(group="Asia", group_fa="آسیا", name="China", name_fa="چین",
         value=40000, iso="CN", height=36.4, color=""),
    dict(group="Asia", group_fa="آسیا", name="Tajikistan", name_fa="تاجیکستان",
         value=22000, iso="TJ", height=20.0, color=""),
    dict(group="Asia", group_fa="آسیا", name="Myanmar", name_fa="میانمار",
         value=4500, iso="MM", height=4.1, color=""),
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


def rows_to_items(rows):
    """Voronoi keeps its own Item type; convert the generic table into it."""
    from ..treemap import Item

    items = []
    for row in rows:
        name = text_of(row, "name")
        value = num(row, "value")
        if not name or value <= 0:
            continue
        raw_height = text_of(row, "height")
        items.append(Item(
            name=name, value=value, group=text_of(row, "group"),
            iso=text_of(row, "iso"), color=text_of(row, "color"),
            name_fa=text_of(row, "name_fa"), group_fa=text_of(row, "group_fa"),
            flag_image=text_of(row, "flag_image"),
            height=num(row, "height") if raw_height else None))
    return items


def _render_voronoi(rows, cfg: ChartConfig, fig, fonts):
    from ..dataio import compute_layout
    from .. import render2d, render3d

    items = rows_to_items(rows)
    if not items:
        fig.patch.set_facecolor("#F4EFE4")
        return
    result = compute_layout(items, cfg)
    renderer = render3d if cfg.mode == "3d" else render2d
    renderer.render(result, cfg, fig, fonts)
    return result


register(ChartType(
    key="voronoi",
    label_en="Voronoi treemap",
    label_fa="نمودار وُرونوی",
    hint_en="Irregular cells packed into a frame, each cell's area proportional to its "
            "value. Add a group column for a two-level chart.",
    hint_fa="سلول‌های نامنظم درون یک قاب که مساحت هر کدام با مقدارش متناسب است. "
            "ستون گروه را پر کنید تا نمودار دوسطحی شود.",
    columns=VORONOI_COLUMNS,
    sample=VORONOI_SAMPLE,
    render=_render_voronoi,
    supports_3d=True,
    supports_groups=True,
    default_size=(12.6, 11.2),
))

from . import bump, dumbbell, marimekko, risk, tornado          # noqa: E402,F401

ORDER = ["voronoi", "tornado", "marimekko", "bump", "dumbbell", "risk"]


def chart_types() -> list[ChartType]:
    return [REGISTRY[k] for k in ORDER if k in REGISTRY]


def get(key: str) -> ChartType:
    return REGISTRY.get(key, REGISTRY["voronoi"])
