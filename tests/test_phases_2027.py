"""The phases of 2027, the calendar year, against the US Naval Observatory."""
from datetime import datetime, timezone
from pathlib import Path

from aeonheliacal.almanac import lunar_phases

DATA = Path(__file__).resolve().parent / "data" / "usno_phases_2027.txt"
NAMES = {"new": "new Moon", "first": "first quarter", "full": "full Moon", "last": "last quarter"}


def test_all_49_phases_agree_with_usno_to_one_minute():
    rows = [line.split() for line in DATA.read_text().splitlines() if not line.startswith("#")]
    mine = lunar_phases(datetime(2027, 1, 1, tzinfo=timezone.utc), datetime(2028, 1, 1, tzinfo=timezone.utc))
    assert len(mine) == len(rows) == 49
    for got, (day, clock, kind) in zip(mine, rows):
        assert got["event"].lower() == NAMES[kind].lower()
        delta = datetime.fromisoformat(got["utc"][:16]) - datetime.fromisoformat(f"{day}T{clock}")
        assert abs(delta.total_seconds()) <= 60, (got, day, clock)
