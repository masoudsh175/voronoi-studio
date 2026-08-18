# Contributing

Thanks for picking this up. The project is small on purpose: one package, no build
step for the Python side, and a test suite that runs in about half a minute.

## Getting set up

```bash
git clone https://github.com/masoudsh175/voronoi-studio.git
cd voronoi-studio
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m voronoi_studio.app
```

Python 3.10–3.12. On Linux, run `python -m voronoi_studio.cli --check-deps` first — Qt
needs a few system libraries that pip does not install.

## Layout of the code

```
voronoi_studio/
├── app.py                 # the Qt window: sidebar, table, live preview
├── cli.py                 # batch front end, no Qt required
└── core/
    ├── treemap.py         # the power-diagram solver
    ├── render2d.py        # flat Voronoi renderer
    ├── render3d.py        # isometric Voronoi renderer
    ├── charts/            # every other chart type, one file each
    ├── config.py          # ChartConfig: every setting in one dataclass
    ├── dataio.py          # Excel/CSV import, project save/load, dispatch
    ├── textutil.py        # Persian shaping, bidi, numerals
    ├── flags.py           # declarative flag badges
    ├── palettes.py        # themes
    ├── presets.py         # one-click style bundles
    └── validate.py        # data errors and warnings
```

## Adding a chart type

Copy `core/charts/dumbbell.py` — it is the shortest complete example — and change four
things:

1. `COLUMNS` — what the data table shows for this chart.
2. `SAMPLE` — rows that load when the user picks it, so the shape is visible before
   they type anything.
3. `render(rows, cfg, fig, fonts)` — the drawing, using `frame()`, `axis_labels()` and
   `localise_ticks()` from `charts/base.py` so it matches the house style.
4. `register(ChartType(...))` at the bottom.

Then add the key to `ORDER` in `core/charts/__init__.py`. The app picks it up
automatically: the type appears in the dropdown, the table rebuilds itself, and the
parametrised tests start covering it.

Use `num(row, "key")` to read numbers — it tolerates blanks, thousands separators and
Persian digits. Use `shape()` on every string you draw, or Persian will render
unjoined and backwards.

## Things worth knowing

**Never draw raw strings.** Everything user-visible goes through `shape()` from
`textutil`. Matplotlib does no complex text layout.

**Keep the solver off the UI thread.** `DrawWorker` in `app.py` renders into an
off-screen figure; the window only swaps the finished canvas in.

**Colours come from the theme.** Use `THEMES[cfg.theme]` and `series_colors()` rather
than hard-coded hex, so all five themes keep working.

**Interface strings live in `core/i18n.py`**, in both dictionaries. English is the
default; Persian is a menu away.

## Tests

```bash
python -m pytest
```

Add tests with the change, not after it. The suite already covers:

* layout accuracy, group containment, seed reproducibility;
* every chart type against empty, partial and full data;
* every theme, frame, numeral style and preset;
* Persian shaping against the reference libraries;
* the launcher scripts' syntax and line endings.

That last one exists because a stray character in a `.bat` file breaks silently on a
user's machine rather than in CI.

## Style

Follow what is there: descriptive names, comments that explain *why* rather than
restating the code, and no dead code left behind. Keep functions short enough to read
in one screen.

## Continuous integration

`.github/workflows/tests.yml` runs the suite on Windows and Linux, against Python 3.10
and 3.12, on every push and pull request. A red badge on the README means the branch
is broken; check the run before merging.

## Reporting a problem

Include the chart type, the data that triggered it, and the output of:

```bash
python -m voronoi_studio.cli --check-deps
VoronoiStudio.exe --selftest        # for the packaged Windows build
```

For Windows build failures, run `CHECK_BUILD_ENVIRONMENT.bat` and attach
`build-environment-report.txt`.
