"""Voronoi Studio — desktop app for mining and market charts.

Run with:  python -m voronoi_studio.app      (or use the launcher scripts)

The window reads top to bottom: pick a chart, fill the table, write the titles, tune
the look, export. Every change repaints the preview immediately; only the Voronoi
treemap needs a background solve, and that runs off the UI thread.
"""
from __future__ import annotations

import os
import sys
import traceback

# --- Pre-flight: check system libraries BEFORE importing Qt ----------------
# On headless Linux servers PySide6 needs libEGL.so.1 and friends.
# Importing QtGui without them crashes with an opaque ImportError; this guard
# prints a clear fix instead.
from .core.check_deps import guard as _check_deps_guard
_check_deps_guard()
# ---------------------------------------------------------------------------

import matplotlib
matplotlib.use("QtAgg")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

try:
    from PySide6.QtCore import Qt, QThread, QTimer, Signal
    from PySide6.QtGui import QAction, QActionGroup, QColor, QFont, QIcon, QKeySequence
    from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
                                   QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                                   QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
                                   QProgressBar, QPushButton, QScrollArea, QSpinBox,
                                   QSplitter, QTableWidget, QTableWidgetItem, QToolBar,
                                   QVBoxLayout, QWidget)
except ImportError as _qt_err:
    _msg = str(_qt_err)
    if "libEGL" in _msg or "EGL" in _msg:
        from .core.check_deps import report as _deps_report
        print(_deps_report(), file=sys.stderr)
        print("\nThe GUI cannot start without these system libraries.", file=sys.stderr)
        print("Use the CLI instead:  python -m voronoi_studio.cli data.xlsx -o chart.png",
              file=sys.stderr)
    else:
        print(f"Failed to import PySide6/Qt: {_msg}", file=sys.stderr)
        print("Install it with:  pip install PySide6-Essentials", file=sys.stderr)
    sys.exit(1)

from .core import charts as chart_registry
from .core.config import ChartConfig
from .core.dataio import (draw_chart, layout_key, load_project, read_table,
                          save_project, write_template)
from .core.i18n import Translator
from .core.palettes import THEMES
from .core.presets import PRESETS, apply_preset
from .core.resources import asset_dir, icon_path as _icon_path
from .core.textutil import shaping_backend
from .core.validate import merge_small, validate

CREDIT = "Developed by Masoud Shahryari Sarhadi"
MEMORIAL = "In memory of Erfan Mazloum"


# --------------------------------------------------------------- worker ----
class Cancelled(Exception):
    """Raised inside the progress callback to unwind a superseded solve."""


class DrawWorker(QThread):
    """Renders into an off-screen figure so the window never freezes."""

    finished_ok = Signal(object, object)
    failed = Signal(str)
    progressed = Signal(int)

    def __init__(self, rows, cfg):
        super().__init__()
        self.rows = rows
        self.cfg = cfg
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    def run(self):
        try:
            fig = Figure(figsize=(self.cfg.width_in, self.cfg.height_in), dpi=100)
            _, result = draw_chart(self.rows, self.cfg, fig)
        except Exception:
            if not self.cancelled:
                self.failed.emit(traceback.format_exc(limit=3))
            return
        if not self.cancelled:
            self.finished_ok.emit(fig, result)


# ----------------------------------------------------------- main window ---
class MainWindow(QMainWindow):
    def __init__(self, language: str = "en"):
        super().__init__()
        self.tr = Translator(language)
        self.cfg = ChartConfig()
        self.rows: list[dict] = []
        self.result = None
        self.worker: DrawWorker | None = None
        self._retired: list[DrawWorker] = []
        self._building = False
        self._widgets: list[tuple] = []
        self.report = None

        self.figure = Figure(figsize=(self.cfg.width_in, self.cfg.height_in), dpi=100)
        self.canvas = FigureCanvas(self.figure)

        self.redraw_timer = QTimer(self)
        self.redraw_timer.setSingleShot(True)
        self.redraw_timer.setInterval(300)
        self.redraw_timer.timeout.connect(self.rebuild)

        if os.path.exists(_icon_path()):
            self.setWindowIcon(QIcon(_icon_path()))
        self.resize(1560, 960)
        self._build_ui()
        self.apply_language()
        self.select_chart("voronoi", load_sample=True)

    # ------------------------------------------------------------ ui ------
    def _build_ui(self):
        self._build_menu()
        self._build_toolbar()

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_sidebar())
        splitter.addWidget(self._wrap_canvas())
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 7)
        splitter.setSizes([520, 1040])
        self.setCentralWidget(splitter)

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(180)
        self.progress.setVisible(False)
        self.status_label = QLabel()
        small = QFont()
        small.setPointSize(9)
        small.setItalic(True)

        self.credit_label = QLabel(CREDIT)
        self.credit_label.setFont(small)
        self.credit_label.setStyleSheet("color:#7A7266; padding-right:8px;")
        self.shaping_label = QLabel()
        if shaping_backend() == "built-in":
            self.shaping_label.setText("Persian shaping: built-in fallback")
            self.shaping_label.setToolTip(
                "arabic_reshaper / python-bidi were not found, so the built-in shaper "
                "is being used. Persian still renders correctly; run\n"
                "    pip install arabic-reshaper python-bidi\n"
                "to use the reference libraries.")
            self.shaping_label.setStyleSheet("color:#B8860B; padding-right:10px;")
        self.statusBar().addWidget(self.status_label, 1)
        self.statusBar().addPermanentWidget(self.shaping_label)
        self.statusBar().addPermanentWidget(self.progress)
        self.statusBar().addPermanentWidget(self.credit_label)

    def _build_menu(self):
        bar = self.menuBar()
        self.menu_lang = bar.addMenu("")
        group = QActionGroup(self)
        self.act_en = QAction("", self, checkable=True)
        self.act_fa = QAction("", self, checkable=True)
        for act, code in ((self.act_en, "en"), (self.act_fa, "fa")):
            act.setActionGroup(group)
            act.triggered.connect(lambda _, c=code: self.switch_language(c))
            self.menu_lang.addAction(act)
        self.act_en.setChecked(True)

        self.menu_help = bar.addMenu("")
        self.act_dedication = QAction("", self)
        self.act_dedication.triggered.connect(self.show_dedication)
        self.menu_help.addAction(self.act_dedication)
        self.menu_help.addSeparator()
        self.act_about = QAction("", self)
        self.act_about.triggered.connect(self.show_about)
        self.menu_help.addAction(self.act_about)

    def _build_toolbar(self):
        self.toolbar = QToolBar()
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        def act(key, slot, shortcut=None, tip_key=None):
            a = QAction("", self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            self.toolbar.addAction(a)
            self._widgets.append(("action", a, key, tip_key))

        act("tb.open", self.open_table, "Ctrl+O", "tb.open.tip")
        act("tb.template", self.make_template, None, "tb.template.tip")
        self.toolbar.addSeparator()
        act("tb.openproj", self.open_project)
        act("tb.saveproj", self.save_project_as, "Ctrl+S", "tb.saveproj.tip")
        self.toolbar.addSeparator()
        act("tb.rebuild", self.rebuild, "F5", "tb.rebuild.tip")
        act("tb.export", self.export_image, "Ctrl+E", "tb.export.tip")

    def _wrap_canvas(self):
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.addWidget(self.canvas)
        return box

    def _step(self, parent_layout, key):
        """A numbered section of the sidebar."""
        box = QGroupBox()
        box.setStyleSheet(
            "QGroupBox{font-weight:bold; border:1px solid #D8D2C6; border-radius:6px;"
            " margin-top:14px; padding-top:10px;}"
            "QGroupBox::title{subcontrol-origin:margin; left:12px; padding:0 6px;}")
        parent_layout.addWidget(box)
        self._widgets.append(("group", box, key, None))
        return box

    def _build_sidebar(self):
        panel = QWidget()
        outer = QVBoxLayout(panel)
        outer.setSpacing(4)

        # --- 1. chart type -------------------------------------------------
        box = self._step(outer, "step.1")
        lay = QVBoxLayout(box)
        self.chart_combo = QComboBox()
        for chart in chart_registry.chart_types():
            self.chart_combo.addItem("", chart.key)
        self.chart_combo.currentIndexChanged.connect(
            lambda i: self.select_chart(self.chart_combo.itemData(i), load_sample=False))
        lay.addWidget(self.chart_combo)
        self.chart_hint = QLabel()
        self.chart_hint.setWordWrap(True)
        self.chart_hint.setStyleSheet("color:#666; font-size:11px;")
        lay.addWidget(self.chart_hint)

        row = QHBoxLayout()
        self.preset_combo = QComboBox()
        self.preset_combo.currentIndexChanged.connect(self.on_preset)
        self.preset_caption = QLabel()
        row.addWidget(self.preset_caption)
        row.addWidget(self.preset_combo, 1)
        lay.addLayout(row)
        self._widgets.append(("label", self.preset_caption, "tb.preset", None))

        # --- 2. data -------------------------------------------------------
        box = self._step(outer, "step.2")
        lay = QVBoxLayout(box)
        self.table = QTableWidget(0, 0)
        self.table.setMinimumHeight(240)
        self.table.itemChanged.connect(self.on_table_edit)
        lay.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        for key, slot in (("data.add", self.add_row),
                          ("data.remove", self.remove_row),
                          ("data.clear", self.clear_rows)):
            b = QPushButton()
            b.clicked.connect(slot)
            buttons.addWidget(b)
            self._widgets.append(("button", b, key, None))
        lay.addLayout(buttons)

        sample = QPushButton()
        sample.clicked.connect(lambda: self.select_chart(self.cfg.chart_type, load_sample=True))
        lay.addWidget(sample)
        self._widgets.append(("button", sample, "f.loadsample", None))

        self.merge_button = QPushButton()
        self.merge_button.clicked.connect(self.merge_small_items)
        lay.addWidget(self.merge_button)
        self._widgets.append(("button", self.merge_button, "f.mergesmall", None))

        self.data_hint = QLabel()
        self.data_hint.setWordWrap(True)
        self.data_hint.setStyleSheet("color:#666; font-size:11px;")
        lay.addWidget(self.data_hint)
        self._widgets.append(("label", self.data_hint, "data.hint", None))

        # --- 3. titles -----------------------------------------------------
        box = self._step(outer, "step.3")
        f = QFormLayout(box)
        self._line(f, "f.title", "title")
        self._line(f, "f.subtitle", "subtitle")
        self._line(f, "f.highlight", "highlight")
        self._line(f, "f.footer", "footer")
        self._line(f, "f.unit", "unit")

        # --- 4. appearance -------------------------------------------------
        box = self._step(outer, "step.4")
        f = QFormLayout(box)
        self._combo(f, "f.theme", "theme", {k: f"theme.{k}" for k in THEMES})
        self._combo(f, "f.chartlang", "label_language",
                    {"en": "opt.en_digits", "fa": "opt.fa_digits"})
        self.mode_row = self._combo(f, "f.mode", "mode",
                                    {"2d": "opt.2d", "3d": "opt.3d"}, relayout=True)
        self.itemlang_row = self._combo(f, "f.itemlang", "item_language",
                                        {"auto": "opt.lang_auto", "en": "opt.lang_en",
                                         "fa": "opt.lang_fa", "both": "opt.lang_both"})
        self.domain_row = self._combo(f, "f.domain", "domain",
                                      {"circle": "opt.circle", "rounded": "opt.rounded",
                                       "rect": "opt.rect", "hexagon": "opt.hexagon"},
                                      relayout=True)
        self.quality_row = self._combo(f, "f.quality", "quality",
                                       {"draft": "opt.draft", "normal": "opt.normal",
                                        "high": "opt.high", "ultra": "opt.ultra"},
                                       relayout=True)
        self.seed_row = self._spin(f, "f.seed", "seed", 0, 999, 1, 0, relayout=True)
        self._check(f, "f.values", "show_values")
        self.flags_row = self._check(f, "f.flags", "show_flags")
        self.rank_row = self._check(f, "f.rank", "show_rank")
        self.shares_row = self._check(f, "f.shares", "show_shares")
        self.grouplabels_row = self._check(f, "f.grouplabels", "show_group_labels")
        self.groupstyle_row = self._combo(f, "f.grouplabelstyle", "group_label_style",
                                          {"banner": "opt.banner", "arc": "opt.arc"})
        self.leaders_row = self._check(f, "f.leaders", "show_leaders")
        self.hero_row = self._check(f, "f.hero", "hero_first")
        self._check(f, "f.compact", "compact_numbers")

        # --- 5. 3D ---------------------------------------------------------
        self.box_3d = self._step(outer, "step.5")
        f = QFormLayout(self.box_3d)
        self._combo(f, "f.heightmode", "height_mode",
                    {"uniform": "opt.uniform", "value": "opt.byvalue",
                     "sqrt": "opt.sqrt", "column": "opt.column"})
        self._spin(f, "f.maxheight", "max_height", 4.0, 70.0, 2.0, 1)
        self._spin(f, "f.elevation", "elevation", 12.0, 55.0, 1.0, 1)
        self._spin(f, "f.sideshade", "side_shade", 0.35, 1.0, 0.05, 2)
        self._check(f, "f.shadow", "show_shadow")

        # --- 6. export -----------------------------------------------------
        box = self._step(outer, "step.6")
        f = QFormLayout(box)
        self._spin(f, "f.width", "width_in", 5.0, 30.0, 0.5, 1)
        self._spin(f, "f.height", "height_in", 4.0, 30.0, 0.5, 1)
        self._spin(f, "f.dpi", "dpi", 72, 600, 10, 0)
        pick = QPushButton()
        pick.clicked.connect(self.pick_background)
        f.addRow(pick)
        self._widgets.append(("button", pick, "f.bgimage.pick", None))
        clear = QPushButton()
        clear.clicked.connect(lambda: self.set_cfg("background_image", ""))
        f.addRow(clear)
        self._widgets.append(("button", clear, "f.bgimage.clear", None))
        save_btn = QPushButton()
        save_btn.clicked.connect(self.export_image)
        f.addRow(save_btn)
        self._widgets.append(("button", save_btn, "f.savebtn", None))

        outer.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(panel)
        scroll.setMinimumWidth(400)
        return scroll

    # -- field builders ------------------------------------------------------
    def _row(self, form, key, widget):
        label = QLabel()
        form.addRow(label, widget)
        self._widgets.append(("label", label, key, None))
        return (label, widget)

    def _line(self, form, key, attr):
        w = QLineEdit(getattr(self.cfg, attr))
        w.textChanged.connect(lambda t, a=attr: self.set_cfg(a, t))
        self._widgets.append(("bind", w, attr, "line"))
        return self._row(form, key, w)

    def _combo(self, form, key, attr, option_keys: dict, relayout=False):
        w = QComboBox()
        w.setProperty("optionKeys", option_keys)
        for value in option_keys:
            w.addItem("", value)
        index = w.findData(getattr(self.cfg, attr))
        w.setCurrentIndex(max(index, 0))
        w.currentIndexChanged.connect(
            lambda i, ww=w, a=attr: self.set_cfg(a, ww.itemData(i)))
        self._widgets.append(("combo", w, attr, None))
        return self._row(form, key, w)

    def _check(self, form, key, attr):
        w = QCheckBox()
        w.setChecked(bool(getattr(self.cfg, attr)))
        w.toggled.connect(lambda v, a=attr: self.set_cfg(a, v))
        self._widgets.append(("bind", w, attr, "check"))
        return self._row(form, key, w)

    def _spin(self, form, key, attr, lo, hi, step=1.0, decimals=1, relayout=False):
        if decimals == 0:
            w = QSpinBox()
            w.setRange(int(lo), int(hi))
            w.setValue(int(getattr(self.cfg, attr)))
            w.setSingleStep(int(step))
        else:
            w = QDoubleSpinBox()
            w.setRange(lo, hi)
            w.setValue(float(getattr(self.cfg, attr)))
            w.setSingleStep(step)
            w.setDecimals(decimals)
        w.valueChanged.connect(lambda v, a=attr: self.set_cfg(a, float(v)))
        self._widgets.append(("bind", w, attr, "spin"))
        return self._row(form, key, w)

    # -------------------------------------------------------- language ----
    def switch_language(self, code):
        self.tr.set_language(code)
        self.apply_language()

    def apply_language(self):
        t = self.tr
        direction = Qt.RightToLeft if t.is_rtl else Qt.LeftToRight
        self.setLayoutDirection(direction)
        QApplication.instance().setLayoutDirection(direction)

        self.setWindowTitle(f"{t('app.title')} — {t('app.subtitle')}")
        self.menu_lang.setTitle(t("menu.language"))
        self.act_en.setText(t("menu.english"))
        self.act_fa.setText(t("menu.persian"))
        self.menu_help.setTitle(t("menu.help"))
        self.act_about.setText(t("menu.about"))
        self.act_dedication.setText(t("menu.dedication"))
        self.credit_label.setText(CREDIT)

        for entry in self._widgets:
            kind, widget, key, extra = entry
            if kind in ("label", "button"):
                widget.setText(t(key))
            elif kind == "group":
                widget.setTitle(t(key))
            elif kind == "action":
                widget.setText(t(key))
                widget.setToolTip(t(extra) if extra else t(key))
            elif kind == "combo":
                blocked = widget.blockSignals(True)
                option_keys = widget.property("optionKeys")
                for i in range(widget.count()):
                    value = widget.itemData(i)
                    label_key = option_keys.get(value, value)
                    widget.setItemText(i, self._theme_label(value)
                                       if label_key.startswith("theme.") else t(label_key))
                widget.blockSignals(blocked)

        blocked = self.chart_combo.blockSignals(True)
        for i in range(self.chart_combo.count()):
            chart = chart_registry.get(self.chart_combo.itemData(i))
            self.chart_combo.setItemText(i, chart.label(t.language))
        self.chart_combo.blockSignals(blocked)
        self.chart_hint.setText(chart_registry.get(self.cfg.chart_type).hint(t.language))

        self._fill_presets()
        self._retitle_table()
        if not self.status_label.text():
            self.status_label.setText(t("st.ready"))

    def _theme_label(self, key) -> str:
        names_en = {"editorial": "Editorial paper", "midnight": "Midnight (dark)",
                    "slate": "Slate (light grey)", "mineral": "Mineral (warm earth)",
                    "corporate": "Corporate (blue, white)"}
        return THEMES[key].label if self.tr.is_rtl else names_en.get(key, key)

    def _fill_presets(self):
        blocked = self.preset_combo.blockSignals(True)
        current = self.preset_combo.currentData()
        self.preset_combo.clear()
        key = "label_fa" if self.tr.is_rtl else "label_en"
        for name, spec in PRESETS.items():
            self.preset_combo.addItem(spec[key], name)
        if current:
            index = self.preset_combo.findData(current)
            if index >= 0:
                self.preset_combo.setCurrentIndex(index)
        self.preset_combo.blockSignals(blocked)

    def on_preset(self, index):
        name = self.preset_combo.itemData(index)
        if not name:
            return
        apply_preset(self.cfg, name)
        self.sync_controls()
        self.rebuild()

    def sync_controls(self):
        for kind, widget, attr, sub in self._widgets:
            if kind == "bind":
                value = getattr(self.cfg, attr)
                blocked = widget.blockSignals(True)
                if sub == "line":
                    widget.setText(str(value))
                elif sub == "check":
                    widget.setChecked(bool(value))
                elif sub == "spin":
                    widget.setValue(type(widget.value())(value))
                widget.blockSignals(blocked)
            elif kind == "combo":
                blocked = widget.blockSignals(True)
                index = widget.findData(getattr(self.cfg, attr))
                if index >= 0:
                    widget.setCurrentIndex(index)
                widget.blockSignals(blocked)

    # ------------------------------------------------------ chart types ---
    def select_chart(self, key, load_sample=False):
        chart = chart_registry.get(key)
        self.cfg.chart_type = chart.key
        self.cfg.width_in, self.cfg.height_in = chart.default_size

        blocked = self.chart_combo.blockSignals(True)
        self.chart_combo.setCurrentIndex(max(self.chart_combo.findData(chart.key), 0))
        self.chart_combo.blockSignals(blocked)
        self.chart_hint.setText(chart.hint(self.tr.language))

        self._retitle_table()
        if load_sample or not self.rows:
            self.rows = [dict(r) for r in chart.sample]
            if not self.cfg.title:
                self.cfg.title = chart.label("en")
        else:
            self.rows = [self._reshape(r, chart) for r in self.rows]
        self._toggle_chart_options(chart)
        self.sync_controls()
        self.fill_table()
        self.rebuild()

    def _reshape(self, row, chart):
        """Keep whatever the new chart understands, drop the rest."""
        return {c.key: row.get(c.key, "") for c in chart.columns}

    def _toggle_chart_options(self, chart):
        voronoi = chart.key == "voronoi"
        for pair in (self.mode_row, self.domain_row, self.quality_row, self.seed_row,
                     self.flags_row, self.leaders_row, self.hero_row, self.shares_row,
                     self.grouplabels_row, self.groupstyle_row, self.itemlang_row,
                     self.rank_row):
            for widget in pair:
                widget.setVisible(voronoi)
        self.box_3d.setVisible(voronoi and chart.supports_3d)
        self.merge_button.setVisible(voronoi)

    def _retitle_table(self):
        chart = chart_registry.get(self.cfg.chart_type)
        self._building = True
        self.table.setColumnCount(len(chart.columns))
        self.table.setHorizontalHeaderLabels(
            [c.label(self.tr.language) for c in chart.columns])
        header = self.table.horizontalHeader()
        for i, column in enumerate(chart.columns):
            header.setSectionResizeMode(i, QHeaderView.Interactive)
            self.table.setColumnWidth(i, column.width)
        self._building = False

    # ---------------------------------------------------------- data ------
    def fill_table(self):
        chart = chart_registry.get(self.cfg.chart_type)
        self._building = True
        self.table.setRowCount(len(self.rows))
        for r, row in enumerate(self.rows):
            for c, column in enumerate(chart.columns):
                value = row.get(column.key, "")
                cell = QTableWidgetItem("" if value is None else str(value))
                if column.key == "color" and value:
                    cell.setBackground(QColor(str(value)))
                self.table.setItem(r, c, cell)
        self._building = False

    def read_table_widget(self):
        chart = chart_registry.get(self.cfg.chart_type)
        rows = []
        for r in range(self.table.rowCount()):
            row = {}
            for c, column in enumerate(chart.columns):
                item = self.table.item(r, c)
                row[column.key] = item.text().strip() if item else ""
            rows.append(row)
        return rows

    def on_table_edit(self, *_):
        if self._building:
            return
        self.rows = self.read_table_widget()
        self.redraw_timer.start()

    def add_row(self):
        chart = chart_registry.get(self.cfg.chart_type)
        self._building = True
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, column in enumerate(chart.columns):
            default = self.tr("dlg.newitem") if column.key == "name" else (
                "100" if column.required and column.kind != "text" else "")
            self.table.setItem(r, c, QTableWidgetItem(default))
        self._building = False
        self.on_table_edit()

    def remove_row(self):
        selected = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        if not selected:
            selected = [self.table.rowCount() - 1]
        for r in selected:
            if r >= 0:
                self.table.removeRow(r)
        self.on_table_edit()

    def clear_rows(self):
        self.table.setRowCount(0)
        self.rows = []
        self.result = None
        self.figure.clear()
        self.canvas.draw_idle()

    def merge_small_items(self):
        from .core.charts import rows_to_items

        items = rows_to_items(self.rows)
        merged = merge_small(items)
        if len(merged) == len(items):
            return
        folded = len(items) - len(merged) + 1
        self.rows = [dict(group=i.group, group_fa=i.group_fa, name=i.name,
                          name_fa=i.name_fa, value=i.value, iso=i.iso,
                          height="" if i.height is None else i.height, color=i.color)
                     for i in merged]
        self.fill_table()
        self.rebuild()
        QMessageBox.information(self, self.tr("dlg.done"), self.tr("dlg.merged", n=folded))

    # -------------------------------------------------------- actions -----
    def open_table(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr("dlg.opendata"), "",
                                              self.tr("dlg.datafilter"))
        if not path:
            return
        try:
            items = read_table(path)
            self.rows = [dict(group=i.group, group_fa=i.group_fa, name=i.name,
                              name_fa=i.name_fa, value=i.value, iso=i.iso,
                              height="" if i.height is None else i.height,
                              color=i.color) for i in items]
            chart = chart_registry.get(self.cfg.chart_type)
            self.rows = [self._reshape(r, chart) for r in self.rows]
            self.fill_table()
            self.rebuild()
            self.status_label.setText(self.tr("st.loaded", n=len(self.rows),
                                              name=os.path.basename(path)))
        except Exception as exc:
            QMessageBox.critical(self, self.tr("dlg.readerror"), str(exc))

    def make_template(self):
        path, _ = QFileDialog.getSaveFileName(self, self.tr("dlg.savetemplate"),
                                              "voronoi_template.xlsx",
                                              self.tr("dlg.xlsxfilter"))
        if not path:
            return
        try:
            write_template(path)
            QMessageBox.information(self, self.tr("dlg.done"), self.tr("dlg.templatemade"))
        except Exception as exc:
            QMessageBox.critical(self, self.tr("dlg.error"), str(exc))

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr("dlg.openproj"), "",
                                              self.tr("dlg.projfilter"))
        if not path:
            return
        try:
            import json
            with open(path, "r", encoding="utf-8") as fh:
                payload = json.load(fh)
            self.cfg = ChartConfig.from_dict(payload.get("config", {}))
            self.rows = payload.get("rows") or payload.get("items") or []
            self._retitle_table()
            self._toggle_chart_options(chart_registry.get(self.cfg.chart_type))
            self.sync_controls()
            self.fill_table()
            self.rebuild()
            QMessageBox.information(self, self.tr("dlg.done"), self.tr("dlg.projloaded"))
        except Exception as exc:
            QMessageBox.critical(self, self.tr("dlg.error"), str(exc))

    def save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(self, self.tr("dlg.saveproj"),
                                              "voronoi_project.json",
                                              self.tr("dlg.projfilter"))
        if not path:
            return
        try:
            import json
            payload = {"version": 2, "config": self.cfg.to_dict(), "rows": self.rows}
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
            self.status_label.setText(self.tr("st.projsaved"))
        except Exception as exc:
            QMessageBox.critical(self, self.tr("dlg.saveerror"), str(exc))

    def pick_background(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr("dlg.pickimage"), "",
                                              self.tr("dlg.imagefiles"))
        if path:
            self.set_cfg("background_image", path)

    def export_image(self):
        if self.result is None and not self.rows:
            QMessageBox.warning(self, self.tr("dlg.warning"), self.tr("dlg.nochart"))
            return
        path, _ = QFileDialog.getSaveFileName(self, self.tr("dlg.saveimage"),
                                              "chart.png", self.tr("dlg.imagefilter"))
        if not path:
            return
        try:
            out = Figure(figsize=(self.cfg.width_in, self.cfg.height_in), dpi=self.cfg.dpi)
            draw_chart(self.rows, self.cfg, out)
            out.savefig(path, facecolor=out.get_facecolor(), dpi=self.cfg.dpi)
            self.status_label.setText(self.tr("st.saved", name=os.path.basename(path)))
        except Exception as exc:
            QMessageBox.critical(self, self.tr("dlg.saveerror"), str(exc))

    def show_about(self):
        QMessageBox.information(
            self, self.tr("menu.about"),
            self.tr("about.body") + "\n\n" + CREDIT)

    def closeEvent(self, event):
        """Let any in-flight render finish unwinding before the window goes away,
        otherwise Qt aborts on a still-running QThread."""
        for worker in [self.worker] + self._retired:
            if worker is not None and worker.isRunning():
                worker.cancel()
                worker.wait(3000)
        super().closeEvent(event)

    def show_dedication(self, *_):
        box = QMessageBox(self)
        box.setWindowTitle(self.tr("dedication.title"))
        box.setIcon(QMessageBox.NoIcon)
        box.setText(self.tr("dedication.body"))
        box.setTextFormat(Qt.PlainText)
        box.setStandardButtons(QMessageBox.Close)
        box.exec()

    # --------------------------------------------------------- render -----
    def set_cfg(self, attr, value, relayout=False):
        setattr(self.cfg, attr, value)
        if attr in ("dpi",):
            return
        self.redraw_timer.start()

    def rebuild(self):
        if not self.rows:
            return
        if self.cfg.chart_type == "voronoi":
            from .core.charts import rows_to_items
            self.report = validate(rows_to_items(self.rows), self.cfg)
            if not self.report.ok:
                self.progress.setVisible(False)
                self.status_label.setText(self.report.summary())
                return
        else:
            self.report = None

        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            self._retired.append(self.worker)
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.status_label.setText(self.tr("st.solving"))
        self.worker = DrawWorker([dict(r) for r in self.rows],
                                 ChartConfig.from_dict(self.cfg.to_dict()))
        self.worker.finished_ok.connect(self.on_drawn)
        self.worker.failed.connect(self.on_failed)
        self.worker.start()

    def on_drawn(self, fig, result):
        self._retired = [w for w in self._retired if w.isRunning()]
        self.result = result
        self.progress.setVisible(False)
        self.figure = fig
        self.canvas.figure = fig
        fig.set_canvas(self.canvas)
        self.canvas.draw_idle()

        count = len(self.rows)
        if result is not None and hasattr(result, "error"):
            total = sum(float(r.get("value") or 0) for r in self.rows
                        if str(r.get("value") or "").replace(".", "", 1).isdigit())
            summary = self.tr("st.summary", n=count, total=f"{total:,.0f}",
                              err=f"{result.error * 100:.2f}")
        else:
            summary = f"{count} rows" if not self.tr.is_rtl else f"{count} ردیف"
        if self.report is not None and self.report.warnings:
            summary += "  |  " + self.tr("st.warn", msg=self.report.warnings[0])
        self.status_label.setText(summary)

    def on_failed(self, message):
        self.progress.setVisible(False)
        self.status_label.setText(self.tr("st.drawerror", err=message.strip().splitlines()[-1]))


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Voronoi Studio")
    app.setOrganizationName("Masoud Shahryari Sarhadi")
    if os.path.exists(_icon_path()):
        app.setWindowIcon(QIcon(_icon_path()))
    win = MainWindow(language="en")
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
