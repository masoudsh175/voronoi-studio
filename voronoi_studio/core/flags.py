"""Simplified circular flag badges drawn with matplotlib primitives.

Each entry is a small declarative spec so adding a country stays a one-liner:
    bands   -- horizontal stripes, top to bottom
    vbands  -- vertical stripes, left to right
    bg      -- solid field colour
    circle  -- (dx, dy, r, colour) in units of the badge radius
    crescent-- (dx, dy, r, colour) draws a crescent by masking two circles
    stars   -- [(dx, dy, r), ...] with `star_color`
    canton  -- (colour, n_dots) for a flag with an upper-left canton
    cross   -- (colour, thickness) for a Nordic-style cross
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Circle, Polygon as MplPoly, Rectangle

FLAGS: dict[str, dict] = {
    "CN": dict(bg="#DE2910", star_color="#FFDE00",
               stars=[(-0.35, 0.32, 0.30), (0.10, 0.62, 0.11), (0.34, 0.44, 0.11),
                      (0.34, 0.10, 0.11), (0.10, -0.08, 0.11)]),
    "RU": dict(bands=["#FFFFFF", "#0039A6", "#D52B1E"]),
    "TJ": dict(bands=["#CC0000", "#FFFFFF", "#006600"], circle=(0, 0, 0.20, "#F8C300")),
    "BO": dict(bands=["#D52B1E", "#F9E300", "#007934"]),
    "MM": dict(bands=["#FECB00", "#34B233", "#EA2839"], star_color="#FFFFFF",
               stars=[(0, 0, 0.45)]),
    "TR": dict(bg="#E30A17", crescent=(-0.08, 0, 0.42, "#FFFFFF"), star_color="#FFFFFF",
               stars=[(0.46, 0, 0.20)]),
    "AU": dict(bg="#00247D", canton=("#00247D", 0), star_color="#FFFFFF",
               stars=[(0.30, -0.35, 0.24), (0.55, 0.30, 0.13), (0.20, 0.20, 0.10)],
               union=True),
    "NZ": dict(bg="#00247D", union=True, star_color="#CC142B",
               stars=[(0.35, -0.30, 0.16), (0.55, 0.18, 0.12)]),
    "KZ": dict(bg="#00AFCA", circle=(0, 0.05, 0.30, "#FEC50C")),
    "KG": dict(bg="#E8112D", circle=(0, 0, 0.34, "#FFEF00")),
    "MX": dict(vbands=["#006847", "#FFFFFF", "#CE1126"], circle=(0, 0, 0.18, "#8B5A2B")),
    "PK": dict(bg="#01411C", left_bar=("#FFFFFF", 0.28), crescent=(0.18, 0, 0.40, "#FFFFFF"),
               star_color="#FFFFFF", stars=[(0.55, 0.25, 0.13)]),
    "VN": dict(bg="#DA251D", star_color="#FFFF00", stars=[(0, 0, 0.55)]),
    "LA": dict(bands=["#CE1126", "#002868", "#CE1126"], circle=(0, 0, 0.26, "#FFFFFF")),
    "IR": dict(bands=["#239F40", "#FFFFFF", "#DA0000"], circle=(0, 0, 0.16, "#DA0000")),
    "GT": dict(vbands=["#4997D0", "#FFFFFF", "#4997D0"]),
    "CA": dict(vbands=["#FF0000", "#FFFFFF", "#FF0000"], star_color="#FF0000",
               stars=[(0, 0, 0.34)]),
    "US": dict(stripes=("#B22234", "#FFFFFF", 8), canton=("#3C3B6E", 6)),
    "GB": dict(bg="#00247D", union=True),
    "IN": dict(bands=["#FF9933", "#FFFFFF", "#138808"], circle=(0, 0, 0.16, "#000088")),
    "BR": dict(bg="#009C3B", circle=(0, 0, 0.40, "#002776"), diamond="#FFDF00"),
    "ID": dict(bands=["#CE1126", "#FFFFFF"]),
    "JP": dict(bg="#FFFFFF", circle=(0, 0, 0.34, "#BC002D")),
    "KR": dict(bg="#FFFFFF", circle=(0, 0, 0.28, "#CD2E3A")),
    "DE": dict(bands=["#000000", "#DD0000", "#FFCE00"]),
    "FR": dict(vbands=["#0055A4", "#FFFFFF", "#EF4135"]),
    "IT": dict(vbands=["#009246", "#FFFFFF", "#CE2B37"]),
    "ES": dict(bands=["#AA151B", "#F1BF00", "#F1BF00", "#AA151B"]),
    "NL": dict(bands=["#AE1C28", "#FFFFFF", "#21468B"]),
    "BE": dict(vbands=["#000000", "#FDDA24", "#EF3340"]),
    "AT": dict(bands=["#ED2939", "#FFFFFF", "#ED2939"]),
    "CH": dict(bg="#D52B1E", cross=("#FFFFFF", 0.22)),
    "SE": dict(bg="#006AA7", cross=("#FECC00", 0.20), nordic=True),
    "NO": dict(bg="#BA0C2F", cross=("#FFFFFF", 0.26), nordic=True),
    "FI": dict(bg="#FFFFFF", cross=("#002F6C", 0.22), nordic=True),
    "PL": dict(bands=["#FFFFFF", "#DC143C"]),
    "UA": dict(bands=["#0057B7", "#FFD700"]),
    "EG": dict(bands=["#CE1126", "#FFFFFF", "#000000"]),
    "SA": dict(bg="#006C35"),
    "AE": dict(bands=["#00732F", "#FFFFFF", "#000000"], left_bar=("#FF0000", 0.26)),
    "ZA": dict(bands=["#007A4D", "#FFFFFF", "#DE3831"]),
    "NG": dict(vbands=["#008751", "#FFFFFF", "#008751"]),
    "DZ": dict(vbands=["#006233", "#FFFFFF"], crescent=(0.06, 0, 0.34, "#D21034")),
    "MA": dict(bg="#C1272D", star_color="#006233", stars=[(0, 0, 0.36)]),
    "KE": dict(bands=["#000000", "#BB0000", "#006600"]),
    "CI": dict(vbands=["#F77F00", "#FFFFFF", "#009E60"]),
    "PE": dict(vbands=["#D91023", "#FFFFFF", "#D91023"]),
    "CO": dict(bands=["#FCD116", "#FCD116", "#003893", "#CE1126"]),
    "CL": dict(bands=["#FFFFFF", "#D52B1E"], canton=("#0039A6", 1)),
    "AR": dict(bands=["#74ACDF", "#FFFFFF", "#74ACDF"], circle=(0, 0, 0.14, "#F6B40E")),
    "TH": dict(bands=["#A51931", "#F4F5F8", "#2D2A4A", "#F4F5F8", "#A51931"]),
    "PH": dict(bands=["#0038A8", "#CE1126"], left_bar=("#FFFFFF", 0.30)),
    "MY": dict(stripes=("#CC0001", "#FFFFFF", 7), canton=("#010066", 1)),
    "BD": dict(bg="#006A4E", circle=(-0.08, 0, 0.30, "#F42A41")),
    "MN": dict(vbands=["#C4272F", "#015197", "#C4272F"]),
}

GENERIC = dict(bg="#B9AE94")


def _clip_all(patches, clip):
    for p in patches:
        p.set_clip_path(clip)


def _star_points(x, y, r, rot=0.0):
    pts = []
    for i in range(10):
        ang = rot + np.pi / 2 + i * np.pi / 5
        rad = r if i % 2 == 0 else r * 0.42
        pts.append((x + rad * np.cos(ang), y + rad * np.sin(ang)))
    return pts


def draw_flag(ax, x: float, y: float, r: float, iso: str, ring: str = "#FFFFFF",
              lw: float = 1.2, z: int = 20) -> None:
    """Draw a circular flag badge of radius r centred at (x, y)."""
    spec = FLAGS.get((iso or "").upper(), GENERIC)
    base = Circle((x, y), r, facecolor="#FFFFFF", edgecolor="none", zorder=z)
    ax.add_patch(base)
    made = []

    def band(colors, horizontal=True):
        n = len(colors)
        for i, c in enumerate(colors):
            if horizontal:
                p = Rectangle((x - r, y + r - (i + 1) * 2 * r / n), 2 * r, 2 * r / n,
                              facecolor=c, edgecolor="none", zorder=z + 1)
            else:
                p = Rectangle((x - r + i * 2 * r / n, y - r), 2 * r / n, 2 * r,
                              facecolor=c, edgecolor="none", zorder=z + 1)
            ax.add_patch(p)
            made.append(p)

    if "bg" in spec:
        p = Circle((x, y), r, facecolor=spec["bg"], edgecolor="none", zorder=z + 1)
        ax.add_patch(p)
        made.append(p)
    if "bands" in spec:
        band(spec["bands"], True)
    if "vbands" in spec:
        band(spec["vbands"], False)
    if "stripes" in spec:
        c1, c2, n = spec["stripes"]
        band([c1 if i % 2 == 0 else c2 for i in range(n)], True)
    if spec.get("union"):
        for p in [Rectangle((x - r, y), r, r, facecolor="#00247D", edgecolor="none", zorder=z + 2),
                  Rectangle((x - r, y + r * 0.42), r, r * 0.17, facecolor="#FFFFFF", zorder=z + 3),
                  Rectangle((x - r * 0.58, y), r * 0.17, r, facecolor="#FFFFFF", zorder=z + 3)]:
            ax.add_patch(p)
            made.append(p)
    if "canton" in spec:
        color, dots = spec["canton"]
        p = Rectangle((x - r, y), r * 1.05, r, facecolor=color, edgecolor="none", zorder=z + 2)
        ax.add_patch(p)
        made.append(p)
        for i in range(min(dots, 6)):
            col, row = i % 3, i // 3
            d = Circle((x - r * 0.82 + col * r * 0.30, y + r * 0.28 + row * r * 0.38),
                       r * 0.07, facecolor="#FFFFFF", edgecolor="none", zorder=z + 3)
            ax.add_patch(d)
            made.append(d)
    if "left_bar" in spec:
        color, frac = spec["left_bar"]
        p = Rectangle((x - r, y - r), 2 * r * frac, 2 * r, facecolor=color,
                      edgecolor="none", zorder=z + 2)
        ax.add_patch(p)
        made.append(p)
    if "cross" in spec:
        color, th = spec["cross"]
        offset = -r * 0.22 if spec.get("nordic") else 0.0
        for p in [Rectangle((x - r, y - r * th), 2 * r, 2 * r * th, facecolor=color, zorder=z + 2),
                  Rectangle((x + offset - r * th, y - r), 2 * r * th, 2 * r,
                            facecolor=color, zorder=z + 2)]:
            ax.add_patch(p)
            made.append(p)
    if "diamond" in spec:
        p = MplPoly([(x, y + r * 0.72), (x + r * 0.80, y), (x, y - r * 0.72), (x - r * 0.80, y)],
                    closed=True, facecolor=spec["diamond"], edgecolor="none", zorder=z + 2)
        ax.add_patch(p)
        made.append(p)
        c = Circle((x, y), r * 0.34, facecolor="#002776", edgecolor="none", zorder=z + 3)
        ax.add_patch(c)
        made.append(c)
    if "crescent" in spec:
        dx, dy, rr, color = spec["crescent"]
        outer = Circle((x + dx * r, y + dy * r), rr * r, facecolor=color,
                       edgecolor="none", zorder=z + 3)
        inner_bg = spec.get("bg") or (spec.get("vbands") or spec.get("bands") or ["#FFFFFF"])[-1]
        inner = Circle((x + (dx + 0.13) * r, y + dy * r), rr * r * 0.80,
                       facecolor=inner_bg, edgecolor="none", zorder=z + 4)
        ax.add_patch(outer)
        ax.add_patch(inner)
        made += [outer, inner]
    if "circle" in spec:
        dx, dy, rr, color = spec["circle"]
        p = Circle((x + dx * r, y + dy * r), rr * r, facecolor=color, edgecolor="none", zorder=z + 4)
        ax.add_patch(p)
        made.append(p)
    for (dx, dy, rr) in spec.get("stars", []):
        p = MplPoly(_star_points(x + dx * r, y + dy * r, rr * r), closed=True,
                    facecolor=spec.get("star_color", "#FFFFFF"), edgecolor="none", zorder=z + 5)
        ax.add_patch(p)
        made.append(p)

    _clip_all(made, base)
    ax.add_patch(Circle((x, y), r, facecolor="none", edgecolor=ring, linewidth=lw, zorder=z + 8))


def known_isos() -> list[str]:
    return sorted(FLAGS.keys())


def draw_flag_image(ax, x: float, y: float, r: float, path: str,
                    ring: str = "#FFFFFF", lw: float = 1.2, z: int = 20) -> bool:
    """Draw a real flag image clipped to a circle.

    Returns False when the file cannot be read, so the caller can fall back to the
    drawn badge rather than leaving a hole in the chart.
    """
    import matplotlib.image as mpimg
    from matplotlib.patches import Circle as _Circle

    try:
        img = mpimg.imread(path)
    except Exception:
        return False

    clip = _Circle((x, y), r, transform=ax.transData, facecolor="none", edgecolor="none")
    ax.add_patch(clip)
    handle = ax.imshow(img, extent=[x - r, x + r, y - r, y + r], zorder=z,
                       interpolation="bilinear", aspect="auto")
    handle.set_clip_path(clip)
    ax.add_patch(_Circle((x, y), r, facecolor="none", edgecolor=ring,
                         linewidth=lw, zorder=z + 8))
    return True
