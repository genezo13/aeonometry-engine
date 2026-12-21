"""Lunar Chronology: every new and full Moon of a life, on the 88 constellations.

A lunation is named by where the Moon stood, not the Sun: geocentric, apparent,
true equinox of date, on the IAU boundaries (the almanac's positions).
At about one new Moon in ten the Moon and the Sun stand in different
constellations; the Sun is recorded too.

  lunations(start, end)      every new and full Moon, start <= time < end
  birth_lunation(t)          the Moon's phase at a moment and the new or full Moon
                             before it (the prenatal syzygy)
  moon_returns(t, until)     Moon Returns: every 235 lunations (the Metonic
                             cycle, 19 years) the Sun and Moon stand again in the
                             birth phase, close to the birth places on the sky
  wanderer_moons(...)        lunations whose Moon stood off the road of the Gates
                             (Cetus, Orion, Sextans, Auriga)
  seal_links(rec, con)       the parts of a Sky Seal a constellation holds
  chronology(t, now, rec)    a life's lunations: counts, the birth lunation, Moon
                             Returns, Wanderer Moons and the next lunations, each
                             marked with the Seal parts it touches
  blocks(chron)              the same as tagged Sky, Codex and Reflection blocks

Time: from 1960 civil time is UTC (leap seconds applied, UT1 taken as UTC; past
the leap-second table no new leap seconds are assumed);
before 1960 it is UT, and TT = UT + Delta T from the Morrison & Stephenson (2004)
parabola, as the Lattice does for a Sky Seal. Supported years: 1900 to 2100,
the Seal's range. Lunation times agree with Espenak's Six Millennium Catalog of
Phases of the Moon (NASA/GSFC) to within a minute or two from 1850 on (tests).
"""
from __future__ import annotations

import warnings
from collections import Counter
from datetime import datetime, timedelta, timezone

import erfa
import numpy as np

from . import codex
from .boundaries import constellation_gcrs
from .ephem import EpochState, sun_longitude
from .orders import CONSTELLATIONS, order_of
from .timescales import deltat_seconds

LUNAR_VERSION = "0.2.0"
SYNODIC = 29.530588861                 # mean synodic month, days (Meeus)
NEW_MOON_K0 = 2451550.09766            # mean new Moon of 6 Jan 2000, JDE (Meeus, Astronomical Algorithms ch. 49)
METONIC = 235                          # lunations in 19 years
FIRST_YEAR, LAST_YEAR = 1900, 2100
TWO_PI = 2 * np.pi
KIND = {0.0: "new", 180.0: "full"}


# ------------------------------------------------------------------ the almanac's sky
# The same positions and root-finding as almanac.py, repeated here because the
# almanac is an operator module kept out of the browser package and this one
# runs in the browser. tests/test_lunar.py pins the two to the same minutes.
def as_utc(t: datetime) -> datetime:
    return t.astimezone(timezone.utc) if t.tzinfo is not None else t.replace(tzinfo=timezone.utc)


def apparent(body, tt):
    """Unit vector of the Sun or Moon, apparent, true equator and equinox of date (geocentric)."""
    ep = EpochState(tt, earth="modern")
    if body == "Sun":
        return ep._apparent(-ep.earth_p / ep.sun_dist)[0], ep
    return ep._apparent(ep.moon()[0])[0], ep


def ecliptic(body, tt):
    """Apparent ecliptic longitude and latitude of date, radians."""
    v, ep = apparent(body, tt)
    lam, beta = ep.ecliptic(np.arctan2(v[1], v[0]), np.arcsin(np.clip(v[2], -1, 1)))
    return float(np.asarray(lam).ravel()[0]), float(np.asarray(beta).ravel()[0])


def ecliptic_longitude(body, tt):
    return ecliptic(body, tt)[0]


def constellation(body, tt):
    v, ep = apparent(body, tt)
    return constellation_gcrs(v @ ep.npb)              # date frame back to GCRS


def _elongation(tt):
    return (ecliptic_longitude("Moon", tt) - sun_longitude(tt, earth="modern")) % TWO_PI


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


def utc_from_tt(tt: float) -> datetime:
    a1, a2 = erfa.tttai(tt, 0.0)
    u1, u2 = erfa.taiutc(a1, a2)
    y, mo, d, f = erfa.d2dtf("UTC", 0, u1, u2)
    return datetime(int(y), int(mo), int(d), int(f[0]), int(f[1]), int(f[2]), tzinfo=timezone.utc)


# ------------------------------------------------------------------ time
def _quiet(f):
    """Silence ERFA's "dubious year" for UTC past its leap-second table: future
    times assume no new leap seconds (a second at most per leap second)."""
    def g(*a, **k):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", erfa.ErfaWarning)
            return f(*a, **k)
    g.__name__, g.__doc__ = f.__name__, f.__doc__
    return g


def _tt_1960():
    """1960-01-01 00:00 UTC in TT, where civil time changes from UT to UTC."""
    d1, d2 = erfa.dtf2d("UTC", 1960, 1, 1, 0, 0, 0.0)
    return float(sum(erfa.taitt(*erfa.utctai(d1, d2))))


@_quiet
def tt_from_civil(t: datetime) -> float:
    """TT Julian Date of a civil instant: UTC from 1960, UT before (TT = UT + Delta T)."""
    t = as_utc(t)
    if not FIRST_YEAR <= t.year <= LAST_YEAR:
        raise ValueError(f"Lunar Chronology covers {FIRST_YEAR} to {LAST_YEAR}; got {t.year}")
    if t.year >= 1960:
        d1, d2 = erfa.dtf2d("UTC", t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6)
        a1, a2 = erfa.utctai(d1, d2)
        b1, b2 = erfa.taitt(a1, a2)
        return float(b1 + b2)
    d1, d2 = erfa.cal2jd(t.year, t.month, t.day)
    ut = float(d1 + d2) + (t.hour * 3600 + t.minute * 60 + t.second + t.microsecond / 1e6) / 86400.0
    return ut + deltat_seconds(t.year + (t.month - 0.5) / 12) / 86400.0


@_quiet
def civil_from_tt(tt: float) -> datetime:
    """Civil instant of a TT Julian Date: UTC from 1960, UT before."""
    if tt >= _tt_1960():
        return utc_from_tt(tt)
    ut = tt
    for _ in range(2):                                 # Delta T depends on the year; two passes settle it
        y, m, _d, _f = erfa.jd2cal(ut, 0.0)
        ut = tt - deltat_seconds(y + (m - 0.5) / 12) / 86400.0
    y, m, d, f = erfa.jd2cal(ut, 0.0)
    base = datetime(int(y), int(m), int(d), tzinfo=timezone.utc)
    return base + timedelta(seconds=round(f * 86400.0))


def civil_label(t: datetime) -> str:
    """Rounded to the minute, with its scale: UTC from 1960, UT before."""
    t = (t + timedelta(seconds=30)).replace(second=0, microsecond=0)
    return t.strftime("%Y-%m-%dT%H:%MZ") if t.year >= 1960 else t.strftime("%Y-%m-%dT%H:%M UT")


# ------------------------------------------------------------------ positions
def _moon_lat(tt):
    """Apparent ecliptic latitude of the Moon, degrees (true ecliptic of date)."""
    return float(np.degrees(ecliptic("Moon", tt)[1]))


def _record(tt, kind, k):
    moon = constellation("Moon", tt)
    return {"kind": kind, "lunation": k, "tt": round(tt, 7), "time": civil_label(civil_from_tt(tt)),
            "moon": moon, "sun": constellation("Sun", tt), "wanderer": bool(order_of(moon) != "Gates"),
            "moon_lat": round(_moon_lat(tt), 3)}


def _syzygy(k, target_deg):
    """The new (0) or full (180) Moon of lunation k (Meeus numbering, 0 = 6 Jan 2000)."""
    t0 = NEW_MOON_K0 + SYNODIC * (k + target_deg / 360.0)
    target = np.radians(target_deg)
    return float(_solve(lambda x: _elongation(x) - target, t0, TWO_PI / SYNODIC))


# ------------------------------------------------------------------ the lunations
@_quiet
def lunations(start: datetime, end: datetime, kinds=("new", "full")):
    """Every new and full Moon with start <= time < end, in time order."""
    t_lo, t_hi = tt_from_civil(start), tt_from_civil(end)
    k = int(np.floor((t_lo - NEW_MOON_K0) / SYNODIC)) - 1
    out = []
    while True:
        done = True
        for deg, kind in KIND.items():
            tt = _syzygy(k, deg)
            if tt < t_hi:
                done = False
            if kind in kinds and t_lo <= tt < t_hi:
                out.append(_record(tt, kind, k))
        if done:
            break
        k += 1
    return out


@_quiet
def phase_at(tt):
    """The Moon's phase at an instant: the reading's own names, from elongation."""
    d = float(np.degrees(_elongation(tt)))
    lat = _moon_lat(tt)
    elong = float(np.degrees(np.arccos(np.cos(np.radians(lat)) * np.cos(np.radians(d)))))
    waxing = d < 180
    if elong < 10:
        name = "new"
    elif elong > 170:
        name = "full"
    elif 80 <= elong <= 100:
        name = "first quarter" if waxing else "last quarter"
    elif elong < 90:
        name = "waxing crescent" if waxing else "waning crescent"
    else:
        name = "waxing gibbous" if waxing else "waning gibbous"
    return {"phase": name, "moon_minus_sun_deg": round(d, 3), "illuminated": round(float((1 - np.cos(np.radians(elong))) / 2), 3),
            "days_since_new": round(d / 360.0 * SYNODIC, 2), "moon": constellation("Moon", tt), "sun": constellation("Sun", tt)}


@_quiet
def birth_lunation(t: datetime):
    """The phase at the moment, and the new or full Moon before it (the prenatal syzygy)."""
    tt = tt_from_civil(t)
    k = int(np.floor((tt - NEW_MOON_K0) / SYNODIC))
    candidates = [(_syzygy(kk, deg), deg, kk) for kk in (k - 1, k, k + 1) for deg in KIND]
    tt_s, deg, kk = max(c for c in candidates if c[0] <= tt)
    return {"phase": phase_at(tt), "before": _record(tt_s, KIND[deg], kk), "hours_before": round((tt - tt_s) * 24.0, 1)}


@_quiet
def moon_returns(t: datetime, until: datetime | None = None, count=5):
    """Moon Returns: the instants, 235, 470 ... lunations after the moment, when the
    Moon stands again at the birth phase (same Moon-minus-Sun longitude). Each
    records how far the Sun and Moon then stood from their birth longitudes."""
    tt0 = tt_from_civil(t)
    target = _elongation(tt0)
    sun0 = np.degrees(sun_longitude(tt0, earth="modern"))
    moon0 = np.degrees(ecliptic_longitude("Moon", tt0))
    lat0 = _moon_lat(tt0)
    tt_end = tt_from_civil(until) if until else np.inf
    out = []
    for n in range(1, count + 1):
        guess = tt0 + METONIC * n * SYNODIC
        if guess > tt_from_civil(datetime(LAST_YEAR, 12, 31, tzinfo=timezone.utc)):
            break
        tt = float(_solve(lambda x: _elongation(x) - target, guess, TWO_PI / SYNODIC))
        if tt > tt_end:
            break
        dsun = (np.degrees(sun_longitude(tt, earth="modern")) - sun0 + 180) % 360 - 180
        dmoon = (np.degrees(ecliptic_longitude("Moon", tt)) - moon0 + 180) % 360 - 180
        out.append({"return": n, "years": round((tt - tt0) / 365.25, 2), "time": civil_label(civil_from_tt(tt)),
                    "tt": round(tt, 7), "moon": constellation("Moon", tt), "sun": constellation("Sun", tt),
                    "sun_shift_deg": round(float(dsun), 2), "moon_shift_deg": round(float(dmoon), 2),
                    "moon_lat_shift_deg": round(_moon_lat(tt) - lat0, 2)})
    return out


def wanderer_moons(lunes):
    """The lunations whose Moon stood off the road of the Gates."""
    return [x for x in lunes if x["wanderer"]]


# ------------------------------------------------------------------ the Seal
SEAL_PARTS = ("Crown", "Root", "Field", "Flame", "Frequency", "Form", "Sun", "Moon")


def seal_parts(rec):
    """Constellation of each Seal part used here: Crown, Root, the four angles,
    and the birth Sun and Moon. The Heart (the whole horizon ring) is left out:
    it holds most constellations, so it would mark almost every lunation."""
    hz, bo = rec["horizon"], rec["bodies"]
    parts = {"Crown": hz["Crown"]["constellation"], "Root": hz["Root"]["constellation"]}
    parts.update({a: hz["angles"][a]["constellation"] for a in ("Field", "Flame", "Frequency", "Form")})
    parts.update({"Sun": bo["Sun"]["constellation"], "Moon": bo["Moon"]["constellation"]})
    return parts


def seal_links(rec, con):
    """The Seal parts a constellation holds, in SEAL_PARTS order."""
    parts = seal_parts(rec)
    return [p for p in SEAL_PARTS if parts[p] == con]


# ------------------------------------------------------------------ a life
def _parse_utc(s):
    return datetime.fromisoformat(s.replace("Z", "")).replace(tzinfo=timezone.utc)


@_quiet
def chronology(birth: datetime, now: datetime, rec=None, upcoming=6):
    """A life's lunations from the birth moment to now, and the next ones.

    birth, now: civil instants (UTC from 1960, UT before). rec: a Sky Seal record,
    optional; when given, the birth moment is taken from it and every lunation
    is marked with the Seal parts its constellation holds."""
    if rec is not None:
        birth = _parse_utc(rec["birth"]["utc"])
    birth, now = as_utc(birth), as_utc(now)
    lived = lunations(birth, now)
    ahead = lunations(now, now + timedelta(days=SYNODIC * (upcoming / 2 + 1)))[:upcoming]
    if rec is not None:
        for x in lived + ahead:
            x["seal"] = seal_links(rec, x["moon"])
    counts = {kind: dict(Counter(x["moon"] for x in lived if x["kind"] == kind).most_common()) for kind in ("new", "full")}
    out = {
        "lunar_version": LUNAR_VERSION,
        "birth": civil_label(birth), "now": civil_label(now),
        "lived": {"new": sum(counts["new"].values()), "full": sum(counts["full"].values()), "by_constellation": counts},
        "birth_lunation": birth_lunation(birth),
        "moon_returns": moon_returns(birth, until=None, count=5),
        "wanderer_moons": wanderer_moons(lived),
        "upcoming": ahead,
    }
    for r in out["moon_returns"]:
        r["lived"] = bool(r["tt"] <= tt_from_civil(now))
    if rec is not None:
        out["seal_parts"] = seal_parts(rec)
    return out


# ------------------------------------------------------------------ tagged blocks
def _name(c):
    return CONSTELLATIONS[c][0]


def _image(c):
    return codex.CONSTELLATIONS[c][0]


def _theme(c):
    return codex.CONSTELLATIONS[c][2]


def _when(label):
    t = _parse_utc(label.replace(" UT", ""))
    return f"{t.day} {t.strftime('%B %Y, %H:%M')} {'UT' if label.endswith(' UT') else 'UTC'}"


def _seal_phrase(parts):
    names = {"Sun": "your birth Sun", "Moon": "your birth Moon"}
    words = [names.get(p, f"your {p}") for p in parts]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def blocks(ch):
    """The chronology as tagged blocks (layer: sky, codex or reflection), drawn
    only from the engine's facts and the Codex's existing constellation entries."""
    B = lambda layer, text: {"layer": layer, "text": text}            # noqa: E731
    out = []
    lv = ch["lived"]
    out.append(B("sky", f"Since your birth you have lived {lv['new']:,} new Moons and {lv['full']:,} full Moons."))
    bl = ch["birth_lunation"]
    ph, before = bl["phase"], bl["before"]
    out.append(B("sky", f"You were born under a {ph['phase']} Moon in {_name(ph['moon'])}, {round(ph['illuminated'] * 100)} percent lit. "
                        f"The {before['kind']} Moon before your birth stood in {_name(before['moon'])}, {_when(before['time'])}."))
    out.append(B("codex", f"The Moon carries {codex.BODIES['Moon']['theme']}. At your birth it wore {_image(ph['moon'])}: {_theme(ph['moon'])}"))
    for r in ch["moon_returns"]:
        tense = "came" if r["lived"] else "comes"
        out.append(B("sky", f"Moon Return {r['return']} {tense} at {r['years']:.0f} years, {_when(r['time'])}: the Moon at your birth phase "
                            f"in {_name(r['moon'])}, {abs(r['moon_shift_deg']):.1f} degrees from where it stood when you were born."))
    if ch["moon_returns"]:
        out.append(B("reflection", "Every nineteen years the Sun and Moon stand again as they did when you arrived. "
                                   "What were you beginning at your last Moon Return?"))
    wm = ch["wanderer_moons"]
    if wm:
        cons = Counter(x["moon"] for x in wm)
        listing = ", ".join(f"{n} in {_name(c)}" for c, n in cons.most_common())
        out.append(B("sky", f"{len(wm)} of your lunations stood off the road of the Gates: {listing}."))
        last = wm[-1]
        out.append(B("codex", f"A Wanderer Moon leaves the Gates for {_image(last['moon'])}. {_theme(last['moon'])}"))
    for x in ch["upcoming"]:
        line = f"Next {x['kind']} Moon: {_when(x['time'])}, in {_name(x['moon'])}"
        if x["wanderer"]:
            line += ", a Wanderer Moon"
        out.append(B("sky", line + "."))
        if x.get("seal"):
            out.append(B("codex", f"{_name(x['moon'])} holds {_seal_phrase(x['seal'])}. It wears {_image(x['moon'])}: {_theme(x['moon'])}"))
            out.append(B("reflection", f"When the {x['kind']} Moon returns to {_name(x['moon'])}, what in you answers it?"))
    return out
