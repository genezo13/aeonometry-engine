"""The sky picture: the Sky Seal drawn as one disc holding the whole sphere.

The disc is an azimuthal equidistant projection about the zenith extended to
the full sphere: the zenith (Crown) is the centre, the horizon (Heart) is the
ring at half the radius, and the nadir (Root) is the rim. East is on the left,
as seen lying on your back with your head to the north. The sky below the
horizon lies between the Heart and the rim, veiled.

Drawn from the Sky Seal's birth data with the engine's own frames: stars to
magnitude 6.0 (HYG v4.1) tinted by B-V, IAU boundaries, constellation names,
the ecliptic, Field, Frequency, Flame and Form, the twelve Campanus sectors,
the Sun, Moon (at its phase) and planets. Outside the rim, the 256 bits of the
Seal's SHA-256 code and the code itself. The Milky Way follows the galactic
plane with an illustrative brightness profile. Output is SVG, deterministic.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from html import escape

import erfa
import numpy as np

from .boundaries import R_GCRS_TO_B1875
from .catalog import DATA_DIR, load
from .lattice import Birth, Sky, verify_seal
from .orders import CONSTELLATIONS
from .reading import moon_phase

PICTURE_VERSION = "0.3.0"
STAR_FILE = "stars_v6_hyg41.csv"
W = H = 1200
R = 430
CX, CY = 600, 600

# One palette for every drawing: the release colours of the brand book, night theme. scripts/build_site.py uses it too.
INK = {"ground": "#08090b", "sky0": "#101115", "sky1": "#17181d", "heart_glow": "#2b261c", "sky2": "#111216",
       "sky3": "#0a0b0e", "centre": "#0d0e11", "veil": "#0a0b0e", "surface": "#15171c", "dust": "#050506", "moon_dark": "#2a2b30",
       "line": "#a59479", "rule": "#414248", "label": "#b4b5ba", "text": "#f7f3e9", "quiet": "#b4b5ba", "faint": "#989a9d",
       "gold": "#e4bd7e", "gold2": "#c79a55", "great_year": "#eed19e", "root": "#cbd6ff", "horizon": "#fffef8", "mw": "#ccc2ab",
       "sea": "#191b20", "land": "#4a4436", "star": "#ecf0ff"}
SANS = "Geist, 'Helvetica Neue', Arial, sans-serif"
MONO = "'Geist Mono', ui-monospace, monospace"
PLANET = {"Sun": "#ffd88a", "Mercury": "#c7cede", "Venus": "#fff1c8", "Mars": "#ff8f6a", "Jupiter": "#f6dcae",
          "Saturn": "#f0d9a0", "Uranus": "#a8eef2", "Neptune": "#93b8ff"}
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


# --------------------------------------------------------------------------
# Geometry
# --------------------------------------------------------------------------
def _unit(ra, dec):
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=-1)


def _hvec(alt, az):
    a, z = np.radians(alt), np.radians(az)
    return np.array([np.cos(a) * np.sin(z), np.cos(a) * np.cos(z), np.sin(a)])


def _project(h):
    """Horizon unit vectors (east, north, up) -> (x, y) on the full-sphere disc."""
    h = np.atleast_2d(h)
    alt = np.degrees(np.arcsin(np.clip(h[:, 2], -1, 1)))
    az = np.arctan2(h[:, 0], h[:, 1])
    r = (90.0 - alt) / 180.0 * R
    return CX - r * np.sin(az), CY - r * np.cos(az)


def _path(x, y, breaks=None):
    """SVG path through the points, broken where `breaks` is True or a jump crosses the rim."""
    jump = np.r_[False, np.hypot(np.diff(x), np.diff(y)) > 60]
    if breaks is not None:
        jump = jump | breaks
    out, seg = [], []
    for i in range(len(x)):
        if jump[i] and len(seg) > 1:
            out.append("M" + "L".join(seg))
        if jump[i]:
            seg = []
        seg.append(f"{x[i]:.1f},{y[i]:.1f}")
    if len(seg) > 1:
        out.append("M" + "L".join(seg))
    return " ".join(out)


@lru_cache(maxsize=1)
def _edges():
    """Unique IAU boundary edges, densified to about one point per degree, B1875 unit vectors."""
    d = json.load(open(DATA_DIR / "iau_boundaries_b1875.json"))["constellations"]
    seen, polys = set(), []
    for rings in d.values():
        for ring in rings:
            for (ra1, de1), (ra2, de2) in zip(ring[:-1], ring[1:]):
                key = tuple(sorted(((round(ra1, 5), round(de1, 5)), (round(ra2, 5), round(de2, 5)))))
                if key in seen:
                    continue
                seen.add(key)
                dra = ((ra2 - ra1 + 12.0) % 24.0) - 12.0
                span = max(abs(dra) * 15 * np.cos(np.radians((de1 + de2) / 2)), abs(de2 - de1))
                n = max(2, int(np.ceil(span)) + 1)
                t = np.linspace(0, 1, n)
                polys.append(_unit(np.radians((ra1 + t * dra) * 15.0), np.radians(de1 + t * (de2 - de1))))
    return polys


@lru_cache(maxsize=1)
def _catalog():
    import csv
    cat = load(STAR_FILE, mag_limit=6.0)
    proper = [r["proper"] for r in csv.DictReader(open(DATA_DIR / STAR_FILE))]
    return cat, proper


def _milky_way():
    """Galactic-plane ribbons (galactic l, b in degrees) with an illustrative brightness each."""
    out = []
    wrap = lambda x: (x + 180) % 360 - 180
    for l0 in np.arange(0, 360, 4.0):
        lw = wrap(l0 + 2)
        core = math.exp(-(lw / 38) ** 2)
        inten = 0.22 + 0.78 * core + 0.3 * math.exp(-((lw - 78) / 22) ** 2)
        widen = 1 + 0.7 * core
        for w, a in ((2.5, 1.0), (6, .55), (11, .3), (17, .14)):
            ls = np.linspace(l0, l0 + 4.6, 4)
            pts = [(l, w * widen * (1 + 0.15 * math.sin(l / 9))) for l in ls] + \
                  [(l, -w * widen * (1 + 0.12 * math.cos(l / 7))) for l in ls[::-1]]
            out.append((pts, inten * a, "mw"))
    for l0 in np.arange(8, 74, 3.0):                     # the Great Rift, Cygnus to Ophiuchus
        ls = np.linspace(l0, l0 + 3.4, 3)
        pts = [(l, 4.2 - 0.001 * (l - 40) ** 2) for l in ls] + [(l, -0.6) for l in ls[::-1]]
        out.append((pts, 0.75, "rift"))
    th = np.linspace(0, 2 * np.pi, 24)
    for s, a in ((1.0, .6), (0.55, .8)):                 # the bulge
        out.append(([(16 * s * math.cos(q), 10 * s * math.sin(q)) for q in th], a, "mw"))
    return out


# --------------------------------------------------------------------------
# Drawing helpers
# --------------------------------------------------------------------------
def _text(x, y, s, size=12, fill=None, anchor="middle", family=SANS, weight=400, ls=0.0, op=1.0, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:.1f}" fill="{fill or INK["text"]}" text-anchor="{anchor}" '
            f'font-family="{family}" font-weight="{weight}" letter-spacing="{ls}" opacity="{op:.2f}"{extra}>{escape(s)}</text>')


def _sparkle(x, y, s, fill):
    q = .18
    return (f'<path d="M{x:.1f},{y - s:.1f} Q{x + s * q:.1f},{y - s * q:.1f} {x + s:.1f},{y:.1f} '
            f'Q{x + s * q:.1f},{y + s * q:.1f} {x:.1f},{y + s:.1f} Q{x - s * q:.1f},{y + s * q:.1f} '
            f'{x - s:.1f},{y:.1f} Q{x - s * q:.1f},{y - s * q:.1f} {x:.1f},{y - s:.1f}Z" fill="{fill}"/>')


# --------------------------------------------------------------------------
# Labels: placed last, by priority, so that no two overlap and none covers a mark
# --------------------------------------------------------------------------
def _width(text, size, family, ls):
    k = 0.61 if family == MONO else 0.54
    wide = sum(1 for ch in text if ch in "MWmw@") * 0.25
    return (len(text) + wide) * size * k + max(0, len(text) - 1) * ls


class _Labels:
    """Greedy placement: each label takes the first candidate box that is free."""
    DIRS = [(1, 0), (-1, 0), (0, -1), (0, 1), (1, -1), (-1, -1), (1, 1), (-1, 1)]

    def __init__(self):
        self.boxes, self.out, self.leaders = [], [], []

    @staticmethod
    def _hit(a, b, pad=2.0):
        return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])

    def free(self, box, limit=None):
        if limit is not None:
            cx, cy, rr = limit
            for (x, y) in ((box[0], box[1]), (box[2], box[1]), (box[0], box[3]), (box[2], box[3])):
                if math.hypot(x - cx, y - cy) > rr:
                    return False
        return not any(self._hit(box, b) for b in self.boxes)

    def block(self, x, y, r):
        """A mark the labels must not cover."""
        self.boxes.append((x - r, y - r, x + r, y + r))

    def fixed(self, x, y, lines, anchor="middle"):
        """A label that stays where it is; others keep clear of it."""
        box = self._box(x, y, lines, anchor)
        self.boxes.append(box)
        self._emit(x, y, lines, anchor)

    @staticmethod
    def _box(x, y, lines, anchor):
        w = max(_width(t, sz, fam, ls) for t, sz, _, fam, _, ls, _ in lines)
        h = sum(sz * 1.18 for _, sz, *_ in lines)
        top = y - lines[0][1] * 0.82
        left = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
        return (left, top, left + w, top + h)

    def _emit(self, x, y, lines, anchor):
        yy = y
        for t, sz, fill, fam, wt, ls, op in lines:
            self.out.append(_text(x, yy, t, sz, fill, anchor, fam, wt, ls, op))
            yy += sz * 1.18

    def place(self, mx, my, r, lines, prefer=None, steps=(0, 14, 30, 52), leader=None, limit=None, drop=False):
        """Put a label beside the mark at (mx, my) of radius r. Returns True if placed."""
        dirs = list(self.DIRS)
        if prefer:
            dirs.sort(key=lambda d: -(d[0] * prefer[0] + d[1] * prefer[1]) / (math.hypot(*d) or 1))
        h = sum(sz * 1.18 for _, sz, *_ in lines)
        first = lines[0][1]
        for step in steps:
            for dx, dy in dirs:
                g = r + 6 + step
                anchor = "start" if dx > 0 else ("end" if dx < 0 else "middle")
                x = mx + dx * g
                if dy < 0:
                    y = my - g - h + first * 0.82
                elif dy > 0:
                    y = my + g + first * 0.82
                else:
                    y = my - h / 2 + first * 0.82
                if dx and dy:
                    x, y = mx + dx * g * 0.75, (my - g * 0.75 - h + first * 0.82) if dy < 0 else (my + g * 0.75 + first * 0.82)
                box = self._box(x, y, lines, anchor)
                if self.free(box, limit):
                    self.boxes.append(box)
                    self._emit(x, y, lines, anchor)
                    if step and leader:
                        bx = min(max(mx, box[0]), box[2])
                        by = min(max(my, box[1]), box[3])
                        L = math.hypot(bx - mx, by - my)
                        if L > r + 4:
                            ux, uy = (bx - mx) / L, (by - my) / L
                            self.leaders.append(f'<path d="M{mx + ux * (r + 2):.1f},{my + uy * (r + 2):.1f}'
                                                f'L{bx - ux * 3:.1f},{by - uy * 3:.1f}" stroke="{leader}" '
                                                f'stroke-width=".7" opacity=".7"/>')
                    return True
        if not drop:   # nowhere free: keep it beside the mark rather than lose it
            anchor = "start"
            x, y = mx + r + 6, my - h / 2 + first * 0.82
            self.boxes.append(self._box(x, y, lines, anchor))
            self._emit(x, y, lines, anchor)
            return True
        return False

    def svg(self):
        return "".join(self.leaders) + "".join(self.out)


def _bv_rgb(bv):
    pts = [(-0.4, (155, 178, 255)), (0.0, (196, 212, 255)), (0.35, (236, 240, 255)), (0.6, (255, 246, 232)),
           (0.85, (255, 228, 196)), (1.2, (255, 206, 150)), (1.6, (255, 176, 110)), (2.2, (255, 140, 80))]
    bv = min(max(float(bv), -0.4), 2.2)
    for (x0, c0), (x1, c1) in zip(pts[:-1], pts[1:]):
        if bv <= x1:
            f = (bv - x0) / (x1 - x0)
            return "#%02x%02x%02x" % tuple(int(c0[i] + f * (c1[i] - c0[i])) for i in range(3))
    return "#ff8c50"


def _moon(x, y, r, k, sx, sy):
    """Moon disc of lit fraction k; the bright limb faces the screen point (sx, sy)."""
    ang = math.degrees(math.atan2(sy - y, sx - x))
    e = abs(2 * k - 1) * r
    sweep = 1 if k > 0.5 else 0
    d = f"M0,{-r:.2f} A{r:.2f},{r:.2f} 0 0 1 0,{r:.2f} A{e:.2f},{r:.2f} 0 0 {sweep} 0,{-r:.2f}Z"
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f})">'
            f'<circle r="{r * 2.4:.1f}" fill="#f4f1e6" opacity=".10" filter="url(#soft)"/>'
            f'<circle r="{r:.2f}" fill="{INK["moon_dark"]}"/><path d="{d}" fill="#f4f1e6"/></g>')


DEFS = """<defs>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>
<filter id="mwf" x="-20%" y="-20%" width="140%" height="140%">
 <feGaussianBlur in="SourceGraphic" stdDeviation="6" result="b"/>
 <feTurbulence type="fractalNoise" baseFrequency="0.022" numOctaves="4" seed="11" result="n"/>
 <feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.6 -0.35" result="na"/>
 <feComposite in="b" in2="na" operator="arithmetic" k1="1.25" k2="0.38" k3="0" k4="0"/>
</filter>
<radialGradient id="sky" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{sky0}"/><stop offset=".46" stop-color="{sky1}"/>
<stop offset=".5" stop-color="{heart_glow}"/><stop offset=".54" stop-color="{sky2}"/><stop offset="1" stop-color="{sky3}"/></radialGradient>
<radialGradient id="bg" cx="50%" cy="50%" r="60%"><stop offset="0" stop-color="{centre}"/><stop offset="1" stop-color="{ground}"/></radialGradient>
<clipPath id="disc"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
</defs>"""


# --------------------------------------------------------------------------
# The picture
# --------------------------------------------------------------------------
def sky_picture(rec):
    """SVG of the Sky Seal for a verified Sky Seal record."""
    if not verify_seal(rec):
        raise ValueError("the Sky Seal does not verify")
    return _draw(rec, live=False)


def live_picture(rec, compact=False):
    """SVG of the sky at one moment (a record from live.moment): the disc alone, no seal ring.

    compact=True is for phone-width display: the same sky with only the main labels, set large enough to read."""
    return _draw(rec, live=True, compact=compact)


def _draw(rec, live=False, compact=False):
    z = 2.3 if compact else 1.0                                  # label size
    bold = 1.85 if compact else 1.0                              # line weight
    b = rec["birth"]
    t = b["utc"]
    sky = Sky(Birth(int(t[:4]), int(t[5:7]), int(t[8:10]), int(t[11:13]), int(t[14:16]), float(t[17:]),
                    b["lat"], b["lon"]), precession=rec["precession"])
    below_dim = lambda h: 0.55 if h[2] < 0 else 1.0
    lat_s = f"{abs(b['lat']):.2f}° {'N' if b['lat'] >= 0 else 'S'}"
    lon_s = f"{abs(b['lon']):.2f}° {'E' if b['lon'] >= 0 else 'W'}"
    months = ["", "JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER",
              "OCTOBER", "NOVEMBER", "DECEMBER"]
    date_s = f"{int(t[8:10])} {months[int(t[5:7])]} {int(t[:4])}"

    aria = ("The whole sky at this moment, above and below the horizon" if live else
            "Sky Seal: the whole sky at birth, above and below the horizon")
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" '
         f'width="{W}" height="{H}" role="img" aria-label="{aria}">',
         DEFS.format(cx=CX, cy=CY, r=R, **INK),
         f'<rect width="{W}" height="{H}" fill="url(#bg)"/>',
         f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="url(#sky)"/>']

    # Milky Way
    mw = []
    for pts, a, kind in _milky_way():
        lb = np.radians(np.array(pts))
        ra_, de_ = erfa.g2icrs(lb[:, 0] % (2 * np.pi), lb[:, 1])
        x, y = _project(sky.to_horizon(sky.gcrs_to_date(_unit(ra_, de_))))
        if np.hypot(np.diff(x), np.diff(y)).max() > 120:
            continue
        d = "M" + "L".join(f"{xx:.1f},{yy:.1f}" for xx, yy in zip(x, y)) + "Z"
        mw.append(f'<path d="{d}" fill="{INK["mw"] if kind == "mw" else INK["dust"]}" '
                  f'fill-opacity="{a * (0.16 if kind == "mw" else 0.55):.3f}"/>')
    s.append('<g clip-path="url(#disc)"><g filter="url(#mwf)">' + "".join(mw) + "</g>")

    # the sky below the horizon, veiled
    s.append(f'<path d="M{CX - R},{CY}a{R},{R} 0 1,0 {2 * R},0a{R},{R} 0 1,0 {-2 * R},0Z'
             f'M{CX - R / 2},{CY}a{R / 2},{R / 2} 0 1,1 {R},0a{R / 2},{R / 2} 0 1,1 {-R},0Z" '
             f'fill="{INK["veil"]}" fill-rule="evenodd" opacity=".42"/>')

    # Campanus sector boundaries: great circles through the north and south points
    tt = np.linspace(0, 2 * np.pi, 361)
    for psi in range(0, 180, 30):
        p = np.radians(psi)
        pts = np.cos(tt)[:, None] * np.array([0, 1, 0]) + np.sin(tt)[:, None] * np.array([np.cos(p), 0, -np.sin(p)])
        x, y = _project(pts)
        s.append(f'<path d="{_path(x, y)}" fill="none" stroke="{INK["gold"]}" stroke-width=".7" opacity=".32"/>')

    # IAU boundaries
    ds = []
    for poly in _edges():
        x, y = _project(sky.to_horizon(sky.gcrs_to_date(poly @ R_GCRS_TO_B1875)))
        d = _path(x, y)
        if d:
            ds.append(d)
    s.append(f'<path d="{" ".join(ds)}" fill="none" stroke="{INK["line"]}" stroke-width=".6" opacity=".47" '
             f'stroke-linejoin="round"/>')

    # constellation names: placed with the other labels, last
    crown, root = rec["horizon"]["Crown"]["constellation"], rec["horizon"]["Root"]["constellation"]
    lab = _Labels()
    con_names = []
    for ab, v in rec["stars"].items():
        if ab == crown:
            continue
        x, y = _project(_hvec(v["centroid_alt"], v["centroid_az"]))
        con_names.append((float(x[0]), float(y[0]), CONSTELLATIONS[ab][0], .7 * (0.75 if v["centroid_alt"] < 0 else 1)))

    # the ecliptic
    lam = np.radians(np.arange(0, 360.5, 0.5))
    e = sky.ep.eps
    ecl = sky.to_horizon(np.stack([np.cos(lam), np.sin(lam) * np.cos(e), np.sin(lam) * np.sin(e)], axis=1))
    x, y = _project(ecl)
    d = _path(x, y)
    s.append(f'<path d="{d}" fill="none" stroke="{INK["gold"]}" stroke-width="5.2" opacity=".18" filter="url(#glow)"/>'
             f'<path d="{d}" fill="none" stroke="{INK["gold"]}" stroke-width="{1.3 * bold:.2g}" opacity=".9"/>')

    # stars
    cat, proper = _catalog()
    ra, dec = sky.ep.stars(cat)
    hs = sky.to_horizon(_unit(ra, dec))
    x, y = _project(hs)
    mag, bv = np.array(cat.vmag), np.array(cat.bv)
    halo, core, spikes, labels, placed = [], [], [], [], []
    for i in np.argsort(mag, kind="stable"):
        f = below_dim(hs[i])
        col, m = _bv_rgb(bv[i]), mag[i]
        r = 0.85 * max(0.42, 3.5 * 10 ** (-0.135 * (m + 1.0)))
        core.append(f'<circle cx="{x[i]:.1f}" cy="{y[i]:.1f}" r="{r:.2f}" fill="{col}" '
                    f'opacity="{min(1.0, 0.35 + 0.65 * (6.2 - m) / 5) * f:.2f}"/>')
        if m < 3.2:
            halo.append(f'<circle cx="{x[i]:.1f}" cy="{y[i]:.1f}" r="{r * 3.4:.1f}" fill="{col}" opacity="{0.42 * f:.2f}"/>')
        if m < 0.9:
            L = r * 9
            spikes.append(f'<path d="M{x[i] - L:.1f},{y[i]:.1f}H{x[i] + L:.1f}M{x[i]:.1f},{y[i] - L:.1f}V{y[i] + L:.1f}" '
                          f'stroke="{col}" stroke-width=".7" opacity="{0.55 * f:.2f}"/>')
        if m < 1.35 and proper[i] and not compact:
            labels.append((float(x[i]), float(y[i]), r, proper[i], .9 * f))
    s += ['<g filter="url(#glow)">' + "".join(halo) + "</g>"] + spikes + core

    # Sun, Moon and planets
    sun = rec["bodies"]["Sun"]
    sx, sy = _project(_hvec(sun["alt"], sun["az"]))
    _, lit, _ = moon_phase(sun, rec["bodies"]["Moon"])
    body_labels = []
    for n, v in rec["bodies"].items():
        h = _hvec(v["alt"], v["az"])
        bx, by = (float(c[0]) for c in _project(h))
        f = below_dim(h)
        if n == "Moon":
            s.append(f'<g opacity="{f:.2f}">' + _moon(bx, by, 17 if compact else 8.5, lit, float(sx[0]), float(sy[0])) + "</g>")
            body_labels.append((bx, by, 18.5 if compact else 10.0, "Moon", "#f4f1e6", f))
            continue
        c, r = PLANET[n], (6.6 if n == "Sun" else 3.0)
        s.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r * 3:.1f}" fill="{c}" opacity="{.35 * f:.2f}" filter="url(#soft)"/>'
                 f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r:.1f}" fill="{c}" opacity="{f:.2f}"/>'
                 f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r + 3.8:.1f}" fill="none" stroke="{c}" stroke-width=".7" opacity="{.6 * f:.2f}"/>')
        body_labels.append((bx, by, r + 4.5, n, c, f))
    s.append("</g>")

    # the Heart: the horizon ring
    s.append(f'<circle cx="{CX}" cy="{CY}" r="{R / 2}" fill="none" stroke="{INK["horizon"]}" stroke-width="7" opacity=".28" filter="url(#glow)"/>'
             f'<circle cx="{CX}" cy="{CY}" r="{R / 2}" fill="none" stroke="{INK["horizon"]}" stroke-width="{1.3 * bold:.2g}" opacity=".95"/>')

    # sector numerals on the prime vertical
    for k in () if compact else range(1, 13):
        psi = np.radians((k - 1) * 30 + 15)
        x, y = _project(np.array([np.cos(psi), 0, -np.sin(psi)]))
        lab.fixed(float(x[0]), float(y[0]) + 5, [(ROMAN[k], 13.5, INK["gold"], SANS, 400, 1, .8 if k >= 7 else .55)])

    # Field, Frequency, Flame, Form
    angle_marks = []
    for nme in ("Field", "Flame", "Frequency", "Form"):
        a = rec["horizon"]["angles"][nme]
        lamr = np.radians(a["ecliptic_lon"])
        h = sky.to_horizon(np.array([np.cos(lamr), np.sin(lamr) * np.cos(e), np.sin(lamr) * np.sin(e)]))[0]
        ax, ay = (float(c[0]) for c in _project(h))
        f = 1.0 if h[2] >= -1e-6 or nme in ("Field", "Flame") else 0.8
        s.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="14.4" fill="{INK["gold"]}" opacity="{.25 * f:.2f}" filter="url(#soft)"/>'
                 + _sparkle(ax, ay, 15 if compact else 8.1, INK["gold"]))
        angle_marks.append((ax, ay, nme, CONSTELLATIONS[a["constellation"]][0].upper(), f))

    # Crown and Root
    s.append(_sparkle(CX, CY, 7, INK["gold"]))
    s.append(f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="{INK["root"]}" stroke-width="1.2" opacity=".7"/>')
    root_text = (f"Below your feet · {CONSTELLATIONS[root][0]}" if live else
                 f"Root · {CONSTELLATIONS[root][0]} — the nadir is the whole rim")
    low = compact and any(m[2] == "Form" and m[1] > CY + .7 * R for m in angle_marks)     # Form holds the foot of the disc
    lab.fixed(CX, CY - R + 40 if low else CY + R - (30 if compact else 14), [(root_text, 11 * z, INK["root"], SANS, 500, .6, .85)])

    # every label, by priority: no overlaps, no mark covered
    lab.block(CX, CY, 9)
    for ax, ay, *_ in angle_marks:
        lab.block(ax, ay, 10)
    for bx, by, r, *_ in body_labels:
        lab.block(bx, by, r - 1)
    out = lambda x, y: ((x - CX) / (math.hypot(x - CX, y - CY) or 1), (y - CY) / (math.hypot(x - CX, y - CY) or 1))
    for ax, ay, nme, cname, f in angle_marks:
        if compact:
            lines = [(nme, 31, INK["gold"], SANS, 500, .2, f), (cname.title(), 25, INK["gold2"], SANS, 400, 0, f)]
            side = (0, 1) if ay < CY - .7 * R else (0, -1) if ay > CY + .7 * R else out(ax, ay)      # keep the name inside the picture
        else:
            lines = [(nme, 15.2, INK["gold"], SANS, 500, .2, f), (cname, 9.5, INK["gold2"], MONO, 500, 1.2, f)]
            side = out(ax, ay)
        lab.place(ax, ay, 10, lines, prefer=side, leader=INK["gold"])
    if compact:
        lab.place(CX, CY, 9, [("Overhead", 25, INK["gold2"], SANS, 400, 0, 1.0), (CONSTELLATIONS[crown][0], 31, INK["gold"], SANS, 500, 0, 1.0)],
                  prefer=(1, -1), leader=INK["gold"])
        body_labels = [b for b in body_labels if b[3] not in ("Mercury", "Uranus", "Neptune")]
        con_names = []
    else:
        lab.place(CX, CY, 9, [(("Overhead · " if live else "Crown · ") + CONSTELLATIONS[crown][0], 14, INK["gold"], SANS, 500, 0, 1.0)],
                  prefer=(0, 1), leader=INK["gold"])
    for bx, by, r, n, c, f in sorted(body_labels, key=lambda b: ["Sun", "Moon"].index(b[3]) if b[3] in ("Sun", "Moon") else 2):
        lab.place(bx, by, r, [(n, 11.6 * z, c, SANS, 500, .5, f)], prefer=(0, -1), leader=c)
    for x, y, r, name, op in labels:
        lab.place(x, y, r, [(name, 10.5, INK["quiet"], SANS, 400, .3, op)], prefer=(1, 0), steps=(0, 8), drop=True)
    disc = (CX, CY, R - 4)
    for x, y, name, op in con_names:
        lines = [(name, 10.8, INK["label"], SANS, 300, .4, op)]
        box = lab._box(x, y + 3.5, lines, "middle")
        if lab.free(box, disc):
            lab.boxes.append(box)
            lab._emit(x, y + 3.5, lines, "middle")
        else:
            lab.place(x, y, 2, lines, steps=(0, 10, 22), limit=disc, drop=True)
    s.append(lab.svg())

    if live:
        s.append("</svg>")
        out = "\n".join(s)
        return out.replace(f'viewBox="0 0 {W} {H}" width="{W}" height="{H}"',
                           f'viewBox="{CX - R - 6} {CY - R - 6} {2 * R + 12} {2 * R + 12}" width="{2 * R + 12}" height="{2 * R + 12}"', 1)

    # the seal: 256 bits, then the code
    bits = bin(int(rec["seal"], 16))[2:].zfill(256)
    ticks, dots = [], []
    for i, bit in enumerate(bits):
        a = math.radians(i * 360 / 256)
        ux, uy = math.sin(a), -math.cos(a)
        r0 = R + 18
        if bit == "1":
            ticks.append(f"M{CX + r0 * ux:.1f},{CY + r0 * uy:.1f}L{CX + (r0 + 26) * ux:.1f},{CY + (r0 + 26) * uy:.1f}")
        else:
            dots.append(f'<circle cx="{CX + (r0 + 13) * ux:.1f}" cy="{CY + (r0 + 13) * uy:.1f}" r="1.3" fill="{INK["gold2"]}"/>')
    s.append(f'<path d="{"".join(ticks)}" stroke="{INK["gold"]}" stroke-width="2" stroke-linecap="round"/>' + "".join(dots))
    s.append(f'<circle cx="{CX}" cy="{CY}" r="{R + 10}" fill="none" stroke="{INK["gold2"]}" stroke-width=".6"/>'
             f'<circle cx="{CX}" cy="{CY}" r="{R + 52}" fill="none" stroke="{INK["gold2"]}" stroke-width=".6"/>')
    rr = R + 76
    groups = " ".join(rec["seal"][i:i + 8] for i in range(0, 64, 8))
    s.append(f'<path id="codering" d="M{CX},{CY - rr}a{rr},{rr} 0 1,1 -0.01,0" fill="none"/>')
    s.append(f'<text font-size="14" fill="{INK["gold"]}" font-family="{MONO}" letter-spacing="3">'
             f'<textPath href="#codering" xlink:href="#codering">SKY SEAL · {groups} · {date_s} · {t[11:16]} UTC · '
             f'{lat_s} {lon_s} · </textPath></text>')

    # header and footer
    sun_alt = sun["alt"]
    note = ("Daylight at birth: the stars are drawn as if the sky were dark." if sun_alt > -0.833 else
            "Twilight at birth: the faintest stars drawn here were not yet visible." if sun_alt > -12 else
            "Night at birth: every star drawn here was in the sky.")
    gy = rec["great_year"]
    s.append(_text(CX, 40, "AEONOMETRY", 12, INK["gold"], weight=500, ls=6))
    s.append(_text(CX, H - 40, f"Aeon Degree {gy['aeon_degree']:.2f} · the inner disc is the sky above, "
                               f"the outer ring the sky below", 12, INK["great_year"], weight=400, ls=.4))
    s.append(_text(CX, H - 20, note + " Milky Way: galactic plane, illustrative brightness.", 10.5, INK["quiet"],
                   weight=300, ls=.3))
    s.append("</svg>")
    return "\n".join(s)
