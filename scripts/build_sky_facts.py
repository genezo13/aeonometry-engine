"""Build the computed sky facts used by the interpretation layer.

  data/bright_stars_hyg41.csv  every HYG v4.1 star with V <= 4.5, with its
                               IAU constellation from the B1875 boundaries
  data/sky_facts.json          per constellation: area (deg^2, from the sky
                               grid) and its rank, naked-eye stars (V <= 6.0),
                               brightest star (name, V, distance in light-years)

Usage: python scripts/build_sky_facts.py /path/to/hygdata_v41.csv
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aeonheliacal.boundaries import constellation_b1875, to_b1875  # noqa: E402
from aeonheliacal.catalog import _label  # noqa: E402

LY_PER_PC = 3.26156
COLS = ["hip", "hd", "hr", "proper", "bayer", "flam", "con", "ra", "dec", "pmra", "pmdec", "rv", "dist", "mag", "ci"]

grid = np.load(ROOT / "aeonheliacal" / "data" / "sky_grid_b1875.npz")
names = [str(n) for n in grid["names"]]
area = np.bincount(grid["con"].astype(int), minlength=88) / len(grid["con"]) * 41252.96
rank = {names[i]: r + 1 for r, i in enumerate(np.argsort(-area))}
facts = {n: {"area_deg2": round(float(area[i]), 1), "area_rank": rank[n], "naked_eye_stars": 0,
             "brightest": None} for i, n in enumerate(names)}

bright = []
for r in csv.DictReader(open(sys.argv[1])):
    if r["id"] == "0" or not r["mag"]:
        continue
    mag = float(r["mag"])
    if mag > 6.0:
        continue
    ra, dec = np.radians(float(r["ra"]) * 15), np.radians(float(r["dec"]))
    con = constellation_b1875(*to_b1875(np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])))
    f = facts[con]
    f["naked_eye_stars"] += 1
    dist = float(r["dist"]) if r["dist"] else 0.0
    ly = round(dist * LY_PER_PC) if 0 < dist < 100000 else None
    r2 = dict(r, con=con)
    if f["brightest"] is None or mag < f["brightest"]["vmag"]:
        f["brightest"] = {"name": _label(r2), "vmag": mag, "light_years": ly, "parallax_reliable": bool(ly and dist < 250)}
    if mag <= 4.5:
        bright.append({k: r2.get(k, "") for k in COLS})

with open(ROOT / "aeonheliacal" / "data" / "bright_stars_hyg41.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    w.writerows(bright)
json.dump(facts, open(ROOT / "aeonheliacal" / "data" / "sky_facts.json", "w"), indent=1, sort_keys=True)
print(len(bright), "bright stars;", sum(f["naked_eye_stars"] for f in facts.values()), "naked-eye stars")
for k in ("Ori", "CMa", "Cen", "Psc", "Aqr", "Dra", "Car", "Mic", "Equ"):
    print(k, facts[k])
