"""IAU constellation membership on the exact Delporte (B1875.0) boundaries.

Method: carry a direction into the mean equator and equinox of B1875.0, where
every boundary edge is a line of constant RA or Dec, then cast a ray due north
(increasing Dec) and count crossings with each constellation's edges. Odd means
inside. Ursa Minor contains the north celestial pole, which every ray reaches,
so its parity is inverted. This is the same principle as Roman (1987),
"Identification of a constellation from a position", PASP 99, 695.
"""
from __future__ import annotations

import json
from functools import lru_cache

import erfa
import numpy as np

from .catalog import DATA_DIR

J2000 = 2451545.0
JD_B1875 = float(sum(erfa.epb2jd(1875.0)))
R_GCRS_TO_B1875 = erfa.pmat06(J2000, JD_B1875 - J2000)


@lru_cache(maxsize=1)
def _segments():
    d = json.load(open(DATA_DIR / "iau_boundaries_b1875.json"))["constellations"]
    names, a, b, d1, d2 = [], [], [], [], []
    for con, rings in d.items():
        for ring in rings:
            for (ra1, de1), (ra2, de2) in zip(ring[:-1], ring[1:]):
                names.append(con); a.append(ra1); b.append(ra2); d1.append(de1); d2.append(de2)
    names = np.array(names)
    return names, np.array(a), np.array(b), np.array(d1), np.array(d2), sorted(d.keys())


def constellation_b1875(ra_h, dec_deg):
    """IAU constellation of a B1875.0 position (RA hours, Dec degrees)."""
    names, a, b, d1, d2, cons = _segments()
    delta = ((b - a + 12.0) % 24.0) - 12.0
    moving = np.abs(delta) > 1e-12
    off = ((ra_h - a + 12.0) % 24.0) - 12.0
    t = np.where(moving, off / np.where(moving, delta, 1.0), -1.0)
    hit = moving & (t >= 0.0) & (t < 1.0) & ((d1 + t * (d2 - d1)) > dec_deg)
    counts = {}
    for n in names[hit]:
        counts[n] = counts.get(n, 0) + 1
    inside = [c for c in cons if (counts.get(c, 0) % 2 == 1) != (c == "UMi")]
    return inside[0] if len(inside) == 1 else ("|".join(inside) if inside else None)


def to_b1875(unit_vector_gcrs):
    v = R_GCRS_TO_B1875 @ np.asarray(unit_vector_gcrs, float)
    r, d = erfa.c2s(v)
    return (np.degrees(r) % 360.0) / 15.0, np.degrees(d)


def constellation_gcrs(unit_vector_gcrs):
    return constellation_b1875(*to_b1875(unit_vector_gcrs))


def mean_of_date_matrix(tt, precession="iau2006"):
    """GCRS -> mean equator and equinox of date."""
    if precession == "iau2006":
        return erfa.pmat06(J2000, tt - J2000)
    return erfa.ltpb(erfa.epj(J2000, tt - J2000))


def ecliptic_point_gcrs(lam_deg, tt, precession="iau2006"):
    """GCRS unit vector of the point at mean ecliptic longitude lam (deg),
    latitude 0, on the mean ecliptic and equinox of date tt."""
    from .ephem import mean_obliquity
    eps = float(mean_obliquity(tt, precession))
    lam = np.radians(lam_deg)
    v_date = np.array([np.cos(lam), np.sin(lam) * np.cos(eps), np.sin(lam) * np.sin(eps)])
    return mean_of_date_matrix(tt, precession).T @ v_date


def ecliptic_constellation(lam_deg, tt, precession="iau2006"):
    return constellation_gcrs(ecliptic_point_gcrs(lam_deg, tt, precession))


def boundary_crossing(tt, west="Aqr", east="Psc", lam_lo=300.0, lam_hi=390.0,
                      precession="iau2006", step=0.5, tol=1e-7):
    """Mean ecliptic longitude (deg, 0-360) where the ecliptic passes from
    constellation `west` into `east`, for the equinox of date tt."""
    lams = np.arange(lam_lo, lam_hi + 1e-9, step)
    cons = [ecliptic_constellation(l % 360, tt, precession) for l in lams]
    for i in range(len(lams) - 1):
        if cons[i] == west and cons[i + 1] == east:
            lo, hi = lams[i], lams[i + 1]
            while hi - lo > tol:
                mid = 0.5 * (lo + hi)
                if ecliptic_constellation(mid % 360, tt, precession) == west:
                    lo = mid
                else:
                    hi = mid
            return (0.5 * (lo + hi)) % 360.0
    raise RuntimeError("boundary crossing not found in range")
