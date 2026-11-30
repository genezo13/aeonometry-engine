# Period writing guide

These formats and lengths are editorial defaults, not doctrine. Explicit instructions from the user override them.

## Resolve the interval

Use an inclusive range for readers and a half-open interval internally: the start is inclusive, the next boundary exclusive. Keep both the source timestamp and its displayed conversion. Check membership after converting, especially near midnight and across year boundaries.

- **Day:** the requested local calendar day for a local edition; the UTC day for a global one.
- **Week:** explicit dates first. Otherwise Monday to Sunday of the week containing the anchor date. "The next seven days" means that rolling span. Show both months or both years when the week crosses a boundary.
- **Month:** the full calendar month. December 2026 is `[2026-12-01T00:00Z, 2027-01-01T00:00Z)`.
- **Quarter:** calendar quarters unless fiscal quarters are specified; include the year.
- **Season:** follow the explicit dates, hemisphere and definition (astronomical or meteorological). A global edition can use the named equinox and solstice instants and describe both hemispheres. If "summer" alone leaves the dates uncertain, resolve them from context or ask one short question.
- **Year:** 1 January to 31 December unless another annual cycle is specified.
- **Custom:** keep the supplied endpoints. Ask only about ambiguities that change the interval.

Never silently substitute a month for another requested duration.

## Scale

Follow the period's actual pace. Sparse evidence is a reason to focus, not to invent. Suggested lengths when none is given:

- Day: 500–800 words.
- Week: 800–1,200.
- Month: 1,100–1,600.
- Quarter or season: 1,400–2,000.
- Year: 2,000–2,800.

Removing labels, citations or tables must never shrink a full reading into a summary.

- **Day or week:** follow the immediate sequence and a few subjects in depth.
- **Month:** a few connected passages through its changing sky.
- **Quarter or season:** the longer arc, with events kept in proportion.
- **Year:** the annual solar structure and the developments that matter. One lunar sequence cannot stand for a year, and twelve miniature monthly reports are not an annual reading. Quiet seasonal headings are allowed in a year.

## Title, subtitle, opening, version line

```
Aeonometry outlook reading for **December 2026**

From the Serpent-Bearer to the Archer
```

- **Title:** one line. Only the period label is bold; nothing is italic. Use normal spaces, never HTML entities. Adapt the label: `30 November–6 December 2026`, `Q1 2027`, `2027`, or a named seasonal or custom span. Add no separate date heading or duration line.
- **Subtitle:** a plain line naming this edition's movement, image or tension, and it must follow from the ledger. The example above fits December 2026 only.
- **Opening:** begin inside an experience: changing daylight, a measured passage of the sky, an observing moment. A global edition acknowledges both hemispheres wherever that changes the experience.
- **Version line:** the last line is `Computed with aeonheliacal <version> · <day Month year>`, matching the ledger. It is the only technical line in the edition.

## Sustain the prose

- Let an observation lead to its existing meaning, then let a human connection emerge. Vary the order and the paragraph lengths so this never becomes a formula.
- Keep each interpretation attached to its sky element.
- Choose dates for their role in the story and give them in full sentences.
- A meteor maximum is an expected window, not a guaranteed count. A solstice is one instant, lived as different seasons. A single planetary placement must not be stretched across a period it does not hold for.
- Use concrete human detail without claiming to know the reader's life. Reflection can be a question, an optional action or an image left open. Avoid chains of assignments, repeated "the month invites", cosmic commands, unsupported medical imagery and promises of transformation.
- End on a grounded scene or on continuing sky motion.
- For a narrow edit (title, subtitle or punctuation), keep the approved wording and do not rewrite the whole reading.

## Worked example: December 2026 (global)

The engine's almanac for `[2026-12-01, 2027-01-01)` gives these (UTC):

- The Sun is in Ophiuchus at the start and crosses into Sagittarius on 18 December at 13:04.
- Lunar phases: last quarter 1 December 06:09; new Moon 9 December 00:53; first quarter 17 December 05:43; full Moon 24 December 01:28; last quarter 30 December 19:00.
- December solstice: 21 December 20:51.

The Serpent-Bearer and the Archer meanings support a thread from careful handling toward deliberate direction; hence the subtitle. Northern winter is not a global experience: the same solstice is midsummer in the south. Research the Geminids' 2026 maximum and the Moon's interference with it before including them, and record them as published facts.

Recompute these for any real edition rather than copying them. They illustrate the method.

## Final review

Read once for facts and once for voice. Check that:

- the subtitle follows from the evidence;
- dates and samples keep their proper scope;
- Codex meanings sit on the right elements;
- the imagery adds no unsupported astronomy;
- nothing infers the reader's condition or predicts an outcome.

State any material gap briefly and naturally. Never claim complete verification, or a check you did not run.
