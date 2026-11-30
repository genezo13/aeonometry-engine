"""Validation of the Aeonic Lattice v0.1 and the reference Sky Seal.

Writes results/lattice_validation.json and examples/sky_seal_j2000_greenwich.{json,txt}.
"""
import json
import sys
import warnings
from pathlib import Path

import erfa
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore", category=erfa.ErfaWarning)

from aeonheliacal.lattice import (ANGLES, AU_KM, J2000, Birth, Sky, _grid, angles,  # noqa: E402
                                  angles_closed_form, campanus_sector, sky_seal, stars_axis,
                                  summary, verify_seal)
from aeonheliacal.orders import ORDERS, order_of  # noqa: E402

out = {}

# 1. Angles: numerical horizon/meridian intersections vs textbook closed forms.
rng = np.random.default_rng(20260320)
worst = {k: 0.0 for k in ANGLES}
for _ in range(1000):
    b = Birth(int(rng.integers(1900, 2100)), int(rng.integers(1, 13)), int(rng.integers(1, 29)),
              int(rng.integers(0, 24)), int(rng.integers(0, 60)), 0.0,
              float(rng.uniform(-66, 66)), float(rng.uniform(-180, 180)))
    s = Sky(b)
    a, c = angles(s), angles_closed_form(s)
    for k in ANGLES:
        worst[k] = max(worst[k], abs((a[k] - c[k] + 180) % 360 - 180))
out["angles_max_abs_diff_deg"] = {k: float(v) for k, v in worst.items()}

# 2. Sidereal time: GAST at 2000-01-01 12:00 UT1, Greenwich = GMST 18.697374558 h + equation of the equinoxes (-0.85 s) = 18.697138 h.
s0 = Sky(Birth(2000, 1, 1, 12, 0, 0.0, 51.4779, 0.0))
out["lst_j2000_h"] = round(np.degrees(s0.lst) / 15, 7)

# 3. Geocentric Moon, 2000-01-01 12:00 TT: lambda 223.32, beta +5.17 (Meeus-class reference).
m = erfa.moon98(J2000, s0.tt - J2000)["p"]
a = s0.ep._apparent(m / np.linalg.norm(m))[0]
lam, bet = s0.ep.ecliptic(np.arctan2(a[1], a[0]), np.arcsin(a[2]))
out["moon_geocentric_j2000"] = {"lon": round(float(np.degrees(lam)), 3), "lat": round(float(np.degrees(bet)), 3),
                                "distance_km": round(float(np.linalg.norm(m) * AU_KM), 0)}

# 4. Campanus sectors of the cardinal points.
cards = {"east": [1, 0, -1e-9], "nadir": [0, 0, -1], "west": [-1, 0, 1e-9], "zenith": [0, 0, 1]}
out["campanus_cardinals"] = {k: int(campanus_sector(np.array(v, float) / np.linalg.norm(v))) for k, v in cards.items()}

# 5. Stars axis: area above the horizon must be half the sky; classes against analytic counts.
v_gcrs, con, names = _grid()
area = np.bincount(con, minlength=88) / len(con) * 41252.96
checks = []
for lat in (-60.0, -33.9, 0.0, 19.4, 51.4779, 70.0):
    s = Sky(Birth(2026, 3, 20, 14, 46, 0.0, lat, 0.0))
    st = stars_axis(s)
    up = sum(area[i] * st[n]["above_horizon"] for i, n in enumerate(names))
    cls = {c: sum(1 for v in st.values() if v["visibility"] == c) for c in ("Constant", "Cyclic", "Hidden")}
    ang = angles(s)
    checks.append({"lat": lat, "area_above_deg2": round(up, 1), "classes": cls,
                   "angles_found": all(v is not None for v in ang.values())})
out["stars_axis_checks"] = checks
out["order_counts"] = {o: sum(1 for n in names if order_of(n) == o) for o in ORDERS}

# 6. Birth-time uncertainty is deterministic for a fixed seed.
bu = Birth(1987, 7, 14, 3, 25, 0.0, 19.4326, -99.1332, 20.0)
r1, r2 = sky_seal(bu, samples=100), sky_seal(bu, samples=100)
out["seal_reproducible"] = r1["seal"] == r2["seal"] and verify_seal(r1)

# 7. Stellar Dial (Lattice 0.2).
from aeonheliacal.heliacal import heliacal_rising  # noqa: E402
from aeonheliacal.lattice import asterisms  # noqa: E402
from aeonheliacal.params import RunConfig  # noqa: E402
from aeonheliacal.stellar_dial import group_catalog, heliacal_return, sirius_zenith  # noqa: E402
cfg = RunConfig()
# Group search vs the single-star heliacal engine (validated on Sirius, Cairo, 6 August)
g = heliacal_return("Sirius", "Sirius", 2000, 30.04, 31.24)
r = heliacal_rising(group_catalog("Sirius"), 30.04, 31.24, 2000, 6, 1, cfg)
pl = group_catalog("Pleiades")
alc = pl.subset(np.arange(len(pl)) == int(np.argmin(pl.vmag)))
g2 = heliacal_return("Pleiades Rising", "Pleiades", 2026, 40.0, 0.0)
r2 = heliacal_rising(alc, 40.0, 0.0, 2026, 5, 1, cfg)
out["dial_consistency"] = {
    "sirius_cairo_2000": {"group_search": g.date, "single_star_engine": f"2000-06-01 + {r[0]} d"},
    "pleiades_40N_2026": {"group_search": g2.date, "single_star_engine_alcyone": f"2026-05-01 + {r2[0]} d"}}
out["dial_star_counts"] = {k: len(group_catalog(k)) for k in ("Orion", "Pleiades", "Sirius")}
rows = []
for lat in (-60, -33.9, 0, 30, 40, 51.48, 60, 70):
    o = heliacal_return("Orion Return", "Orion", 2026, lat, 0.0)
    p = heliacal_return("Pleiades Rising", "Pleiades", 2026, lat, 0.0)
    rows.append({"lat": lat, "orion_return": o.date or o.status, "orion_first_star": o.first_star,
                 "pleiades_rising": p.date or p.status})
out["dial_2026_lon0"] = rows
out["sirius_zenith_latitude"] = {str(y): round(sirius_zenith(float(sum(erfa.epj2jd(y)))), 3) for y in (2000, 2026, 2100, 2597)}
# Asterism flags: the Pleiades culminate in the zenith at latitude = their declination.
best = None
for m in range(0, 24 * 60, 2):
    s_ = Sky(Birth(2026, 11, 29, m // 60, m % 60, 0.0, 24.2, 0.0))
    a_ = asterisms(s_)["Pleiades"]
    if best is None or a_["alt"] > best[1]["alt"]:
        best = (m, a_)
out["pleiades_zenith_test"] = {"utc_minute": best[0], **best[1]}

# 8. Interpretation layer: every reading verifies its seal, is deterministic,
#    covers the 88, and keeps the voice rule of no prediction.
from aeonheliacal import codex  # noqa: E402
from aeonheliacal.reading import BANNED, reading, sky_facts, to_markdown  # noqa: E402
rng2 = np.random.default_rng(7)
words, bad = [], []
for _ in range(10):
    bb = Birth(int(rng2.integers(1930, 2026)), int(rng2.integers(1, 13)), int(rng2.integers(1, 29)),
               int(rng2.integers(0, 24)), int(rng2.integers(0, 60)), 0.0,
               float(rng2.uniform(-60, 65)), float(rng2.uniform(-180, 180)))
    rec_ = sky_seal(bb, samples=20)
    m1, m2 = to_markdown(reading(rec_)), to_markdown(reading(rec_))
    assert m1 == m2
    words.append(len(m1.split()))
    bad += [w for w in BANNED if w in m1.lower()]
out["reading_checks"] = {"births": 10, "deterministic": True, "words_min_max": [min(words), max(words)],
                         "banned_phrases_found": bad, "codex_entries": len(codex.CONSTELLATIONS),
                         "sky_facts_entries": len(sky_facts())}

# 9. Sectors: the sky passes through them in falling order, rising at 1->12,
#    culminating at 10->9 (hour angle 0), setting at 7->6, lowest at 4->3.
from aeonheliacal.lattice import campanus_sector as _cs  # noqa: E402
sir = group_catalog("Sirius")
crossings = {}
for lat in (40.0, -33.9):
    prev, seq = None, []
    for m in range(0, 24 * 60, 2):
        s_ = Sky(Birth(2026, 1, 15, m // 60, m % 60, 0.0, lat, 0.0))
        ra_, de_ = s_.ep.stars(sir)
        h_ = s_.to_horizon(np.array([np.cos(de_[0]) * np.cos(ra_[0]), np.cos(de_[0]) * np.sin(ra_[0]), np.sin(de_[0])]))[0]
        sec = int(_cs(h_))
        if prev is not None and sec != prev:
            ha = float(np.degrees((s_.lst - ra_[0] + np.pi) % (2 * np.pi) - np.pi))
            seq.append({"from": prev, "to": sec, "alt": round(float(np.degrees(np.arcsin(h_[2]))), 1), "hour_angle": round(ha, 1)})
        prev = sec
    crossings[str(lat)] = seq
out["sirius_sector_crossings_2026_01_15"] = crossings

# 10. Personal readings: the checker passes the template readings and the demo,
#     and catches tampered numbers, placements, bound values and predictions.
from aeonheliacal.brief import build_brief  # noqa: E402
from aeonheliacal.checker import check  # noqa: E402
from aeonheliacal.profile import Profile  # noqa: E402
ex = ROOT / "examples"
prof = Profile(**json.load(open(ex / "personal_profile_demo.json")))
seal_m = json.load(open(ex / "sky_seal_1987_mexico_city.json"))
br = build_brief(seal_m, prof)
demo = (ex / "personal_reading_demo.md").read_text()
tampered = (demo.replace("8.52° of ecliptic", "8.62° of ecliptic").replace("Saturn 48.1° up", "Saturn 58.1° up")
            .replace("Mars was in Cancer", "Mars was in Leo").replace("86 percent lit", "88 percent lit")
            + "\n\n**Reflection.** You will find the answer in spring.")
t_res = check(tampered, br)
out["personal_reading_checks"] = {
    "demo": check(demo, br)["ok"], "demo_words": check(demo, br)["words"],
    "template_mexico": check((ex / "reading_1987_mexico_city.md").read_text(), br)["ok"],
    "tampered_errors_found": len(t_res["errors"]), "tampered_ok": t_res["ok"]}

# Reference Sky Seal: J2000.0 at Greenwich, birth time known to +/- 30 min.
ref = sky_seal(Birth(2000, 1, 1, 12, 0, 0.0, 51.4779, 0.0, 30.0))
ex = ROOT / "examples"
ex.mkdir(exist_ok=True)
(ex / "sky_seal_j2000_greenwich.json").write_text(json.dumps(ref, indent=1, sort_keys=False))
(ex / "sky_seal_j2000_greenwich.txt").write_text(summary(ref) + "\n")
out["reference_seal"] = ref["seal"]

(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "lattice_validation.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
