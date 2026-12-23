"""Lunar Chronology: lunations agree with NASA, with the almanac and with themselves."""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from aeonheliacal import lunar
from aeonheliacal.almanac import _elongation, constellation, lunar_phases
from aeonheliacal.orders import order_of

ROOT = Path(__file__).resolve().parents[1]
UTC = timezone.utc


def _espenak():
    rows = []
    for line in (ROOT / "tests" / "data" / "espenak_phases.txt").read_text().splitlines():
        if line[:1].isdigit():
            y, m, d, hm, kind = line.split()
            rows.append((int(y), f"{y}-{m}-{d}", int(hm[:2]) * 60 + int(hm[3:]), kind))
    return rows


def test_lunations_agree_with_espenak():
    """1901, 1925 and 1955 (UT, Delta T) and 2025 (UTC) against NASA's catalogue."""
    rows = [r for r in _espenak() if r[0] >= lunar.FIRST_YEAR]
    assert len(rows) == 99
    exact = 0
    for year in sorted({r[0] for r in rows}):
        mine = {(x["kind"], x["time"][:10]): x for x in
                lunar.lunations(datetime(year, 1, 1, tzinfo=UTC), datetime(year + 1, 1, 1, tzinfo=UTC))}
        for y, day, minutes, kind in (r for r in rows if r[0] == year):
            x = mine[(kind, day)]
            off = int(x["time"][11:13]) * 60 + int(x["time"][14:16]) - minutes
            exact += off == 0
            assert abs(off) <= 1, (x, day, kind)
            assert x["time"].endswith(" UT") == (year < 1960)
    assert exact >= 85, exact          # 92; without light time the Moon gave 26


def test_moon_agrees_with_jpl():
    """Apparent place against JPL DE421, 1901 to 2049. Aberration without light time errs by up to 28 arcseconds."""
    rows = np.loadtxt(ROOT / "tests" / "data" / "jpl_moon_de421.txt")
    sep = [np.degrees(np.linalg.norm(lunar.apparent("Moon", tt)[0] - v)) * 3600 for tt, *v in rows]
    assert len(sep) == 60 and max(sep) < 10 and np.median(sep) < 4


def test_sun_agrees_with_jpl():
    """Apparent place against JPL DE421, 1901 to 2049. The long-range Earth series errs by up to 8 arcseconds."""
    rows = np.loadtxt(ROOT / "tests" / "data" / "jpl_sun_de421.txt")
    sep = [np.degrees(np.linalg.norm(lunar.apparent("Sun", tt)[0] - v)) * 3600 for tt, *v in rows]
    assert len(sep) == 60 and max(sep) < 0.2


def test_lunations_match_the_almanac():
    start, end = datetime(2026, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC)
    ours = [(x["kind"], x["time"]) for x in lunar.lunations(start, end)]
    theirs = [(p["event"].split()[0], p["utc"]) for p in lunar_phases(start, end) if p["event"] in ("new Moon", "full Moon")]
    assert ours == theirs


def test_each_lunation_is_named_by_the_moon():
    for x in lunar.lunations(datetime(2017, 1, 1, tzinfo=UTC), datetime(2019, 1, 1, tzinfo=UTC)):
        assert x["moon"] == constellation("Moon", x["tt"])
        assert x["sun"] == constellation("Sun", x["tt"])
        assert x["wanderer"] == (order_of(x["moon"]) != "Gates")
        target = 0.0 if x["kind"] == "new" else np.pi
        assert abs((_elongation(x["tt"]) - target + np.pi) % (2 * np.pi) - np.pi) < 1e-6


def test_wanderer_moons_of_one_metonic_cycle():
    """2006 to 2025: the Moon leaves the Gates only for Cetus, Orion, Sextans and Auriga."""
    lunes = lunar.lunations(datetime(2006, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC))
    hosts = {x["moon"] for x in lunar.wanderer_moons(lunes)}
    assert hosts == {"Cet", "Ori", "Sex", "Aur"}
    aur = [x["time"][:10] for x in lunes if x["moon"] == "Aur" and x["kind"] == "new"]
    assert aur == ["2006-06-25", "2025-06-25"]                 # one Metonic cycle apart


def test_civil_time_round_trips_on_both_sides_of_1960():
    for t in (datetime(1901, 5, 18, 5, 38, tzinfo=UTC), datetime(1959, 12, 31, 23, 0, tzinfo=UTC),
              datetime(1960, 1, 1, 1, 0, tzinfo=UTC), datetime(2026, 12, 9, 0, 53, tzinfo=UTC)):
        assert abs((lunar.civil_from_tt(lunar.tt_from_civil(t)) - t).total_seconds()) <= 1


def test_range_is_the_seals():
    with pytest.raises(ValueError):
        lunar.tt_from_civil(datetime(1899, 12, 31, tzinfo=UTC))
    with pytest.raises(ValueError):
        lunar.tt_from_civil(datetime(2101, 1, 1, tzinfo=UTC))


def test_birth_lunation_and_moon_returns():
    birth = datetime(1950, 3, 15, 8, 30, tzinfo=UTC)
    bl = lunar.birth_lunation(birth)
    assert 0 < bl["hours_before"] < 15 * 24
    assert bl["before"]["time"].endswith(" UT")
    target = _elongation(lunar.tt_from_civil(birth))
    rets = lunar.moon_returns(birth, count=4)
    assert [r["return"] for r in rets] == [1, 2, 3, 4]
    for r in rets:
        assert abs(r["years"] - 19 * r["return"]) < 0.1
        assert abs(_elongation(r["tt"]) - target) < 1e-6
        assert abs(r["moon_shift_deg"]) < 3 and r["moon"] == bl["phase"]["moon"]


def test_chronology_of_the_reference_seal():
    rec = json.loads((ROOT / "examples" / "sky_seal_1987_mexico_city.json").read_text())
    ch = lunar.chronology(None, datetime(2026, 12, 5, 12, tzinfo=UTC), rec)
    lv = ch["lived"]
    assert lv["new"] == sum(lv["by_constellation"]["new"].values()) == 487
    assert ch["seal_parts"]["Crown"] == "Her" and ch["seal_parts"]["Sun"] == "Gem"
    assert [r["lived"] for r in ch["moon_returns"]][:3] == [True, True, False]
    assert ch["upcoming"][0]["time"] == "2026-12-09T00:52Z" and ch["upcoming"][0]["moon"] == "Oph"
    for x in ch["upcoming"]:
        assert x["seal"] == lunar.seal_links(rec, x["moon"])
    json.dumps(ch)                                            # plain types only
    bl = lunar.blocks(ch)
    assert {b["layer"] for b in bl} == {"sky", "codex", "reflection"}
    assert bl[0]["layer"] == "sky"


def test_a_whole_day_lists_every_constellation():
    """On 2 January 2027 the Moon left Virgo early in the day: a birth date without a time must show both."""
    from aeonheliacal import live
    assert live.through(0, 0, "2027-01-02T00:00:00", "2027-01-03T00:00:00") == {"Sun": ["Sgr"], "Moon": ["Vir", "Lib"]}
