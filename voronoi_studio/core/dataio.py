"""Data import/export and the single entry point that turns data into a figure."""
from __future__ import annotations

import json
import os

from matplotlib.figure import Figure

from .config import ChartConfig
from .treemap import DOMAINS, Item, build_layout
from . import render2d, render3d
from .textutil import register_fonts

from .resources import font_dir

FONT_DIR = font_dir()

COLUMN_ALIASES = {
    "name": {"name", "name_en", "nameen", "label", "item", "country",
             "نام", "عنوان", "کشور", "شرح"},
    "name_fa": {"name_fa", "namefa", "name (fa)", "persian", "نام فارسی", "نام_فارسی"},
    "group_fa": {"group_fa", "groupfa", "region_fa", "گروه فارسی", "منطقه فارسی"},
    "flag_image": {"flag_image", "flagimage", "flag_path", "flagfile", "تصویر پرچم",
                   "مسیر پرچم"},
    "value": {"value", "amount", "qty", "quantity", "مقدار", "ارزش", "عدد", "تولید", "ذخیره"},
    "group": {"group", "region", "category", "parent", "گروه", "منطقه", "دسته", "قاره"},
    "iso": {"iso", "code", "country_code", "flag", "کد", "پرچم"},
    "height": {"height", "second", "metric2", "ارتفاع", "شاخص", "شاخص دوم", "رشد"},
    "color": {"color", "colour", "رنگ"},
    "note": {"note", "comment", "یادداشت", "توضیح"},
}

_FONTS = None


def fonts():
    global _FONTS
    if _FONTS is None:
        _FONTS = register_fonts(FONT_DIR)
    return _FONTS


def _match_columns(columns) -> dict:
    out = {}
    lowered = {str(c).strip().lower(): c for c in columns}
    for field, names in COLUMN_ALIASES.items():
        for key, original in lowered.items():
            if key in names:
                out[field] = original
                break
    return out


def read_table(path: str, sheet=0) -> list[Item]:
    """Read items from .xlsx/.xls/.csv. Column names are matched loosely, in
    Persian or English; unmatched files fall back to positional columns."""
    import pandas as pd

    ext = os.path.splitext(path)[1].lower()
    if ext in (".csv", ".txt"):
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path, sheet_name=sheet)

    cols = _match_columns(df.columns)
    if "name" not in cols or "value" not in cols:
        # Positional fallback: first text column is the name, first numeric one the
        # value. Dtype is tested with the pandas helper because recent versions infer
        # StringDtype rather than object for text columns.
        num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        text_cols = [c for c in df.columns if c not in num_cols]
        if not text_cols or not num_cols:
            raise ValueError(
                "No name or value column found. Rename the headers to 'name' and "
                "'value', or use the template from \u201cCreate template\u201d.")
        cols.setdefault("name", text_cols[0])
        cols.setdefault("value", num_cols[0])
        if len(text_cols) > 1:
            cols.setdefault("group", text_cols[1])

    items = []
    for _, row in df.iterrows():
        try:
            value = float(row[cols["value"]])
        except (TypeError, ValueError):
            continue
        if value <= 0:
            continue
        name = str(row[cols["name"]]).strip()
        if not name or name.lower() == "nan":
            continue
        height = None
        if "height" in cols:
            try:
                height = float(row[cols["height"]])
            except (TypeError, ValueError):
                height = None

        def get(field):
            if field not in cols:
                return ""
            v = row[cols[field]]
            return "" if v is None or str(v).lower() == "nan" else str(v).strip()

        items.append(Item(name=name, value=value, group=get("group"), iso=get("iso"),
                          height=height, color=get("color"), note=get("note"),
                          name_fa=get("name_fa"), group_fa=get("group_fa"),
                          flag_image=get("flag_image")))
    if not items:
        raise ValueError("No valid rows found: every row needs a name and a value above zero.")
    return items


def write_template(path: str) -> None:
    """Write a starter workbook the user can fill in."""
    import pandas as pd

    df = pd.DataFrame([
        {"group": "Asia", "group_fa": "آسیا", "name": "China", "name_fa": "چین",
         "value": 40000, "iso": "CN", "height": 36.4},
        {"group": "Asia", "group_fa": "آسیا", "name": "Tajikistan", "name_fa": "تاجیکستان",
         "value": 22000, "iso": "TJ", "height": 20.0},
        {"group": "Asia", "group_fa": "آسیا", "name": "Myanmar", "name_fa": "میانمار",
         "value": 4500, "iso": "MM", "height": 4.1},
        {"group": "Russia & Eurasia", "group_fa": "روسیه و اوراسیا", "name": "Russia",
         "name_fa": "روسیه", "value": 32000, "iso": "RU", "height": 29.1},
        {"group": "Americas", "group_fa": "آمریکا", "name": "Bolivia", "name_fa": "بولیوی",
         "value": 5000, "iso": "BO", "height": 4.5},
        {"group": "Americas", "group_fa": "آمریکا", "name": "Mexico", "name_fa": "مکزیک",
         "value": 600, "iso": "MX", "height": 0.5},
        {"group": "Middle East", "group_fa": "خاورمیانه", "name": "Türkiye",
         "name_fa": "ترکیه", "value": 3000, "iso": "TR", "height": 2.7},
        {"group": "Middle East", "group_fa": "خاورمیانه", "name": "Iran", "name_fa": "ایران",
         "value": 90, "iso": "IR", "height": 0.1},
        {"group": "Oceania", "group_fa": "اقیانوسیه", "name": "Australia",
         "name_fa": "استرالیا", "value": 1300, "iso": "AU", "height": 1.2},
    ])
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="data")
        guide = pd.DataFrame({
            "ستون": ["group", "group_fa", "name", "name_fa", "value", "iso",
                     "height", "color", "flag_image", "note"],
            "توضیح": [
                "گروه یا منطقه (اختیاری) — سلول‌ها را دو سطحی می‌کند",
                "نام فارسی گروه (اختیاری)",
                "نام آیتم (الزامی) — معمولاً انگلیسی",
                "نام فارسی آیتم (اختیاری)",
                "مقدار عددی؛ مساحت سلول با آن متناسب می‌شود (الزامی)",
                "کد دو حرفی کشور برای پرچم، مثل CN یا IR (اختیاری)",
                "شاخص دوم برای ارتفاع در حالت سه‌بعدی (اختیاری)",
                "کد رنگ دلخواه مثل #C8452F برای بازنویسی رنگ خودکار (اختیاری)",
                "مسیر فایل تصویر پرچم واقعی؛ جای پرچم ترسیمی می‌نشیند (اختیاری)",
                "یادداشت آزاد (اختیاری)",
            ]})
        guide.to_excel(writer, index=False, sheet_name="راهنما")


def items_to_records(items: list[Item]) -> list[dict]:
    return [dict(group=i.group, name=i.name, value=i.value, iso=i.iso,
                 height=i.height, color=i.color, note=i.note,
                 name_fa=i.name_fa, group_fa=i.group_fa, flag_image=i.flag_image)
            for i in items]


def records_to_items(records) -> list[Item]:
    out = []
    for r in records:
        try:
            value = float(r.get("value") or 0)
        except (TypeError, ValueError):
            continue
        if value <= 0 or not str(r.get("name") or "").strip():
            continue
        h = r.get("height")
        try:
            h = float(h) if h not in (None, "", "nan") else None
        except (TypeError, ValueError):
            h = None
        out.append(Item(name=str(r["name"]).strip(), value=value,
                        group=str(r.get("group") or "").strip(),
                        iso=str(r.get("iso") or "").strip(),
                        height=h, color=str(r.get("color") or "").strip(),
                        note=str(r.get("note") or "").strip(),
                        name_fa=str(r.get("name_fa") or "").strip(),
                        group_fa=str(r.get("group_fa") or "").strip(),
                        flag_image=str(r.get("flag_image") or "").strip()))
    return out


def save_project(path: str, items: list[Item], cfg: ChartConfig) -> None:
    payload = {"version": 1, "config": cfg.to_dict(), "items": items_to_records(items)}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def load_project(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    return records_to_items(payload.get("items", [])), ChartConfig.from_dict(payload.get("config", {}))


def make_domain(cfg: ChartConfig):
    builder = DOMAINS.get(cfg.domain, DOMAINS["circle"])
    if cfg.domain == "rect":
        return builder(220, 150)
    if cfg.domain == "rounded":
        return builder(210, 150, 20)
    return builder()


def compute_layout(items: list[Item], cfg: ChartConfig, progress=None):
    """Solve the treemap only. Safe to call from a worker thread."""
    return build_layout(items, make_domain(cfg), quality=cfg.quality, seed=cfg.seed,
                        progress=progress)


def draw_layout(result, cfg: ChartConfig, fig: Figure) -> Figure:
    """Draw an already-solved layout onto a figure. Fast; call on the GUI thread."""
    fig.clear()
    renderer = render3d if cfg.mode == "3d" else render2d
    renderer.render(result, cfg, fig, fonts())
    return fig


def layout_key(items: list[Item], cfg: ChartConfig) -> tuple:
    """Anything that changes this tuple requires a fresh solve; everything else is style."""
    data = tuple((i.group, i.name, round(float(i.value), 9)) for i in items)
    return (data, cfg.domain, cfg.quality, cfg.seed)


def build_figure(items: list[Item], cfg: ChartConfig, fig: Figure | None = None,
                 progress=None):
    """Lay the data out and draw it. Returns (figure, layout result)."""
    if fig is None:
        fig = Figure(figsize=(cfg.width_in, cfg.height_in), dpi=cfg.dpi)
    result = compute_layout(items, cfg, progress=progress)
    draw_layout(result, cfg, fig)
    return fig, result


def draw_chart(rows: list[dict], cfg: ChartConfig, fig: Figure | None = None):
    """Draw any registered chart type from the generic row table."""
    from .charts import get

    chart = get(cfg.chart_type)
    if fig is None:
        fig = Figure(figsize=(cfg.width_in, cfg.height_in), dpi=cfg.dpi)
    fig.clear()
    result = chart.render(rows, cfg, fig, fonts())
    return fig, result
