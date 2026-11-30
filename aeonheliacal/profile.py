"""The reading profile: what the person tells us, and where it points in their sky.

Birth data decides what the sky was (the Sky Seal). The profile decides what the
reading dwells on. Nothing here is inferred from the birth data: every focus
comes from an answer the person gave.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PROFILE_VERSION = "0.2.1"
NAME_RE = re.compile(r"[^\W\d_]*(?:[ '’.-][^\W\d_]*)*")    # letters in any script; no digits or symbols

INTAKE = [
    {"id": "name", "kind": "text", "optional": True, "max": 40,
     "prompt": "What should the reading call you?"},
    {"id": "season", "kind": "one",
     "prompt": "Which of these is closest to the season you're in?",
     "options": {"beginning": "Beginning something", "building": "In the middle of building",
                 "crossroads": "At a crossroads", "letting_go": "Letting something go",
                 "resting": "Resting or recovering", "steady": "Steady, and curious"}},
    {"id": "want", "kind": "one",
     "prompt": "What would you most like from this reading?",
     "options": {"direction": "A sense of direction", "self": "To understand myself a little better",
                 "wonder": "Wonder: what the sky was doing when I arrived",
                 "time": "My place in the long story of time", "gift": "It's a gift for someone"}},
    {"id": "focus", "kind": "up_to_two",
     "prompt": "Which parts of life matter most to you right now? Pick up to two.",
     "options": {"work": "Work and calling", "love": "Love and partnership", "home": "Home and family",
                 "making": "Creativity and play", "meaning": "Learning and meaning",
                 "community": "Friends and community", "daily": "Daily life and care"}},
    {"id": "question", "kind": "one", "optional": True,
     "prompt": "Is one of these questions close to one you're carrying? The reading won't answer it for you; it will keep it company.",
     "options": {"stay_or_change": "Should I stay on this path or change course?",
                 "work_asks": "What is my work really asking of me?",
                 "closer": "How do I meet the people closest to me more fully?",
                 "let_go": "What am I ready to let go of?",
                 "belong": "Where do I belong?",
                 "building": "What am I building, and for whom?"}},
    {"id": "style", "kind": "one", "prompt": "How do you like to read?",
     "options": {"poetic": "More poetic", "balanced": "Balanced", "plain": "Plain and direct"}},
    {"id": "keep", "kind": "one", "prompt": "May we keep your profile so later readings remember it?",
     "options": {"yes": "Yes, keep it", "no": "No, use it once and delete it"}},
]

# Each focus area points at Lattice elements whose Codex meaning speaks to it.
FOCUS_MAP = {
    "work":      {"angles": ["Frequency"], "sectors": [10, 9], "bodies": ["Sun", "Saturn", "Mars"], "triad": ["Crown"]},
    "love":      {"angles": ["Flame"], "sectors": [7, 8], "bodies": ["Venus", "Moon"], "triad": ["Heart"]},
    "home":      {"angles": ["Form"], "sectors": [4, 3], "bodies": ["Moon"], "triad": ["Root"]},
    "making":    {"angles": ["Field"], "sectors": [5, 12], "bodies": ["Venus", "Mercury", "Uranus"], "triad": []},
    "meaning":   {"angles": ["Frequency"], "sectors": [9, 3], "bodies": ["Jupiter", "Mercury", "Neptune"], "triad": ["Crown"]},
    "community": {"angles": ["Flame"], "sectors": [11, 8], "bodies": ["Jupiter"], "triad": ["Heart"]},
    "daily":     {"angles": ["Form"], "sectors": [6, 2], "bodies": ["Moon", "Mars"], "triad": ["Root"]},
}

# The season frames the reading: which points open and close it.
SEASON_MAP = {
    "beginning":  {"angles": ["Field"], "sectors": [12, 1], "frame": "what is rising"},
    "building":   {"angles": ["Frequency"], "sectors": [11, 10, 2], "frame": "the climb"},
    "crossroads": {"angles": ["Field", "Flame"], "sectors": [], "frame": "the meeting of rising and setting"},
    "letting_go": {"angles": ["Flame"], "sectors": [7, 6], "frame": "what is setting"},
    "resting":    {"angles": ["Form"], "sectors": [4, 5], "frame": "the ground below"},
    "steady":     {"angles": [], "sectors": [], "frame": "the whole sky"},
}

# What the person wants decides which parts of the reading grow.
WANT_MAP = {
    "direction": ["directions", "wanderers", "great_year"],
    "self":      ["crown_root", "wanderers", "directions"],
    "wonder":    ["your_sky", "stellar_dial", "crown_root"],
    "time":      ["great_year", "stellar_dial", "your_sky"],
    "gift":      ["crown_root", "directions", "stellar_dial"],
}

PARTS = ("log", "crown_root", "directions", "horizon", "wanderers", "your_sky", "great_year", "stellar_dial", "verse")
READING_WORDS = 3000                     # one length for every personal reading


@dataclass
class Profile:
    season: str = "steady"
    want: str = "self"
    focus: list = field(default_factory=list)
    style: str = "balanced"
    name: str = ""
    question: str = ""
    keep: str = "no"

    def validate(self):
        opts = {q["id"]: q.get("options", {}) for q in INTAKE}
        for k in ("season", "want", "style", "keep"):
            if getattr(self, k) not in opts[k]:
                raise ValueError(f"{k}: {getattr(self, k)!r} is not an option")
        if len(self.focus) > 2 or any(f not in opts["focus"] for f in self.focus):
            raise ValueError("focus: up to two of " + ", ".join(opts["focus"]))
        if self.question and self.question not in opts["question"]:
            raise ValueError("question: one of " + ", ".join(opts["question"]))
        if len(self.name) > 40 or len(self.name.split()) > 4 or not NAME_RE.fullmatch(self.name):
            raise ValueError("name: up to four words of letters, with spaces, hyphens, apostrophes or periods")
        return self


def emphasis(p: Profile, seal):
    """Where this person's answers point in this sky, and how many words each
    part of the reading gets."""
    p.validate()
    hz, bo = seal["horizon"], seal["bodies"]
    angles, sectors, bodies, triad = [], [], [], []
    why = {}

    def add(lst, x, reason):
        if x not in lst:
            lst.append(x)
        why.setdefault(str(x), []).append(reason)

    s = SEASON_MAP[p.season]
    for a in s["angles"]:
        add(angles, a, f"season: {p.season}")
    for n in s["sectors"]:
        add(sectors, n, f"season: {p.season}")
    for f in p.focus:
        m = FOCUS_MAP[f]
        for a in m["angles"]:
            add(angles, a, f"focus: {f}")
        for n in m["sectors"]:
            add(sectors, n, f"focus: {f}")
        for b in m["bodies"]:
            add(bodies, b, f"focus: {f}")
        for t in m["triad"]:
            add(triad, t, f"focus: {f}")
    # bodies that actually stand in an emphasised sector join the focus
    for b, v in bo.items():
        if v["sector"] in sectors:
            add(bodies, b, f"stands in sector {v['sector']}")

    grow = WANT_MAP[p.want]
    if p.focus or p.season != "steady":
        grow = list(dict.fromkeys(grow + ["directions", "wanderers"]))
    total = READING_WORDS
    base = {"log": 0.06, "crown_root": 0.10, "directions": 0.12, "horizon": 0.06, "wanderers": 0.16,
            "your_sky": 0.10, "great_year": 0.10, "stellar_dial": 0.08, "verse": 0.04}
    for k in grow[:3]:
        base[k] += 0.06
    if p.question:
        base["reflection"] = 0.06
    norm = sum(base.values())
    budget = {k: int(round(total * v / norm, -1)) for k, v in base.items()}
    focus_points = []
    for a in angles:
        focus_points.append({"kind": "angle", "name": a, "constellation": hz["angles"][a]["constellation"],
                             "why": why[a]})
    for t in triad:
        focus_points.append({"kind": "triad", "name": t,
                             "constellation": None if t == "Heart" else hz[t]["constellation"], "why": why[t]})
    for n in sectors:
        focus_points.append({"kind": "sector", "name": n, "bodies": [b for b, v in bo.items() if v["sector"] == n],
                             "why": why[str(n)]})
    for b in bodies:
        focus_points.append({"kind": "body", "name": b, "constellation": bo[b]["constellation"],
                             "sector": bo[b]["sector"], "why": why[b]})
    order = ["log"] + [k for k in grow if k != "log"] + [k for k in PARTS if k not in grow and k not in ("log", "verse")] + ["verse"]
    return {"profile_version": PROFILE_VERSION, "frame": s["frame"], "order": order, "budget_words": budget,
            "focus_points": focus_points}
