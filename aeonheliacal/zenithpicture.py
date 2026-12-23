"""The zenith map: a Sky Seal's sky laid on the Earth, drawn as SVG.

Equal Earth projection (Šavrič, Patterson and Jenny 2018), centred on the
birth longitude. Each sky direction is drawn at its zenith point (see
zenith.py): the 88 IAU regions, stars to magnitude 4.6 (HYG v4.1), the
ecliptic, the zenith points of the Sun, Moon and planets, the line between day
and night, the birthplace (where the Crown stood overhead), its antipode (the
Root) and the latitude where Sirius passes the zenith (the Stellar Dial).
Land: Natural Earth 1:50m (public domain). Output is SVG, deterministic.
"""
from __future__ import annotations

import csv
import math
from functools import lru_cache

import numpy as np

from .catalog import DATA_DIR
from .lattice import verify_seal
from .orders import CONSTELLATIONS
from .skypicture import INK, MONO, PLANET, SANS, _edges, _Labels, _text, _unit
from .zenith import ZENITH_VERSION, b1875_to_date, body_points, land, overhead, region_centres, sky_of, zenith_point

W, H = 1600, 900
MAP_TOP, MAP_H = 24, 800
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
_S3 = math.sqrt(3) / 2
_XMAX = 2.7066297319215575
SCALE = (W - 64) / (2 * _XMAX)
CX, CY = W / 2, MAP_TOP + MAP_H / 2
MONTHS = ["", "JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER",
          "NOVEMBER", "DECEMBER"]


def _ee(lat, rlon):
    """Equal Earth, degrees in, pixels out. rlon is relative to the centre and may pass ±180 (clipped later)."""
    phi = np.radians(np.asarray(lat, float)); lam = np.radians(np.asarray(rlon, float))
    th = np.arcsin(_S3 * np.sin(phi))
    t2 = th * th; t6 = t2 ** 3
    x = 2 * math.sqrt(3) * lam * np.cos(th) / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    y = A4 * t6 * t2 * th + A3 * t6 * th + A2 * t2 * th + A1 * th
    return CX + x * SCALE, CY - y * SCALE


def _d(x, y, close=False):
    return "M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in zip(x, y)) + ("Z" if close else "")


class _Map:
    def __init__(self, lon0):
        self.lon0 = lon0

    def rel(self, lon):
        """Longitudes relative to the centre, unwrapped along the sequence, starting in (-180, 180]."""
        r = np.degrees(np.unwrap(np.radians(np.asarray(lon, float) - self.lon0)))
        r0 = (r[0] + 180.0) % 360.0 - 180.0
        return r + (r0 - r[0])

    def copies(self, lat, lon, close=False):
        """Path data for a line or ring, drawn at -360, 0 and +360 so the map edge clips it cleanly."""
        lat = np.asarray(lat, float); r = self.rel(lon)
        out = []
        for k in (-360.0, 0.0, 360.0):
            rr = r + k
            if rr.max() < -181 or rr.min() > 181:
                continue
            x, y = _ee(lat, rr)
            out.append(_d(x, y, close))
        return "".join(out)

    def point(self, lat, lon):
        x, y = _ee(lat, (lon - self.lon0 + 180.0) % 360.0 - 180.0)
        return float(x), float(y)


def _outline():
    lats = np.linspace(-90, 90, 121)
    x1, y1 = _ee(lats, np.full_like(lats, 180.0))
    x2, y2 = _ee(lats[::-1], np.full_like(lats, -180.0))
    return _d(np.r_[x1, x2], np.r_[y1, y2], True)


def _inside(x, y, pad=0.0):
    """Is the pixel inside the map outline (with padding)?"""
    v = (CY - y) / SCALE
    if abs(v) > 1.3174 - pad / SCALE:
        return False
    # invert y -> theta numerically, then the edge x at that latitude
    lo, hi = -math.pi / 3, math.pi / 3
    for _ in range(40):
        m = (lo + hi) / 2
        yy = A4 * m ** 9 + A3 * m ** 7 + A2 * m ** 3 + A1 * m
        lo, hi = (m, hi) if yy < v else (lo, m)
    th = (lo + hi) / 2
    xedge = 2 * math.sqrt(3) * math.pi * math.cos(th) / (3 * (9 * A4 * th ** 8 + 7 * A3 * th ** 6 + 3 * A2 * th ** 2 + A1))
    return abs(x - CX) / SCALE < xedge - pad / SCALE


def _land_paths(m: _Map):
    out = []
    for ring in land():
        lon, lat = ring[:, 0], ring[:, 1]
        span = np.ptp(m.rel(lon))
        if span >= 300 and lat.min() < -60:          # the ring that encloses the South Pole (Antarctica)
            keep = lat > -89.5
            if not keep.all():
                cut = int(np.argmin(keep))
                order = np.r_[np.arange(cut, len(lat)), np.arange(cut)]
                lon, lat, keep = lon[order], lat[order], keep[order]
                lon, lat = lon[keep], lat[keep]
            r = m.rel(lon)
            lat = np.r_[lat, -90, -90]; r = np.r_[r, r[-1], r[0]]
            for k in (-360.0, 0.0, 360.0):
                x, y = _ee(lat, r + k)
                out.append(_d(x, y, True))
        else:
            out.append(m.copies(lat, lon, True))
    return "".join(out)


@lru_cache(maxsize=1)
def _bright_stars():
    rows = []
    with open(DATA_DIR / "bright_stars_hyg41.csv") as f:
        for r in csv.DictReader(f):
            mag = float(r["mag"])
            if mag <= 4.6:
                rows.append((math.radians(float(r["ra"]) * 15), math.radians(float(r["dec"])), mag))
    a = np.array(rows)
    return _unit(a[:, 0], a[:, 1]), a[:, 2]


def zenith_picture(rec, share=False):
    """SVG zenith map for a verified Sky Seal. share=True leaves out the birthplace, its antipode, the date and the place.

    The map is still centred on the birth longitude and drawn for the birth instant."""
    if not verify_seal(rec):
        raise ValueError("the Sky Seal does not verify")
    sky = sky_of(rec)
    b = rec["birth"]
    m = _Map(b["lon"])
    outline = _outline()
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="Zenith Cartography: the sky of the Sky Seal laid on the Earth">',
         '<defs>'
         f'<clipPath id="zc-globe"><path d="{outline}"/></clipPath>'
         f'<radialGradient id="zc-sea" cx="50%" cy="46%" r="68%"><stop offset="0" stop-color="{INK["sea"]}"/>'
         f'<stop offset="1" stop-color="{INK["ground"]}"/></radialGradient>'
         f'<radialGradient id="zc-day"><stop offset="0" stop-color="{INK["gold"]}" stop-opacity=".22"/>'
         f'<stop offset="1" stop-color="{INK["gold"]}" stop-opacity="0"/></radialGradient>'
         '<filter id="zc-glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3" result="b"/>'
         '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
         '</defs>',
         f'<rect width="{W}" height="{H}" fill="{INK["ground"]}"/>',
         f'<path d="{outline}" fill="url(#zc-sea)"/>',
         '<g clip-path="url(#zc-globe)">']
    # graticule
    for la in (-60, -30, 0, 30, 60):
        lon = np.linspace(-180, 180, 181)
        s.append(f'<path d="{m.copies(np.full_like(lon, la), lon)}" fill="none" stroke="{INK["rule"]}" stroke-width=".6" opacity=".6"/>')
    for lo in range(-180, 180, 30):
        lat = np.linspace(-89.9, 89.9, 91)
        s.append(f'<path d="{m.copies(lat, np.full_like(lat, lo))}" fill="none" stroke="{INK["rule"]}" stroke-width=".6" opacity=".6"/>')
    # land
    s.append(f'<path d="{_land_paths(m)}" fill="{INK["land"]}" fill-opacity=".62" fill-rule="nonzero"/>')
    # day and night
    bp = body_points(sky)
    sl, so = bp["Sun"]["lat"], bp["Sun"]["lon"]
    sx, sy = m.point(sl, so)
    for k in (-1, 0, 1):
        s.append(f'<circle cx="{sx + k * 2 * _XMAX * SCALE:.0f}" cy="{sy:.0f}" r="330" fill="url(#zc-day)"/>')
    az = np.linspace(0, 2 * np.pi, 361)
    p1 = math.radians(sl)
    tl = np.arcsin(np.cos(p1) * np.cos(az))
    tn = math.radians(so) + np.arctan2(np.sin(az), -np.sin(p1) * np.cos(az))
    s.append(f'<path d="{m.copies(np.degrees(tl), np.degrees(tn))}" fill="none" stroke="{INK["gold"]}" '
             f'stroke-width="1.1" stroke-dasharray="2 5" opacity=".6"/>')
    # IAU borders overhead
    bd = []
    for poly in _edges():
        la, lo = zenith_point(b1875_to_date(poly, sky), sky)
        bd.append(m.copies(la, lo))
    s.append(f'<path d="{"".join(bd)}" fill="none" stroke="{INK["line"]}" stroke-width=".8" opacity=".5"/>')
    # ecliptic overhead
    la, lo = zenith_point(sky.ecliptic_date(np.arange(0, 361, 1.0)), sky)
    s.append(f'<path d="{m.copies(la, lo)}" fill="none" stroke="{INK["gold"]}" stroke-width="1.4" '
             f'stroke-dasharray="7 5" opacity=".7"/>')
    # Sirius Zenith (Stellar Dial)
    sz = rec["stellar_dial"]["sirius_zenith"]["latitude"]
    lon = np.linspace(-180, 180, 181)
    s.append(f'<path d="{m.copies(np.full_like(lon, sz), lon)}" fill="none" stroke="{INK["root"]}" '
             f'stroke-width="1.3" stroke-dasharray="1 4" opacity=".85"/>')
    # stars overhead
    v, mag = _bright_stars()
    la, lo = zenith_point(sky.gcrs_to_date(v), sky)
    stars = []
    for a, o, mg in zip(la, lo, mag):
        x, y = m.point(a, o)
        r = max(.6, 2.6 - .42 * mg)
        if mg < 1.6:
            stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 3:.1f}" fill="{INK["star"]}" opacity=".22"/>')
        stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{INK["star"]}" opacity="{min(1, .45 + .55 * (5 - mg) / 4):.2f}"/>')
    s.append("".join(stars))
    s.append("</g>")
    s.append(f'<path d="{outline}" fill="none" stroke="{INK["line"]}" stroke-width="1.2" opacity=".85"/>')

    # ---- marks and labels
    lab = _Labels()
    marks = []
    bx, by = m.point(b["lat"], b["lon"])
    crown = overhead(rec, b["lat"], b["lon"], sky)
    alat, alon = -b["lat"], (b["lon"] + 360.0) % 360.0 - 180.0
    ax, ay = m.point(alat, alon)
    root = overhead(rec, alat, alon, sky)
    if not share:
        marks.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="13" fill="none" stroke="{INK["text"]}" stroke-width="1.6"/>'
                     f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="3" fill="{INK["text"]}"/>')
        lab.block(bx, by, 15)
    if not share:
        marks.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="9" fill="none" stroke="{INK["root"]}" stroke-width="1.2" stroke-dasharray="2 3"/>')
        lab.block(ax, ay, 11)
    order = ["Sun", "Moon", "Venus", "Jupiter", "Mars", "Saturn", "Mercury", "Uranus", "Neptune"]
    for name in order:
        p = bp[name]
        x, y = m.point(p["lat"], p["lon"])
        r = 9 if name == "Sun" else (8 if name == "Moon" else 5.5)
        col = PLANET.get(name, INK["text"]) if name != "Moon" else INK["text"]
        marks.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" filter="url(#zc-glow)"/>')
        lab.block(x, y, r + 2)
    if not share:
        lab.place(bx, by, 15, [("Born here", 16, INK["text"], SANS, 400, 0, 1),
                               (f"CROWN · {crown['name'].upper()}", 12, INK["gold"], MONO, 500, 1.6, 1)],
                  prefer=(0, -1), steps=(10, 30, 56), leader=INK["text"])
        lab.place(ax, ay, 11, [(f"ROOT · {root['name'].upper()}", 11.5, INK["root"], MONO, 500, 1.5, .95)],
                  prefer=(1, 0), steps=(0, 14, 30), leader=INK["root"])
    for name in order:
        p = bp[name]
        x, y = m.point(p["lat"], p["lon"])
        r = 9 if name == "Sun" else (8 if name == "Moon" else 5.5)
        col = PLANET.get(name, INK["text"]) if name != "Moon" else INK["text"]
        lab.place(x, y, r, [(name.upper(), 12.5, col, MONO, 500, 1.4, 1)], steps=(0, 12, 26, 44), leader=col)
    zx, zy = m.point(sz, b["lon"] + 120)
    lab.place(zx, zy, 0, [(f"SIRIUS ZENITH {abs(sz):.1f}°{'S' if sz < 0 else 'N'}", 11.5, INK["root"], MONO, 500, 1.5, 1)],
              prefer=(0, -1), steps=(4, 16), drop=True)
    # constellation names at the zenith point of each region's centre: the Gates first, then by size
    cen = region_centres()
    names = sorted(cen, key=lambda n: (CONSTELLATIONS[n][1] != "Gates", -cen[n][1]))
    for n in names:
        la, lo = zenith_point(b1875_to_date(cen[n][0], sky), sky)
        x, y = m.point(float(la[0]), float(lo[0]))
        gate = CONSTELLATIONS[n][1] == "Gates"
        size = 12 if gate else 10.5
        t = CONSTELLATIONS[n][0].upper()
        box = lab._box(x, y + size * .35, [(t, size, None, MONO, 400, 1.6, 1)], "middle")
        if not (_inside(box[0], box[1], 4) and _inside(box[2], box[3], 4)) or not lab.free(box):
            continue
        lab.boxes.append(box)
        lab.out.append(_text(x, y + size * .35, t, size, INK["gold"] if gate else INK["quiet"], "middle", MONO, 400, 1.6,
                             .9 if gate else .6))
    s.append("".join(marks))
    s.append(lab.svg())

    # ---- caption band
    t = b["utc"]
    yb = H - 34
    s.append(_text(40, yb, "AEONOMETRY · ZENITH CARTOGRAPHY", 13, INK["gold"], "start", MONO, 500, 3))
    if share:
        right = "THE SKY OF ONE MOMENT, LAID ON THE EARTH · AEONOMETRY.COM"
    else:
        lat_s = f"{abs(b['lat']):.2f}° {'N' if b['lat'] >= 0 else 'S'}"
        lon_s = f"{abs(b['lon']):.2f}° {'E' if b['lon'] >= 0 else 'W'}"
        right = (f"{int(t[8:10])} {MONTHS[int(t[5:7])]} {int(t[:4])} · {t[11:16]} UTC · {lat_s} {lon_s} · "
                 f"SEAL {rec['seal'][:8].upper()}")
    s.append(_text(W - 40, yb, right, 12, INK["quiet"], "end", MONO, 400, 1.6))
    s.append(_text(W - 40, yb + 18, f"ZENITH {ZENITH_VERSION} · EQUAL EARTH · LAND: NATURAL EARTH · STARS: HYG 4.1 · "
                   f"BORDERS: IAU", 9.5, INK["quiet"], "end", MONO, 400, 1.2, .7))
    s.append("</svg>")
    return "".join(s)


__all__ = ["zenith_picture", "W", "H"]
