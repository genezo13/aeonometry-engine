"""Build data/dial_stars_hyg41.csv: the stars of the Stellar Dial events.

  Orion     every HYG star with V <= 6.0 inside the IAU Orion region
            (membership from the B1875 boundaries, not the HYG label)
  Pleiades  every HYG star with V <= 6.0 within 1.0 deg of the cluster
            centre (RA 3h 47.0m, Dec +24 07', J2000)
  Sirius    alpha CMa

Usage: python scripts/build_dial_stars.py /path/to/hygdata_v41.csv
"""
import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aeonheliacal.boundaries import constellation_b1875, to_b1875  # noqa: E402

PLEIADES_RA, PLEIADES_DEC, PLEIADES_R = 56.75, 24.1167, 1.0
COLS = ["hip", "hd", "hr", "proper", "bayer", "flam", "con", "ra", "dec", "pmra", "pmdec", "rv", "dist", "mag", "ci", "group"]


def sep(ra1, de1, ra2, de2):
    r1, d1, r2, d2 = map(np.radians, (ra1, de1, ra2, de2))
    return np.degrees(np.arccos(np.clip(np.sin(d1) * np.sin(d2) + np.cos(d1) * np.cos(d2) * np.cos(r1 - r2), -1, 1)))


out = []
for r in csv.DictReader(open(sys.argv[1])):
    if not r["mag"] or float(r["mag"]) > 6.0 or r["id"] == "0":
        continue
    ra_h, dec = float(r["ra"]), float(r["dec"])
    groups = []
    if r["proper"] == "Sirius":
        groups.append("Sirius")
    if sep(ra_h * 15, dec, PLEIADES_RA, PLEIADES_DEC) <= PLEIADES_R:
        groups.append("Pleiades")
    if abs(dec) < 25 and 4.5 < ra_h < 6.5 or r["con"] == "Ori":
        v = np.array([np.cos(np.radians(dec)) * np.cos(np.radians(ra_h * 15)),
                      np.cos(np.radians(dec)) * np.sin(np.radians(ra_h * 15)), np.sin(np.radians(dec))])
        if constellation_b1875(*to_b1875(v)) == "Ori":
            groups.append("Orion")
    for g in groups:
        row = {k: r.get(k, "") for k in COLS[:-1]}
        row["group"] = g
        out.append(row)

dst = ROOT / "aeonheliacal" / "data" / "dial_stars_hyg41.csv"
with open(dst, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(out)
for g in ("Orion", "Pleiades", "Sirius"):
    print(g, sum(1 for r in out if r["group"] == g))
