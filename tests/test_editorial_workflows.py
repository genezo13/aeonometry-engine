import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from aeonheliacal.almanac import almanac
from aeonheliacal.outlook import check_folder

ROOT = Path(__file__).resolve().parents[1]


def test_offset_across_new_year():
    start = datetime.fromisoformat("2027-01-01T00:00:00+05:00")
    end = datetime.fromisoformat("2027-01-01T01:00:00+05:00")
    output = almanac(start, end, bodies=[])
    assert output["start"] == "2026-12-31T19:00Z"
    assert output == almanac(start.astimezone(timezone.utc), end.astimezone(timezone.utc), bodies=[])


def test_invalid_ledger_archives_prior_output(tmp_path):
    (tmp_path / "outlook.md").write_text("prior approved text")
    (tmp_path / "ledger.json").write_text("{")
    with pytest.raises(ValueError):
        check_folder(tmp_path)
    assert not (tmp_path / "outlook.md").exists()
    assert next(tmp_path.glob("outlook.last-approved-*.md")).read_text() == "prior approved text"


def test_profile_retention(tmp_path):
    args = [sys.executable, str(ROOT / "scripts/personal_reading.py"), "brief",
            str(ROOT / "examples/sky_seal_1987_mexico_city.json"), "-"]
    profile = json.loads((ROOT / "examples/personal_profile_demo.json").read_text())
    saved = tmp_path / "prompt.txt"
    def invoke(*flags):
        return subprocess.run([*args, *flags], input=json.dumps(profile), text=True, capture_output=True)
    profile["keep"] = "no"
    assert invoke("--prompt", str(saved)).returncode != 0
    assert not saved.exists()
    assert "BRIEF" in invoke("--stdout", "prompt").stdout
    profile["keep"] = "yes"
    assert invoke("--prompt", str(saved)).returncode == 0
    assert "BRIEF" in saved.read_text()
