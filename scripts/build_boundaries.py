"""Rebuild the exact Delporte (B1875.0) constellation boundaries.

Input: J2000 boundary vertices (d3-celestial, constellations.bounds.json,
BSD licence, O. Frohn). Each vertex is precessed back to the mean equator and
equinox of B1875.0 with IAU 2006 precession and snapped to Delporte's grid
(RA to whole seconds of time, Dec to 0.1 arcmin). In B1875 every boundary
edge is a line of constant RA or constant Dec, which makes membership tests
exact, and the build stops if any edge is not.

The source adds vertices along the border of Cepheus and Ursa Minor to draw it
as chords past the pole. Delporte's border there is Dec +88 from 23h through 0h
to 8h, so those extra vertices are dropped.

Usage: python scripts/build_boundaries.py <d3 bounds json> <output json>
"""
import json
import sys

import erfa
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src))
jd1875 = sum(erfa.epb2jd(1875.0))
rp = erfa.pmat06(2451545.0, jd1875 - 2451545.0)



def square(ring):
    """The ring with chord vertices dropped, so every edge keeps RA or Dec constant."""
    pts = ring[:-1]
    level = lambda p, q: p[0] == q[0] or p[1] == q[1]          # noqa: E731
    while True:
        n = len(pts)
        drop = [i for i in range(n) if not level(pts[i - 1], pts[i]) and not level(pts[i], pts[(i + 1) % n])]
        if not drop:
            break
        pts = [p for i, p in enumerate(pts) if i not in drop]
    pts.append(pts[0])
    for p, q in zip(pts[:-1], pts[1:]):
        if not level(p, q):
            raise SystemExit(f"slanted border edge {p} -> {q}")
    return pts


out, worst_ra, worst_dec = {}, 0.0, 0.0
for f in d["features"]:
    rings = []
    for ring in f["geometry"]["coordinates"]:
        pts = []
        for lon, lat in ring:
            v = rp @ erfa.s2c(np.radians(lon % 360), np.radians(lat))
            r, dd = erfa.c2s(v)
            ra_s = (np.degrees(r) % 360) / 15 * 3600          # seconds of time
            dec_m = np.degrees(dd) * 60                        # arcmin
            ra_q = round(ra_s)                                 # whole seconds of time
            tol = min(1.0, 0.1 / max(np.cos(dd), 0.01))        # RA is coarser close to a pole
            if abs(ra_s - 60 * round(ra_s / 60)) < tol and dec_m > 4800:
                ra_q = 60 * round(ra_s / 60)                   # near the pole borders sit on whole minutes
            dec_q = round(dec_m * 10) / 10                     # 0.1 arcmin
            worst_ra = max(worst_ra, abs(ra_s - ra_q))
            worst_dec = max(worst_dec, abs(dec_m - dec_q))
            pts.append([(ra_q % 86400) / 3600.0, dec_q / 60.0])   # hours, degrees
        rings.append(square(pts))
    out.setdefault(f["id"], []).extend(rings)   # Serpens comes as two features

json.dump({"frame": "mean equator and equinox B1875.0", "units": ["hours", "degrees"],
           "source": "d3-celestial constellations.bounds.json (BSD), snapped to Delporte grid",
           "constellations": out}, open(dst, "w"))
print(f"{len(out)} constellations; worst snap RA {worst_ra:.3f} s, Dec {worst_dec:.4f} arcmin")
