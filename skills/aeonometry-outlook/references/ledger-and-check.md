# Ledger and check

## The edition folder

Each edition lives in `outlooks/<slug>/` in the repository. Name the slug for its period: `2026-12`, `2026-W49`, `2027-Q1`, `2027`, or `2026-12-21_2027-03-20`.

| File | Written by | Holds |
| --- | --- | --- |
| `ledger.json` | `outlook almanac`, then you | The evidence |
| `outlook.tagged.md` | you | The reading with layer markers |
| `outlook.md` | `outlook check`, on a pass | The publication copy: the tagged copy with its markers removed |

Commit all three together. The ledger stays in the repository; it is never published.

## Ledger schema

```json
{
 "outlook_version": "0.1.0",
 "edition": {"label": "December 2026", "start": "2026-12-01T00:00Z", "end": "2027-01-01T00:00Z",
             "scope": "global", "timezone": "UTC", "language": "en"},
 "engine": {"version": "0.9.0", "revision": "fded72d", "computed": "2026-12-01"},
 "facts": [
  {"id": "sun-sgr-2026-12-18", "claim": "Sun leaves Ophiuchus for Sagittarius, 18 December 2026, 13:04 UTC",
   "utc": "2026-12-18T13:04Z", "constellations": ["Oph", "Sgr"], "scope": "geocentric, IAU boundaries",
   "source": "engine almanac.ingresses", "status": "computed"}
 ],
 "codex": [
  {"key": "Oph", "name": "Ophiuchus", "image": "the Serpent-Bearer",
   "meaning": "Healing and the knowledge of poisons; the passage the twelve forgot."}
 ]
}
```

- `status`: `computed` (the engine), `published` (an authoritative table), or `observed`.
- `source`: the engine function, or the name of the authoritative table or institution. It lives here only; the reading never names it.
- Add a local fact with its place and IANA timezone in `scope`, and local times in `claim`, e.g. "Saturn sets 01:50 America/Chicago". The check accepts a clock time only if it appears in a fact.
- `codex`: copy `codex.CONSTELLATIONS[key]` unchanged. The image is its index 0 and the meaning its index 2. Body, angle and sector meanings come from `codex.BODIES`, `codex.ANGLES` and `codex.SECTORS`; record any you use as an extra entry, with `key` set to the body or term.

## Markers

`[[sky]]`, `[[codex]]` and `[[reflection]]` stand before each run of sentences of that layer. A paragraph may change layer as often as the prose needs. Every reading paragraph begins with a marker. The title, the subtitle and the version line carry none.

```
[[sky]] The Sun spends the first eighteen days of the month in Ophiuchus, and crosses into Sagittarius on 18 December at 13:04 UTC. [[codex]] The Serpent-Bearer carries healing and the knowledge of poisons; the Archer, aim and meaning. [[reflection]] What would it take to carry care into direction?
```

## What the check proves

`python -m aeonheliacal.outlook check outlooks/<slug>` passes only if:

- **Title:** the first line is `Aeonometry outlook reading for **<label>**`, and the label matches the ledger.
- **Version line:** the last line is `Computed with aeonheliacal <version> · <day Month year>`, and the version matches the ledger.
- **Subtitle:** a plain line with no markers. Every constellation it names has a Codex entry.
- **Markers:** every reading paragraph is fully under markers.
- **Numbers and times:** every number is in the ledger, allowing for its written rounding, and every clock time (HH:MM) is in a fact.
- **Sky sentences:** every constellation they name appears in a fact.
- **Codex sentences:** every constellation they name has a Codex entry.
- **Forbidden content:** no banned phrases, no predictions, no links, no citations, no italics, and no bold outside the title.

It cannot prove that a sentence's claim follows from its facts, that dates fall inside the period, or that a hemisphere or local statement is scoped correctly. Read for those yourself. Never claim a pass you did not run.
