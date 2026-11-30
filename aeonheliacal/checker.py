"""The Canonical Boundary check for written readings.

A reading is released only if:
  1. every paragraph outside the verse carries a layer tag (Sky, Codex, Reflection);
  2. every number in it is found in the brief (facts, codex, or the person's own
     words), allowing for the rounding it is written with;
  3. every placement it states for an angle, a body, the Crown or the Root names
     the constellation the seal gives;
  4. it uses no banned phrase and no prediction;
  5. it ends with the closing line.
"""
from __future__ import annotations

import json
import re

from . import codex
from .orders import CONSTELLATIONS

TAG = re.compile(r"^\*\*(Sky|Codex|Reflection)\.\*\*\s")
NUM = re.compile(r"(?<![\w.])[-−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])[-−]?\d+(?:\.\d+)?")
PREDICT = re.compile(r"\byou will\b|\bwill (happen|bring|come to you|change your)\b|\bis destined\b|\bit is written\b", re.I)
ELEMENTS = ["Field", "Frequency", "Flame", "Form", "Crown", "Root", "Sun", "Moon", "Mercury", "Venus", "Mars",
            "Jupiter", "Saturn", "Uranus", "Neptune"]
WORD_NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
             "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13}


def _numbers(obj, out):
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        out.add(float(obj))
        out.add(abs(float(obj)))
    elif isinstance(obj, str):
        for m in NUM.findall(obj):
            v = float(m.replace(",", "").replace("−", "-"))
            out.add(v)
            out.add(abs(v))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _numbers(k, out)
            _numbers(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _numbers(v, out)


def _matches(token, pool):
    s = token.replace(",", "").replace("−", "-")
    x = float(s)
    dec = len(s.split(".")[1]) if "." in s else 0
    tol = 0.5 * 10 ** (-dec) + 1e-9
    for v in pool:
        if abs(abs(x) - abs(v)) <= tol:
            return True
    if dec == 0 and abs(x) >= 100:                      # rounded to tens or hundreds
        for v in pool:
            for nd in (-1, -2):
                if abs(round(abs(v), nd) - abs(x)) < 1e-9:
                    return True
    return False


def _names_index():
    idx = {}
    for ab, (nm, _) in CONSTELLATIONS.items():
        idx[nm.lower()] = ab
        idx[codex.CONSTELLATIONS[ab][0].lower()] = ab
    idx["boötes"] = "Boo"
    return idx


def _placements(brief):
    f = brief["facts"]
    p = {k: v["constellation"] for k, v in f["angles"].items()}
    p.update({k: v["constellation"] for k, v in f["bodies"].items()})
    p["Crown"], p["Root"] = f["crown"]["constellation"], f["root"]["constellation"]
    return p


def check(text, brief):
    errors, warnings = [], []
    pool = set()
    _numbers({k: brief[k] for k in ("facts", "codex", "person", "plan")}, pool)
    _numbers(brief["closing"], pool)
    pool |= {float(n) for n in range(0, 13)}            # section and sector counts, list numbers
    names = _names_index()
    place = _placements(brief)
    lines = [ln.rstrip() for ln in text.strip().splitlines()]
    paras, cur = [], []
    for ln in lines + [""]:
        if ln.strip():
            cur.append(ln)
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    tagged = 0
    for i, p in enumerate(paras):
        if p.startswith(("#", ">", "Sky Seal `", "![")):
            continue
        if i == len(paras) - 1 and p.strip("*_ ") == brief["closing"]:
            continue
        m = TAG.match(p)
        if not m:
            errors.append(f"untagged paragraph: {p[:70]}…")
            continue
        tagged += 1
        layer = m.group(1)
        for tok in NUM.findall(p[m.end():]):
            if not _matches(tok, pool):
                errors.append(f"[{layer}] number not in the brief: {tok} in “{p[m.end():][:60]}…”")
        if layer == "Sky":
            for sent in re.split(r"(?<=[.;])\s+", p[m.end():]):
                cons = {ab for nm, ab in names.items() if re.search(rf"\b{re.escape(nm)}\b", sent.lower())}
                bare = sent
                for nm in sorted(names, key=len, reverse=True):      # "Southern Crown" is not the Crown
                    bare = re.sub(rf"\b{re.escape(nm)}\b", " ", bare, flags=re.I)
                els = [e for e in ELEMENTS if re.search(rf"\b{e}\b", bare)]
                if len(els) == 1 and len(cons) == 1:
                    e, c = els[0], next(iter(cons))
                    if place.get(e) and place[e] != c and not re.search(r"\b(not|beside|toward|from)\b", sent):
                        errors.append(f"placement: {e} written in {c}, seal has {place[e]}: “{sent[:70]}”")
    # bound numbers: values that must equal one specific fact
    f = brief["facts"]
    for mm in re.finditer(r"(\d+)\s*(?:percent|%)\s*lit", text):
        if int(mm.group(1)) != f["moon_phase"]["percent_lit"]:
            errors.append(f"bound: Moon {mm.group(1)} percent lit, seal gives {f['moon_phase']['percent_lit']}")
    lons = [v["ecliptic_lon"] for v in f["angles"].values()] + [v["ecliptic_lon"] for v in f["bodies"].values()]
    for mm in re.finditer(r"(\d+(?:\.\d+)?)°\s*of ecliptic longitude", text):
        if not _matches(mm.group(1), set(lons)):
            errors.append(f"bound: ecliptic longitude {mm.group(1)}° matches no angle or body")
    for mm in re.finditer(r"Aeon Degree\W{0,3}(?:of |is |was |at )?(\d+\.\d+)|(\d+\.\d+)°[^.]{0,60}Aeon Degree", text):
        v = mm.group(1) or mm.group(2)
        if not _matches(v, {f["great_year"]["aeon_degree"]}):
            errors.append(f"bound: Aeon Degree {v}, seal gives {f['great_year']['aeon_degree']}")
    low = text.lower()
    for w in brief["banned"]:
        if w in low:
            errors.append(f"banned phrase: {w.strip()!r}")
    for mm in PREDICT.finditer(text):
        errors.append(f"prediction: {mm.group(0)!r}")
    if brief["closing"] not in text:
        errors.append("closing line missing")
    words = len(re.sub(r"[#*>_]", " ", text).split())
    target = brief["plan"]["total_words"]
    if not 0.75 * target <= words <= 1.3 * target:
        warnings.append(f"length {words} words; plan {target}")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "words": words, "tagged_paragraphs": tagged}


def report(result):
    return json.dumps(result, indent=1, ensure_ascii=False)
