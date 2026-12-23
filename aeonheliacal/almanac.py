"""The almanac: dated sky events for outlooks, computed by the engine.

  seasons(year)                 March and September equinoxes, June and December
                                solstices: apparent solar longitude 0, 90, 180, 270
  lunar_phases(start, end)      new Moon, first quarter, full Moon, last quarter:
                                apparent geocentric Moon-minus-Sun longitude 0, 90,
                                180, 270
  ingresses(body, start, end)   the moments a body crosses an IAU constellation
                                boundary (geocentric, apparent, true equinox of date)

Times are UTC (from 1960; UT1 taken as UTC, as in the rest of the engine),
rounded to the minute. Positions use ERFA: epv00 for the Earth (1900-2100),
plan94 for the planets, moon98 for the Moon, with light time, aberration and
IAU 2006/2000A precession-nutation. Against JPL DE421 the Sun is within 0.1
arcseconds and Jupiter and Saturn within 90. The Moon differs by at most 11.7
arcseconds on 1,000 dates spaced evenly from 1900 to 2050 (a sampled maximum).
Meteor showers, eclipses and observing conditions are not computed here.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import erfa
import numpy as np

from .boundaries import constellation_gcrs
from .ephem import J2000, EpochState, sun_longitude

ALMANAC_VERSION = "0.2.0"
PLANET_N = {"Mercury": 1, "Venus": 2, "Mars": 4, "Jupiter": 5, "Saturn": 6, "Uranus": 7, "Neptune": 8}
C_AU_PER_DAY = 173.1446326742403
TWO_PI = 2 * np.pi


# ------------------------------------------------------------------ time scales
def as_utc(t: datetime) -> datetime:
    return t.astimezone(timezone.utc) if t.tzinfo is not None else t.replace(tzinfo=timezone.utc)


def tt_from_utc(t: datetime) -> float:
    t = as_utc(t)
    d1, d2 = erfa.dtf2d("UTC", t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6)
    a1, a2 = erfa.utctai(d1, d2)
    b1, b2 = erfa.taitt(a1, a2)
    return float(b1 + b2)


def utc_from_tt(tt: float) -> datetime:
    a1, a2 = erfa.tttai(tt, 0.0)
    u1, u2 = erfa.taiutc(a1, a2)
    y, mo, d, f = erfa.d2dtf("UTC", 0, u1, u2)
    return datetime(int(y), int(mo), int(d), int(f[0]), int(f[1]), int(f[2]), tzinfo=timezone.utc)


def _minute(t: datetime) -> str:
    t = (t + timedelta(seconds=30)).replace(second=0, microsecond=0)
    return t.strftime("%Y-%m-%dT%H:%MZ")


# ------------------------------------------------------------------ positions
def _moon_apparent(tt, ep):
    return ep._apparent(ep.moon()[0])[0]


def _planet_apparent(tt, ep, n):
    tau = 0.0
    for _ in range(3):
        g = erfa.plan94(J2000, tt - J2000 - tau, n)["p"] - ep.earth_p
        tau = float(np.linalg.norm(g)) / C_AU_PER_DAY
    return ep._apparent(g / np.linalg.norm(g))[0]


def apparent(body, tt, precession="iau2006"):
    """Unit vector of a body, apparent, true equator and equinox of date (geocentric)."""
    ep = EpochState(tt, precession, "modern")
    if body == "Sun":
        return ep._apparent(-ep.earth_p / ep.sun_dist)[0]
    if body == "Moon":
        return _moon_apparent(tt, ep)
    return _planet_apparent(tt, ep, PLANET_N[body])


def ecliptic_longitude(body, tt, precession="iau2006"):
    ep = EpochState(tt, precession, "modern")
    v = apparent(body, tt, precession)
    lam, _ = ep.ecliptic(np.arctan2(v[1], v[0]), np.arcsin(np.clip(v[2], -1, 1)))
    return float(np.asarray(lam).ravel()[0])


def constellation(body, tt, precession="iau2006"):
    ep = EpochState(tt, precession, "modern")
    v = apparent(body, tt, precession)
    return constellation_gcrs(v @ ep.npb)              # date frame back to GCRS, as Sky.con_of_date


# ------------------------------------------------------------------ events
def _solve(f, t0, rate, tol=1e-7):
    """Root of a wrapped angle function near t0 (Newton with a fixed rate)."""
    tt = t0
    for _ in range(12):
        d = (f(tt) + np.pi) % TWO_PI - np.pi
        step = -d / rate
        tt += step
        if abs(step) < tol:
            break
    return tt


SEASONS = [(0, 3, 20, "March equinox"), (90, 6, 21, "June solstice"), (180, 9, 22, "September equinox"),
           (270, 12, 21, "December solstice")]


def seasons(year, precession="iau2006"):
    out = []
    for lon, mo, d, label in SEASONS:
        t0 = tt_from_utc(datetime(year, mo, d, 12))
        tt = _solve(lambda t: sun_longitude(t, precession, "modern") - np.radians(lon), t0, TWO_PI / 365.2422)
        out.append({"event": label, "utc": _minute(utc_from_tt(tt)), "solar_longitude": lon})
    return out


PHASES = {0: "new Moon", 90: "first quarter", 180: "full Moon", 270: "last quarter"}


def _elongation(tt, precession="iau2006"):
    return (ecliptic_longitude("Moon", tt, precession) - sun_longitude(tt, precession, "modern")) % TWO_PI


def lunar_phases(start: datetime, end: datetime, precession="iau2006"):
    """Principal phases with start <= time < end."""
    start, end = as_utc(start), as_utc(end)
    t, t_end = tt_from_utc(start) - 1.0, tt_from_utc(end) + 1.0
    out, step = [], 0.25
    e0 = _elongation(t, precession)
    while t < t_end:
        e1 = _elongation(t + step, precession)
        for k, label in PHASES.items():
            target = np.radians(k)
            a, b = (e0 - target) % TWO_PI, (e1 - target) % TWO_PI
            if a > b and a - b > np.pi:              # crossed the target going forward
                tt = _solve(lambda x: _elongation(x, precession) - target, t + step / 2, TWO_PI / 29.530589)
                u = utc_from_tt(tt)
                if start <= u < end:
                    out.append({"event": label, "utc": _minute(u)})
        t, e0 = t + step, e1
    return out


def ingresses(body, start: datetime, end: datetime, step_hours=None, precession="iau2006"):
    """Times the body enters a new IAU constellation, start <= time < end."""
    step = (step_hours or (2 if body == "Moon" else 12)) / 24.0
    t, t_end = tt_from_utc(start), tt_from_utc(end)
    prev = constellation(body, t, precession)
    out = []
    while t < t_end:
        t2 = min(t + step, t_end)
        c2 = constellation(body, t2, precession)
        if c2 != prev:
            a, b = t, t2
            while (b - a) * 1440 > 0.25:               # bisect to a quarter minute
                m = (a + b) / 2
                if constellation(body, m, precession) == prev:
                    a = m
                else:
                    b = m
            out.append({"body": body, "from": prev, "into": c2, "utc": _minute(utc_from_tt(b))})
            prev = c2
        t = t2
    return out


def month_almanac(year, month, bodies=("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn")):
    """Everything above for one calendar month (UTC)."""
    start = datetime(year, month, 1)
    end = datetime(year + (month == 12), month % 12 + 1, 1)
    return almanac(start, end, bodies)


def almanac(start: datetime, end: datetime, bodies=("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn")):
    s, e = as_utc(start), as_utc(end)
    seas = [x for y in range(s.year, e.year + 1) for x in seasons(y)
            if s <= datetime.strptime(x["utc"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc) < e]
    return {"start": _minute(s), "end": _minute(e), "seasons": seas, "lunar_phases": lunar_phases(start, end),
            "ingresses": [x for b in bodies for x in ingresses(b, start, end)]}
