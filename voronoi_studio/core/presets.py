"""Built-in style presets.

Each preset is a patch applied on top of the current configuration: it changes look
and layout, never the user's own titles or data.
"""
from __future__ import annotations

PRESETS: dict[str, dict] = {
    "global_editorial": {
        "label_en": "Global editorial (reference look)",
        "label_fa": "نشریاتی جهانی (سبک مرجع)",
        "patch": dict(mode="2d", theme="editorial", domain="circle", quality="high",
                      show_flags=True, show_values=True, show_shares=False,
                      show_group_labels=True, show_leaders=True, hero_first=True,
                      show_rank=False, group_label_style="banner",
                      cell_gap=1.6, group_gap=3.4, width_in=12.6, height_in=11.2, dpi=200),
    },
    "global_ranked": {
        "label_en": "Global editorial with rank badges",
        "label_fa": "نشریاتی جهانی با نشان رتبه",
        "patch": dict(mode="2d", theme="editorial", domain="circle", quality="high",
                      show_flags=True, show_values=True, show_shares=False,
                      show_group_labels=True, show_leaders=True, hero_first=True,
                      show_rank=True, group_label_style="arc", group_label_radius=1.14,
                      width_in=12.6, height_in=11.2, dpi=200),
    },
    "global_editorial_shares": {
        "label_en": "Global editorial with shares",
        "label_fa": "نشریاتی جهانی با درصد سهم",
        "patch": dict(mode="2d", theme="editorial", domain="circle", quality="high",
                      show_flags=True, show_values=True, show_shares=True,
                      show_group_labels=True, show_leaders=True, hero_first=True,
                      width_in=12.6, height_in=11.2, dpi=200),
    },
    "isometric_light": {
        "label_en": "Isometric 3D — light",
        "label_fa": "سه‌بعدی ایزومتریک — روشن",
        "patch": dict(mode="3d", theme="editorial", domain="circle", quality="high",
                      height_mode="column", max_height=26.0, elevation=30.0,
                      side_shade=0.72, show_shadow=True, show_leaders=True,
                      width_in=13.5, height_in=9.5, dpi=200),
    },
    "isometric_dark": {
        "label_en": "Isometric 3D — dark",
        "label_fa": "سه‌بعدی ایزومتریک — تیره",
        "patch": dict(mode="3d", theme="midnight", domain="rounded", quality="high",
                      height_mode="value", max_height=30.0, elevation=28.0,
                      side_shade=0.66, show_shadow=True,
                      width_in=13.5, height_in=9.5, dpi=200),
    },
    "corporate_report": {
        "label_en": "Corporate report (white background)",
        "label_fa": "گزارش شرکتی (زمینه سفید)",
        "patch": dict(mode="2d", theme="corporate", domain="rounded", quality="high",
                      show_flags=False, show_values=True, show_shares=True,
                      hero_first=False, cell_gap=1.2, group_gap=2.6,
                      width_in=11.0, height_in=8.5, dpi=220),
    },
    "mineral_hex": {
        "label_en": "Mineral hexagon",
        "label_fa": "شش‌ضلعی معدنی",
        "patch": dict(mode="2d", theme="mineral", domain="hexagon", quality="high",
                      show_flags=True, show_values=True, hero_first=True,
                      width_in=12.0, height_in=11.0, dpi=200),
    },
    "print_poster": {
        "label_en": "Print poster (300 DPI)",
        "label_fa": "پوستر چاپی (۳۰۰ DPI)",
        "patch": dict(mode="2d", theme="slate", domain="circle", quality="ultra",
                      show_flags=True, show_values=True, show_shares=True,
                      width_in=16.0, height_in=14.0, dpi=300),
    },
}


def preset_labels(language: str = "en") -> dict[str, str]:
    key = "label_fa" if language == "fa" else "label_en"
    return {spec[key]: name for name, spec in PRESETS.items()}


def apply_preset(cfg, name: str):
    spec = PRESETS.get(name)
    if not spec:
        return cfg
    for field, value in spec["patch"].items():
        setattr(cfg, field, value)
    return cfg
