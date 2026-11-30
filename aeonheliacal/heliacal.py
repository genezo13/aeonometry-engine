"""Heliacal visibility: morning sweeps, heliacal rising dates, and a
diagnostic "heliacal constellation" of the March-equinox morning.

Equinox morning
    The sky at a site of latitude phi with the Sun and stars frozen at their
    apparent places for the March-equinox instant, while the Earth turns
    through morning twilight. Longitude does not enter.

Heliacal constellation H(year, phi)  (diagnostic only)
    Among zodiacal stars the standard observer can see at some moment of the
    equinox morning, the constellation of the one that rises last before the
    Sun. It flickers between Pisces, Aquarius and Capricornus as individual
    stars cross the visibility threshold, which is why the Great Year Standard
    defines Dawn by the disappearance of Pisces instead (see standard.py).
"""
from __future__ import annotations

from dataclasses import dataclass

import erfa
import numpy as np

from .ephem import EpochState, march_equinox
from .params import RunConfig
from .timescales import deltat_seconds, jd_ut_from_calendar
from .vision import Extinction, apparent_altitude, limiting_magnitude, sky_brightness

SIDEREAL_MIN_PER_RAD = 1436.0682 / (2 * np.pi)


def _rising_hour_angle(h0_deg, dec, phi):
    c = (np.sin(np.radians(h0_deg)) - np.sin(phi) * np.sin(dec)) / (np.cos(phi) * np.cos(dec))
    rises = np.abs(c) < 1.0
    return -np.arccos(np.clip(c, -1.0, 1.0)), rises


def morning_sweep(sun_radec, star_radec, cat, lat_deg, cfg: RunConfig):
    """Visibility margin (limiting magnitude minus star magnitude) for every
    star at every step of morning twilight. Shape (steps, stars)."""
    m, atm, obs = cfg.model, cfg.atmosphere, cfg.observer
    sra, sdec = sun_radec
    ra, dec = star_radec
    phi = np.radians(lat_deg)

    alts = np.arange(m.sun_alt_min_deg, m.sun_alt_max_deg + 1e-9, m.sun_alt_step_deg)
    c = (np.sin(np.radians(alts)) - np.sin(phi) * np.sin(sdec)) / (np.cos(phi) * np.cos(sdec))
    ok = np.abs(c) <= 1.0
    alts = alts[ok]
    hs = -np.arccos(c[ok])                       # Sun hour angle, rising side
    lst = sra + hs

    ha = lst[:, None] - ra[None, :]
    _, el = erfa.hd2ae(ha, np.broadcast_to(dec, ha.shape), phi)
    h_true = np.degrees(el)
    h_app = apparent_altitude(h_true, atm.pressure_hpa, atm.temperature_c)
    sun_app = apparent_altitude(alts, atm.pressure_hpa, atm.temperature_c)

    cos_rs = np.sin(dec) * np.sin(sdec) + np.cos(dec) * np.cos(sdec) * np.cos(ra - sra)
    rs = np.degrees(np.arccos(np.clip(cos_rs, -1, 1)))

    ext = Extinction(alts[:, None], np.degrees(sra), lat_deg, atm, m)
    b, kx = sky_brightness(h_app, alts[:, None], sun_app[:, None], rs[None, :], ext, m)
    mlim = limiting_magnitude(b, kx, cat.bv[None, :], obs, m.use_star_color)
    margin = np.where(h_app > 0.0, mlim - cat.vmag[None, :], -np.inf)
    return {"sun_alt": alts, "margin": margin, "h_app": h_app, "sky_nl": b,
            "kx": kx, "rs": rs}


def rising_lead_minutes(sun_radec, star_radec, lat_deg, cfg: RunConfig):
    """Minutes by which each star's apparent rising precedes sunrise."""
    sra, sdec = sun_radec
    ra, dec = star_radec
    phi = np.radians(lat_deg)
    hr, rises = _rising_hour_angle(cfg.model.star_horizon_deg, dec, phi)
    hsr, _ = _rising_hour_angle(cfg.model.sun_horizon_deg, np.array([sdec]), phi)
    lead = ((sra + hsr[0]) - (ra + hr)) % (2 * np.pi)
    return np.where(rises, lead * SIDEREAL_MIN_PER_RAD, np.nan)


# --------------------------------------------------------------------------
# Equinox epochs, cached per year (independent of latitude and atmosphere)
# --------------------------------------------------------------------------
@dataclass
class EquinoxEpoch:
    year: int
    tt: float
    sun_radec: tuple
    star_radec: tuple
    idx: np.ndarray            # catalogue indices kept (near the Sun)


class EquinoxCache:
    def __init__(self, cat, cfg: RunConfig, max_sep_deg=75.0):
        self.cat = cat
        self.cfg = cfg
        self.max_sep = np.radians(max_sep_deg)
        self._d: dict[int, EquinoxEpoch] = {}

    def get(self, year: int) -> EquinoxEpoch:
        if year not in self._d:
            prec = self.cfg.model.precession
            tt = march_equinox(year, prec)
            ep = EpochState(tt, prec)
            sra, sdec, _ = ep.sun()
            ra, dec = ep.stars(self.cat)
            sep = np.arccos(np.clip(np.sin(dec) * np.sin(sdec) +
                                    np.cos(dec) * np.cos(sdec) * np.cos(ra - sra), -1, 1))
            idx = np.nonzero(sep < self.max_sep)[0]
            self._d[year] = EquinoxEpoch(year, tt, (sra, sdec), (ra[idx], dec[idx]), idx)
        return self._d[year]


@dataclass
class HeliacalResult:
    year: int
    lat: float
    con: str | None
    star: str | None
    lead_min: float | None
    margin_mag: float | None
    n_visible: int


def heliacal_constellation(year, lat_deg, cache: EquinoxCache, cfg: RunConfig | None = None):
    cfg = cfg or cache.cfg
    e = cache.get(year)
    cat = cache.cat.subset(e.idx)
    sw = morning_sweep(e.sun_radec, e.star_radec, cat, lat_deg, cfg)
    if sw["margin"].size == 0:                       # no morning twilight at this latitude and date
        return HeliacalResult(year, lat_deg, None, None, None, None, 0)
    best = sw["margin"].max(axis=0)
    lead = rising_lead_minutes(e.sun_radec, e.star_radec, lat_deg, cfg)
    cand = (best > 0) & np.isfinite(lead)
    if not cand.any():
        return HeliacalResult(year, lat_deg, None, None, None, None, 0)
    i = int(np.argmin(np.where(cand, lead, np.inf)))
    return HeliacalResult(year, lat_deg, str(cat.con[i]), str(cat.name[i]),
                          float(lead[i]), float(best[i]), int(cand.sum()))


# --------------------------------------------------------------------------
# Generic heliacal rising by calendar date (used for validation)
# --------------------------------------------------------------------------
def morning_tt(year, month, day, lon_deg):
    """TT of roughly 06:00 local mean time on a proleptic-Gregorian date."""
    jd_ut = jd_ut_from_calendar(year, month, day) - lon_deg / 360.0 + 0.25
    return jd_ut + deltat_seconds(year + (month - 0.5) / 12.0) / 86400.0


def heliacal_rising(cat1, lat_deg, lon_deg, year, start_month, start_day, cfg: RunConfig,
                    days=200, min_invisible=15):
    """First morning of visibility after a run of invisible mornings, for a
    single-star catalogue. Returns (day offset, tt, details) or None."""
    base = morning_tt(year, start_month, start_day, lon_deg)
    run_invisible = 0
    for k in range(days):
        tt = base + k
        ep = EpochState(tt, cfg.model.precession)
        sra, sdec, _ = ep.sun()
        ra, dec = ep.stars(cat1)
        sw = morning_sweep((sra, sdec), (ra, dec), cat1, lat_deg, cfg)
        vis = bool((sw["margin"][:, 0] > 0).any())
        if not vis:
            run_invisible += 1
            continue
        if run_invisible >= min_invisible:
            j = int(np.argmax(sw["margin"][:, 0] > 0))
            phi = np.radians(lat_deg)
            hr, _ = _rising_hour_angle(cfg.model.star_horizon_deg, dec, phi)
            lst_rise = ra[0] + hr[0]
            _, el = erfa.hd2ae(lst_rise - sra, sdec, phi)
            details = {
                "sun_alt_at_star_rising_deg": float(np.degrees(el)),
                "sun_alt_first_seen_deg": float(sw["sun_alt"][j]),
                "star_app_alt_first_seen_deg": float(sw["h_app"][j, 0]),
                "arcus_visionis_alt_diff_deg": float(sw["h_app"][j, 0] - sw["sun_alt"][j]),
            }
            return k, tt, details
        run_invisible = 0
    return None
