"""Rebuild the exact Delporte (B1875.0) constellation boundaries.

Input: J2000 boundary vertices (d3-celestial, constellations.bounds.json,
BSD licence, O. Frohn). Each vertex is precessed back to the mean equator and
equinox of B1875.0 with IAU 2006 precession and snapped to Delporte's grid
(RA to whole seconds of time, Dec to 0.1 arcmin; the few near-pole vertices
that sit off that grid are kept as given). In B1875 every boundary
edge is a line of constant RA or constant Dec, which makes membership tests
exact.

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
            if abs(ra_s - ra_q) > 0.1:                         # off-grid (near-pole) vertex: keep as given
                ra_q = ra_s
            dec_q = round(dec_m * 10) / 10                     # 0.1 arcmin
            if abs(dec_m - dec_q) > 0.05:
                dec_q = dec_m
            worst_ra = max(worst_ra, abs(ra_s - ra_q))
            worst_dec = max(worst_dec, abs(dec_m - dec_q))
            pts.append([(ra_q % 86400) / 3600.0, dec_q / 60.0])   # hours, degrees
        rings.append(pts)
    out.setdefault(f["id"], []).extend(rings)   # Serpens comes as two features

json.dump({"frame": "mean equator and equinox B1875.0", "units": ["hours", "degrees"],
           "source": "d3-celestial constellations.bounds.json (BSD), snapped to Delporte grid",
           "constellations": out}, open(dst, "w"))
print(f"{len(out)} constellations; worst snap RA {worst_ra:.3f} s, Dec {worst_dec:.4f} arcmin")
