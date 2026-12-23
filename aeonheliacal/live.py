"""The live sky: the sky at any moment and place, drawn and listed.

Light records for Sky now. They carry the horizon, the Sun, Moon and planets,
and every constellation's centroid, but no Stellar Dial, no time-uncertainty
sampling and no seal: a moment is not sealed. One moment costs a few hundredths
of a second natively, so a whole night of frames is cheap enough for a browser.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from . import __version__
from .lattice import Birth, Sky, _grid_horizon, _moon_gcrs, bodies, great_year_axis, horizon_axis, stars_axis
from .reading import moon_phase
from .skypicture import PICTURE_VERSION, live_picture
from .zenith import ZENITH_VERSION

LIVE_VERSION = "0.3.0"


def _birth(lat, lon, t: datetime):
    return Birth(t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6, lat, lon, 0.0)


def moment(lat, lon, utc: str, great_year=False):
    """The sky over (lat, lon) at an ISO UTC time, as a light record."""
    t = datetime.fromisoformat(utc)
    sky = Sky(_birth(lat, lon, t))
    grid = _grid_horizon(sky)
    rec = {"birth": {"utc": f"{t:%Y-%m-%dT%H:%M}:{t.second:06.3f}", "lat": lat, "lon": lon, "uncertainty_min": 0.0},
           "precession": "iau2006", "horizon": horizon_axis(sky, grid), "bodies": bodies(sky),
           "stars": stars_axis(sky, grid)}
    if great_year:
        rec["great_year"] = great_year_axis(sky)
    return rec


def through(lat, lon, start: str, end: str, step_min=10):
    """The constellations the Sun and the Moon stand in, in order, from start up to end (ISO UTC), as a Seal places them.

    A stay shorter than step_min inside a boundary corner can be missed.
    """
    t0, t1 = datetime.fromisoformat(start), datetime.fromisoformat(end)
    out = {"Sun": [], "Moon": []}
    n = int((t1 - t0).total_seconds() // (60 * step_min))
    for t in [t0 + timedelta(minutes=step_min * i) for i in range(n + 1)] + [t1 - timedelta(seconds=1)]:
        if t >= t1:
            continue
        sky = Sky(_birth(lat, lon, t))
        for name, u in (("Sun", -sky.ep.earth_p / sky.ep.sun_dist), ("Moon", _moon_gcrs(sky)[0])):
            con = sky.con_of_date(sky.ep._apparent(u)[0])
            if not out[name] or out[name][-1] != con:
                out[name].append(con)
    return out


def frame(rec):
    """The compact numbers Sky now needs from one moment."""
    return {"utc": rec["birth"]["utc"][:16],
            "bodies": {n: [round(v["alt"], 1), round(v["az"], 1), v["constellation"]] for n, v in rec["bodies"].items()},
            "stars": {ab: [v["centroid_alt"], v["centroid_az"], v["above_horizon"]] for ab, v in rec["stars"].items()}}


def now(lat, lon, utc: str, compact=False):
    """Everything Sky now shows for the present moment, with the drawing."""
    rec = moment(lat, lon, utc, great_year=True)
    sun, moon = rec["bodies"]["Sun"], rec["bodies"]["Moon"]
    phase, lit, _ = moon_phase(sun, moon)
    vis = {ab: v["visibility"] for ab, v in rec["stars"].items()}
    gy = rec.pop("great_year")
    rec["great_year"] = {"aeon_degree": gy["aeon_degree"]}       # the drawing's footer needs only this
    return {"frame": frame(rec), "svg": live_picture(rec, compact), "overhead": rec["horizon"]["Crown"]["constellation"],
            "below": rec["horizon"]["Root"]["constellation"], "moon": [phase, round(lit * 100)],
            "visibility": vis, "aeon_degree": gy["aeon_degree"], "dawn": gy["dawn"],
            "versions": {"engine": __version__, "picture": PICTURE_VERSION, "live": LIVE_VERSION, "zenith": ZENITH_VERSION}}


def night(lat, lon, start_utc: str, hours=16, step_min=30):
    """Frames from start_utc forward, every step_min minutes."""
    t0 = datetime.fromisoformat(start_utc)
    n = int(hours * 60 / step_min) + 1
    return [frame(moment(lat, lon, (t0 + timedelta(minutes=step_min * k)).isoformat())) for k in range(n)]


def picture_at(lat, lon, utc: str, compact=False):
    """The drawing alone, for a moment on the timeline."""
    rec = moment(lat, lon, utc)
    rec["great_year"] = {"aeon_degree": 0.0}
    return live_picture(rec, compact)
