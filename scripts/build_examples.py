"""Rebuild every example from the engine: Seals, readings, pictures and the lunar sample.

Usage: python scripts/build_examples.py

Run after any change to the engine's figures. The Greenwich reference itself is
written by scripts/validate_lattice.py; this script checks that it is current.
"""
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

from aeonheliacal import lunar  # noqa: E402
from aeonheliacal.brief import build_brief, writer_prompt  # noqa: E402
from aeonheliacal.lattice import Birth, sky_seal  # noqa: E402
from aeonheliacal.profile import Profile  # noqa: E402
from aeonheliacal.reading import reading, to_markdown  # noqa: E402
from aeonheliacal.skypicture import sky_picture  # noqa: E402

EX = ROOT / "examples"
LUNAR_NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)


def write(name, value):
    (EX / name).write_text(value if isinstance(value, str) else json.dumps(value, indent=1, ensure_ascii=False))


def main():
    seals = {
        "j2000_greenwich": Birth(2000, 1, 1, 12, 0, 0.0, 51.4779, 0.0, 30.0),
        "1987_mexico_city": Birth(1987, 7, 14, 3, 25, 0.0, 19.4326, -99.1332, 20.0),
        "2001_buenos_aires": Birth(2001, 8, 15, 2, 10, 0.0, -34.6037, -58.3816, 15.0),
    }
    records = {name: sky_seal(birth) for name, birth in seals.items()}
    stored = json.loads((EX / "sky_seal_j2000_greenwich.json").read_text())
    if stored["seal"] != records["j2000_greenwich"]["seal"]:
        raise SystemExit("The Greenwich reference is out of date: run scripts/validate_lattice.py first.")
    for name, record in records.items():
        if name != "j2000_greenwich":
            (EX / f"sky_seal_{name}.json").write_text(json.dumps(record, indent=1))
        write(f"sky_picture_{name}.svg", sky_picture(record))
    for name in ("j2000_greenwich", "1987_mexico_city"):
        r = reading(records[name])
        write(f"reading_{name}.json", r)
        write(f"reading_{name}.md", to_markdown(r, f"sky_picture_{name}.svg"))
    mexico = records["1987_mexico_city"]
    chronology = lunar.chronology(None, LUNAR_NOW, mexico)
    write("lunar_1987_mexico_city.json", json.dumps(chronology, indent=1, ensure_ascii=False) + "\n")
    write("lunar_1987_mexico_city.md", "# Lunar Chronology: Mexico City, 14 July 1987 (as of 5 December 2026)\n\n"
          + "\n\n".join(f"[{b['layer']}] {b['text']}" for b in lunar.blocks(chronology)) + "\n")
    brief = build_brief(mexico, Profile(**json.loads((EX / "personal_profile_demo.json").read_text())))
    write("personal_reading_demo_brief.json", brief)
    write("personal_reading_demo_prompt.txt", writer_prompt(brief))
    for name, record in records.items():
        print(name, record["seal"])


if __name__ == "__main__":
    main()
