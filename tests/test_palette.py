"""The drawings wear the release colours only: no beta blue or aqua may return."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BETA = ("070f27", "0b1a40", "11214d", "43599c", "eef1fb", "9aa8d1", "7d8ab8", "ecd29a", "b8975a", "e6fbfb", "86e3d8", "b9caff",
        "6f86cf", "d9a066", "050a1c", "0b1638", "050b1f", "132a63", "12204a", "11285e", "2a4685", "c9f4f4", "aab6dc")
BETA_RGB = ("7,15,39", "67,89,156", "238,241,251")


def test_no_beta_colour_left():
    files = [p for d in ("aeonheliacal", "examples") for p in (ROOT / d).rglob("*")
             if p.suffix in {".html", ".css", ".js", ".svg", ".py", ".webmanifest"}]
    found = []
    for p in files:
        s = p.read_text().lower()
        if p.suffix == ".svg":
            s = s.replace("#b9caff", "")          # also the true tint of some blue-white stars
        found += [f"{p.relative_to(ROOT)}: #{c}" for c in BETA if "#" + c in s]
        found += [f"{p.relative_to(ROOT)}: rgba({c})" for c in BETA_RGB if f"({c}," in re.sub(r"\s", "", s)]
    assert not found, found


def test_text_and_controls_have_contrast():
    from aeonheliacal.skypicture import INK

    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]

    ratio = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for ground in ("ground", "sky0", "surface"):
        for ink in ("text", "quiet", "faint", "gold", "great_year", "root"):
            assert ratio(INK[ink], INK[ground]) >= 4.5, (ink, ground)
        assert ratio(INK["line"], INK[ground]) >= 3, ground
