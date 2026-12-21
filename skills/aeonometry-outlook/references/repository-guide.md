# Repository guide

Repository: `genezo13/aeonometry-engine`. Reviewed on 21 December 2026. Engine 0.12.0, Lattice 0.3.0, interpretation layer 0.2.1, sky picture 0.2.2, almanac 0.2.0, live 0.1.0, outlook 0.1.0, writer brief 0.1.0. These versions identify the baseline, not requirements. Read the current source for every new edition, and record its revision in the ledger.

## Sources

| Source | Read it for |
| --- | --- |
| `README.md` | Product vocabulary, methods, observer assumptions, limits, reproduction commands, almanac checks |
| `outlooks/README.md` | Edition folder, ledger, markers, check |
| `aeonheliacal/outlook.py` | `draft_ledger`, `check_outlook`, `untag`; the CLI `almanac` and `check` |
| `aeonheliacal/almanac.py` | `seasons(year)`, `lunar_phases(start, end)`, `ingresses(body, start, end)`, `constellation(body, tt)`, `almanac(start, end)` |
| `aeonheliacal/live.py` | `moment(lat, lon, utc)`, `night(lat, lon, start, hours, step_min)`, `now(...)`: a place's sky at any instant, constellation altitudes and directions, bodies |
| `aeonheliacal/brief.py` | `VOICE`, `LAYER_RULES`, `STYLE`; fact before meaning, questions before verdicts |
| `aeonheliacal/codex.py` | Canonical meanings: Orders, angles, Crown/Heart/Root, sectors, bodies, Dial, all 88 constellations |
| `aeonheliacal/reading.py` | Layer names, `BANNED`, sky-state and Moon-phase wording, `GUIDE` (plain explanations of each term), `for_reader` |
| `aeonheliacal/checker.py` | Single-seal personal-reading check; the outlook check reuses its number matching |
| `aeonheliacal/lattice.py` | `Birth`, `Sky`, bodies, horizon geometry, Great Year, seal verification |
| `aeonheliacal/stellar_dial.py` | Orion Return, Pleiades Rising, Sirius Zenith, and their status values |
| `aeonheliacal/ephem.py` | Apparent places, solar longitude, precession models |
| `aeonheliacal/skypicture.py` | `sky_picture` (a Seal) and `live_picture` (a moment, without the code ring), for any requested visual |
| `aeonheliacal/data/sky_facts.json` | Catalogue-derived constellation facts |
| `examples/` | Tone; their birth-specific values are not period data |

## Terms that need care

- **Orders:** Gates 13, Myths 38, Voyagers 16, Watchers 7, Instruments 14; 88 in all. This is the repository's classification, not the IAU's.
- **Angles:** Field is the eastern ecliptic–horizon intersection; Frequency, the upper-meridian ecliptic point; Flame, the western intersection; Form, the lower-meridian point. Astrologers call them Ascendant, Midheaven, Descendant and Imum Coeli. They need an instant and a place.
- **Crown, Heart and Root:** the zenith region, the horizon ring and the nadir region. They are local and instantaneous, never a placement for a whole period.
- **Campanus sectors:** daily motion runs from 12 toward 1: rising in 12, culmination from 10 into 9, setting from 7 into 6, the lower passage from 4 into 3. These are not zodiac houses.
- **Visibility:** Constant, Cyclic and Hidden describe rising and setting at a latitude. "Above the horizon" does not establish visibility through daylight, weather or light pollution.
- **Asterisms:** a display layer only. The Pleiades stay in Taurus for IAU-region purposes. "Orion in the evening" is not Orion Return.
- **Stellar Dial:**
  - Orion Return and Pleiades Rising are the first modelled visible morning after at least ten absent mornings, under the standard observer. Preserve `never_absent` and `never_rises`; never invent a date for a missing one.
  - Sirius Zenith is a latitude, not a date.
- **Great Year:** Dawn is latitude-dependent and sometimes undefined. Arrival is 2597.38. Do not recast a period as an impending historical or personal transformation.

## Computation boundaries

- **Times:** almanac times are UTC (UT1 taken as UTC) and rounded to the minute. Positions are geocentric, apparent, in the true equator and equinox of date, against IAU boundaries. Sampling cannot locate a boundary crossing; use `ingresses`, which bisects to the quarter minute.
- **Not computed by the engine:** meteor maxima and rates, eclipses and their visibility, Moon interference with showers, weather. Research these only when the edition needs them, record them as `published` facts, and never name their sources in the reading.
- **Local skies:** use `aeonheliacal.live`, which is topocentric with no refraction correction on body altitudes. The Moon uses a spherical-Earth parallax.
- **Dial mornings** use local mean solar time, not a civil timezone clock.
- **Visuals:** if a visual is requested, render measured geometry with the engine or use attributed real photography. Generated illustrations never stand in for a dated sky.
