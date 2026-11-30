"""The Aeonic Lattice v0.1: a birth sky on three axes.

Stars axis      all 88 IAU constellation regions, each placed on the birth
                horizon (centroid altitude and azimuth, Campanus sector, share
                above the horizon) and classed Constant, Cyclic or Hidden for
                the birth latitude.
Horizon axis    the triad Root (nadir), Heart (the horizon ring) and Crown
                (zenith), and the four angles where the ecliptic meets the
                horizon and the meridian:
                    Field      eastern horizon (ascendant)
                    Frequency  upper meridian, hour angle 0 (midheaven)
                    Flame      western horizon (descendant)
                    Form       lower meridian, hour angle 12h (imum coeli)
Great Year axis the Aeon Degree: the arc of mean ecliptic still lying between
                the mean equinox of the birth date and the IAU Psc/Aqr
                boundary; one Aeon Degree is one Harmonic Shift (about 71.6
                years). Also the birth's place between Dawn (at the birth
                latitude) and Arrival (2597.38).

Bodies (Sun, Moon, Mercury to Neptune) are placed on all three axes. A body
outside the 13 Gates is a Wanderer. Pluto is not placed (IAU 2006 dwarf planet).

Lattice 0.2 adds the Stellar Dial (Orion Return, Pleiades Rising, Sirius
Zenith) and the asterism layer (display only; see stellar_dial.py).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache

import erfa
import numpy as np

from .boundaries import R_GCRS_TO_B1875, boundary_crossing, constellation_gcrs
from .catalog import DATA_DIR
from .ephem import C_AU_PER_DAY, J2000, EpochState
from .orders import CONSTELLATIONS, order_of
from .params import ENGINE_VERSION, RunConfig
from .timescales import deltat_seconds

LATTICE_VERSION = "0.2.1"
ARRIVAL_YEAR = 2597.38            # Great Year Standard v0.1, both precession models
AU_KM = 149597870.7
R_EARTH_KM = 6378.137
ANGLES = ("Field", "Frequency", "Flame", "Form")
PLANETS = {"Mercury": 1, "Venus": 2, "Mars": 4, "Jupiter": 5, "Saturn": 6, "Uranus": 7, "Neptune": 8}
HEART_BAND_DEG = 1.5
DAWN_STATUS = {
    "pisces_not_visible_at_window_start": "undefined: already no Pisces star visible on the March-equinox morning at 500 BCE, the start of the computed window",
    "pisces_still_visible_at_window_end": "after 2600 CE",
}


@dataclass(frozen=True)
class Birth:
    year: int
    month: int
    day: int
    hour: int
    minute: int
    second: float
    lat: float                 # degrees, north positive
    lon: float                 # degrees, east positive
    uncertainty_min: float = 0.0


# --------------------------------------------------------------------------
# Time
# --------------------------------------------------------------------------
def birth_times(b: Birth, offset_min=0.0):
    """(tt, ut1) Julian Dates. From 1960 the input is UTC (leap seconds
    applied, UT1 taken as UTC, |UT1-UTC| < 0.9 s). Before 1960 the input is
    taken as UT and TT = UT + Delta T (Morrison & Stephenson parabola)."""
    sec = b.second + offset_min * 60.0
    d1, d2 = erfa.cal2jd(b.year, b.month, b.day)
    ut = float(d1 + d2) + (b.hour * 3600 + b.minute * 60 + sec) / 86400.0
    if b.year >= 1960:
        dat = float(erfa.dat(b.year, b.month, b.day, 0.5))
        return ut + (dat + 32.184) / 86400.0, ut
    return ut + deltat_seconds(b.year + (b.month - 0.5) / 12) / 86400.0, ut


# --------------------------------------------------------------------------
# Frames
# --------------------------------------------------------------------------
class Sky:
    """Everything fixed for one instant and place. Directions are unit
    vectors; 'date' is the true equator and equinox of date; the horizon
    frame is (east, north, up)."""

    def __init__(self, b: Birth, offset_min=0.0, precession="iau2006"):
        self.b = b
        self.tt, self.ut1 = birth_times(b, offset_min)
        self.ep = EpochState(self.tt, precession)
        self.lst = float((erfa.gst06a(self.ut1, 0.0, self.tt, 0.0) + np.radians(b.lon)) % (2 * np.pi))
        sl, cl = np.sin(self.lst), np.cos(self.lst)
        p = np.radians(b.lat)
        sp, cp = np.sin(p), np.cos(p)
        self.enz = np.array([[-sl, cl, 0.0],
                             [-sp * cl, -sp * sl, cp],
                             [cp * cl, cp * sl, sp]])
        self.meridian = np.array([cl, sl, 0.0])       # hour angle 0 direction on the equator

    def to_horizon(self, v_date):
        return np.atleast_2d(v_date) @ self.enz.T

    def gcrs_to_date(self, v):
        return np.atleast_2d(v) @ self.ep.npb.T

    def date_to_gcrs(self, v):
        return np.atleast_2d(v) @ self.ep.npb

    def ecliptic_date(self, lam_deg):
        lam = np.radians(np.atleast_1d(lam_deg))
        e = self.ep.eps
        return np.stack([np.cos(lam), np.sin(lam) * np.cos(e), np.sin(lam) * np.sin(e)], axis=1)

    def con_of_date(self, v_date):
        return constellation_gcrs(self.date_to_gcrs(v_date)[0])


def alt_az(h):
    alt = np.degrees(np.arcsin(np.clip(h[..., 2], -1, 1)))
    az = np.degrees(np.arctan2(h[..., 0], h[..., 1])) % 360.0
    return alt, az


def campanus_sector(h):
    """Campanus sector 1-12: the prime vertical cut into 30-degree lunes by
    great circles through the north and south points. Sector 1 begins at the
    east point and runs below the horizon; 4 begins at the nadir, 7 at the
    west point, 10 at the zenith."""
    psi = np.degrees(np.arctan2(-h[..., 2], h[..., 0])) % 360.0
    return (psi // 30).astype(int) + 1


def _arc(az):
    """Smallest azimuth arc covering a set of azimuths: (from, to, length)."""
    a = np.sort(np.asarray(az) % 360.0)
    gaps = np.diff(np.concatenate([a, [a[0] + 360.0]]))
    i = int(np.argmax(gaps))
    start, end = a[(i + 1) % len(a)], a[i]
    return float(start), float(end), float((end - start) % 360.0)


# --------------------------------------------------------------------------
# Stars axis
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _grid():
    d = np.load(DATA_DIR / "sky_grid_b1875.npz")
    v_gcrs = d["xyz"].astype(float) @ R_GCRS_TO_B1875      # row-vector form of R.T @ v
    return v_gcrs, d["con"].astype(int), [str(n) for n in d["names"]]


def _grid_horizon(sky: Sky):
    v_gcrs, con, names = _grid()
    v_date = sky.gcrs_to_date(v_gcrs)
    return v_date, sky.to_horizon(v_date), con, names


def stars_axis(sky: Sky, grid=None):
    v_date, h, con, names = grid or _grid_horizon(sky)
    dec = np.degrees(np.arcsin(np.clip(v_date[:, 2], -1, 1)))
    lat = sky.b.lat
    never_sets = dec > 90 - lat if lat >= 0 else dec < -90 - lat
    never_rises = dec < lat - 90 if lat >= 0 else dec > 90 + lat
    sector = campanus_sector(h)
    out = {}
    for k, ab in enumerate(names):
        m = con == k
        c = h[m].mean(axis=0)
        c /= np.linalg.norm(c)
        alt, az = alt_az(c)
        shares = {"Constant": float(never_sets[m].mean()),
                  "Cyclic": float((~never_sets[m] & ~never_rises[m]).mean()),
                  "Hidden": float(never_rises[m].mean())}
        if shares["Constant"] == 1.0:
            cls = "Constant"
        elif shares["Hidden"] == 1.0:
            cls = "Hidden"
        else:
            cls = "Cyclic"
        out[ab] = {"name": CONSTELLATIONS[ab][0], "order": order_of(ab),
                   "above_horizon": round(float((h[m, 2] > 0).mean()), 3),
                   "centroid_alt": round(float(alt), 2), "centroid_az": round(float(az), 2),
                   "sector": int(campanus_sector(c)),
                   "sectors": sorted({int(s) for s in sector[m]}),
                   "visibility": cls,
                   "visibility_shares": {s: round(v, 3) for s, v in shares.items()}}
    return out


# --------------------------------------------------------------------------
# Horizon axis
# --------------------------------------------------------------------------
_LAM = np.arange(0.0, 360.0, 0.5)


def _ecliptic_root(sky: Sky, f, keep):
    """Ecliptic longitude (deg) where f(v_date) changes sign and keep(v_date)."""
    vals = f(sky.ecliptic_date(_LAM))
    for i in range(len(_LAM)):
        j = (i + 1) % len(_LAM)
        if np.sign(vals[i]) != np.sign(vals[j]):
            lo, hi = _LAM[i], _LAM[i] + 0.5
            flo = vals[i]
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                fm = f(sky.ecliptic_date(mid))[0]
                if np.sign(fm) == np.sign(flo):
                    lo, flo = mid, fm
                else:
                    hi = mid
            x = 0.5 * (lo + hi)
            if keep(sky.ecliptic_date(x)[0]):
                return x % 360.0
    raise RuntimeError("angle not found")


def angles(sky: Sky):
    """Ecliptic longitudes (true of date, deg) of the four angles."""
    up = lambda v: sky.to_horizon(v)[:, 2]
    east = lambda v: sky.to_horizon(v)[:, 0]
    return {
        "Field": _ecliptic_root(sky, up, lambda v: sky.to_horizon(v)[0, 0] > 0),
        "Flame": _ecliptic_root(sky, up, lambda v: sky.to_horizon(v)[0, 0] < 0),
        "Frequency": _ecliptic_root(sky, east, lambda v: v @ sky.meridian > 0),
        "Form": _ecliptic_root(sky, east, lambda v: v @ sky.meridian < 0),
    }


def angles_closed_form(sky: Sky):
    """Textbook formulas (Meeus, Astronomical Algorithms, ch. 13-14), for validation."""
    t, e, p = sky.lst, sky.ep.eps, np.radians(sky.b.lat)
    mc = np.degrees(np.arctan2(np.sin(t), np.cos(t) * np.cos(e))) % 360
    asc = np.degrees(np.arctan2(np.cos(t), -(np.sin(t) * np.cos(e) + np.tan(p) * np.sin(e)))) % 360
    return {"Field": asc, "Frequency": mc, "Flame": (asc + 180) % 360, "Form": (mc + 180) % 360}


def horizon_axis(sky: Sky, grid=None):
    v_date, h, con, names = grid or _grid_horizon(sky)
    z = sky.enz[2]
    crown, root = sky.con_of_date(z), sky.con_of_date(-z)
    band = np.abs(h[:, 2]) < np.sin(np.radians(HEART_BAND_DEG))
    _, az = alt_az(h[band])
    heart = []
    for k in np.unique(con[band]):
        a0, a1, length = _arc(az[con[band] == k])
        heart.append({"constellation": names[k], "order": order_of(names[k]),
                      "az_from": round(a0, 1), "az_to": round(a1, 1), "arc_deg": round(length, 1)})
    heart.sort(key=lambda r: r["az_from"])
    ang = {}
    for k, lam in angles(sky).items():
        c = sky.con_of_date(sky.ecliptic_date(lam)[0])
        ang[k] = {"ecliptic_lon": round(lam, 4), "constellation": c, "order": order_of(c)}
    return {"Crown": {"constellation": crown, "order": order_of(crown)},
            "Root": {"constellation": root, "order": order_of(root)},
            "Heart": heart, "angles": ang}


# --------------------------------------------------------------------------
# Bodies
# --------------------------------------------------------------------------
def _moon_gcrs(sky: Sky):
    """Topocentric Moon direction (GCRS, before aberration) and distance (au).
    Observer offset uses a spherical Earth along the astronomical zenith."""
    moon = erfa.moon98(J2000, sky.tt - J2000)["p"]
    obs = sky.date_to_gcrs(sky.enz[2])[0] * R_EARTH_KM / AU_KM
    m = moon - obs
    return m / np.linalg.norm(m), float(np.linalg.norm(m))


def _body_vectors(sky: Sky):
    ep = sky.ep
    out = {"Sun": (-ep.earth_p / ep.sun_dist, ep.sun_dist), "Moon": _moon_gcrs(sky)}
    for name, n in PLANETS.items():
        tau = 0.0
        for _ in range(3):                                  # light time
            p = erfa.plan94(J2000, sky.tt - J2000 - tau, n)["p"]
            g = p - ep.earth_p
            tau = float(np.linalg.norm(g)) / C_AU_PER_DAY
        out[name] = (g / np.linalg.norm(g), float(np.linalg.norm(g)))
    return out


def bodies(sky: Sky):
    res = {}
    for name, (u, dist) in _body_vectors(sky).items():
        app = sky.ep._apparent(u)[0]                         # aberration, then NPB
        con = sky.con_of_date(app)
        h = sky.to_horizon(app)[0]
        alt, az = alt_az(h)
        lam, bet = sky.ep.ecliptic(np.arctan2(app[1], app[0]), np.arcsin(app[2]))
        res[name] = {"constellation": con, "order": order_of(con), "wanderer": order_of(con) != "Gates",
                     "ecliptic_lon": round(float(np.degrees(lam)), 4),
                     "ecliptic_lat": round(float(np.degrees(bet)), 4),
                     "alt": round(float(alt), 2), "az": round(float(az), 2),
                     "sector": int(campanus_sector(h)), "distance_au": round(dist, 6)}
    return res


# --------------------------------------------------------------------------
# Great Year axis
# --------------------------------------------------------------------------
def great_year_axis(sky: Sky, cfg: RunConfig | None = None):
    from .standard import dawn_year, pisces_cache
    prec = sky.ep.precession
    lb = boundary_crossing(sky.tt, precession=prec)
    lb10 = boundary_crossing(sky.tt + 3652.5, precession=prec)
    deg = (360.0 - lb) % 360.0
    rate = ((lb10 - lb + 180) % 360 - 180) / 10.0           # deg per year
    epj = float(erfa.epj(sky.tt, 0.0))
    out = {"boundary_lon": round(lb, 5), "aeon_degree": round(deg, 4),
           "harmonic_shifts_to_arrival": int(np.ceil(deg)),
           "years_per_aeon_degree": round(1.0 / rate, 2),
           "arrival_year": ARRIVAL_YEAR, "years_to_arrival": round(ARRIVAL_YEAR - epj, 1)}
    cfg = cfg or RunConfig()
    lat = int(round(sky.b.lat))
    d = dawn_year(lat, cfg, pisces_cache(cfg))
    out["dawn"] = {"latitude": lat, "year": d.year, "status": d.status, "last_pisces_star": d.last_star,
                   "years_since_dawn": None if d.year is None else round(epj - d.year, 1)}
    return out


# --------------------------------------------------------------------------
# Stellar Dial and asterisms (Lattice 0.2)
# --------------------------------------------------------------------------
def stellar_dial(sky: Sky, cfg: RunConfig | None = None):
    from .stellar_dial import heliacal_return, sirius_zenith
    b = sky.b
    out = {}
    for key, name, group in (("orion_return", "Orion Return", "Orion"),
                             ("pleiades_rising", "Pleiades Rising", "Pleiades")):
        ev = heliacal_return(name, group, b.year, b.lat, b.lon, cfg).asdict()
        ev["days_from_event_to_birth"] = None if ev["jd_ut"] is None else round(sky.ut1 - ev["jd_ut"], 2)
        out[key] = ev
    zl = sirius_zenith(sky.tt, sky.ep.precession)
    out["sirius_zenith"] = {"latitude": round(zl, 4), "birth_offset_deg": round(b.lat - zl, 4)}
    return out


def asterisms(sky: Sky):
    from .stellar_dial import ASTERISMS, group_catalog
    out = {}
    for name, (region, _, _, radius) in ASTERISMS.items():
        cat = group_catalog(name)
        ra, dec = sky.ep.stars(cat)
        v = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=1).mean(axis=0)
        v /= np.linalg.norm(v)
        h = sky.to_horizon(v)[0]
        alt, az = alt_az(h)
        out[name] = {"region": region, "alt": round(float(alt), 2), "az": round(float(az), 2),
                     "sector": int(campanus_sector(h)),
                     "on_heart": bool(abs(alt) < HEART_BAND_DEG),
                     "at_crown": bool(alt >= 90 - radius), "at_root": bool(alt <= -90 + radius)}
    return out


# --------------------------------------------------------------------------
# Birth-time uncertainty
# --------------------------------------------------------------------------
def _horizon_light(sky: Sky):
    z = sky.enz[2]
    out = {"Crown": sky.con_of_date(z), "Root": sky.con_of_date(-z)}
    for k, lam in angles(sky).items():
        out[k] = sky.con_of_date(sky.ecliptic_date(lam)[0])
    out["Moon"] = sky.con_of_date(sky.ep._apparent(_moon_gcrs(sky)[0])[0])
    return out


def time_uncertainty(b: Birth, samples=200, seed=20260320):
    """Share of birth times, uniform within +/- uncertainty, giving each
    constellation for the angles, Crown, Root and Moon."""
    if b.uncertainty_min <= 0:
        return None
    rng = np.random.default_rng(seed)
    tally = {}
    for off in rng.uniform(-b.uncertainty_min, b.uncertainty_min, samples):
        for k, v in _horizon_light(Sky(b, off)).items():
            tally.setdefault(k, {})
            tally[k][v] = tally[k].get(v, 0) + 1
    return {"samples": samples, "seed": seed,
            "shares": {k: {c: round(n / samples, 3) for c, n in sorted(v.items(), key=lambda x: -x[1])}
                       for k, v in tally.items()}}


# --------------------------------------------------------------------------
# The Sky Seal
# --------------------------------------------------------------------------
def seal_provenance():
    """Seal format 2: the data files and library versions behind every value."""
    from .provenance import SEAL_DATA, data_hashes, libraries
    return {"seal_format": 2, "data_sha256": data_hashes(SEAL_DATA), "libraries": libraries()}


def sky_seal(b: Birth, samples=200, precession="iau2006"):
    sky = Sky(b, precession=precession)
    grid = _grid_horizon(sky)
    record = {
        "lattice_version": LATTICE_VERSION, "engine_version": ENGINE_VERSION, "precession": precession,
        "birth": {"utc": f"{b.year:04d}-{b.month:02d}-{b.day:02d}T{b.hour:02d}:{b.minute:02d}:{b.second:06.3f}",
                  "lat": b.lat, "lon": b.lon, "uncertainty_min": b.uncertainty_min},
        "tt_jd": round(sky.tt, 8),
        "local_sidereal_time_h": round(np.degrees(sky.lst) / 15, 6),
        "obliquity_deg": round(float(np.degrees(sky.ep.eps)), 6),
        "horizon": horizon_axis(sky, grid),
        "bodies": bodies(sky),
        "great_year": great_year_axis(sky),
        "stars": stars_axis(sky, grid),
        "stellar_dial": stellar_dial(sky),
        "asterisms": asterisms(sky),
        "time_uncertainty": time_uncertainty(b, samples),
        "provenance": seal_provenance(),
    }
    canon = json.dumps(record, sort_keys=True, separators=(",", ":"))
    record["seal"] = hashlib.sha256(canon.encode()).hexdigest()
    return record


def verify_seal(record):
    r = {k: v for k, v in record.items() if k != "seal"}
    canon = json.dumps(r, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode()).hexdigest() == record.get("seal")


def summary(rec):
    """Plain-text outline of a Sky Seal (structure only, no interpretation)."""
    hz, gy, st = rec["horizon"], rec["great_year"], rec["stars"]
    b = rec["birth"]
    L = [f"Sky Seal {rec['seal'][:16]}",
         f"{b['utc']} UTC   lat {b['lat']}   lon {b['lon']}",
         "",
         f"Crown     {hz['Crown']['constellation']:<4} {hz['Crown']['order']}",
         f"Root      {hz['Root']['constellation']:<4} {hz['Root']['order']}",
         "Heart     " + "  ".join(r["constellation"] for r in hz["Heart"]),
         ""]
    for k in ANGLES:
        a = hz["angles"][k]
        L.append(f"{k:<9} {a['constellation']:<4} {a['order']:<11} ecliptic {a['ecliptic_lon']:8.3f}")
    L.append("")
    for n, v in rec["bodies"].items():
        L.append(f"{n:<9} {v['constellation']:<4} {v['order']:<11} sector {v['sector']:>2}"
                 + ("   Wanderer" if v["wanderer"] else ""))
    L.append("")
    L.append(f"Aeon Degree {gy['aeon_degree']:.4f}   {gy['harmonic_shifts_to_arrival']} Harmonic Shifts to Arrival"
             f"   ({gy['years_per_aeon_degree']} yr each, {gy['years_to_arrival']} yr to {gy['arrival_year']})")
    d = gy["dawn"]
    L.append(f"Dawn at {d['latitude']} deg: " + (f"{d['year']} ({d['years_since_dawn']} yr before birth)"
                                                 if d["year"] is not None else DAWN_STATUS.get(d["status"], d["status"])))
    sd = rec.get("stellar_dial")
    if sd:
        for k, label in (("orion_return", "Orion Return"), ("pleiades_rising", "Pleiades Rising")):
            e = sd[k]
            L.append(f"{label:<16} " + (f"{e['date']} (first star {e['first_star']}), birth {abs(e['days_from_event_to_birth']):.1f} d "
                                        + ("after" if e["days_from_event_to_birth"] >= 0 else "before")
                                       if e["status"] == "ok" else e["status"].replace("_", " ")))
        z = sd["sirius_zenith"]
        L.append(f"Sirius Zenith    latitude {z['latitude']:.3f}, birth {z['birth_offset_deg']:+.3f} deg from it")
    for n, a in rec.get("asterisms", {}).items():
        flags = [f for f, on in (("Heart", a["on_heart"]), ("Crown", a["at_crown"]), ("Root", a["at_root"])) if on]
        L.append(f"{n:<16} in {a['region']}, alt {a['alt']:.1f}, sector {a['sector']}" + (f", on {', '.join(flags)}" if flags else ""))
    L.append("")
    for cls in ("Constant", "Cyclic", "Hidden"):
        L.append(f"{cls:<9} {sum(1 for v in st.values() if v['visibility'] == cls):>2} constellations")
    above = sum(1 for v in st.values() if v["above_horizon"] > 0.5)
    L.append(f"Above     {above:>2} constellations more than half above the horizon")
    return "\n".join(L)
