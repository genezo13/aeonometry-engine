"""Zenith Cartography: the birth sky laid on the Earth.

At one instant every place on Earth has one direction of the sky straight
overhead. The place under a sky direction is its zenith point: latitude =
declination of date, longitude = right ascension of date minus Greenwich
apparent sidereal time. Zenith Cartography maps the sky of a Sky Seal onto the
globe this way: the 88 IAU regions, the stars, the ecliptic, and the zenith
points of the Sun, Moon and planets. The constellation overhead at the
birthplace is the Seal's Crown; at the antipode, its Root.

Zenith only, by design: no rising, setting or culmination lines.

Frames and time are the Lattice's own (Sky): true equator and equinox of date,
apparent sidereal time with UT1 taken as UTC (before 1960, UT). Directions are
geocentric and apparent; the Moon here is geocentric, where the Seal records it
topocentric (they differ by up to about 1 degree on the sky, so by up to about
110 km in where the Moon stood overhead). Polar motion is ignored (under 0.0003
degrees).
"""
from __future__ import annotations

import json
import math
from functools import lru_cache

import erfa
import numpy as np

from .boundaries import R_GCRS_TO_B1875, constellation_gcrs
from .catalog import DATA_DIR
from .lattice import J2000, Birth, Sky, _body_vectors, verify_seal
from .orders import CONSTELLATIONS

ZENITH_VERSION = "0.1.0"
BODIES = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")


def sky_of(rec) -> Sky:
    """The Lattice's Sky for a Seal record's birth instant and place."""
    b = rec["birth"]
    t = b["utc"]
    return Sky(Birth(int(t[:4]), int(t[5:7]), int(t[8:10]), int(t[11:13]), int(t[14:16]), float(t[17:]),
                     b["lat"], b["lon"]), precession=rec.get("precession", "iau2006"))


def gast(sky: Sky) -> float:
    """Greenwich apparent sidereal time, radians."""
    return (sky.lst - math.radians(sky.b.lon)) % (2 * math.pi)


def zenith_point(v_date, sky: Sky):
    """(lat, lon) in degrees of the place that has the true-of-date direction v_date overhead."""
    v = np.asarray(v_date, float)
    ra = np.arctan2(v[..., 1], v[..., 0])
    dec = np.arcsin(np.clip(v[..., 2], -1, 1))
    lon = (np.degrees(ra - gast(sky)) + 180.0) % 360.0 - 180.0
    return np.degrees(dec), lon


def overhead_vector(lat, lon, sky: Sky):
    """True-of-date direction straight overhead at (lat, lon), degrees."""
    ra = gast(sky) + math.radians(lon)
    de = math.radians(lat)
    return np.array([math.cos(de) * math.cos(ra), math.cos(de) * math.sin(ra), math.sin(de)])


def overhead(rec, lat, lon, sky: Sky | None = None):
    """The IAU constellation straight overhead at (lat, lon) at the Seal's birth instant."""
    sky = sky or sky_of(rec)
    con = sky.con_of_date(overhead_vector(lat, lon, sky))
    return {"constellation": con, "name": CONSTELLATIONS[con][0], "order": CONSTELLATIONS[con][1]}


def body_points(sky: Sky):
    """Zenith points of the Sun, Moon (geocentric) and planets, apparent."""
    vec = _body_vectors(sky)
    moon = erfa.moon98(J2000, sky.tt - J2000)["p"]
    vec["Moon"] = (moon / np.linalg.norm(moon), float(np.linalg.norm(moon)))
    out = {}
    for name in BODIES:
        app = sky.ep._apparent(vec[name][0])[0]
        lat, lon = zenith_point(app, sky)
        con = sky.con_of_date(app)
        out[name] = {"lat": round(float(lat), 3), "lon": round(float(lon), 3), "constellation": con}
    return out


def zenith_map(rec):
    """The Zenith Cartography record for a verified Sky Seal: positions, no drawing."""
    if not verify_seal(rec):
        raise ValueError("the Sky Seal does not verify")
    sky = sky_of(rec)
    b = rec["birth"]
    anti = (-b["lat"], (b["lon"] + 360.0) % 360.0 - 180.0)
    sun = body_points(sky)
    return {
        "zenith_version": ZENITH_VERSION,
        "seal": rec["seal"],
        "gast_h": round(math.degrees(gast(sky)) / 15.0, 6),
        "birthplace": {"lat": b["lat"], "lon": b["lon"], **overhead(rec, b["lat"], b["lon"], sky)},
        "antipode": {"lat": anti[0], "lon": round(anti[1], 6), **overhead(rec, anti[0], anti[1], sky)},
        "bodies": sun,
        "sirius_zenith_lat": rec["stellar_dial"]["sirius_zenith"]["latitude"],
    }


# --------------------------------------------------------------------------
# Data for drawing
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def land():
    d = json.load(open(DATA_DIR / "land_ne50m.json"))
    return [np.array(r, float).reshape(-1, 2) / 100.0 for r in d["rings"]]   # (lon, lat)


@lru_cache(maxsize=1)
def region_centres():
    """Mean direction of each IAU region's grid points (B1875 unit vectors) and its point count."""
    g = np.load(DATA_DIR / "sky_grid_b1875.npz")
    out = {}
    for i, n in enumerate(g["names"]):
        pts = g["xyz"][g["con"] == i]
        c = pts.mean(0)
        out[str(n)] = (c / np.linalg.norm(c), len(pts))
    return out


def b1875_to_date(v_b1875, sky: Sky):
    """B1875 unit vectors (rows) to true equator and equinox of date."""
    return sky.gcrs_to_date(np.atleast_2d(v_b1875) @ R_GCRS_TO_B1875)


def check_overhead(rec, n=12, seed=1):
    """Self-check: the zenith map's constellation at the birthplace and antipode equals the Seal's Crown and Root."""
    sky = sky_of(rec)
    b = rec["birth"]
    crown = overhead(rec, b["lat"], b["lon"], sky)["constellation"]
    root = overhead(rec, -b["lat"], (b["lon"] + 360.0) % 360.0 - 180.0, sky)["constellation"]
    return crown == rec["horizon"]["Crown"]["constellation"] and root == rec["horizon"]["Root"]["constellation"]


__all__ = ["ZENITH_VERSION", "zenith_map", "overhead", "zenith_point", "body_points", "check_overhead",
           "constellation_gcrs"]
