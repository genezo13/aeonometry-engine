"""Compute a Sky Seal.

  python scripts/sky_seal.py 2000-01-01T12:00:00 51.4779 0.0 --uncertainty 30 --out seal.json

Time is UTC (from 1960) or UT (before 1960). Latitude north positive,
longitude east positive.
"""
import argparse
import json
import sys
import warnings
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")
from aeonheliacal.lattice import Birth, sky_seal, summary  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("utc")
ap.add_argument("lat", type=float)
ap.add_argument("lon", type=float)
ap.add_argument("--uncertainty", type=float, default=0.0, help="birth-time uncertainty, +/- minutes")
ap.add_argument("--samples", type=int, default=200)
ap.add_argument("--precession", default="iau2006", choices=["iau2006", "vondrak2011"])
ap.add_argument("--out")
ap.add_argument("--picture", help="write the sky picture (SVG) to this file")
ap.add_argument("--reading", help="write the Night Assistant's reading (Markdown) to this file")
a = ap.parse_args()
t = datetime.fromisoformat(a.utc)
rec = sky_seal(Birth(t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6,
                     a.lat, a.lon, a.uncertainty), samples=a.samples, precession=a.precession)
if a.out:
    Path(a.out).write_text(json.dumps(rec, indent=1))
print(summary(rec))
if a.picture:
    from aeonheliacal.skypicture import sky_picture  # noqa: E402
    Path(a.picture).write_text(sky_picture(rec))
if a.reading:
    from aeonheliacal.reading import reading, to_markdown  # noqa: E402
    Path(a.reading).write_text(to_markdown(reading(rec)))
