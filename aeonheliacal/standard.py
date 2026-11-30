"""The two events of the Great Year Standard v0.1.

Arrival
    The mean equinox of date crosses the IAU boundary between Pisces and
    Aquarius on the mean ecliptic (Delporte boundaries, B1875.0).

Dawn(phi)
    The first year in which no star of Pisces (IAU membership, V <= 6.0) can
    be seen by the standard observer on the March-equinox morning at latitude
    phi. From then on the last zodiacal stars visible before sunrise on that
    morning belong to Aquarius. Precession carries every Pisces star west of
    the Sun steadily toward it, so the visibility of Pisces on the equinox
    morning can only decline, and the transition happens once per latitude.
    The star whose disappearance sets the date is reported with it.

Diagnostic (not part of the definition): the arc of visibility, i.e. the
smallest elongation at which a reference star like alpha/beta Aquarii
(V = 2.95, B-V = 0.90) placed on the ecliptic is seen on the same morning.
"""
from __future__ import annotations

from dataclasses import dataclass

import erfa
import numpy as np

from .boundaries import boundary_crossing
from .catalog import Catalog
from .ephem import EpochState, march_equinox
from .heliacal import EquinoxCache, morning_sweep
from .catalog import load
from .params import RunConfig

REF_VMAG = 2.95
REF_BV = 0.90


def tt_of_julian_year(y):
    return float(sum(erfa.epj2jd(y)))


def _signed(x):
    return ((x + 180.0) % 360.0) - 180.0


def arrival_year(cfg: RunConfig | None = None, lo=2400.0, hi=2800.0, tol=1e-4):
    prec = (cfg or RunConfig()).model.precession
    f = lambda y: _signed(boundary_crossing(tt_of_julian_year(y), precession=prec))
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _reference_star(ep: EpochState, elong_deg, vmag, bv):
    _, _, slam = ep.sun()
    lam = slam - np.radians(elong_deg)
    eps = ep.eps
    x, y, z = np.cos(lam), np.sin(lam) * np.cos(eps), np.sin(lam) * np.sin(eps)
    ra = np.array([np.arctan2(y, x) % (2 * np.pi)])
    dec = np.array([np.arcsin(z)])
    one = lambda v: np.array([v], dtype=float)
    cat = Catalog(name=np.array(["reference"]), con=np.array(["-"]), ra=ra, dec=dec,
                  pmr=one(0), pmd=one(0), px=one(0), rv=one(0), vmag=one(vmag), bv=one(bv))
    return cat, (ra, dec)


def visible_at(elong_deg, lat_deg, ep: EpochState, cfg: RunConfig, vmag=REF_VMAG, bv=REF_BV):
    sra, sdec, _ = ep.sun()
    cat, radec = _reference_star(ep, elong_deg, vmag, bv)
    sw = morning_sweep((sra, sdec), radec, cat, lat_deg, cfg)
    return bool((sw["margin"][:, 0] > 0).any()), float(np.max(sw["margin"][:, 0]))


def min_elongation(lat_deg, ep: EpochState, cfg: RunConfig, vmag=REF_VMAG, bv=REF_BV,
                   lo=1.0, hi=60.0, tol=0.005):
    """Smallest western elongation (deg) at which the reference star is seen."""
    if not visible_at(hi, lat_deg, ep, cfg, vmag, bv)[0]:
        return None
    if visible_at(lo, lat_deg, ep, cfg, vmag, bv)[0]:
        return lo
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if visible_at(mid, lat_deg, ep, cfg, vmag, bv)[0]:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


@dataclass
class DawnEvent:
    lat: float
    year: int | None
    status: str
    last_star: str | None = None        # last Pisces star seen, in year - 1
    last_star_margin: float | None = None
    monotonic: bool | None = None


def pisces_visible(year, lat_deg, cache: EquinoxCache, cfg: RunConfig):
    """(visible?, best star name, best margin) for Pisces on the equinox morning."""
    e = cache.get(year)
    cat = cache.cat.subset(e.idx)
    sw = morning_sweep(e.sun_radec, e.star_radec, cat, lat_deg, cfg)
    m = sw["margin"]
    best = m.max(axis=0) if (len(cat) and m.size) else np.array([])     # no twilight at all: nothing visible
    if best.size == 0 or not np.isfinite(best).any():
        return False, None, None
    i = int(np.argmax(best))
    return bool(best[i] > 0), str(cat.name[i]), float(best[i])


def pisces_cache(cfg: RunConfig):
    cat = load(constellations=("Psc",), mag_limit=cfg.model.star_mag_limit)
    return EquinoxCache(cat, cfg, max_sep_deg=90.0)


def dawn_year(lat_deg, cfg: RunConfig, cache: EquinoxCache | None = None,
              y0=-500, y1=2600, scan_step=None):
    """Dawn at latitude lat_deg. With scan_step, the whole window is scanned at
    that step first to confirm the transition is single; otherwise bisection."""
    cache = cache or pisces_cache(cfg)
    vis = lambda y: pisces_visible(y, lat_deg, cache, cfg)
    v0, v1 = vis(y0), vis(y1)
    if not v0[0]:
        return DawnEvent(lat_deg, None, "pisces_not_visible_at_window_start")
    if v1[0]:
        return DawnEvent(lat_deg, None, "pisces_still_visible_at_window_end")
    monotonic = None
    lo, hi = y0, y1
    if scan_step:
        ys = list(range(y0, y1 + 1, scan_step))
        flags = [vis(y)[0] for y in ys]
        changes = sum(1 for a, b in zip(flags[:-1], flags[1:]) if a != b)
        monotonic = changes == 1
        last_true = max(y for y, f in zip(ys, flags) if f)
        lo, hi = last_true, min(y1, last_true + scan_step)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if vis(mid)[0]:
            lo = mid
        else:
            hi = mid
    last = vis(lo)
    return DawnEvent(lat_deg, hi, "ok", last[1], last[2], monotonic)


def arc_of_visibility(lat_deg, year, cfg: RunConfig):
    ep = EpochState(march_equinox(year, cfg.model.precession), cfg.model.precession)
    return min_elongation(lat_deg, ep, cfg)


# --------------------------------------------------------------------------
# Uncertainty: sample sky and observer, keep everything else fixed
# --------------------------------------------------------------------------
MC_PRIORS = {
    "relative_humidity": "uniform 20-80 %",
    "temperature_c": "uniform 0-30 C",
    "aerosol_scale": "lognormal, median 1, sigma(ln) 0.35",
    "observer_age": "uniform 20-50 yr",
    "snellen": "lognormal, median 1, sigma(ln) 0.15, clipped 0.6-2.0",
}


def sample_configs(base: RunConfig, n, seed=20260320):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        atm = dict(relative_humidity=float(rng.uniform(20, 80)),
                   temperature_c=float(rng.uniform(0, 30)),
                   aerosol_scale=float(np.exp(rng.normal(0, 0.35))))
        obs = dict(age=float(rng.uniform(20, 50)),
                   snellen=float(np.clip(np.exp(rng.normal(0, 0.15)), 0.6, 2.0)))
        out.append(base.with_atmosphere(**atm).with_observer(**obs))
    return out
