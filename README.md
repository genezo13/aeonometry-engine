# Aeonometry engine (v0.13.0: heliacal engine 0.1.0, Aeonic Lattice 0.3.0, interpretation layer 0.2.1, personal readings 0.2.1, sky picture 0.3.0, Zenith Cartography 0.2.1, Lunar Chronology 0.2.0, almanac 0.2.0)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24725999.svg)](https://doi.org/10.5281/zenodo.24725999)

Naked-eye heliacal visibility computed on the real sky, and the two events of the **Great Year Standard v0.1**.


**Aeonometry** · [aeonometry.com](https://aeonometry.com/) · [Instagram](https://www.instagram.com/aeonometry) · [X](https://x.com/aeonometry) · [hello@aeonometry.com](mailto:hello@aeonometry.com)

This is the engine behind [aeonometry.com](https://aeonometry.com/). The Sky Seal caster, Sky now and the Aeon Clock run this package in the visitor's browser (Pyodide); the [methods page](https://aeonometry.com/methods) shows how to check a Seal against the Greenwich reference. The site has run version 0.13.0 since 22 December 2026. Check a Seal against the version named in it.

## White paper

**[Aeonometry: Measuring the Whole Sky](https://doi.org/10.5281/zenodo.25513590)** (Zenodo, 21 pages, version 1.0, December 2026)

How the slow turn of the Earth's axis moves the March equinox through the constellations, why this system places its arrival in Aquarius in 2597, and how a Sky Seal records all 88 constellations at a birth. It shows how the figures are checked and what they do not claim. No astronomy is assumed. [Full description, contents and rights](paper/README.md).

## What changed in 0.13.0

The sky picture and the zenith map use the release colours, and the live sky has a compact drawing for phones with fewer, larger labels. The reader's version of a reading marks its verse and closing line as Codex. Positions, Seal codes and the Great Year are unchanged from 0.12.0.

One addition, Live 0.3.0: `live.through` lists every constellation the Sun and Moon stand in between two times, for a birth date without a time.

## What changed in 0.12.0

Three corrections to positions, checked against JPL's DE421 ephemeris and the published IAU borders. Largest error, before and after:

| Measure | 0.11.0 | 0.12.0 |
|---|---|---|
| Sun position, 1900–2049 | 7.7″ | under 0.05″ |
| Moon position | 28.6″ | 8.3″ (11.7″ across a denser set of 1,000 dates) |
| Equinox and solstice times, 2020–2035 | 3.3 min | 0.5 min |
| Cepheus–Ursa Minor border, near the pole | 0.45° | within 10″ |

- **Moon:** light time is applied together with annual aberration.
- **Sun:** from 1900 to 2100 the Earth's orbit uses ERFA's epv00. The Great Year Standard and the Stellar Dial keep the long-range series.
- **Border:** Cepheus meets Ursa Minor at exactly 88° north (B1875) from 23h to 8h.

Seal codes change with the version. Seals cast earlier still verify. The Great Year results are the same, and their fingerprint is reissued.

## The two events

**Arrival.** The mean equinox of date crosses the IAU boundary between Pisces and Aquarius on the mean ecliptic. Computed result: **2597.38**, the same with IAU 2006 and with Vondrák (2011) long-term precession.

**Dawn(latitude).** The first year in which no star of Pisces (IAU membership, V ≤ 6.0) can be seen by the standard observer on the morning of the March equinox at that latitude. After that year, the last zodiacal stars to rise visibly before the Sun on that morning usually belong to Aquarius, but not everywhere: in 2027 they belong to Capricornus at 20°, 25° and 35° N. Dawn marks the loss of Pisces only. Precession carries every Pisces star west of the Sun steadily toward it. The visibility of Pisces on that morning therefore only declines, and each latitude has exactly one transition (confirmed by a full 25-year scan at every latitude).

The equinox morning uses the Sun and stars at their apparent places for the instant of the March equinox, while the Earth turns through twilight. Longitude never enters, so the result depends on latitude alone and on no clock or Delta T.

## Results (standard observer; Monte Carlo over 100 skies and observers)

| Latitude | Dawn, standard | Median | 5–95 % | Last Pisces star |
|---|---|---|---|---|
| 45° N | 259 BCE | (50 % defined) | n/a | β Psc |
| 40° N | 164 | 113 | 400 BCE – 502 | β Psc |
| 30° N | 671 | 558 | 232 BCE – 921 | β Psc |
| 20° N | 932 | 807 | 160 – 1140 | β Psc |
| 10° N | 1061 | 951 | 382 – 1245 | β Psc |
| 0° | 1107 | 1006 | 482 – 1275 | β Psc |
| 20° S | 1018 | 923 | 432 – 1175 | β Psc |
| 40° S | 692 | 590 | 63 – 861 | β Psc |
| 60° S | 64 BCE | (80 % defined) | n/a | β Psc |

North of about 45° N, Pisces has not been visible on the equinox morning since at least 500 BCE, so Dawn is undefined there. The full table is in `results/dawn_by_latitude.csv` and the chart in `results/dawn_by_latitude.png`.

**Sensitivity.** If only Pisces stars of V ≤ 4.0 count, the last star becomes γ Psc and Dawn moves 4–276 years earlier (most at 40° N).

**Uncertainty.** Real skies differ, so a single year is not meaningful. The 5–95 % range spans 700–800 years at most latitudes.

## Standard observer and sky

| Parameter | Value |
|---|---|
| Atmosphere | ISA sea level: 1013.25 hPa, 15 °C, 40 % relative humidity |
| Observer | Age 30, Snellen ratio 1.0, both eyes |
| Moon | None (moonless sky) |
| Solar-cycle term of the night sky | Mean value |
| Extinction scale heights | Schaefer (2000): 8200 m Rayleigh and water, 1500 m aerosol, 20 km ozone |
| Morning sweep | True solar altitude −20° to 0° in 0.25° steps |

**Monte Carlo priors:**
- Relative humidity: uniform, 20–80 %
- Temperature: uniform, 0–30 °C
- Aerosol multiplier: lognormal, median 1, σ_ln 0.35
- Observer age: uniform, 20–50 years
- Snellen ratio: lognormal, median 1, σ_ln 0.15

The random seed is fixed. Every run writes `results/manifest.json` with all parameters and their SHA-256 hash. Manifest version 2 also hashes the data files, the engine modules the standard uses, the library versions and the Dawn table itself, so any change to inputs, code or output changes the hash (current: `1366091afc835ac1ac2df777b237b95f3923db3f316dd3446eac9702c4696ca8`).

## Validation (`results/validation.json`)

| Check | Result | Reference |
|---|---|---|
| March equinox 2000 / 2024 / 2026 (UTC) | 07:34 / 03:05 / 14:46 | 07:35 / 03:06 / 14:46 |
| Solar longitude, 500 BCE–3000 CE | max 0.008° from Meeus | independent theory |
| Constellation membership, 5000 random directions | 0 ambiguous | — |
| Catalogue stars V ≤ 5 (1637) | 1 mismatch: ρ Aql → Del | ρ Aql moved into Delphinus in 1992 by proper motion |
| Arrival | 2597.38 | 2597 (Meeus) |
| Sirius, Alexandria 150 CE: Sun depression at heliacal rising | 11.7° | about 11° (Ptolemy) |
| Sirius, Babylon 300 BCE | 11.9° | 8.6–11.0° (de Jong) |
| Sirius, Cairo 2000: heliacal rising date | 6 August | early August |

## How it is built

| Part | Method |
|---|---|
| Ephemerides | ERFA (BSD). Earth: eraEpv00 from 1900 to 2100 for Seals, the live sky and the almanac; Simon et al. 1994 plus the Moon offset (eraMoon98) for the Great Year Standard, the Stellar Dial and other dates. Precession and nutation: IAU 2006/2000A, or Vondrák, Capitaine & Wallace (2011) long-term precession |
| Stars | HYG v4.1 (Hipparcos-based), rigorous space motion from J2000 (eraPmsafe), annual aberration |
| Constellations | Exact Delporte boundaries in B1875.0, rebuilt from J2000 vertices by precessing back and snapping to Delporte's grid (worst snap 0.1 s of RA). Ray-casting membership as in Roman (1987) |
| Visibility | Schaefer's model of extinction, twilight, daylight and night sky, and the visual threshold (Schaefer 1993, 2000), with Garstang (2000) pupil ageing |

The visibility module is an independent implementation. Its constants were checked against the published model as transcribed in V. Reijs' heliacal module of the Swiss Ephemeris; no code was taken from it.

**What is new compared with existing heliacal tools:**
1. Each star's own B−V drives the scotopic colour correction, instead of one fixed colour for every star.
2. Visibility is scanned through all of morning twilight rather than read off a fixed arcus visionis.
3. Results come with uncertainty from sampling the sky and the observer, not as a single number.
4. Constellation membership is evaluated on the exact IAU boundaries at every epoch.
5. A manifest and hash over parameters, data, code, libraries and output make every published date reproducible.

## Limits

- The visibility model is empirical. Its calibration rests on modern and historical sightings, and the Babylon check runs about 1° high.
- The standard sky is moonless and free of light pollution, by design. Real mornings differ.
- Planetary theory is accurate to arcseconds over 1000–3000 CE; earlier dates are checked against a second solar theory only.
- Dates are proleptic Gregorian with astronomical year numbering (0 = 1 BCE).

## Reproduce

```
pip install pyerfa numpy matplotlib
python scripts/run_standard.py results 100      # about 35 s on 2 cores
python scripts/validate.py [hygdata_v41.csv]     # the full HYG file enables check 4
```

## The Aeonic Lattice (`aeonheliacal/lattice.py`), Canonical since 29 November 2026

A birth sky placed on three axes. Input: time (UTC from 1960, UT before),
latitude, longitude, and an optional birth-time uncertainty in minutes.

**Stars axis.** All 88 IAU constellation regions, sampled by a 40,000-point
grid (`data/sky_grid_b1875.npz`, about one point per square degree, every
point assigned; Hya 1304.6 deg² against the IAU 1302.8, Cru 68.1 against 68.4). For each: centroid altitude and azimuth, Campanus sector,
share above the horizon, and visibility class at the birth latitude:
Constant (never sets), Hidden (never rises), Cyclic (otherwise).
Each constellation belongs to one of five Orders (`orders.py`): Gates 13,
Myths 38, Voyagers 16, Watchers 7, Instruments 14.

**Horizon axis.** Crown = constellation at the zenith, Root = at the nadir,
Heart = constellations on the horizon ring (within 1.5 degrees), each with its
azimuth arc. The four angles, where the true ecliptic of date meets the horizon
and the meridian, each with its constellation:

| Angle | Point |
|---|---|
| Field | eastern horizon (ascendant) |
| Frequency | upper meridian, hour angle 0 (midheaven) |
| Flame | western horizon (descendant) |
| Form | lower meridian, hour angle 12 h (imum coeli) |

**Great Year axis.** Aeon Degree = 360 minus the mean ecliptic longitude of
the IAU Psc/Aqr boundary on the birth date: the arc the equinox has still to
travel to Arrival. One Aeon Degree is one Harmonic Shift (71.6–71.7 years at
present). Also the years to Arrival (2597.38) and the Dawn year at the birth
latitude.

**Bodies.** Sun, Moon (topocentric), Mercury to Neptune (ERFA plan94 and
moon98, light time, aberration, true equator and equinox of date): constellation,
Order, ecliptic position, altitude, azimuth, Campanus sector. A body outside
the 13 Gates is a Wanderer.

**Birth-time uncertainty.** Uniform sampling within plus or minus the stated
minutes (200 samples, fixed seed) gives the share of times that put each
constellation on the angles, Crown, Root and Moon.

**Stellar Dial (0.2, `stellar_dial.py`).** Three events, all on the standard
observer of the Great Year Standard:

| Event | Definition |
|---|---|
| Orion Return | Orion's return to the morning sky: the first morning on which any star of the IAU Orion region with V ≤ 6.0 is visible in morning twilight, after at least ten mornings with none visible. Searched 150 days either side of Orion's conjunction with the Sun. |
| Pleiades Rising | The same rule for the Pleiades: every star with V ≤ 6.0 within 1.0° of the cluster centre (11 stars). |
| Sirius Zenith | The latitude where Sirius passes the zenith: its apparent declination of date (16.718°S in 2000, 16.752°S in 2026, 17.752°S at Arrival). |

The Sky Seal records each return's local date in the birth year at the birth
latitude, the first star seen, and the days between event and birth; for
Sirius, the zenith latitude and the birth's offset from it. Where a group
never leaves the morning sky, the status is `never_absent`; where it never
rises, `never_rises`. Stars: `data/dial_stars_hyg41.csv`, built from HYG
v4.1 by `scripts/build_dial_stars.py`, Orion membership from the IAU
boundaries (128 stars).

**Asterism layer (0.2).** Display only: an asterism never replaces the region
that holds it. The Pleiades (in Taurus) are placed by altitude, azimuth and
Campanus sector, and flagged when on the Heart (within 1.5° of the horizon),
at the Crown or at the Root (within 1.0° of the zenith or nadir).

**Pluto** is not placed: IAU 2006 classes it as a dwarf planet.

**Sky Seal.** The full record as JSON with a SHA-256 over its canonical form
(`verify_seal`). Seal format 2 adds a provenance block: the SHA-256 of every data
file the seal draws on and the Python, pyerfa and numpy versions.

```
python scripts/sky_seal.py 2000-01-01T12:00:00 51.4779 0.0 --uncertainty 30 --out seal.json
python scripts/validate_lattice.py
```

Reference seal: `examples/sky_seal_j2000_greenwich.json` (J2000.0, Greenwich,
plus or minus 30 min), seal `0a6c21368df6f83a1e5a77bc1437fb25e1781f7480b5f6361fa9cbd6e55ab618` (seal format 2, with provenance).
Lattice 0.3.0 corrected the Moon by up to 21 arcseconds, the Sun by up to 8 and one border near the pole, so a birth cast with 0.2.1 has a
different code. Earlier records still verify.

### Lattice validation (`results/lattice_validation.json`)

| Check | Result |
|---|---|
| Angles, numerical intersections vs closed forms (Meeus ch. 13–14), 1000 random births, 1900–2100, latitude ±66° | max 1e-13 deg |
| Apparent sidereal time, 2000-01-01 12:00 UT1, Greenwich | 18.6971382 h (GMST 18.6973746 h + equation of the equinoxes −0.85 s) |
| Geocentric Moon, 2000-01-01 12:00 TT | λ 223.321°, β +5.171°, 402,447 km |
| Campanus sectors of east, nadir, west, zenith | 1, 4, 7, 10 |
| Area above the horizon, six latitudes −60° to +70° | 20,617–20,643 deg² (half sky 20,626) |
| Sky Seal reproducible for a fixed seed | yes |
| Group search vs single-star heliacal engine: Sirius, Cairo, 2000 | both 6 August (the validated value) |
| Group search vs single-star engine: Pleiades and Alcyone, 40°N, 2026 | both 25 June |
| Pleiades culminating at latitude 24.2°N, 2026-11-29 | altitude 89.8°, flagged at the Crown |

### Lattice limits

- Before 1960 the input time is UT and Delta T comes from the Morrison–Stephenson parabola (about 5 s off in 1950).
- UT1 is taken as UTC. Up to 20 May 2027 the difference is under 0.9 s. From that date UTC has no more leap seconds and |UT1-UTC| may grow, up to a limit of 3600 s (28th CGPM, 2026, Resolution 5); no jump is planned for that date. Each second of difference is 0.00418 deg of Earth rotation, a minute 0.25 deg. How far the four angles, Crown and Root move for it depends on place and time: for the Greenwich reference, one minute moves Field by 0.55 deg and Crown by 0.16 deg. Until UT1 is applied, seals for births after that date carry this error. TT is unaffected.
- The Moon's parallax uses a spherical Earth; refraction is not applied to body altitudes.
- plan94 is accurate to arcseconds for 1000–3000 CE. From 1900 to 2100 the Earth uses epv00, and the Sun is within 0.1 arcseconds of JPL DE421.
- At the geographic poles (|latitude| of 90°) the east point and the meridian are undefined, so the four angles there are a convention of the frame, not of the sky.
- Stellar Dial dates are for the local morning to the day; they use the IAU 2006 precession model whatever model the seal uses.
- Field and Flame above the polar circles follow the east/west horizon rule, not the classical rising-point convention.

## The interpretation layer (`aeonheliacal/reading.py`, `aeonheliacal/codex.py`)

Turns a verified Sky Seal into a reading in the Night Assistant's voice. Every
block carries one of the Aeonic Kernel's four layers: Sky (Canonical
Retrieval: only what was physically there, from the seal and the star
catalogue), Codex (Codex Interpretation: meanings from `codex.py`), Reflection
(Reflective Analysis: questions), Proposed (Proposed Material: reserved; the
engine writes none). The interpretation layer and the Codex were ratified as Canonical on 29 November 2026; its
angle principles come from Scroll 09 of the Aeonic Core Scrolls.

The twelve Campanus sectors carry meanings grown from the sky's daily passage
through them (Codex 0.2): the sky turns through them from 12 to 1, rising
into 12, culminating at 10 to 9, setting at 7 to 6, lowest at 4 to 3.

| Sector | Name | Sky |
|---|---|---|
| 1 | the Threshold | just below the eastern horizon: next to rise |
| 2 | the Gathering | below the east at middle depth |
| 3 | the Kindling | deep below the east, just past the lowest point |
| 4 | the Turning | deep below the west, down to the nadir |
| 5 | the Undertow | below the west at middle depth |
| 6 | the Afterglow | just below the western horizon: just set |
| 7 | the Farewell | just above the western horizon: about to set |
| 8 | the Descent | the western sky at middle height |
| 9 | the Summit | high in the west: just culminated |
| 10 | the Approach | high in the east: the last climb before culmination |
| 11 | the Ascent | the eastern sky at middle height |
| 12 | the Emergence | just above the eastern horizon: just risen |

Sections: the log, Crown and Root, the four directions, the horizon ring, the
wanderers, your sky, the Great Year, the Stellar Dial, a three-line log verse.
Readings are deterministic: the same seal gives the same text.

Supporting data, built by `scripts/build_sky_facts.py` from HYG v4.1:
`data/sky_facts.json` (per constellation: area and rank, naked-eye stars,
brightest star) and `data/bright_stars_hyg41.csv` (925 stars, V ≤ 4.5).
Light-travel times are given only for stars closer than 250 parsecs.

```
python scripts/sky_seal.py 1987-07-14T03:25:00 19.4326 -99.1332 --uncertainty 20 --reading reading.md
```

Examples: `examples/reading_j2000_greenwich.md`, `examples/reading_1987_mexico_city.md`.

## The sky picture (`skypicture.py`)

The Sky Seal drawn as one disc holding the whole sphere, shown before the reading:

- the zenith (Crown) at the centre, the horizon (Heart) as the bright ring at half
  the radius, the nadir (Root) as the rim; east on the left, as seen lying on your
  back with your head to the north (azimuthal equidistant about the zenith,
  extended to the full sphere);
- the sky above the horizon inside the Heart, the sky below between the Heart and
  the rim, veiled;
- stars to magnitude 6.0 (HYG v4.1) sized by magnitude and tinted by B-V, IAU
  boundaries, constellation names, the ecliptic, Field, Frequency, Flame and Form,
  the twelve Campanus sectors with their numerals, the Sun, the Moon at its phase
  and the planets;
- outside the rim, the 256 bits of the Seal's SHA-256 code (a tick for 1, a dot
  for 0, clockwise from north) and the code itself with the date, time and place.

The Milky Way follows the galactic plane with an illustrative brightness profile,
and says so on the picture. A daylight or twilight birth is noted. Output is SVG,
deterministic. Colours and type follow the Aeonometry design system (night blue,
gold for what is measured, Geist and Geist Mono).

```
python scripts/sky_seal.py 1987-07-14T03:25:00 19.4326 -99.1332 --picture sky.svg --reading reading.md
```

Examples: `examples/sky_picture_1987_mexico_city.svg`, `examples/sky_picture_j2000_greenwich.svg`.

## Zenith Cartography (`zenith.py`, `zenithpicture.py`)

The birth sky laid on the Earth. At one instant every place on Earth has one
direction of the sky straight overhead; the place under a direction is its
zenith point: latitude = declination of date, longitude = right ascension of
date minus Greenwich apparent sidereal time. Frames and time are the Lattice's
own (`Sky`), so the constellation over the birthplace is the Seal's Crown and
the one over the antipode is its Root (checked in `tests/test_zenith.py` on
the reference Seals and 25 random births).

- `zenith_map(seal)`: the record: Greenwich apparent sidereal time, the
  birthplace and antipode with the constellation overhead, the zenith points
  of the Sun, Moon and planets (apparent, geocentric), the Sirius Zenith
  latitude from the Stellar Dial.
- `overhead(seal, lat, lon)`: the IAU constellation overhead at any place at the
  birth instant.
- `zenith_picture(seal, share=False)`: SVG world map, Equal Earth projection
  centred on the birth longitude: the 88 IAU regions, stars to magnitude 4.6,
  the ecliptic, the zenith points, the line between day and night, the
  birthplace (Crown), the antipode (Root) and the Sirius Zenith latitude.
  `share=True` leaves out the birthplace, the antipode, the date and the place.

Zenith only, by design: no rising, setting or culmination lines. The Moon is
geocentric here and topocentric in the Seal (up to about 1° apart on the sky,
so up to about 110 km in its zenith point). Polar motion is ignored. Land:
Natural Earth 1:50m, simplified to 0.06° (`data/land_ne50m.json`, built by
`scripts/build_land.py`).

```
python -c "import json; from aeonheliacal.zenithpicture import zenith_picture; \
  open('zenith.svg','w').write(zenith_picture(json.load(open('examples/sky_seal_1987_mexico_city.json'))))"
```

## Lunar Chronology (`lunar.py`)

Every new and full Moon of a life, on the 88 constellations. A lunation is
named by where the Moon stood (geocentric, apparent, IAU boundaries); the Sun
is recorded too, since at about one new Moon in ten they stand in different
constellations.

- `lunations(start, end)`: every new and full Moon, with its time, the Moon's
  and the Sun's constellations, and whether the Moon stood off the road of the
  Gates (a Wanderer Moon: Cetus, Orion, Sextans or Auriga).
- `birth_lunation(t)`: the phase at birth and the new or full Moon before it.
- `moon_returns(t)`: Moon Returns. Every 235 lunations (the Metonic cycle,
  19 years) the Moon stands again at the birth phase, within about 1.5° of
  where it stood at birth.
- `chronology(birth, now, seal)`: the lunations lived, counted by
  constellation, the birth lunation, Moon Returns, Wanderer Moons and the next
  lunations, each marked with the Seal parts its constellation holds (Crown,
  Root, Field, Flame, Frequency, Form, birth Sun, birth Moon; the Heart is left
  out because the horizon ring holds most constellations).
- `blocks(chronology)`: the same as tagged Sky, Codex and Reflection blocks,
  drawn only from the engine's facts and the Codex's constellation entries.

Years 1900 to 2100, the Seal's range. Civil time is UTC from 1960 and UT
before, with TT = UT + Delta T from the Morrison & Stephenson (2004) parabola,
as for a Seal. Times agree with Fred Espenak's Six Millennium Catalog of Phases
of the Moon (NASA/GSFC) within a minute for 1901, 1925, 1955 and 2025
(`tests/test_lunar.py`, reference rows in `tests/data/espenak_phases.txt`).

```
python -c "import json; from datetime import datetime, timezone; from aeonheliacal import lunar; \
  print(json.dumps(lunar.chronology(None, datetime.now(timezone.utc), \
  json.load(open('examples/sky_seal_1987_mexico_city.json'))), indent=1))"
```

## Personal readings (`profile.py`, `brief.py`, `checker.py`)

Birth data decides what the sky was; the person's own answers decide what the
reading dwells on. Nothing is inferred from the birth data.

1. **Intake** (`profile.INTAKE`, ratified 29 November 2026): seven questions:
   name (the one free-text answer), season of life, what they want from the
   reading, up to two areas of life, an optional question chosen from six,
   style, and consent to keep the profile. Every reading runs about 3,000 words.
2. **Emphasis** (`profile.emphasis`): each answer points at Lattice elements
   (angles, sectors, bodies, triad) and sets the order and word budget of the
   reading's parts. Bodies standing in an emphasised sector join the focus.
3. **Brief** (`brief.build_brief`): the only material a writer may use: facts
   from the seal and catalogue, Codex meanings, the person's answers, the plan,
   the voice rules. `brief.writer_prompt` turns it into a language-model prompt.
4. **Check** (`checker.check`): a reading is released only if every paragraph
   carries a layer tag, every number appears in the brief at its written
   precision, every stated placement of an angle, body, Crown or Root matches
   the seal, bound values (Moon percent lit, ecliptic longitudes, Aeon Degree)
   equal their facts, and no banned phrase or prediction appears.

The checker guards numbers and placements, not every sentence: a qualitative
claim that is false but uses no number can pass. Generated readings also need
a second reader, human or model, against the brief.

```
python scripts/personal_reading.py brief examples/sky_seal_1987_mexico_city.json examples/personal_profile_demo.json --stdout prompt
python scripts/personal_reading.py check examples/sky_seal_1987_mexico_city.json examples/personal_profile_demo.json examples/personal_reading_demo.md
```

Demo (fictional profile): `examples/personal_reading_demo.md` (about 2,500 words, written from the brief
alone, passes the checker; a tampered copy fails with 8 errors).

## Tests

```
pip install -r requirements-dev.txt
python -m pytest -q        # 36 checks, about 8 s
```

The suite pins the reference Sky Seal, the Dawn values at 0°, 30°N and 40°N,
the angle formulas, the poles, the Codex coverage, reading determinism and the
checker. Exact dependency versions are in `requirements.txt`: Sky Seal hashes
are reproducible only on the same versions.

## Licences

| Item | Licence |
|---|---|
| Code | MIT (`LICENSE`); data terms and the d3-celestial notice in `NOTICE` |
| `zodiac_stars_hyg41.csv`, `validation_stars_hyg41.csv` | Derived from HYG v4.1 by astronexus, CC BY-SA 4.0 |
| `sky_facts.json`, `bright_stars_hyg41.csv`, `dial_stars_hyg41.csv` | Derived from HYG v4.1, CC BY-SA 4.0 |
| `sky_grid_b1875.npz` | Derived from `iau_boundaries_b1875.json` |
| `iau_boundaries_b1875.json` | Derived from d3-celestial (BSD, O. Frohn), snapped to the IAU (Delporte 1930) boundary definitions |
| `land_ne50m.json` | Natural Earth 1:50m land (public domain), via world-atlas (ISC), simplified |

## References

- Schaefer, B. E. (1993). Astronomy and the limits of vision. *Vistas in Astronomy* 36, 311.
- Schaefer, B. E. (2000). New methods and techniques for historical astronomy and archaeoastronomy. *Archaeoastronomy* XV; model equations on pp. 128–129.
- Garstang, R. H. (2000b). In P. Cinzano (ed.), *Measuring and Modelling Light Pollution*, Mem. Soc. Astron. Ital. 71, 83–92; pupil diameter by age and sky brightness, eq. 6, as reproduced in Cinzano, P., Falchi, F., Elvidge, C. D. (2001), arXiv:astro-ph/0011310, eqs. 28–29. Our `vision.pupil_mm` matches that expression.
- de Jong, T. (2006). The heliacal rising of Sirius. In E. Hornung, R. Krauss, D. A. Warburton (eds.), *Ancient Egyptian Chronology*, Brill, 432–438. The two genuinely observed Babylonian dates give arcus visionis 11.0° (22 July 325 BC) and 8.6° (20 July 290 BC).
- Roman, N. G. (1987). Identification of a constellation from a position. *PASP* 99, 695.
- Vondrák, J., Capitaine, N., Wallace, P. (2011). New precession expressions, valid for long time intervals. *A&A* 534, A22.
- Meeus, J. (1998). *Astronomical Algorithms*, 2nd ed. Willmann-Bell.
- Simon, J. L. et al. (1994). Numerical expressions for precession formulae and mean elements for the Moon and planets. *A&A* 282, 663.

## Almanac and outlooks

`aeonheliacal.almanac` computes dated events for any period, in UTC to the minute: equinoxes and solstices (`seasons`), the four principal lunar phases (`lunar_phases`), and the moments the Sun, Moon and planets cross IAU constellation boundaries (`ingresses`). 2026 checks: March equinox 20 March 14:46, June solstice 21 June 08:24, December solstice 21 December 20:50, full Moon 24 December 01:28 UTC.

`aeonheliacal.outlook` holds editorial outlooks to the same boundary as readings: an evidence ledger, a copy tagged sentence by sentence with `[[sky]]`, `[[codex]]` and `[[reflection]]`, a check of that copy against the ledger, and a publication copy made from exactly the text that passed. See `outlooks/README.md`.

## Cite

Farinez, A. *Aeonometry engine*. Zenodo. https://doi.org/10.5281/zenodo.24725999 (all versions; this DOI always resolves to the latest). Version 0.13.0: https://doi.org/10.5281/zenodo.25562850. GitHub's "Cite this repository" button gives the same in APA and BibTeX.
