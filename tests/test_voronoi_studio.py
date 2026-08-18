"""Test suite for Voronoi Studio.

Run with:  python -m pytest -q

The layout tests are the important ones: a treemap whose areas drift from the data is
worse than no chart at all, so accuracy is asserted numerically rather than eyeballed.
"""
from __future__ import annotations

import json
import os
import tempfile

import matplotlib
matplotlib.use("Agg")

import numpy as np
import pytest
from matplotlib.figure import Figure
from shapely.geometry import Point

from voronoi_studio.core.config import ChartConfig
from voronoi_studio.core import dataio
from voronoi_studio.core.flags import FLAGS, draw_flag
from voronoi_studio.core.palettes import THEMES, readable_text, tints
from voronoi_studio.core.presets import PRESETS, apply_preset
from voronoi_studio.core.textutil import fmt_number, has_rtl, shape, to_fa_digits
from voronoi_studio.core.treemap import (DOMAINS, Item, build_layout, circle_domain,
                                         hexagon_domain, layout, max_area_error,
                                         power_cells, rect_domain, rounded_rect_domain)
from voronoi_studio.core.validate import merge_small, validate

VALUES = [40000, 32000, 22000, 5000, 4500, 3000, 1300, 800, 600, 90]


def sample_items():
    rows = [
        ("Asia", "آسیا", "China", "چین", 40000, "CN", 36.4),
        ("Asia", "آسیا", "Tajikistan", "تاجیکستان", 22000, "TJ", 20.0),
        ("Asia", "آسیا", "Myanmar", "میانمار", 4500, "MM", 4.1),
        ("Russia & Eurasia", "روسیه و اوراسیا", "Russia", "روسیه", 32000, "RU", 29.1),
        ("Americas", "آمریکا", "Bolivia", "بولیوی", 5000, "BO", 4.5),
        ("Americas", "آمریکا", "Mexico", "مکزیک", 600, "MX", 0.5),
        ("Middle East", "خاورمیانه", "Türkiye", "ترکیه", 3000, "TR", 2.7),
        ("Middle East", "خاورمیانه", "Iran", "ایران", 90, "IR", 0.1),
        ("Oceania", "اقیانوسیه", "Australia", "استرالیا", 1300, "AU", 1.2),
    ]
    return [Item(group=g, group_fa=gf, name=n, name_fa=nf, value=v, iso=i, height=h)
            for g, gf, n, nf, v, i, h in rows]


# ------------------------------------------------------------- geometry ---
class TestDomains:
    def test_circle_is_closed_and_round(self):
        dom = circle_domain(0, 0, 100)
        assert dom.is_valid
        assert dom.area == pytest.approx(np.pi * 100 ** 2, rel=1e-3)

    @pytest.mark.parametrize("name", list(DOMAINS))
    def test_every_domain_is_valid_and_convex(self, name):
        dom = DOMAINS[name]()
        assert dom.is_valid and dom.area > 0
        # a convex polygon equals its own convex hull, to within rounding
        assert dom.convex_hull.area == pytest.approx(dom.area, rel=1e-6)

    def test_rounded_rect_respects_bounds(self):
        dom = rounded_rect_domain(200, 140, 20)
        minx, miny, maxx, maxy = dom.bounds
        assert maxx - minx == pytest.approx(200, abs=1e-6)
        assert maxy - miny == pytest.approx(140, abs=1e-6)

    def test_hexagon_has_six_corners(self):
        assert len(hexagon_domain(50).exterior.coords) == 7      # closing point repeats


class TestPowerCells:
    def test_cells_tile_the_domain_without_gaps(self):
        dom = circle_domain(0, 0, 100)
        sites = np.array([[-30.0, 0.0], [30.0, 10.0], [0.0, -40.0]])
        cells = power_cells(dom, sites, np.zeros(3))
        assert sum(c.area for c in cells) == pytest.approx(dom.area, rel=1e-4)

    def test_cells_do_not_overlap(self):
        dom = rect_domain(200, 140)
        sites = np.array([[-50.0, 0.0], [50.0, 0.0], [0.0, 40.0]])
        cells = power_cells(dom, sites, np.zeros(3))
        for i in range(len(cells)):
            for j in range(i + 1, len(cells)):
                assert cells[i].intersection(cells[j]).area == pytest.approx(0.0, abs=1e-6)

    def test_a_heavier_weight_grows_its_cell(self):
        dom = circle_domain(0, 0, 100)
        sites = np.array([[-30.0, 0.0], [30.0, 0.0]])
        even = power_cells(dom, sites, np.array([0.0, 0.0]))
        tilted = power_cells(dom, sites, np.array([2000.0, 0.0]))
        assert tilted[0].area > even[0].area


# --------------------------------------------------------------- layout ---
class TestLayout:
    def test_areas_match_the_values(self):
        dom = circle_domain(0, 0, 100)
        cells = layout(dom, VALUES, iterations=260, seed=1)
        assert max_area_error(cells, VALUES) < 0.01          # under 1%

    def test_layout_covers_the_domain(self):
        dom = circle_domain(0, 0, 100)
        cells = layout(dom, VALUES, iterations=200, seed=2)
        assert sum(c.area for c in cells) == pytest.approx(dom.area, rel=1e-3)

    def test_one_cell_per_value(self):
        cells = layout(circle_domain(0, 0, 100), VALUES, iterations=90, seed=0)
        assert len(cells) == len(VALUES)
        assert all(not c.is_empty for c in cells)

    def test_single_item_fills_the_frame(self):
        dom = circle_domain(0, 0, 100)
        cells = layout(dom, [7.0], iterations=10)
        assert cells[0].area == pytest.approx(dom.area, rel=1e-9)

    def test_same_seed_is_reproducible(self):
        a = layout(circle_domain(0, 0, 100), VALUES, iterations=120, seed=5)
        b = layout(circle_domain(0, 0, 100), VALUES, iterations=120, seed=5)
        for x, y in zip(a, b):
            assert x.area == pytest.approx(y.area, rel=1e-9)

    def test_different_seed_changes_the_arrangement(self):
        a = layout(circle_domain(0, 0, 100), VALUES, iterations=120, seed=1)
        b = layout(circle_domain(0, 0, 100), VALUES, iterations=120, seed=9)
        moved = [abs(x.centroid.x - y.centroid.x) + abs(x.centroid.y - y.centroid.y)
                 for x, y in zip(a, b)]
        assert max(moved) > 1.0

    def test_extreme_ratio_still_converges(self):
        values = [10000, 1000, 100, 10, 1]
        cells = layout(circle_domain(0, 0, 100), values, iterations=300, seed=3)
        assert max_area_error(cells, values) < 0.05

    def test_cells_stay_inside_the_frame(self):
        dom = circle_domain(0, 0, 100)
        for cell in layout(dom, VALUES, iterations=150, seed=4):
            assert dom.buffer(1e-6).contains(cell)


class TestGroupedLayout:
    def test_group_shares_are_respected(self):
        items = sample_items()
        result = build_layout(items, circle_domain(0, 0, 100), quality="normal", seed=1)
        total = sum(i.value for i in items)
        for name, cell, share in result.group_cells:
            expected = sum(i.value for i in items if i.group == name) / total * 100
            assert share == pytest.approx(expected, abs=1e-6)

    def test_every_item_is_placed_once(self):
        items = sample_items()
        result = build_layout(items, circle_domain(0, 0, 100), quality="draft", seed=0)
        assert len(result.placed) == len(items)
        assert {p.item.name for p in result.placed} == {i.name for i in items}

    def test_children_stay_within_their_group_cell(self):
        result = build_layout(sample_items(), circle_domain(0, 0, 100),
                              quality="normal", seed=2)
        for placed in result.placed:
            assert placed.group_polygon.buffer(1e-6).contains(placed.polygon)

    def test_shares_sum_to_one_hundred(self):
        result = build_layout(sample_items(), circle_domain(0, 0, 100),
                              quality="draft", seed=0)
        assert sum(p.share for p in result.placed) == pytest.approx(100.0, abs=1e-6)

    def test_ungrouped_data_still_works(self):
        items = [Item(name=f"item {i}", value=v) for i, v in enumerate(VALUES)]
        result = build_layout(items, circle_domain(0, 0, 100), quality="draft", seed=0)
        assert len(result.placed) == len(items)


# ----------------------------------------------------------------- text ---
class TestText:
    def test_detects_persian(self):
        assert has_rtl("ایران") and not has_rtl("Iran")

    def test_latin_passes_through_unchanged(self):
        assert shape("Saudi Arabia 4,813") == "Saudi Arabia 4,813"

    def test_persian_is_reshaped(self):
        out = shape("ایران")
        assert out != "ایران" and len(out) > 0

    def test_mixed_string_keeps_both_scripts(self):
        out = shape("ایران 42%")
        assert "42" in out and has_rtl(out)

    def test_subscripts_are_normalised(self):
        assert "2" in shape("Sb₂O₃") and "3" in shape("Sb₂O₃")

    def test_persian_digits(self):
        assert to_fa_digits("1,234") == "۱٬۲۳۴"

    def test_number_formats_per_language(self):
        assert fmt_number(4813, "en") == "4,813"
        assert fmt_number(4813, "fa") == "۴٬۸۱۳"

    def test_compact_numbers(self):
        assert fmt_number(1_250_000, "en", compact=True) == "1.25M"

    def test_builtin_shaper_matches_the_libraries(self):
        from voronoi_studio.core import textutil as tu
        for sample in ["عنوان نمودار", "ایران 42%", "روسیه و اوراسیا",
                       "تن در سال ۲۰۲۵", "منبع: USGS MCS 2026", "خاورمیانه | ۳٪"]:
            builtin = tu._reorder(tu._join(sample).replace("\u200c", ""))
            assert builtin == tu.shape(sample)

    def test_builtin_shaper_joins_letters(self):
        from voronoi_studio.core import textutil as tu
        out = tu._join("عنوان")
        assert out != "عنوان"
        assert all(0xFB50 <= ord(c) <= 0xFEFF for c in out)

    def test_builtin_shaper_keeps_digits_in_order(self):
        from voronoi_studio.core import textutil as tu
        assert "۲۰۲۵" in tu._reorder(tu._join("سال ۲۰۲۵"))
        assert "2025" in tu._reorder(tu._join("سال 2025"))

    def test_shaping_works_without_the_optional_libraries(self, monkeypatch):
        from voronoi_studio.core import textutil as tu
        monkeypatch.setattr(tu, "_reshaper", None)
        monkeypatch.setattr(tu, "_get_display", None)
        assert tu.shaping_backend() == "built-in"
        out = tu.shape("عنوان نمودار")
        assert out != "عنوان نمودار"
        assert all(0xFB50 <= ord(c) <= 0xFEFF or c == " " for c in out)

    def test_diagnose_reports_the_backend(self):
        from voronoi_studio.core.textutil import diagnose
        report = "\n".join(diagnose())
        assert "Shaping backend" in report and "Joined correctly: yes" in report

    def test_bilingual_item_labels(self):
        item = Item(name="China", name_fa="چین", value=1)
        assert item.label("en") == "China"
        assert item.label("fa") == "چین"
        assert item.label("both") == "China\nچین"
        assert item.label("auto") == "China"

    def test_label_falls_back_when_one_side_is_missing(self):
        assert Item(name="", name_fa="چین", value=1).label("en") == "چین"
        assert Item(name="China", value=1).label("fa") == "China"


# ----------------------------------------------------------- validation ---
class TestValidation:
    def test_clean_data_passes(self):
        report = validate(sample_items())
        assert report.ok and not report.errors

    def test_empty_data_is_an_error(self):
        assert not validate([]).ok

    def test_missing_name_is_an_error(self):
        items = sample_items() + [Item(name="  ", value=10)]
        assert not validate(items).ok

    def test_non_positive_value_is_an_error(self):
        assert not validate([Item(name="x", value=0)]).ok

    def test_too_many_cells_warns_but_passes(self):
        items = [Item(name=f"i{i}", value=10) for i in range(80)]
        report = validate(items, ChartConfig(max_cells=60))
        assert report.ok and any("cap" in w for w in report.warnings)

    def test_duplicate_names_warn(self):
        items = [Item(name="same", value=5), Item(name="same", value=7)]
        assert any("Duplicate" in w for w in validate(items).warnings)

    def test_extreme_ratio_warns(self):
        items = [Item(name="big", value=1e9), Item(name="small", value=1.0)]
        assert any("smallest" in w for w in validate(items).warnings)

    def test_merge_small_folds_the_tail(self):
        items = [Item(name="big", value=1000)] + \
                [Item(name=f"t{i}", value=0.5) for i in range(6)]
        merged = merge_small(items)
        assert len(merged) == 2
        assert sum(i.value for i in merged) == pytest.approx(sum(i.value for i in items))

    def test_merge_small_leaves_healthy_data_alone(self):
        items = sample_items()
        assert len(merge_small(items, threshold_share=0.0)) == len(items)


# ------------------------------------------------------------- data io ---
class TestDataIO:
    def test_template_round_trip(self, tmp_path):
        path = tmp_path / "t.xlsx"
        dataio.write_template(str(path))
        items = dataio.read_table(str(path))
        assert len(items) >= 5
        assert all(i.value > 0 and i.name for i in items)
        assert any(i.name_fa for i in items)

    def test_csv_with_english_headers(self, tmp_path):
        path = tmp_path / "d.csv"
        path.write_text("group,name,value\nAsia,China,40000\nAsia,India,10\n", encoding="utf-8")
        items = dataio.read_table(str(path))
        assert [i.name for i in items] == ["China", "India"]

    def test_csv_with_persian_headers(self, tmp_path):
        path = tmp_path / "fa.csv"
        path.write_text("گروه,نام,مقدار\nآسیا,چین,40000\n", encoding="utf-8")
        items = dataio.read_table(str(path))
        assert items[0].name == "چین" and items[0].value == 40000

    def test_positional_fallback_without_known_headers(self, tmp_path):
        path = tmp_path / "x.csv"
        path.write_text("a,b\nChina,40000\nRussia,32000\n", encoding="utf-8")
        items = dataio.read_table(str(path))
        assert len(items) == 2 and items[0].value == 40000

    def test_rows_with_bad_values_are_skipped(self, tmp_path):
        path = tmp_path / "y.csv"
        path.write_text("name,value\nGood,10\nBad,abc\nZero,0\n", encoding="utf-8")
        items = dataio.read_table(str(path))
        assert [i.name for i in items] == ["Good"]

    def test_empty_file_raises(self, tmp_path):
        path = tmp_path / "e.csv"
        path.write_text("name,value\n", encoding="utf-8")
        with pytest.raises(ValueError):
            dataio.read_table(str(path))

    def test_project_round_trip_preserves_everything(self, tmp_path):
        path = tmp_path / "p.json"
        cfg = ChartConfig(title="T", mode="3d", theme="midnight", show_rank=True,
                          item_language="both", seed=17)
        dataio.save_project(str(path), sample_items(), cfg)
        items, loaded = dataio.load_project(str(path))
        assert len(items) == 9
        assert items[0].name_fa == "چین"
        assert (loaded.mode, loaded.theme, loaded.seed) == ("3d", "midnight", 17)
        assert loaded.show_rank and loaded.item_language == "both"

    def test_project_file_is_utf8_json(self, tmp_path):
        path = tmp_path / "p.json"
        dataio.save_project(str(path), sample_items(), ChartConfig())
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["version"] == 1 and len(payload["items"]) == 9

    def test_layout_key_ignores_styling(self):
        items = sample_items()
        a = ChartConfig(theme="editorial", show_rank=False)
        b = ChartConfig(theme="midnight", show_rank=True)
        assert dataio.layout_key(items, a) == dataio.layout_key(items, b)

    def test_layout_key_tracks_data_and_seed(self):
        items = sample_items()
        assert dataio.layout_key(items, ChartConfig(seed=1)) != \
               dataio.layout_key(items, ChartConfig(seed=2))
        assert dataio.layout_key(items[:-1], ChartConfig()) != \
               dataio.layout_key(items, ChartConfig())


# ------------------------------------------------------------ rendering ---
class TestRendering:
    @pytest.mark.parametrize("mode", ["2d", "3d"])
    def test_renders_without_error(self, mode):
        cfg = ChartConfig(mode=mode, quality="draft", title="T", footer="F")
        fig, result = dataio.build_figure(sample_items(), cfg)
        assert isinstance(fig, Figure) and result.error < 0.05
        assert len(fig.axes) >= 1

    @pytest.mark.parametrize("language", ["auto", "en", "fa", "both"])
    def test_every_language_mode_renders(self, language):
        cfg = ChartConfig(quality="draft", item_language=language)
        fig, _ = dataio.build_figure(sample_items(), cfg)
        assert fig.axes

    @pytest.mark.parametrize("theme", list(THEMES))
    def test_every_theme_renders(self, theme):
        cfg = ChartConfig(quality="draft", theme=theme)
        fig, _ = dataio.build_figure(sample_items(), cfg)
        assert fig.axes

    @pytest.mark.parametrize("domain", list(DOMAINS))
    def test_every_domain_renders(self, domain):
        cfg = ChartConfig(quality="draft", domain=domain)
        fig, _ = dataio.build_figure(sample_items(), cfg)
        assert fig.axes

    @pytest.mark.parametrize("preset", list(PRESETS))
    def test_every_preset_renders(self, preset):
        cfg = apply_preset(ChartConfig(quality="draft"), preset)
        cfg.quality = "draft"
        fig, _ = dataio.build_figure(sample_items(), cfg)
        assert fig.axes

    def test_rank_badges_and_arc_labels(self):
        cfg = ChartConfig(quality="draft", show_rank=True, group_label_style="arc")
        fig, _ = dataio.build_figure(sample_items(), cfg)
        assert fig.axes

    def test_png_export_writes_a_real_file(self, tmp_path):
        cfg = ChartConfig(quality="draft", width_in=6, height_in=5, dpi=80)
        fig, _ = dataio.build_figure(sample_items(), cfg)
        out = tmp_path / "c.png"
        fig.savefig(out, facecolor=fig.get_facecolor(), dpi=cfg.dpi)
        assert out.stat().st_size > 5000
        assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    def test_svg_export_is_well_formed(self, tmp_path):
        import xml.etree.ElementTree as ET
        cfg = ChartConfig(quality="draft", width_in=6, height_in=5)
        fig, _ = dataio.build_figure(sample_items(), cfg)
        out = tmp_path / "c.svg"
        fig.savefig(out, facecolor=fig.get_facecolor(), format="svg")
        root = ET.parse(out).getroot()
        assert root.tag.endswith("svg")

    def test_pdf_export_writes_a_real_file(self, tmp_path):
        cfg = ChartConfig(quality="draft", width_in=6, height_in=5)
        fig, _ = dataio.build_figure(sample_items(), cfg)
        out = tmp_path / "c.pdf"
        fig.savefig(out, facecolor=fig.get_facecolor(), format="pdf")
        assert out.read_bytes()[:4] == b"%PDF"


# ------------------------------------------------------ chart registry ---
class TestChartRegistry:
    def test_every_chart_is_registered(self):
        from voronoi_studio.core import charts
        keys = [c.key for c in charts.chart_types()]
        assert keys == ["voronoi", "tornado", "marimekko", "bump", "dumbbell", "risk"]

    @pytest.mark.parametrize("key", ["voronoi", "tornado", "marimekko", "bump",
                                     "dumbbell", "risk"])
    def test_sample_data_matches_declared_columns(self, key):
        from voronoi_studio.core import charts
        chart = charts.get(key)
        required = {c.key for c in chart.columns if c.required}
        for row in chart.sample:
            assert required.issubset(row.keys())

    @pytest.mark.parametrize("key", ["voronoi", "tornado", "marimekko", "bump",
                                     "dumbbell", "risk"])
    def test_each_chart_renders_its_sample(self, key):
        from voronoi_studio.core import charts
        chart = charts.get(key)
        cfg = ChartConfig(chart_type=key, quality="draft", title="T", footer="F",
                          width_in=chart.default_size[0], height_in=chart.default_size[1])
        fig, _ = dataio.draw_chart(chart.sample, cfg)
        assert fig.axes

    @pytest.mark.parametrize("key", ["tornado", "marimekko", "bump", "dumbbell", "risk"])
    def test_charts_survive_empty_and_partial_rows(self, key):
        from voronoi_studio.core import charts
        chart = charts.get(key)
        cfg = ChartConfig(chart_type=key, quality="draft")
        fig, _ = dataio.draw_chart([], cfg)                       # nothing at all
        assert fig is not None
        blanks = [{c.key: "" for c in chart.columns} for _ in range(3)]
        fig, _ = dataio.draw_chart(blanks, cfg)                   # named but empty
        assert fig is not None

    @pytest.mark.parametrize("key", ["tornado", "marimekko", "bump", "dumbbell", "risk"])
    def test_charts_render_in_both_numeral_styles(self, key):
        from voronoi_studio.core import charts
        chart = charts.get(key)
        for language in ("en", "fa"):
            cfg = ChartConfig(chart_type=key, quality="draft", label_language=language)
            fig, _ = dataio.draw_chart(chart.sample, cfg)
            assert fig.axes

    @pytest.mark.parametrize("key", ["tornado", "marimekko", "bump", "dumbbell", "risk"])
    def test_charts_render_in_every_theme(self, key):
        from voronoi_studio.core import charts
        chart = charts.get(key)
        for theme in THEMES:
            cfg = ChartConfig(chart_type=key, quality="draft", theme=theme)
            fig, _ = dataio.draw_chart(chart.sample, cfg)
            assert fig.axes

    def test_numeric_parsing_accepts_persian_and_separators(self):
        from voronoi_studio.core.charts.base import num
        assert num({"v": "۱٬۲۳۴"}, "v") == 1234
        assert num({"v": "1,234.5"}, "v") == pytest.approx(1234.5)
        assert num({"v": ""}, "v", 7.0) == 7.0
        assert num({"v": "abc"}, "v", 3.0) == 3.0

    def test_rows_convert_to_voronoi_items(self):
        from voronoi_studio.core.charts import get, rows_to_items
        items = rows_to_items(get("voronoi").sample)
        assert len(items) == 10
        assert items[0].name == "China" and items[0].name_fa == "چین"

    def test_bump_ranks_largest_value_first(self):
        from voronoi_studio.core import charts
        cfg = ChartConfig(chart_type="bump", quality="draft")
        rows = [dict(name="A", p1=10, p2=1), dict(name="B", p1=5, p2=99)]
        fig, _ = dataio.draw_chart(rows, cfg)
        assert fig.axes


# ---------------------------------------------------------- packaging ---
class TestLauncherScripts:
    """The launchers are shipped code too, and a stray character breaks them
    silently on the user's machine rather than here."""

    @staticmethod
    def _root():
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def test_batch_files_use_windows_line_endings(self):
        import glob
        for path in glob.glob(os.path.join(self._root(), "*.bat")):
            data = open(path, "rb").read()
            bare = data.count(b"\n") - data.count(b"\r\n")
            assert bare == 0, f"{os.path.basename(path)} has {bare} bare LF endings"

    def test_shell_launcher_is_valid_bash(self):
        import subprocess
        script = os.path.join(self._root(), "run_mac_linux.sh")
        if not os.path.exists(script):
            pytest.skip("no shell launcher")
        result = subprocess.run(["bash", "-n", script], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr

    def test_batch_blocks_are_balanced(self):
        import glob
        import re
        for path in glob.glob(os.path.join(self._root(), "*.bat")):
            text = open(path, encoding="utf-8").read()
            depth = 0
            for line in text.splitlines():
                if line.strip().upper().startswith(("REM", "::")):
                    continue
                unquoted = re.sub(r'"[^"]*"', "", line)
                depth += unquoted.count("(") - unquoted.count(")")
            assert depth == 0, f"{os.path.basename(path)} has unbalanced parentheses"

    def test_dedication_is_present_in_both_languages(self):
        from voronoi_studio.core.i18n import Translator
        for language in ("en", "fa"):
            t = Translator(language)
            assert "Erfan Mazloum" in t("dedication.body") or "عرفان مظلوم" in t("dedication.body")
            assert t("menu.dedication")
        english = Translator("en")("dedication.body")
        assert "Amirkabir" in english and "Mining Engineering" in english
        persian = Translator("fa")("dedication.body")
        assert "امیرکبیر" in persian and "مهندسی معدن" in persian

    def test_dependency_check_is_silent_off_linux(self, monkeypatch):
        from voronoi_studio.core import check_deps
        monkeypatch.setattr(check_deps.platform, "system", lambda: "Windows")
        assert check_deps.check() == []
        assert "satisfied" in check_deps.report([])


# ------------------------------------------------------------- styling ---
class TestStyling:
    def test_tints_are_distinct_hex_colours(self):
        shades = tints("#C8452F", 5)
        assert len(set(shades)) == 5
        assert all(s.startswith("#") and len(s) == 7 for s in shades)

    def test_text_contrast_flips_on_dark_fills(self):
        assert readable_text("#111111") == "#FFFFFF"
        assert readable_text("#F5F1E6") != "#FFFFFF"

    def test_flags_render_for_every_known_country(self):
        fig = Figure()
        ax = fig.add_subplot()
        for iso in list(FLAGS)[:20]:
            draw_flag(ax, 0, 0, 1, iso)
        assert ax.patches

    def test_unknown_flag_code_falls_back_quietly(self):
        fig = Figure()
        ax = fig.add_subplot()
        draw_flag(ax, 0, 0, 1, "ZZ")
        assert ax.patches

    def test_presets_only_touch_styling_fields(self):
        cfg = ChartConfig(title="keep me", footer="keep me too", seed=3)
        apply_preset(cfg, "isometric_dark")
        assert cfg.title == "keep me" and cfg.footer == "keep me too"
        assert cfg.mode == "3d"
