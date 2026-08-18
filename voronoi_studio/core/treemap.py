"""Weighted Voronoi (power diagram) treemap engine.

The layout follows the classic additively-weighted Voronoi treemap idea: place one
site per item inside a convex domain, then iterate two moves until each cell's area
matches its target share --
  * a Newton-style weight update that pushes cell boundaries outward or inward, and
  * a Lloyd relaxation step that recentres every site on its own cell.

Cells are computed as intersections of half-planes, which keeps the result exact for
any convex domain (a circle, a rectangle, or a parent cell from an earlier level).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from shapely.geometry import Point, Polygon

BIG = 1e7

QUALITY = {"draft": 90, "normal": 200, "high": 340, "ultra": 520}


# --------------------------------------------------------------- domains ---
def circle_domain(cx: float = 0.0, cy: float = 0.0, r: float = 100.0, n: int = 256) -> Polygon:
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return Polygon(np.c_[cx + r * np.cos(t), cy + r * np.sin(t)])


def rect_domain(w: float = 200.0, h: float = 140.0) -> Polygon:
    return Polygon([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])


def rounded_rect_domain(w: float = 200.0, h: float = 140.0, r: float = 18.0, n: int = 24) -> Polygon:
    r = min(r, w / 2, h / 2)
    pts = []
    corners = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, np.pi / 2),
               (-w / 2 + r, -h / 2 + r, np.pi), (w / 2 - r, -h / 2 + r, 1.5 * np.pi)]
    for cx, cy, a0 in corners:
        for a in np.linspace(a0, a0 + np.pi / 2, n):
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return Polygon(pts)


def hexagon_domain(r: float = 100.0) -> Polygon:
    t = np.linspace(0, 2 * np.pi, 6, endpoint=False) + np.pi / 6
    return Polygon(np.c_[r * np.cos(t), r * np.sin(t)])


DOMAINS = {
    "circle": circle_domain,
    "rounded": rounded_rect_domain,
    "rect": rect_domain,
    "hexagon": hexagon_domain,
}


# ----------------------------------------------------------- power cells ---
def _half_plane(a: np.ndarray, b: float) -> Polygon:
    n = float(np.linalg.norm(a))
    ah = a / n
    p0 = ah * (b / n)
    d = np.array([-ah[1], ah[0]])
    return Polygon([p0 + d * BIG, p0 - d * BIG, p0 - d * BIG - ah * BIG, p0 + d * BIG - ah * BIG])


def _corners(bounds):
    minx, miny, maxx, maxy = bounds
    return np.array([[minx, miny], [maxx, miny], [maxx, maxy], [minx, maxy]])


def power_cells(domain: Polygon, sites: np.ndarray, weights: np.ndarray) -> list[Polygon]:
    """Power diagram of `sites` clipped to `domain`.

    Constraints are applied nearest-first and any half-plane that already contains the
    cell's bounding box is skipped, which keeps large inputs practical.
    """
    cells = []
    n = len(sites)
    order_all = np.argsort(np.linalg.norm(sites[:, None, :] - sites[None, :, :], axis=-1), axis=1)
    for i in range(n):
        cell = domain
        si = sites[i]
        for j in order_all[i]:
            if i == j:
                continue
            sj = sites[j]
            a = 2.0 * (sj - si)
            if np.linalg.norm(a) < 1e-12:
                continue
            b = float(sj @ sj - si @ si - weights[j] + weights[i])
            if np.all(_corners(cell.bounds) @ a <= b):
                continue                       # the cell already satisfies this constraint
            cell = cell.intersection(_half_plane(a, b))
            if cell.is_empty:
                break
        if (not cell.is_empty) and cell.geom_type != "Polygon":
            polys = [g for g in getattr(cell, "geoms", []) if g.geom_type == "Polygon"]
            cell = max(polys, key=lambda g: g.area) if polys else Polygon()
        cells.append(cell)
    return cells


# ------------------------------------------------------------ layout ------
def _pack_init(domain: Polygon, values: np.ndarray, seed: int, tries: int = 3000) -> np.ndarray:
    """Seed the sites like a rough circle packing so the solver starts close to home."""
    rng = np.random.default_rng(seed)
    minx, miny, maxx, maxy = domain.bounds
    area = domain.area
    radii = np.sqrt(values / values.sum() * area / np.pi)
    pos = np.zeros((len(values), 2))
    placed: list[tuple[np.ndarray, float]] = []
    for idx in np.argsort(-values):
        best, best_score = None, -np.inf
        for _ in range(tries):
            p = np.array([rng.uniform(minx, maxx), rng.uniform(miny, maxy)])
            if not domain.contains(Point(p)):
                continue
            score = domain.exterior.distance(Point(p)) - 0.55 * radii[idx]
            ok = True
            for q, rq in placed:
                s = float(np.linalg.norm(p - q)) - 0.92 * (radii[idx] + rq)
                if s < 0:
                    ok = False
                    break
                score = min(score, s)
            if not ok:
                continue
            if score > best_score:
                best_score, best = score, p
            if best_score > 0.25 * radii[idx]:
                break
        if best is None:
            c = domain.centroid
            best = np.array([c.x, c.y]) + rng.normal(0, 0.02 * np.sqrt(area), 2)
        pos[idx] = best
        placed.append((best, radii[idx]))
    return pos


def layout(domain: Polygon, values, iterations: int = 200, seed: int = 0,
           relax: float = 0.55, progress=None, tolerance: float = 0.004) -> list[Polygon]:
    """Return polygons whose areas are proportional to `values`."""
    values = np.asarray(values, dtype=float)
    values = np.where(values <= 0, values[values > 0].min() * 1e-3 if (values > 0).any() else 1.0,
                      values)
    n = len(values)
    if n == 1:
        return [domain]

    area = domain.area
    target = values / values.sum() * area
    sites = _pack_init(domain, values, seed)
    weights = np.zeros(n)
    centre = np.array([domain.centroid.x, domain.centroid.y])

    for it in range(iterations):
        cells = power_cells(domain, sites, weights)
        areas = np.array([c.area if not c.is_empty else 0.0 for c in cells])
        perim = np.array([c.length if not c.is_empty else 0.0 for c in cells])

        d = np.linalg.norm(sites[:, None, :] - sites[None, :, :], axis=-1)
        np.fill_diagonal(d, np.inf)
        nn = d.min(axis=1)

        dw = np.zeros(n)
        for i in range(n):
            if areas[i] <= 1e-12 or perim[i] <= 1e-12:
                dw[i] = 0.35 * nn[i] ** 2 + 0.02 * area
            else:
                dw[i] = 2.0 * nn[i] * (target[i] - areas[i]) / perim[i]
        weights = weights + relax * dw
        weights -= weights.max()
        weights = np.maximum(weights, -4.0 * area)

        for i, c in enumerate(cells):
            if (not c.is_empty) and c.area > 1e-12:
                cen = c.centroid
                sites[i] = sites[i] + 0.9 * (np.array([cen.x, cen.y]) - sites[i])
        for i in range(n):
            if not domain.contains(Point(sites[i])):
                pt = domain.exterior.interpolate(domain.exterior.project(Point(sites[i])))
                v = centre - np.array([pt.x, pt.y])
                sites[i] = np.array([pt.x, pt.y]) + v / (np.linalg.norm(v) + 1e-9) * 0.01 * np.sqrt(area)

        if progress is not None and (it % 5 == 0 or it == iterations - 1):
            progress(int(100 * (it + 1) / iterations))

        # stop as soon as every cell is within tolerance of its target area
        if it >= 25 and it % 5 == 0:
            err = float(np.max(np.abs(areas - target) / target))
            if err < tolerance:
                break

    return power_cells(domain, sites, weights)


def max_area_error(cells, values) -> float:
    a = np.array([c.area if not c.is_empty else 0.0 for c in cells])
    if a.sum() <= 0:
        return 1.0
    t = np.asarray(values, dtype=float) / np.sum(values) * a.sum()
    return float(np.max(np.abs(a - t) / t))


# --------------------------------------------------------- item records ---
@dataclass
class Item:
    name: str                      # primary label, usually the English one
    value: float
    group: str = ""
    iso: str = ""
    height: float | None = None
    color: str = ""
    note: str = ""
    name_fa: str = ""              # optional Persian label
    group_fa: str = ""             # optional Persian group label
    flag_image: str = ""           # optional path to a real flag image

    def label(self, language: str = "auto") -> str:
        """Which name to draw. 'auto' keeps whatever the sheet provided."""
        fa, en = self.name_fa.strip(), self.name.strip()
        if language == "fa":
            return fa or en
        if language == "en":
            return en or fa
        if language == "both" and fa and en and fa != en:
            return f"{en}\n{fa}"
        return en or fa

    def group_label(self, language: str = "auto") -> str:
        fa, en = self.group_fa.strip(), self.group.strip()
        if language == "fa":
            return fa or en
        if language == "en":
            return en or fa
        if language == "both" and fa and en and fa != en:
            return f"{en} | {fa}"
        return en or fa


@dataclass
class Placed:
    item: Item
    polygon: Polygon
    color: str
    group_polygon: Polygon | None = None
    group_index: int = 0
    rank: int = 0
    share: float = 0.0


@dataclass
class LayoutResult:
    placed: list[Placed] = field(default_factory=list)
    group_cells: list[tuple[str, Polygon, float]] = field(default_factory=list)
    domain: Polygon | None = None
    total: float = 0.0
    error: float = 0.0


def build_layout(items: list[Item], domain: Polygon, quality: str = "normal",
                 seed: int = 0, progress=None) -> LayoutResult:
    """Two-level layout: groups first (when present), then items inside each group."""
    iters = QUALITY.get(quality, 200)
    total = sum(max(i.value, 0) for i in items)
    result = LayoutResult(domain=domain, total=total)

    groups: dict[str, list[Item]] = {}
    for it in items:
        groups.setdefault(it.group or "", []).append(it)

    use_groups = len(groups) > 1 or (len(groups) == 1 and "" not in groups)

    if use_groups:
        names = list(groups.keys())
        gvals = [sum(max(i.value, 0) for i in groups[g]) for g in names]
        gcells = layout(domain, gvals, iterations=iters, seed=seed,
                        progress=(lambda p: progress(int(p * 0.4))) if progress else None)
    else:
        names = [""]
        gcells = [domain]

    errors = []
    for gi, (gname, gcell) in enumerate(zip(names, gcells)):
        members = sorted(groups[gname], key=lambda x: -x.value)
        vals = [max(m.value, 0) for m in members]
        if len(members) == 1:
            cells = [gcell]
        else:
            cells = layout(gcell, vals, iterations=iters, seed=seed + 11 * (gi + 1))
            errors.append(max_area_error(cells, vals))
        for rank, (m, c) in enumerate(zip(members, cells)):
            result.placed.append(Placed(item=m, polygon=c, color=m.color or "",
                                        group_polygon=gcell, group_index=gi, rank=rank,
                                        share=(m.value / total * 100) if total else 0.0))
        gshare = (sum(vals) / total * 100) if total else 0.0
        result.group_cells.append((gname, gcell, gshare))
        if progress:
            progress(40 + int(60 * (gi + 1) / len(names)))

    result.error = max(errors) if errors else 0.0
    return result
