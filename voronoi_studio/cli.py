"""Command line front end, for batch work and for embedding in scripts.

    python -m voronoi_studio.cli data.xlsx -o chart.png --mode 3d --theme midnight \
        --title "Global Antimony Mine Production" --subtitle "2025 - tonnes"
"""
from __future__ import annotations

import argparse
import sys

import matplotlib
matplotlib.use("Agg")

from .core.config import ChartConfig
from .core.dataio import build_figure, read_table, write_template


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="voronoi-studio",
        description="Build a Voronoi treemap chart from an Excel or CSV file")
    p.add_argument("input", nargs="?", help="input .xlsx or .csv file")
    p.add_argument("-o", "--output", default="voronoi_chart.png",
                   help="output file: png, svg, pdf or jpg")
    p.add_argument("--template", metavar="PATH",
                   help="write a starter Excel workbook and exit")
    p.add_argument("--title", default="")
    p.add_argument("--subtitle", default="")
    p.add_argument("--highlight", default="")
    p.add_argument("--footer", default="")
    p.add_argument("--unit", default="")
    p.add_argument("--chart", default="voronoi",
                   choices=["voronoi", "tornado", "marimekko", "bump", "dumbbell", "risk"],
                   help="which chart type to draw")
    p.add_argument("--mode", choices=["2d", "3d"], default="2d")
    p.add_argument("--theme", default="editorial",
                   choices=["editorial", "midnight", "slate", "mineral", "corporate"])
    p.add_argument("--domain", default="circle",
                   choices=["circle", "rounded", "rect", "hexagon"])
    p.add_argument("--quality", default="high", choices=["draft", "normal", "high", "ultra"])
    p.add_argument("--height-mode", default="uniform",
                   choices=["uniform", "value", "sqrt", "column"])
    p.add_argument("--digits", default="fa", choices=["fa", "en"])
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--width", type=float, default=12.6)
    p.add_argument("--height", type=float, default=11.2)
    p.add_argument("--dpi", type=int, default=200)
    p.add_argument("--no-flags", action="store_true")
    p.add_argument("--no-values", action="store_true")
    p.add_argument("--shares", action="store_true", help="also label percentage shares")
    p.add_argument("--check-deps", action="store_true",
                   help="check system-level dependencies and exit")
    args = p.parse_args(argv)

    if args.check_deps:
        from .core.check_deps import check, report
        missing = check(check_xcb=True)
        print(report(missing))
        return 1 if missing else 0

    if args.template:
        write_template(args.template)
        print("Template written:", args.template)
        return 0

    if not args.input:
        p.error("an input file is required (or use --template)")

    items = read_table(args.input)
    cfg = ChartConfig(
        chart_type=args.chart,
        title=args.title, subtitle=args.subtitle, highlight=args.highlight,
        footer=args.footer, unit=args.unit, mode=args.mode, theme=args.theme,
        domain=args.domain, quality=args.quality, height_mode=args.height_mode,
        label_language=args.digits, seed=args.seed, width_in=args.width,
        height_in=args.height, dpi=args.dpi, show_flags=not args.no_flags,
        show_values=not args.no_values, show_shares=args.shares)

    if cfg.chart_type == "voronoi":
        fig, result = build_figure(items, cfg)
        print(f"{len(items)} items drawn | max area error "
              f"{result.error * 100:.2f}% | output: {args.output}")
    else:
        from .core.dataio import draw_chart
        rows = [dict(group=i.group, group_fa=i.group_fa, name=i.name, name_fa=i.name_fa,
                     value=i.value, iso=i.iso, color=i.color,
                     height="" if i.height is None else i.height) for i in items]
        fig, _ = draw_chart(rows, cfg)
        print(f"{len(rows)} rows drawn | output: {args.output}")
    fig.savefig(args.output, facecolor=fig.get_facecolor(), dpi=cfg.dpi)
    return 0


if __name__ == "__main__":
    sys.exit(main())
