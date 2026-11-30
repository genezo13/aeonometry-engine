"""Validation suite. Writes results/validation.json and prints a summary.

Usage: python scripts/validate.py [path to full hygdata_v41.csv (optional)]
"""
import csv
import json
import sys
import warnings
from pathlib import Path

import erfa
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")

from aeonheliacal import RunConfig, load, heliacal_rising, march_equinox
from aeonheliacal.boundaries import constellation_gcrs
from aeonheliacal.ephem import EpochState
from aeonheliacal.standard import arrival_year
from aeonheliacal.timescales import calendar_from_tt

out = {}

# 1. March equinox instants against almanac values (UTC)
ref = {2000: ("2000-03-20 07:35", 63.8), 2024: ("2024-03-20 03:06", 69.2), 2026: ("2026-03-20 14:46", 69.3)}
eq = {}
for y, (r, dt) in ref.items():
    yy, mm, dd, fd = calendar_from_tt(march_equinox(y) - dt / 86400)
    h, m = divmod(round(fd * 1440), 60)
    eq[y] = {"computed_utc": f"{yy}-{mm:02d}-{dd:02d} {h:02d}:{m:02d}", "almanac_utc": r}
out["march_equinox"] = eq


# 2. Solar longitude against an independent theory (Meeus, Astronomical Algorithms ch. 25)
def meeus(tt):
    T = (tt - 2451545.0) / 36525
    L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T
    M = np.radians(357.52911 + 35999.05029 * T - 0.0001537 * T * T)
    C = (1.914602 - 0.004817 * T - 0.000014 * T * T) * np.sin(M) + (0.019993 - 0.000101 * T) * np.sin(2 * M) \
        + 0.000289 * np.sin(3 * M)
    return (L0 + C - 0.00569 - 0.00478 * np.sin(np.radians(125.04 - 1934.136 * T))) % 360


worst = 0.0
for y in range(-500, 3001, 100):
    for doy in (0, 79, 172, 266):
        tt = float(sum(erfa.epj2jd(y))) + doy
        d = ((np.degrees(EpochState(tt).sun()[2]) - meeus(tt) + 180) % 360) - 180
        worst = max(worst, abs(d))
out["sun_vs_meeus_max_abs_deg_-500_to_3000"] = round(worst, 4)

# 3. Constellation boundaries: every random direction in exactly one constellation
rng = np.random.default_rng(1)
bad = 0
for _ in range(5000):
    v = rng.normal(size=3)
    c = constellation_gcrs(v / np.linalg.norm(v))
    bad += (c is None or "|" in c)
out["boundary_random_points_not_unique_of_5000"] = bad

# 4. Membership of catalogue stars (needs the full HYG file)
if len(sys.argv) > 1:
    rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["id"] != "0" and r["mag"] and float(r["mag"]) <= 5.0]
    mism = []
    for r in rows:
        c = constellation_gcrs(erfa.s2c(np.radians(float(r["ra"]) * 15), np.radians(float(r["dec"]))))
        if c != r["con"]:
            mism.append(f"{r['bayer']} {r['con']} -> {c}")
    out["hyg_membership_V_le_5"] = {"stars": len(rows), "mismatches": mism,
                                    "note": "rho Aql crossed into Delphinus in 1992 by proper motion"}

# 5. Arrival against Meeus (Mathematical Astronomy Morsels): year 2597
out["arrival_year"] = round(arrival_year(), 2)

# 6. Heliacal rising of Sirius
cfg = RunConfig()
cat = load("validation_stars_hyg41.csv", mag_limit=10)
sirius = cat.subset(cat.name == "Sirius")
hr = {}
for label, lat, lon, year, note in (
        ("Alexandria 150 CE", 31.2, 29.9, 150, "Ptolemy's arcus visionis for Sirius: about 11 deg"),
        ("Babylon 300 BCE", 32.54, 44.42, -299, "Babylonian records imply 8.6-11.0 deg (de Jong 2006)"),
        ("Cairo 2000", 30.04, 31.24, 2000, "modern heliacal rising: early August")):
    k, tt, det = heliacal_rising(sirius, lat, lon, year, 6, 1, cfg, days=120)
    y, m, d, _ = calendar_from_tt(tt)
    hr[label] = {"date_proleptic_gregorian": f"{y}-{m:02d}-{d:02d}",
                 "sun_depression_at_star_rising_deg": round(-det["sun_alt_at_star_rising_deg"], 2),
                 "reference": note}
out["sirius_heliacal_rising"] = hr

Path("results").mkdir(exist_ok=True)
json.dump(out, open("results/validation.json", "w"), indent=2)
print(json.dumps(out, indent=2))
