"""The interpretation layer: a Sky Seal read aloud.

Every block of a reading carries one of the Aeonic Kernel's four layers:

  sky         Canonical Retrieval    what was physically there, from the seal
                                     and the star catalogue; nothing else
  codex       Codex Interpretation   meaning drawn from the Codex (codex.py)
  reflection  Reflective Analysis    questions and connections for the reader
  proposed    Proposed Material      new symbolic material outside the Codex
                                     (the engine writes none; reserved)

The voice is the Night Assistant's: the observatory hand who kept the log
through the night. Fact before meaning; meaning grown from the fact; no
prediction; the sky describes, it does not decide.
"""
from __future__ import annotations

import csv
import json
from functools import lru_cache

import numpy as np

from . import codex
from .catalog import DATA_DIR, load
from .lattice import Birth, Sky, alt_az, verify_seal
from .orders import CONSTELLATIONS

READING_VERSION = "0.2.1"
LAYERS = {"sky": "Canonical Retrieval", "codex": "Codex Interpretation",
          "reflection": "Reflective Analysis", "proposed": "Proposed Material"}
GREEK = {"Alp": "α", "Bet": "β", "Gam": "γ", "Del": "δ", "Eps": "ε", "Zet": "ζ", "Eta": "η", "The": "θ",
         "Iot": "ι", "Kap": "κ", "Lam": "λ", "Mu": "μ", "Nu": "ν", "Xi": "ξ", "Omi": "ο", "Pi": "π",
         "Rho": "ρ", "Sig": "σ", "Tau": "τ", "Ups": "υ", "Phi": "φ", "Chi": "χ", "Psi": "ψ", "Ome": "ω"}
GENITIVE = {
    "And": "Andromedae", "Ant": "Antliae", "Aps": "Apodis", "Aql": "Aquilae", "Aqr": "Aquarii", "Ara": "Arae",
    "Ari": "Arietis", "Aur": "Aurigae", "Boo": "Boötis", "Cae": "Caeli", "Cam": "Camelopardalis",
    "Cap": "Capricorni", "Car": "Carinae", "Cas": "Cassiopeiae", "Cen": "Centauri", "Cep": "Cephei",
    "Cet": "Ceti", "Cha": "Chamaeleontis", "Cir": "Circini", "CMa": "Canis Majoris", "CMi": "Canis Minoris",
    "Cnc": "Cancri", "Col": "Columbae", "Com": "Comae Berenices", "CrA": "Coronae Australis",
    "CrB": "Coronae Borealis", "Crt": "Crateris", "Cru": "Crucis", "Crv": "Corvi", "CVn": "Canum Venaticorum",
    "Cyg": "Cygni", "Del": "Delphini", "Dor": "Doradus", "Dra": "Draconis", "Equ": "Equulei", "Eri": "Eridani",
    "For": "Fornacis", "Gem": "Geminorum", "Gru": "Gruis", "Her": "Herculis", "Hor": "Horologii",
    "Hya": "Hydrae", "Hyi": "Hydri", "Ind": "Indi", "Lac": "Lacertae", "Leo": "Leonis", "Lep": "Leporis",
    "Lib": "Librae", "LMi": "Leonis Minoris", "Lup": "Lupi", "Lyn": "Lyncis", "Lyr": "Lyrae", "Men": "Mensae",
    "Mic": "Microscopii", "Mon": "Monocerotis", "Mus": "Muscae", "Nor": "Normae", "Oct": "Octantis",
    "Oph": "Ophiuchi", "Ori": "Orionis", "Pav": "Pavonis", "Peg": "Pegasi", "Per": "Persei", "Phe": "Phoenicis",
    "Pic": "Pictoris", "PsA": "Piscis Austrini", "Psc": "Piscium", "Pup": "Puppis", "Pyx": "Pyxidis",
    "Ret": "Reticuli", "Scl": "Sculptoris", "Sco": "Scorpii", "Sct": "Scuti", "Ser": "Serpentis",
    "Sex": "Sextantis", "Sge": "Sagittae", "Sgr": "Sagittarii", "Tau": "Tauri", "Tel": "Telescopii",
    "TrA": "Trianguli Australis", "Tri": "Trianguli", "Tuc": "Tucanae", "UMa": "Ursae Majoris",
    "UMi": "Ursae Minoris", "Vel": "Velorum", "Vir": "Virginis", "Vol": "Volantis", "Vul": "Vulpeculae",
}
assert len(GENITIVE) == 88
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def sky_facts():
    return json.load(open(DATA_DIR / "sky_facts.json"))


@lru_cache(maxsize=1)
def bright_stars():
    cat = load("bright_stars_hyg41.csv", mag_limit=4.5)
    rows = list(csv.DictReader(open(DATA_DIR / "bright_stars_hyg41.csv")))
    ly = np.array([float(r["dist"]) * 3.26156 if r["dist"] and 0 < float(r["dist"]) < 250 else np.nan for r in rows])
    return cat, ly


def star_name(label):
    parts = label.split(" ")
    if len(parts) == 2 and parts[0].split("-")[0] in GREEK:
        g = parts[0].split("-")
        return GREEK[g[0]] + ("" if len(g) == 1 else g[1]) + " " + GENITIVE.get(parts[1], parts[1])
    return label


def name(ab):
    return CONSTELLATIONS[ab][0]


def image(ab):
    return codex.CONSTELLATIONS[ab][0]


def cap(s):
    return s[:1].upper() + s[1:]


def deg(x, nd=1):
    return f"{x:.{nd}f}°"


def latlon(lat, lon):
    return f"{abs(lat):.2f}°{'N' if lat >= 0 else 'S'}, {abs(lon):.2f}°{'E' if lon >= 0 else 'W'}"


def years_ago(ly):
    """Light-travel time rounded to what the parallax supports."""
    if ly < 20:
        return int(round(ly))
    if ly < 100:
        return int(round(ly / 5) * 5)
    return int(round(ly, -1)) if ly < 1000 else int(round(ly, -2))


def year_label(y):
    return f"{y} CE" if y < 1000 and y > 0 else (f"{1 - y} BCE" if y <= 0 else str(y))


BANNED = ("destiny", "fate", "fated", "doomed", "you will ", "will happen", "is meant to", "lucky day", "unlucky")


def B(layer, text):
    return {"layer": layer, "text": text}


# --------------------------------------------------------------------------
# Facts derived for the reading (Canonical Retrieval)
# --------------------------------------------------------------------------
def sky_state(sun_alt):
    if sun_alt > -0.833:
        return "day", "daylight"
    if sun_alt > -6:
        return "civil", "civil twilight"
    if sun_alt > -12:
        return "nautical", "nautical twilight"
    if sun_alt > -18:
        return "astronomical", "astronomical twilight"
    return "night", "full night"


def moon_phase(sun, moon):
    d = (moon["ecliptic_lon"] - sun["ecliptic_lon"]) % 360.0
    elong = np.degrees(np.arccos(np.cos(np.radians(moon["ecliptic_lat"])) * np.cos(np.radians(d))))
    lit = (1 - np.cos(np.radians(elong))) / 2
    waxing = d < 180
    if elong < 10:
        ph = "new"
    elif elong > 170:
        ph = "full"
    elif 80 <= elong <= 100:
        ph = "first quarter" if waxing else "last quarter"
    elif elong < 90:
        ph = "waxing crescent" if waxing else "waning crescent"
    else:
        ph = "waxing gibbous" if waxing else "waning gibbous"
    return ph, float(lit), float(elong)


def lights(rec):
    """Bright stars (V <= 4.5) at the birth: the one nearest the zenith and the
    brightest above the horizon, with light-travel times where the parallax
    is reliable (closer than 250 parsecs)."""
    b = rec["birth"]
    t = b["utc"]
    birth = Birth(int(t[:4]), int(t[5:7]), int(t[8:10]), int(t[11:13]), int(t[14:16]), float(t[17:]),
                  b["lat"], b["lon"])
    sky = Sky(birth, precession=rec["precession"])
    cat, ly = bright_stars()
    ra, dec = sky.ep.stars(cat)
    v = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=1)
    alt, az = alt_az(sky.to_horizon(v))
    out = {}
    i = int(np.argmax(alt))
    out["zenith_star"] = {"name": star_name(str(cat.name[i])), "con": str(cat.con[i]), "vmag": float(cat.vmag[i]),
                          "from_zenith_deg": round(90 - float(alt[i]), 1),
                          "light_years": None if np.isnan(ly[i]) else float(ly[i])}
    up = alt > 0
    if up.any():
        j = int(np.argmin(np.where(up, cat.vmag, 99)))
        out["brightest_up"] = {"name": star_name(str(cat.name[j])), "con": str(cat.con[j]),
                               "vmag": float(cat.vmag[j]), "alt": round(float(alt[j]), 1),
                               "light_years": None if np.isnan(ly[j]) else float(ly[j])}
    return out


# --------------------------------------------------------------------------
# The reading
# --------------------------------------------------------------------------
def reading(rec):
    if not verify_seal(rec):
        raise ValueError("the Sky Seal does not verify")
    b, hz, bo, gy, st = rec["birth"], rec["horizon"], rec["bodies"], rec["great_year"], rec["stars"]
    year, month, day = int(b["utc"][:4]), int(b["utc"][5:7]), int(b["utc"][8:10])
    sun, moon = bo["Sun"], bo["Moon"]
    state, state_words = sky_state(sun["alt"])
    phase, lit, _ = moon_phase(sun, moon)
    li = lights(rec)
    pick = int(rec["seal"][:8], 16)
    facts = sky_facts()
    sections = []
    seen = set()

    def wears(c, verb="Here it wears"):
        if c in seen:
            return f"{verb} {image(c)} again."
        seen.add(c)
        return f"{verb} {image(c)}. {codex.CONSTELLATIONS[c][2]}"


    # -- The log -------------------------------------------------------------
    blocks = [B("sky", f"{day} {MONTHS[month - 1]} {year}, {b['utc'][11:16]} UTC, at {latlon(b['lat'], b['lon'])}. "
                       f"Sky: {state_words}, the Sun {deg(abs(sun['alt']))} {'above' if sun['alt'] >= 0 else 'below'} the horizon "
                       f"in {name(sun['constellation'])}. The Moon: {phase}, {round(lit * 100)} percent lit, in "
                       f"{name(moon['constellation'])}, {'above' if moon['alt'] >= 0 else 'below'} the horizon.")]
    if state == "day":
        opener = ("You arrived in daylight. Every star in this log was in its place, outshone, "
                  "the way a theatre is full before the lights go down.")
    elif state == "night":
        opener = ("You arrived in full night, the sky as dark as it gets. Everything in this log "
                  "was there to be seen by anyone who looked up.")
    else:
        opener = ("You arrived in twilight, the hour when the brightest stars come through one by one "
                  "and the faint ones wait.")
    blocks.append(B("codex", opener))
    sections.append({"title": "The log", "blocks": blocks})

    # -- Crown and Root ------------------------------------------------------
    blocks = []
    for key in ("Crown", "Root"):
        c = hz[key]["constellation"]
        where = "Straight overhead" if key == "Crown" else "Straight below, through the Earth,"
        blocks.append(B("sky", f"{where} lay {name(c)}, {image(c)}, of the {CONSTELLATIONS[c][1]}. "
                               f"{codex.CONSTELLATIONS[c][1]}"))
        if key == "Crown":
            z = li["zenith_star"]
            line = (f"The bright star nearest your zenith was {z['name']}, {deg(z['from_zenith_deg'])} from it")
            if z["light_years"]:
                ya = years_ago(z["light_years"])
                line += (f". The light that stood over you left it about {ya:,} years before you were born, "
                         f"around {year_label(year - ya if ya < 100 else int(round(year - ya, -1)))}")
            blocks.append(B("sky", line + "."))
        blocks.append(B("codex", f"The {key} is {codex.TRIAD[key]['theme'].replace(': ', ', ', 1)}. " + wears(c)))
    cr, ro = hz["Crown"]["constellation"], hz["Root"]["constellation"]
    blocks.append(B("reflection", f"What would it mean to grow toward {image(cr)} "
                                  f"while standing on {image(ro)}?"))
    sections.append({"title": "Crown and Root", "blocks": blocks})

    # -- The four directions -------------------------------------------------
    blocks = []
    for k in ("Field", "Frequency", "Flame", "Form"):
        a, cx = hz["angles"][k], codex.ANGLES[k]
        c = a["constellation"]
        blocks.append(B("sky", f"{k}, {cx['place']}: {deg(a['ecliptic_lon'], 2)} of ecliptic longitude, "
                               f"in {name(c)}."))
        blocks.append(B("codex", f"{k} carries {cx['quality']}. It is {cx['theme']}. " + wears(c)))
    sections.append({"title": "The four directions", "blocks": blocks})

    # -- The horizon ring ----------------------------------------------------
    heart = hz["Heart"]
    orders = {}
    for r in heart:
        orders[r["order"]] = orders.get(r["order"], 0) + 1
    near = [n for n, v in bo.items() if abs(v["alt"]) < 5]
    blocks = [B("sky", f"{len(heart)} constellations lay along your horizon: "
                       + ", ".join(name(r["constellation"]) for r in heart) + ". By Order: "
                       + ", ".join(f"{n} {o}" for o, n in sorted(orders.items(), key=lambda x: -x[1])) + "."
                       + (f" On the horizon itself, within 5°: {', '.join(near)}." if near else ""))]
    top = max(orders, key=orders.get)
    blocks.append(B("codex", f"The Heart is {codex.TRIAD['Heart']['theme'].replace(': ', ', ', 1)}. Most of your ring belongs to the "
                             f"{top}, {codex.ORDERS[top]['theme']}."))
    sections.append({"title": "The horizon ring", "blocks": blocks})

    # -- The wanderers -------------------------------------------------------
    blocks = [B("sky", codex.SECTOR_MOTION)]
    for n, v in bo.items():
        c = v["constellation"]
        pos = "above" if v["alt"] >= 0 else "below"
        line = f"{'The Sun' if n == 'Sun' else n} in {name(c)}, {deg(abs(v['alt']))} {pos} the horizon, Campanus sector {v['sector']}. {cap(codex.BODIES[n]['sky'])}."
        if n == "Moon":
            line = (f"The Moon in {name(c)}, {deg(abs(v['alt']))} {pos} the horizon, Campanus sector {v['sector']}, "
                    f"{phase}. {cap(codex.BODIES[n]['sky'])}.")
        blocks.append(B("sky", line))
        sn, _, sth = codex.SECTORS[v["sector"]]
        txt = f"{cap(codex.BODIES[n]['theme'])}. " + wears(c, verb="Carried by")
        if ("sector", v["sector"]) in seen:
            txt += f" It stood in sector {v['sector']}, {sn}, again."
        else:
            seen.add(("sector", v["sector"]))
            txt += f" It stood in sector {v['sector']}, {sn}: {sth.replace(': ', ', ', 1)}."
        if v["wanderer"]:
            txt += (f" {n} stood off the road of the Gates, among the {v['order']}: a Wanderer, "
                    f"{codex.ORDERS[v['order']]['theme']}.")
        blocks.append(B("codex", txt))
    occ = {}
    for n, v in bo.items():
        occ.setdefault(v["sector"], []).append(n)
    busiest = max(occ, key=lambda k: len(occ[k]))
    if len(occ[busiest]) >= 3:
        blocks.append(B("reflection", f"{', '.join(occ[busiest][:-1])} and {occ[busiest][-1]} shared sector {busiest}, "
                                      f"{codex.SECTORS[busiest][0]}. What in your life gathers there?"))
    wanderers = [n for n, v in bo.items() if v["wanderer"]]
    if wanderers:
        blocks.append(B("reflection", f"{' and '.join(wanderers)} left the road. Where in your life do you work off the map?"))
    sections.append({"title": "The wanderers", "blocks": blocks})

    # -- Your sky ------------------------------------------------------------
    cls = {k: [a for a, v in st.items() if v["visibility"] == k] for k in ("Constant", "Cyclic", "Hidden")}
    up = {}
    for a, v in st.items():
        if v["above_horizon"] > 0.5:
            up[v["order"]] = up.get(v["order"], 0) + 1
    blocks = [B("sky", f"From {latlon(b['lat'], b['lon'])}: {len(cls['Constant'])} constellations never set, "
                       f"{len(cls['Cyclic'])} rise and set, {len(cls['Hidden'])} never rise. "
                       f"At the moment of birth {sum(up.values())} stood mostly above the horizon: "
                       + ", ".join(f"{n} {o}" for o, n in sorted(up.items(), key=lambda x: -x[1])) + ".")]
    if cls["Constant"]:
        blocks.append(B("codex", f"Constant: {', '.join(name(a) for a in sorted(cls['Constant']))}. These "
                                 f"{codex.VISIBILITY['Constant']}."))
    if cls["Hidden"]:
        big = max(cls["Hidden"], key=lambda a: facts[a]["area_deg2"])
        blocks.append(B("codex", f"Hidden: {len(cls['Hidden'])} constellations, the largest {name(big)}, {image(big)}. "
                                 f"They {codex.VISIBILITY['Hidden']}."))
    if not cls["Constant"] and not cls["Hidden"]:
        blocks.append(B("codex", "Born near the equator, you were given the whole sky: every constellation "
                                 "rises and sets for you, and none is kept or withheld."))
    if "brightest_up" in li:
        s = li["brightest_up"]
        line = f"The brightest star above your horizon was {s['name']}, in {name(s['con'])}, {deg(s['alt'])} up"
        if state == "day":
            line += ", unseen in daylight"
        if s["light_years"]:
            line += f"; its light had travelled about {years_ago(s['light_years']):,} years"
        blocks.append(B("sky", line + "."))
    blocks.append(B("reflection", "Which part of your sky is always with you, and which would you have to travel to meet?"))
    sections.append({"title": "Your sky", "blocks": blocks})

    # -- The Great Year ------------------------------------------------------
    d = gy["dawn"]
    blocks = [B("sky", f"The March equinox stood {gy['aeon_degree']:.4f}° of ecliptic short of the Pisces-Aquarius boundary: "
                       f"your Aeon Degree. One degree is one Harmonic Shift of about {gy['years_per_aeon_degree']:.1f} years; "
                       f"{gy['years_to_arrival']:.0f} years remained to Arrival in {gy['arrival_year']}.")]
    if d["year"] is not None:
        blocks.append(B("sky", f"Dawn at {abs(d['latitude'])}°{'N' if d['latitude'] >= 0 else 'S'}: {year_label(d['year'])}, "
                               f"when the last Pisces star ({d['last_pisces_star']}) left the equinox morning. "
                               f"You were born {d['years_since_dawn']:.0f} years after it."))
    else:
        blocks.append(B("sky", f"Dawn at {abs(d['latitude'])}°{'N' if d['latitude'] >= 0 else 'S'}: no Pisces star has been "
                               "visible on the equinox morning there since before 500 BCE; at your latitude the dawn came "
                               "before the record begins."))
    blocks.append(B("codex", f"The ages are symbolic; Dawn and Arrival are astronomical events. In that sense you were born "
                             f"in the {ordinal(gy['harmonic_shifts_to_arrival'])} Harmonic Shift before Arrival: the Age of Pisces "
                             f"turning, not yet turned, the cord between the Fishes still holding."))
    blocks.append(B("reflection", "What would you carry toward a threshold that lies centuries beyond any single life?"))
    sections.append({"title": "The Great Year", "blocks": blocks})

    # -- The Stellar Dial ----------------------------------------------------
    sd = rec.get("stellar_dial")
    if sd:
        blocks = []
        for key, label, star in (("orion_return", "Orion", "Orion"), ("pleiades_rising", "the Pleiades", "Pleiades")):
            e = sd[key]
            if e["status"] == "ok":
                dd = e["days_from_event_to_birth"]
                rel = f"{abs(dd):.0f} days {'before' if dd >= 0 else 'after'} you were born"
                blocks.append(B("sky", f"In {year}, {label} returned to the dawn on {fmt_date(e['date'])} at your latitude, "
                                       f"{rel}; the first star back was {star_name(e['first_star'])}."))
            else:
                blocks.append(B("sky", f"In {year}, {label} " + ("never rose at your latitude." if e["status"] == "never_rises"
                                                                 else "never left the morning sky at your latitude.")))
        z = sd["sirius_zenith"]
        blocks.append(B("sky", f"Sirius passed the zenith at {abs(z['latitude']):.2f}°S that year; you were born "
                               f"{abs(z['birth_offset_deg']):.1f}° {'north' if z['birth_offset_deg'] >= 0 else 'south'} of that line."))
        blocks.append(B("codex", " ".join(codex.DIAL.values())))
        sections.append({"title": "The Stellar Dial", "blocks": blocks})

    # -- Log verse -----------------------------------------------------------
    f_, fl = hz["angles"]["Field"]["constellation"], hz["angles"]["Flame"]["constellation"]
    if pick % 2 == 0:
        verse = [f"{cap(image(cr))} above you, {image(ro)} below;",
                 f"{image(f_)} rising, {image(fl)} going down;",
                 f"{gy['aeon_degree']:.2f} degrees between you and the Water-Bearer."]
    else:
        verse = [f"The Sun in {image(sun['constellation'])}, the Moon {phase} in {image(moon['constellation'])};",
                 f"overhead, {image(cr)}; underfoot, {image(ro)};",
                 f"the equinox still {gy['aeon_degree']:.2f} degrees from the Water-Bearer."]
    closing = B("codex", "The sky did not decide anything about you. It records where you began, exactly.")
    return {"reading_version": READING_VERSION, "codex_version": codex.CODEX_VERSION,
            "seal": rec["seal"], "layers": LAYERS, "sections": sections, "verse": verse, "closing": closing}


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def fmt_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]}"


def to_markdown(r, picture=None):
    tag = {"sky": "Sky", "codex": "Codex", "reflection": "Reflection", "proposed": "Proposed"}
    L = ["# Night Assistant's log", "", f"Sky Seal `{r['seal'][:16]}` · reading {r['reading_version']} · Codex {r['codex_version']}", ""]
    if picture:
        L += [f"![Sky Seal: the whole sky at your birth, above and below the horizon]({picture})", ""]
    for s in r["sections"]:
        L += [f"## {s['title']}", ""]
        for bl in s["blocks"]:
            L += [f"**{tag[bl['layer']]}.** {bl['text']}", ""]
    L += ["## Log verse", ""] + [f"> {v}" + ("  " if i < len(r["verse"]) - 1 else "") for i, v in enumerate(r["verse"])] + [""]
    L += [f"*{r['closing']['text']}*", ""]
    return "\n".join(L)


# --------------------------------------------------------------------------
# Reader presentation. The tagged log above stays the record (the checker reads
# it); readers see each section as rows: what was in the sky beside what the
# Codex reads in it, with the section's questions set apart at the end.
# --------------------------------------------------------------------------
GUIDE = {
    "The log": "The moment itself: the date, the time, the place, and how light the sky was.",
    "Crown and Root": "The Crown is the point straight above your head at birth, the zenith. The Root is the point "
                      "straight below your feet, through the Earth, the nadir. Each falls in one constellation.",
    "The four directions": "The Sun's yearly path, the ecliptic, crosses your sky at four points: rising in the east "
                           "(Field), highest on the meridian (Frequency), setting in the west (Flame), and lowest, below "
                           "your feet (Form). Astrologers call these points the Ascendant, Midheaven, Descendant and "
                           "Imum Coeli.",
    "The horizon ring": "The Heart: every constellation the horizon crossed at that moment, the line between the sky "
                        "above you and the sky below.",
    "The wanderers": "The Sun, the Moon and the planets: the constellation each stood in, how high it was above or "
                     "below the horizon, and its sector, one of twelve slices of the sky.",
    "Your sky": "What your latitude lets you see: the constellations that never set, those that rise and set, and "
                "those that never rise.",
    "The Great Year": "The slow drift of the March equinox through the constellations, one degree in about 72 years, "
                      "and where you were born on its way from Pisces to Aquarius.",
    "The Stellar Dial": "Three of the oldest sky calendars, measured for your year and latitude: Orion's return to "
                        "the dawn, the Pleiades' rising, and the latitude where Sirius passes straight overhead.",
}


VERSE_ABOUT = "The sky you have just read, told in the Codex's images."


def rows(section):
    """Group a section's blocks into rows of sky facts and the Codex text that follows them."""
    out, questions, cur = [], [], None
    for bl in section["blocks"]:
        layer = bl["layer"]
        if layer == "reflection":
            questions.append(bl["text"])
            continue
        if layer == "sky":
            if cur is None or cur["codex"]:
                cur = {"sky": [], "codex": []}
                out.append(cur)
            cur["sky"].append(bl["text"])
        else:  # codex (and proposed, which the engine never writes)
            if cur is None:
                cur = {"sky": [], "codex": []}
                out.append(cur)
            cur["codex"].append(bl["text"])
    return {"title": section["title"], "about": GUIDE.get(section["title"], ""), "rows": out, "questions": questions}


def for_reader(r):
    """The reading arranged for display: sections of rows, the verse and the closing line."""
    return {"seal": r["seal"], "reading_version": r["reading_version"], "codex_version": r["codex_version"],
            "sections": [rows(s) for s in r["sections"]], "verse": r["verse"], "verse_about": VERSE_ABOUT,
            "closing": r["closing"]["text"]}


def to_reader_markdown(r):
    """Markdown for people: sky facts as plain text, the Codex as quotes, questions marked once."""
    v = for_reader(r)
    L = ["# Night Assistant's log", "", f"Sky Seal `{v['seal'][:16]}` · reading {v['reading_version']} · Codex {v['codex_version']}", "",
         "Plain text is what was in the sky. Quoted text is what the Codex reads in it. Questions are yours to answer.", ""]
    for s in v["sections"]:
        L += [f"## {s['title']}", ""]
        if s["about"]:
            L += [f"About this section: {s['about']}", ""]
        for row in s["rows"]:
            L += [" ".join(row["sky"]), ""] if row["sky"] else []
            L += [f"> {' '.join(row['codex'])}", ""] if row["codex"] else []
        for q in s["questions"]:
            L += [f"**Question.** {q}", ""]
    L += ["## Log verse", "", f"About this section: {v['verse_about']}", ""]
    L += ["> " + line + ("  " if i < len(v["verse"]) - 1 else "") for i, line in enumerate(v["verse"])]
    L += [">", f"> {v['closing']}", ""]
    return "\n".join(L)
