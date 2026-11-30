"""Outlooks: editorial readings for a period, held to the same boundary as readings.

An edition lives in its own folder, outlooks/<slug>/:

  ledger.json         the evidence: edition, engine, facts, Codex entries
  outlook.tagged.md   the reading with inline layer markers, [[sky]], [[codex]]
                      and [[reflection]], placed before each run of sentences
  outlook.md          the publication copy, written by `check`: the same words
                      with the markers removed

The markers let prose weave fact, meaning and question inside one paragraph while
every sentence still carries its layer. The check reads the tagged copy against the
ledger; the publication copy is produced from exactly the text that passed.

    python -m aeonheliacal.outlook almanac 2026-12-01 2027-01-01 "December 2026" outlooks/2026-12
    python -m aeonheliacal.outlook check outlooks/2026-12
"""
from __future__ import annotations

import hashlib
import json
import tempfile
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

from . import __version__, codex
from .almanac import almanac
from .checker import NUM, PREDICT, _matches, _names_index, _numbers
from .orders import CONSTELLATIONS
from .reading import BANNED

OUTLOOK_VERSION = "0.1.0"
MARK = re.compile(r"\[\[(sky|codex|reflection)\]\]\s*")
TITLE = re.compile(r"^Aeonometry outlook reading for \*\*(.+?)\*\*\s*$")
COLOPHON = re.compile(r"^Computed with aeonheliacal (\d+\.\d+\.\d+) · (\d{1,2} \w+ \d{4})\s*$")
LINK = re.compile(r"https?://|www\.|\]\(|<a\s", re.I)
CITATION = re.compile(r"\[\d+\]|\(\s*(source|via|see)\b|\bsource:", re.I)
ITALIC = re.compile(r"(?<![*\w])\*(?!\*)[^*\n]+\*(?!\*)|(?<![_\w])_[^_\n]+_(?![_\w])")
BOLD = re.compile(r"\*\*[^*]+\*\*")
OUTLOOK_BANNED = BANNED + ("the stars say", "the universe wants", "the cosmos is telling")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


# ------------------------------------------------------------------ ledger
def _name(ab):
    return CONSTELLATIONS[ab][0]


def _when(utc):
    t = datetime.strptime(utc, "%Y-%m-%dT%H:%MZ")
    return f"{t.day} {MONTHS[t.month - 1]} {t.year}, {t:%H:%M} UTC"


def _revision():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parents[1], timeout=5).stdout.strip() or None
    except Exception:
        return None


def draft_ledger(start: datetime, end: datetime, label: str, scope="global"):
    """A ledger started from the engine's almanac. Add researched facts before writing."""
    from .almanac import constellation, tt_from_utc
    a = almanac(start, end)
    facts, keys = [], set()
    t0 = tt_from_utc(start)
    for body in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
        ab = constellation(body, t0)
        keys.add(ab)
        facts.append({"id": f"{body.lower()}-at-start", "claim": f"{body} in {_name(ab)} at {_when(a['start'])}",
                      "utc": a["start"], "constellations": [ab], "scope": "geocentric, IAU boundaries",
                      "source": "engine almanac.constellation", "status": "computed"})
    for e in a["seasons"]:
        facts.append({"id": e["event"].lower().replace(" ", "-"), "claim": f"{e['event']}, {_when(e['utc'])}",
                      "utc": e["utc"], "scope": "the whole Earth, one instant", "source": "engine almanac.seasons",
                      "status": "computed"})
    for e in a["lunar_phases"]:
        facts.append({"id": f"{e['event'].replace(' ', '-')}-{e['utc'][:10]}", "claim": f"{e['event']}, {_when(e['utc'])}",
                      "utc": e["utc"], "scope": "geocentric, one instant", "source": "engine almanac.lunar_phases",
                      "status": "computed"})
    for e in a["ingresses"]:
        keys |= {e["from"], e["into"]}
        facts.append({"id": f"{e['body'].lower()}-{e['into'].lower()}-{e['utc'][:10]}",
                      "claim": f"{e['body']} leaves {_name(e['from'])} for {_name(e['into'])}, {_when(e['utc'])}",
                      "utc": e["utc"], "constellations": [e["from"], e["into"]], "scope": "geocentric, IAU boundaries",
                      "source": "engine almanac.ingresses", "status": "computed"})
    return {"outlook_version": OUTLOOK_VERSION,
            "edition": {"label": label, "start": a["start"], "end": a["end"], "scope": scope, "timezone": "UTC",
                        "language": "en"},
            "engine": {"version": __version__, "revision": _revision(), "computed": date.today().isoformat()},
            "facts": facts,
            "codex": [{"key": k, "name": _name(k), "image": codex.CONSTELLATIONS[k][0],
                       "meaning": codex.CONSTELLATIONS[k][2]} for k in sorted(keys)]}


# ------------------------------------------------------------------ the check
def untag(text):
    return MARK.sub("", text)


def _segments(par):
    parts = MARK.split(par)
    lead = parts[0].strip()
    return lead, [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]


def check_outlook(tagged: str, ledger: dict):
    errors, warnings = [], []
    pool = set()
    _numbers({"facts": ledger["facts"], "edition": ledger["edition"], "codex": ledger["codex"]}, pool)
    pool |= {float(n) for n in range(0, 13)}
    names = _names_index()
    codex_keys = {c["key"] for c in ledger["codex"]}
    fact_text = json.dumps(ledger["facts"], ensure_ascii=False).lower()
    fact_keys = {ab for ab in CONSTELLATIONS if f'"{ab.lower()}"' in fact_text or _name(ab).lower() in fact_text}

    clock = set(re.findall(r"(?<!\d)(\d{2}:\d{2})(?!\d)", json.dumps(ledger["facts"])))
    paras = [p.strip() for p in re.split(r"\n\s*\n", tagged.strip()) if p.strip()]
    if not paras or not TITLE.match(paras[0]):
        errors.append("first line must be: Aeonometry outlook reading for **<period>**")
    elif TITLE.match(paras[0]).group(1) != ledger["edition"]["label"]:
        errors.append(f"title period {TITLE.match(paras[0]).group(1)!r} differs from the ledger's {ledger['edition']['label']!r}")
    col = COLOPHON.match(paras[-1]) if paras else None
    if not col:
        errors.append("colophon missing: the last line must be: Computed with aeonheliacal <version> · <day Month year>")
    elif col.group(1) != ledger["engine"]["version"]:
        errors.append(f"colophon engine {col.group(1)} differs from the ledger's {ledger['engine']['version']}")
    body = paras[1:-1] if col else paras[1:]
    if not body:
        errors.append("no subtitle or reading")
        return {"ok": False, "errors": errors, "warnings": warnings}
    subtitle, body = body[0], body[1:]
    if MARK.search(subtitle):
        errors.append("the subtitle is a plain line, without markers")

    ordered = sorted(names, key=len, reverse=True)

    def constellations_in(s):
        """Constellations named in s; a longer name takes its words first (the Serpent-Bearer is not the Serpent)."""
        low, found = s.lower(), set()
        for nm in ordered:
            pat = rf"(?<![\w-]){re.escape(nm)}(?![\w-])"
            if re.search(pat, low):
                found.add(names[nm])
                low = re.sub(pat, " ", low)
        return found

    for ab in constellations_in(subtitle):
        if ab not in codex_keys:
            errors.append(f"subtitle names {_name(ab)}, which has no Codex entry in the ledger")
    for tok in NUM.findall(subtitle):
        if not _matches(tok, pool):
            errors.append(f"subtitle number not in the ledger: {tok}")

    counts = {"sky": 0, "codex": 0, "reflection": 0}
    for p in body:
        lead, segs = _segments(p)
        if lead:
            errors.append(f"text before a layer marker: {lead[:70]}…")
        if not segs:
            errors.append(f"paragraph without layer markers: {p[:70]}…")
        for layer, s in segs:
            counts[layer] += 1
            for hh in re.findall(r"(?<![\d:])(\d{1,2}:\d{2})(?![\d:])", s):
                if hh.zfill(5) not in clock:
                    errors.append(f"[{layer}] time not in the ledger: {hh} in “{s[:60]}…”")
            for tok in NUM.findall(s):
                if not _matches(tok, pool):
                    errors.append(f"[{layer}] number not in the ledger: {tok} in “{s[:60]}…”")
            cons = constellations_in(s)
            if layer == "sky":
                for ab in cons - fact_keys:
                    errors.append(f"[sky] {_name(ab)} appears in no ledger fact: “{s[:60]}…”")
            if layer == "codex":
                for ab in cons - codex_keys:
                    errors.append(f"[codex] {_name(ab)} has no Codex entry in the ledger: “{s[:60]}…”")
    text = untag(tagged)
    low = text.lower()
    for w in OUTLOOK_BANNED:
        if w in low:
            errors.append(f"banned phrase: {w.strip()!r}")
    for mm in PREDICT.finditer(text):
        errors.append(f"prediction: {mm.group(0)!r}")
    if LINK.search(text):
        errors.append("links are not allowed in an outlook")
    if CITATION.search(text):
        errors.append("citations are not allowed in an outlook")
    body_text = "\n\n".join([subtitle] + body)
    if ITALIC.search(body_text) or ITALIC.search(paras[0].replace("**", "")):
        errors.append("italics are not allowed (brand type: nothing is italic)")
    if BOLD.search(body_text):
        errors.append("bold is used only for the period in the title")
    if not counts["sky"]:
        errors.append("no [[sky]] sentence")
    if not counts["reflection"]:
        warnings.append("no [[reflection]] sentence")
    words = len(re.sub(r"[#*>_]", " ", untag("\n\n".join(body))).split())
    return {"ok": not errors, "errors": errors, "warnings": warnings, "words": words, "segments": counts,
            "outlook_version": OUTLOOK_VERSION}


def check_folder(folder):
    folder = Path(folder)
    publication = folder / "outlook.md"
    def archive_previous():
        if publication.exists():
            digest = hashlib.sha256(publication.read_bytes()).hexdigest()
            publication.replace(folder / f"outlook.last-approved-{digest}.md")

    try:
        ledger = json.loads((folder / "ledger.json").read_text())
        tagged = (folder / "outlook.tagged.md").read_text()
        res = check_outlook(tagged, ledger)
    except (OSError, ValueError, KeyError, TypeError):
        archive_previous()
        raise
    if res["ok"]:
        with tempfile.NamedTemporaryFile("w", dir=folder, delete=False, encoding="utf-8") as output:
            output.write(untag(tagged).strip() + "\n")
        Path(output.name).replace(publication)
    else:
        archive_previous()
    return res


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["almanac"] and len(argv) == 5:
        _, start, end, label, out = argv
        led = draft_ledger(datetime.fromisoformat(start), datetime.fromisoformat(end), label)
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / "ledger.json").write_text(json.dumps(led, indent=1, ensure_ascii=False) + "\n")
        print(f"{out}/ledger.json: {len(led['facts'])} facts, {len(led['codex'])} Codex entries")
        return 0
    if argv[:1] == ["check"] and len(argv) == 2:
        res = check_folder(argv[1])
        print(json.dumps(res, indent=1, ensure_ascii=False))
        return 0 if res["ok"] else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
