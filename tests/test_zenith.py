"""Zenith Cartography: the map agrees with the Lattice it is drawn from."""
import json
import random
from pathlib import Path


from aeonheliacal.lattice import Birth, Sky, alt_az, horizon_axis
from aeonheliacal.zenith import ZENITH_VERSION, body_points, check_overhead, overhead, overhead_vector, zenith_map, zenith_point
from aeonheliacal.zenithpicture import zenith_picture

EX = Path(__file__).resolve().parents[1] / "examples"


def _seal(name):
    return json.loads((EX / name).read_text())


def test_reference_seals_crown_and_root():
    for name in ("sky_seal_j2000_greenwich.json", "sky_seal_1987_mexico_city.json"):
        assert check_overhead(_seal(name))


def test_crown_and_root_match_the_lattice_for_random_births():
    rng = random.Random(7)
    for _ in range(25):
        b = Birth(rng.randint(1900, 2100), rng.randint(1, 12), rng.randint(1, 28), rng.randint(0, 23), rng.randint(0, 59), 0.0,
                  round(rng.uniform(-66, 66), 4), round(rng.uniform(-180, 180), 4))
        sky = Sky(b)
        hz = horizon_axis(sky)
        rec = {"birth": {"utc": f"{b.year:04d}-{b.month:02d}-{b.day:02d}T{b.hour:02d}:{b.minute:02d}:00.000", "lat": b.lat, "lon": b.lon}}
        assert overhead(rec, b.lat, b.lon, sky)["constellation"] == hz["Crown"]["constellation"]
        alon = (b.lon + 360.0) % 360.0 - 180.0
        assert overhead(rec, -b.lat, alon, sky)["constellation"] == hz["Root"]["constellation"]


def test_overhead_vector_is_the_zenith():
    sky = Sky(Birth(2000, 1, 1, 12, 0, 0.0, 51.4779, 0.0))
    v = overhead_vector(51.4779, 0.0, sky)
    alt, _ = alt_az(sky.to_horizon(v)[0])
    assert alt > 89.9999
    lat, lon = zenith_point(v, sky)
    assert abs(lat - 51.4779) < 1e-9 and abs(lon) < 1e-9


def test_bodies_stand_at_the_zenith_of_their_points():
    b = Birth(1987, 7, 14, 3, 25, 0.0, 19.4326, -99.1332)
    sky = Sky(b)
    for name, p in body_points(sky).items():
        if name == "Moon":
            continue          # geocentric on the map, topocentric at any one place
        there = Sky(Birth(1987, 7, 14, 3, 25, 0.0, p["lat"], p["lon"]))
        lat, lon = zenith_point(overhead_vector(p["lat"], p["lon"], there), there)
        assert abs(lat - p["lat"]) < 1e-6 and abs(((lon - p["lon"] + 180) % 360) - 180) < 1e-6


def test_record_and_pictures():
    rec = _seal("sky_seal_1987_mexico_city.json")
    m = zenith_map(rec)
    assert m["zenith_version"] == ZENITH_VERSION and m["birthplace"]["constellation"] == "Her" and m["antipode"]["constellation"] == "Eri"
    assert abs(m["bodies"]["Sun"]["lat"] - 21.77) < 0.02
    full, share = zenith_picture(rec), zenith_picture(rec, share=True)
    same = full == zenith_picture(rec)                                       # deterministic
    assert same
    marked = all(t in full for t in ("Born here", "19.43° N", "ROOT · ERIDANUS", "JULY 1987"))
    assert marked
    leaks = [t for t in ("Born here", "19.43", "ROOT", "JULY 1987", rec["seal"][:8].upper()) if t in share]
    assert not leaks
    tampered = dict(rec, seal="0" * 64)
    try:
        zenith_picture(tampered)
    except ValueError:
        pass
    else:
        raise AssertionError("an unverified Seal must not be drawn")
