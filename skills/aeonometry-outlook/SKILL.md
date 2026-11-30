---
name: aeonometry-outlook
description: Write or revise Aeonometry sky outlook readings for a day, week, month, quarter, season, year or custom range, from the Aeonometry engine (genezo13/aeonometry-engine), its Codex and the Night Assistant voice, checked against an evidence ledger. For Aeonometry editorial outlooks, not Microsoft Outlook.
---

# Aeonometry Outlook

Write a substantial, flowing outlook for the requested period from the `genezo13/aeonometry-engine` repository. The prose weaves measured astronomy, existing Codex meanings and reflection without visible labels. Behind it sits a tagged copy, sentence by sentence, checked by the engine against an evidence ledger. The publication copy is made from exactly the text that passed.

Read these before starting:
- [references/repository-guide.md](references/repository-guide.md): sources, terms, engine commands, computation limits.
- [references/ledger-and-check.md](references/ledger-and-check.md): the edition folder, ledger schema, markers and check.
- [references/period-writing.md](references/period-writing.md): resolving dates, scale, title, subtitle, prose, the December 2026 worked example.

## 1. Establish the edition

- Accept a day, week, month, quarter, season, year, or explicit range. Resolve the start, end and display label; interpret relative dates with the user's current date and timezone.
- Default: a global public edition in English, event times in UTC. Follow any supplied audience, language, place, length or format. Do not infer an observing city from the computer's timezone.
- Local directions, altitudes, rising and setting times need an explicit place and an IANA timezone. Ask only for missing information that changes the edition.
- A personal edition also needs a verified Sky Seal or birth data, and the person's stated focus. Keep the natal sky separate from the period; infer neither personality nor circumstances from placements.

## 2. Build the evidence

1. Use the current checkout of `genezo13/aeonometry-engine` or the connected GitHub tools. Read the applicable instructions and record the revision.
2. Read the current `README.md`, `aeonheliacal/brief.py`, `aeonheliacal/codex.py`, `aeonheliacal/outlook.py` and `outlooks/README.md`. Current source outranks this skill's references.
3. Start the ledger from the engine:
   `python -m aeonheliacal.outlook almanac <start> <end> "<label>" outlooks/<slug>`
   It computes the equinoxes and solstices, lunar phases, each body's constellation at the start, and every IAU boundary crossing of the Sun, Moon and planets in the period. It also adds the Codex entries for every constellation involved.
4. Add only what the period needs and the engine does not compute: meteor maxima, eclipses, local observing conditions, a place's sky from `aeonheliacal.live`. Each fact needs an id, claim, UTC time, scope, source and status. Sources stay in the ledger, never in the reading.
5. Add a Codex entry, from `codex.py` and unchanged, for every constellation the reading interprets.
6. Choose the developments that shape this period. Do not force every body, angle, Order or subdivision into it.

## 3. Write the tagged copy

Write `outlooks/<slug>/outlook.tagged.md`:

```
Aeonometry outlook reading for **<period label>**

<subtitle: one plain line, no markers, no italics>

[[sky]] <measured sentences> [[codex]] <meaning from the Codex> [[reflection]] <a question or open invitation> …

…

Computed with aeonheliacal <engine version> · <day Month year>
```

- Put a marker before every run of sentences of one layer. Markers may change mid-paragraph, so the prose can move from sky to meaning to reflection naturally.
- Sky: only what the ledger holds. Codex: only meanings from the ledger's Codex entries. Reflection: questions or invitations that leave the choice with the reader.
- The last line, the version line, names the engine version from the ledger and the day the edition was computed.

## 4. Presentation and voice

- **Title:** exactly one line, `Aeonometry outlook reading for **<period label>**`. Only the period is bold. Nothing in the edition is italic: the brand's type rule is that nothing is italic.
- **Subtitle:** a short line on the next paragraph naming this edition's movement or image, grounded in its ledger and Codex. Do not reuse another edition's subtitle.
- **Opening:** begin with an image or an observation, not by repeating the period's name.
- **Voice:** the Night Assistant. Warm, observant and precise, with concrete detail, varied rhythm and restrained imagery. No flat summaries, no generic year-end or self-help language.
- **Continuous prose:** no visible Sky, Codex or Reflection labels, no event tables, no bullet calendars, no lists of questions. Weave dates and observing chances into sentences, with UTC or local clock labels beside exact times. Use headings only when asked for, or for a long annual edition.
- **No links and no citations,** in any form: no URLs, no source names given as references, no footnotes, no "according to", no source appendix, no method notes, no repository hashes. The version line is the only technical line.
- **No stock disclaimer** that the meanings are symbolic or not causal. The layers keep that boundary. Communicate material observing limits naturally where they matter.
- **Reflection** belongs inside the narrative: a few well-earned questions or concrete invitations, not an exercise after every passage. Add no closing verse unless asked; a lyrical prose ending is fine.
- **Never** suggest the sky causes personal outcomes, and never make health, relationship, financial or personality judgments. Add new symbolism only when expressly asked, and mark it as new.
- **Wording:** future astronomical events are "expected" or "computed". Avoid "destiny", "fate", "fated", "doomed", "you will", "will happen", "is meant to", "lucky day", "unlucky", "the stars say". Do not transplant the natal closing about "where you began".

## 5. Check and deliver

1. Run `python -m aeonheliacal.outlook check outlooks/<slug>`. Fix every error and re-run until it passes. A pass writes `outlook.md`, the publication copy.
2. Then read it twice yourself: once for facts against the ledger (scope, chronology, period boundaries, hemisphere wording, local versus global), and once for voice. The check proves numbers, times, names and form; it cannot prove that a sentence's claim follows from its facts.
3. Keep IAU regions distinct from equal tropical signs. Keep Ophiuchus, and keep asterisms distinct from constellations.
4. Deliver the publication copy, `outlook.md`, complete with title, subtitle and version line, in the requested destination and format. Report the check result in one line outside the copy. Do not publish, post, deploy or email unless asked.

## Example requests

- "Write the global December 2026 outlook."
- "Write an Aeonometry outlook for 30 November to 6 December 2026."
- "Write the 2027 annual outlook."
- "Write a southern-hemisphere outlook for the December solstice to the March equinox."
- "Revise this outlook against the current repository, keeping its voice."
