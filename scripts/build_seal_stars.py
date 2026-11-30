"""Build data/stars_v6_hyg41.csv: every HYG v4.1 star with V <= 6.0 (the Sun
excluded), with the columns catalog.load reads. Used by the sky picture.

Usage: python scripts/build_seal_stars.py /path/to/hygdata_v41.csv
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLS = ["hip", "hd", "hr", "proper", "bayer", "flam", "con", "ra", "dec", "pmra", "pmdec", "rv", "dist", "mag", "ci"]
n = 0
with open(sys.argv[1]) as f, open(ROOT / "aeonheliacal" / "data" / "stars_v6_hyg41.csv", "w", newline="") as g:
    w = csv.DictWriter(g, COLS)
    w.writeheader()
    for row in csv.DictReader(f):
        if row["proper"] == "Sol" or not row["mag"] or float(row["mag"]) > 6.0:
            continue
        w.writerow({k: row[k] for k in COLS})
        n += 1
print(n, "stars")
