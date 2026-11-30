# Outlooks

One folder per edition, named by its period: `2026-12`, `2026-W49`, `2027-Q1`, `2027`, `2026-12-21_2027-03-20`.

| File | What it holds |
| --- | --- |
| `ledger.json` | The evidence. `edition` (label, start, end, scope, timezone, language), `engine` (version, revision, computed), `facts` (id, claim, utc, scope, source, status), `codex` (key, name, image, meaning) |
| `outlook.tagged.md` | The reading with `[[sky]]`, `[[codex]]` and `[[reflection]]` before each run of sentences |
| `outlook.md` | The publication copy, written by the check: the same words without the markers |

Start a ledger from the engine, add any researched facts, write the tagged copy, then check:

```
python -m aeonheliacal.outlook almanac 2026-12-01 2027-01-01 "December 2026" outlooks/2026-12
python -m aeonheliacal.outlook check outlooks/2026-12
```

The check passes only if: the title and the last line (`Computed with aeonheliacal <version> · <date>`) are present and match the ledger; every sentence of the reading sits under a marker; every number and clock time is in the ledger; every constellation in a sky sentence appears in a fact and every constellation in a Codex sentence has a Codex entry; there are no banned phrases, predictions, links, citations, italics, or bold outside the title.
