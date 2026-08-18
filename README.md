# Voronoi Studio

[![tests](https://github.com/masoudsh175/voronoi-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/masoudsh175/voronoi-studio/actions/workflows/tests.yml)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)
[![python](https://img.shields.io/badge/python-3.10%E2%80%933.12-blue.svg)](https://www.python.org/)

**Editorial-quality analytical charts from a spreadsheet — on your desktop, in English and Persian.**

Voronoi Studio builds the kind of charts you see in data-journalism infographics and
in board packs, from a plain Excel sheet, with a live preview and one-click export to
PNG, SVG or PDF. It runs offline on Windows, macOS and Linux.

Market share, portfolio composition, budget sensitivity, risk registers, competitive
ranking — anywhere a spreadsheet holds the numbers and the standard chart types fall
short.

![Global antimony mine production as a Voronoi treemap](docs/images/voronoi-2d.png)

---

## Why it exists

Excel cannot draw a weighted Voronoi treemap, a Marimekko, a bump chart or a bubbled
risk matrix. The usual workaround is a designer, a week of turnaround, and a chart
nobody can update when the numbers change. Voronoi Studio puts those charts one paste
away from the spreadsheet, and keeps them editable.

The maths is not decorative. Cell areas are proportional to their values to a measured
tolerance — the solver reports its own residual error in the status bar, typically
under **0.2%** — so a chart can be trusted in a technical report, not just a slide.

---

## Six chart types

### Voronoi treemap

Irregular cells packed into a frame, each one's area proportional to its value. Add a
group column and it becomes two-level: regions first, members inside them.

![Voronoi treemap with rank badges and arc group labels](docs/images/voronoi-ranked.png)

The isometric mode extrudes every cell into a prism. Set the height from a second
column and one chart carries two variables at once — area for volume, height for
margin, growth rate or any second measure.

![Isometric 3D Voronoi treemap](docs/images/voronoi-3d.png)

### Tornado — sensitivity

Ranks the drivers of one headline number — a valuation, a budget, a forecast — by how
far each moves it. The chart that decides whether a proposal gets approved.

![Tornado sensitivity chart](docs/images/tornado.png)

### Marimekko — market structure

Column width carries one variable, segment height another. Every rectangle's area
equals its value, so share and internal mix read together.

![Marimekko chart](docs/images/marimekko.png)

### Bump — rank over time

Converts values into a ranking per period and traces who climbs and who slips.

![Bump chart of producer ranking](docs/images/bump.png)

### Dumbbell — two-point comparison

Two values per row joined by a bar, so the gap between them is the message: plan
against actual, before against after, or two markets.

![Dumbbell chart](docs/images/dumbbell.png)

### Risk bubble matrix

Probability against impact, with each bubble sized by the money at risk — the thing a
plain colour matrix never tells you.

![Risk bubble matrix](docs/images/risk.png)

---

## Bilingual by design

The interface is English. Charts are not: supply `name` and `name_fa` and choose which
to draw, or draw both. Persian is shaped and reordered before rendering, so letters
join correctly and mixed runs like `ایران 42%` read the right way round. Numerals
switch independently, so an English chart can carry Persian figures.

![Persian Voronoi treemap](docs/images/voronoi-persian.png)

Matplotlib performs no complex text layout, so the app does the shaping itself. When
`arabic_reshaper` and `python-bidi` are installed it uses them; when they are not, a
built-in shaper derives the contextual letter forms from the Unicode database and
reorders the runs. On the label shapes this app produces, the two agree.

---

## Install and run

### Windows

Download the release, run the installer, and start it from the Start menu. Nothing
else is needed — no Python, no internet.

To build the installer yourself:

```bat
build_windows.bat
```

It creates a virtual environment, packages the app with PyInstaller, and — if
[Inno Setup 6](https://jrsoftware.org/isdl.php) is installed — produces
`Output\VoronoiStudio-Setup-1.3.0.exe`. Without Inno Setup it still produces a
portable zip. See [`BUILD_WINDOWS.md`](BUILD_WINDOWS.md).

### From source, any platform

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m voronoi_studio.app
```

Requires Python 3.10–3.12. On Linux, Qt also needs a few system libraries; run
`python -m voronoi_studio.cli --check-deps` and it will name them.

---

## Data format

One row per item. Switching chart type rebuilds the table to exactly the columns that
chart consumes, and loads matching sample data.

| Column | Required | Meaning |
|---|---|---|
| `name` | yes | Item label |
| `value` | yes | Drives the cell area |
| `group` | no | Region or category; makes the chart two-level |
| `iso` | no | Two-letter country code for a flag badge (`CN`, `IR`, `RU`) |
| `height` | no | Second metric, used for prism height in 3D mode |
| `color` | no | Overrides the automatic colour, e.g. `#C8452F` |
| `name_fa`, `group_fa` | no | Persian labels for the same item |
| `flag_image` | no | Path to a real flag image, replacing the drawn badge |

Persian header names (`نام`, `مقدار`, `گروه`, `کد`, `شاخص دوم`, `رنگ`) are recognised
too. A file with no recognisable headers falls back to the first text column for the
name and the first numeric column for the value.

Press **Create template** in the toolbar for a starter workbook with a guide sheet.

---

## Command line

For batch work and pipelines:

```bash
python -m voronoi_studio.cli data.xlsx -o chart.png \
    --chart voronoi --mode 3d --theme midnight --height-mode column \
    --title "Global Antimony Mine Production" --quality high --dpi 300
```

`--template out.xlsx` writes a starter workbook; `--help` lists every option. The CLI
needs no Qt, so it runs on a headless server.

---

## How the layout works

The treemap is a power diagram — an additively weighted Voronoi diagram. One site is
placed per item, then two moves repeat until convergence:

1. **Weight update**, Newton-style: each cell boundary is pushed out or in by the
   difference between its current and target area.
2. **Lloyd relaxation**: every site moves to the centroid of its own cell, which keeps
   the shapes compact and readable.

Cells are built by intersecting half-planes, so the result is exact for any convex
frame — circle, rounded rectangle, rectangle or hexagon. Grouping runs the same
procedure twice: once for the groups across the whole frame, once for the members
inside each group cell.

---

## Development

```bash
python -m pytest        # 141 tests
```

The layout tests assert numerically that cell areas track their values, that children
stay inside their parent group, that a seed reproduces exactly, and that every theme,
frame, language mode, chart type and preset renders. Contributions are welcome — see
[`CONTRIBUTING.md`](CONTRIBUTING.md).

Persian documentation: [`README_fa.md`](README_fa.md).

---

## Dedication

This software is dedicated to the memory of **Erfan Mazloum** (عرفان مظلوم), MSc
student in Mining Engineering at Amirkabir University of Technology (Tehran
Polytechnic), lost in 2026. A colleague and a friend.

---

## Licence

MIT — see [`LICENSE`](LICENSE). The bundled Vazirmatn font is under the SIL Open Font
License 1.1.

Developed by **Masoud Shahryari Sarhadi**.
