"""Stellar Dial events and the asterism layer (Aeonic Lattice 0.2).

Orion Return   Orion's return to the morning sky: the first morning on which
               any star of the IAU Orion region with V <= 6.0 is visible in
               morning twilight, after at least ten mornings with none
               visible; standard observer at the given latitude. The search
               runs 150 days either side of Orion's conjunction with the Sun
               (the Sun's apparent ecliptic longitude equal to the stars'
               mean ecliptic longitude).
Pleiades Rising  the same rule for the Pleiades (every star V <= 6.0 within
               1.0 deg of the cluster centre).
Sirius Zenith  the latitude where Sirius passes the zenith: its apparent
               declination of date.

The asterism layer is display only: an asterism never replaces the IAU
region that holds it (the Pleiades are Taurus in every computation).
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import erfa
import numpy as np

from .catalog import load
from .ephem import EpochState
from .heliacal import morning_sweep, morning_tt
from .params import RunConfig

DIAL_FILE = "dial_stars_hyg41.csv"
ASTERISMS = {
    # name: (region, J2000 RA deg, Dec deg, radius deg)
    "Pleiades": ("Tau", 56.75, 24.1167, 1.0),
}


@lru_cache(maxsize=None)
def group_catalog(group):
    return load(DIAL_FILE, group=group)


@dataclass
class DialEvent:
    name: str
    year: int
    lat: float
    status: str                  # ok | never_rises | never_absent
    date: str | None = None      # local civil date of the morning, YYYY-MM-DD
    jd_ut: float | None = None   # about 06:00 local mean time that morning
    conjunction: str | None = None
    first_star: str | None = None
    margin_mag: float | None = None

    def asdict(self):
        return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in self.__dict__.items()}


def _local_date(jd_ut, lon):
    y, m, d, _ = erfa.jd2cal(jd_ut + lon / 360.0, 0.0)
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def _group_longitude(ep: EpochState, cat):
    ra, dec = ep.stars(cat)
    v = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=1).mean(axis=0)
    lam, _ = ep.ecliptic(np.arctan2(v[1], v[0]), np.arcsin(v[2] / np.linalg.norm(v)))
    return float(lam)


def _conjunction_day(cat, year, lon, prec):
    """Day offset from 1 January (local morning) of the Sun-group conjunction."""
    base = morning_tt(year, 1, 1, lon)

    def gap(k):
        ep = EpochState(base + k, prec)
        return (ep.sun()[2] - _group_longitude(ep, cat) + np.pi) % (2 * np.pi) - np.pi

    ks = np.arange(0, 366, 5)
    g = np.array([gap(k) for k in ks])
    for i in range(len(ks) - 1):
        if g[i] < 0 <= g[i + 1] and g[i + 1] - g[i] < 1.0:
            lo, hi = ks[i], ks[i + 1]
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if gap(mid) < 0 else (lo, mid)
            return int(round(0.5 * (lo + hi)))
    raise RuntimeError("conjunction not found")


def _never_rises(cat, lat):
    dec = cat.dec
    return bool(np.all(dec < np.radians(lat - 90))) if lat >= 0 else bool(np.all(dec > np.radians(90 + lat)))


def _best_margin(ep, cat, lat, cfg):
    sra, sdec, _ = ep.sun()
    ra, dec = ep.stars(cat)
    m = morning_sweep((sra, sdec), (ra, dec), cat, lat, cfg)["margin"]
    if m.size == 0:                                   # no morning twilight (polar day or night)
        return np.full(len(cat), -np.inf)
    return m.max(axis=0)


def heliacal_return(name, group, year, lat, lon, cfg: RunConfig | None = None,
                    before=150, after=150, min_absence=10):
    """The group's return to the morning sky in `year`: the first morning on
    which any of its stars is visible after at least `min_absence` mornings in
    a row with none visible. Searched from `before` days ahead of the group's
    conjunction with the Sun to `after` days past it."""
    cfg = cfg or RunConfig()
    prec = cfg.model.precession
    cat = group_catalog(group)
    if _never_rises(cat, lat):
        return DialEvent(name, year, lat, "never_rises")
    k0 = _conjunction_day(cat, year, lon, prec)
    base = morning_tt(year, 1, 1, lon)
    d1, d2 = erfa.cal2jd(year, 1, 1)
    jd0_ut = float(d1 + d2) - lon / 360.0 + 0.25          # 06:00 local mean time, 1 January
    conj = _local_date(jd0_ut + k0, lon)
    run = 0
    for k in range(k0 - before, k0 + after):
        best = _best_margin(EpochState(base + k, prec), cat, lat, cfg)
        if not (best > 0).any():
            run += 1
            continue
        if run >= min_absence:
            i = int(np.argmax(best))
            return DialEvent(name, year, lat, "ok", _local_date(jd0_ut + k, lon), round(jd0_ut + k, 4), conj,
                             str(cat.name[i]), float(best[i]))
        run = 0
    return DialEvent(name, year, lat, "never_absent", conjunction=conj)


def sirius_zenith(tt, precession="iau2006"):
    """Apparent declination of Sirius (deg): the latitude of its zenith passage."""
    ra, dec = EpochState(tt, precession).stars(group_catalog("Sirius"))
    return float(np.degrees(dec[0]))
