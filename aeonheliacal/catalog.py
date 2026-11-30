"""Star catalogue loader.

Data: HYG v4.1 (astronexus), CC BY-SA 4.0, derived from Hipparcos, Yale BSC
and Gliese. Positions are ICRS, epoch and equinox J2000.0; pmra is mu_alpha*
(includes cos dec), in mas/yr.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).parent / "data"
MAS = np.pi / (180 * 3600 * 1000)


@dataclass
class Catalog:
    name: np.ndarray      # display name
    con: np.ndarray       # IAU constellation abbreviation
    ra: np.ndarray        # rad, J2000
    dec: np.ndarray       # rad, J2000
    pmr: np.ndarray       # d(RA)/dt, rad/yr (not times cos dec)
    pmd: np.ndarray       # d(Dec)/dt, rad/yr
    px: np.ndarray        # parallax, arcsec
    rv: np.ndarray        # radial velocity, km/s
    vmag: np.ndarray      # V magnitude
    bv: np.ndarray        # B-V colour index

    def __len__(self):
        return len(self.ra)

    def subset(self, mask):
        return Catalog(**{k: getattr(self, k)[mask] for k in self.__dataclass_fields__})


def _label(r):
    if r["proper"]:
        return r["proper"]
    if r["bayer"]:
        return f"{r['bayer']} {r['con']}"
    if r["flam"]:
        return f"{r['flam']} {r['con']}"
    return f"HIP {r['hip']}" if r["hip"] else f"HD {r['hd']}"


def load(filename="zodiac_stars_hyg41.csv", constellations=None, mag_limit=6.0, group=None):
    rows = list(csv.DictReader(open(DATA_DIR / filename)))
    out = {k: [] for k in Catalog.__dataclass_fields__}
    for r in rows:
        if group is not None and r.get("group") != group:
            continue
        if constellations is not None and r["con"] not in constellations:
            continue
        mag = float(r["mag"])
        if mag > mag_limit:
            continue
        dec = np.radians(float(r["dec"]))
        dist = float(r["dist"]) if r["dist"] else 0.0
        out["name"].append(_label(r))
        out["con"].append(r["con"])
        out["ra"].append(np.radians(float(r["ra"]) * 15.0))
        out["dec"].append(dec)
        out["pmr"].append(float(r["pmra"] or 0) * MAS / max(np.cos(dec), 1e-9))
        out["pmd"].append(float(r["pmdec"] or 0) * MAS)
        out["px"].append(1.0 / dist if 0 < dist < 100000 else 0.0)
        out["rv"].append(float(r["rv"] or 0))
        out["vmag"].append(mag)
        out["bv"].append(float(r["ci"]) if r["ci"] else 0.5)
    return Catalog(**{k: np.array(v) for k, v in out.items()})
