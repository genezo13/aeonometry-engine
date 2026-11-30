"""Personal readings: build the writer's brief, or check a written reading.

  python scripts/personal_reading.py brief SEAL.json PROFILE.json --stdout prompt
  python scripts/personal_reading.py check SEAL.json PROFILE.json READING.md

PROFILE.json holds the intake answers, e.g.
  {"season": "crossroads", "want": "direction", "focus": ["work", "love"],
   "style": "balanced", "name": "Lucía", "question": "stay_or_change", "keep": "no"}
"""
import argparse
import json
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")
from aeonheliacal.brief import build_brief, writer_prompt  # noqa: E402
from aeonheliacal.checker import check, report  # noqa: E402
from aeonheliacal.profile import Profile  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=["brief", "check"])
ap.add_argument("seal")
ap.add_argument("profile")
ap.add_argument("reading", nargs="?")
ap.add_argument("--out")
ap.add_argument("--prompt")
ap.add_argument("--stdout", choices=["plan", "brief", "prompt"], default="plan")
a = ap.parse_args()
seal = json.load(open(a.seal))
profile_data = json.load(sys.stdin) if a.profile == "-" else json.loads(Path(a.profile).read_text())
profile = Profile(**profile_data)
if a.mode == "brief" and profile.keep != "yes" and (a.out or a.prompt):
    ap.error("This is a one-use profile. Pipe --stdout brief or --stdout prompt directly to the reader.")
brief = build_brief(seal, profile)
if a.mode == "brief":
    if a.out:
        Path(a.out).write_text(json.dumps(brief, indent=1, ensure_ascii=False))
    if a.prompt:
        Path(a.prompt).write_text(writer_prompt(brief))
    if a.stdout == "prompt":
        print(writer_prompt(brief))
    else:
        print(json.dumps(brief if a.stdout == "brief" else brief["plan"], indent=1, ensure_ascii=False))
else:
    r = check(Path(a.reading).read_text(), brief)
    print(report(r))
    sys.exit(0 if r["ok"] else 1)
