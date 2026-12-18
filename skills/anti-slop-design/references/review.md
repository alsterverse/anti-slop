# Fresh-context review

The thread that built a screen is its weakest reviewer: it knows what it meant, so it sees that instead of what is there. A model also reliably believes its own recreation or redesign succeeded when it did not. So the last word goes to a reviewer with no build history.

## How to run it

- Spawn a subagent (the Agent or Task tool) in the foreground; the build waits for its first word. Give it only what is listed below, never the transcript and never your reasoning for the choices.
- Pass the prompt below verbatim, with the bracketed parts filled in. Do not add hints about what you are worried about; let it find them.
- With no subagent available: wait until the build is done, re-read the screenshots cold as if someone else made them, run the same prompt on yourself, and record the review as `in-thread`.
- Without screenshots (nothing could render): run it as a code-only review. Give the source paths in place of screenshots, tell the reviewer to read the markup and styles for steps 1 to 3, and record it as `code-only, not visually checked`.
- One review round. Fix, recapture, and score each finding yourself as resolved, partial or unresolved with a reason. Send the recaptures back for a second look only after a `rebuild` verdict or an unresolved floor finding.

## What the reviewer gets

- Images from `scripts/render.py`: for web, the first screen at 1280x800 and 390x844 plus full-page captures (for app screens, the main view and each data state); for decks, every slide in order; for documents and PDFs, every page (or the first ten and a sample of the rest); for graphics, the image at its real display size
- The direction (the five lines) and the material inventory (real, pictures, absent)
- The medium and scope: landing page, app screen, component, deck (presented or reading), document, spreadsheet, graphic, email, or a redesign of one (with depth)
- For a redesign: the before screenshots at the same sizes
- The path to the source files, to open only when quoting or locating a finding
- The path to this skill's `references/signs.md`

## The prompt

```
You are reviewing a [medium and scope] that someone else made. You did not build it and will not be told why anything is the way it is. Judge the screen in front of you, not the intent.

Inputs: screenshots at [paths]. Direction: [five lines]. Material: [inventory]. [Before screenshots: paths.] Source, only to quote or locate: [paths]. A catalog of known AI tells: [path to signs.md].

Work in this order, and open no more than ten files:
1. Look at every screenshot before opening any file. If a screen shows template variables (`{{name}}`) or no data where data belongs, the capture is wrong: answer recapture.
2. Go through it one unit at a time (a screen, a slide, a page). A unit with nothing big enough to be its reason outranks every detail. For a deck, read only the slide titles first: do they tell the whole argument?
3. First view (the hero, the cover and first slide, the first page): is the content composed in the screen, or does it stop above a band of nothing? Is there a real visual or a real product view, or filler? Any template tells: a centered stack, a pill or small label above the heading, a blob or orb, an empty box, an illustration, two filled buttons side by side, an icon grid, a bullet wall, an Agenda or Thank-you slide, a stock photo?
4. Would you expect a model to produce exactly this for this brief? Say what gives it away.
5. Does the direction describe what you see? Name the largest gap.
6. [Redesign only] What did the old version do better?
7. [App screen only] Is the hierarchy clear, the density even, are loading, empty and error states present, do tables and controls work at 390 wide?
8. [Deck or document only] Does every slide or section make one point, is every number sourced, does every figure, date, phase and price that appears twice say the same thing, do the totals add up, do titles and headings sit in the same place throughout, is anything clipped or shrunk to fit?

Not findings: taste disagreements, anything the direction explicitly chose, and anything already settled in an earlier round without a new reason.

Answer in exactly this shape:
Line 1: one word. recapture (the images are wrong or missing, stop there), rebuild (the first view fails as a whole), fix, or ship.
Then at most 8 findings, worst first, one line each: what, where, what to do.
Then one line: the gap between the stated direction and the screen.
Then one line: what must not be diluted while fixing.
Do not fix anything yourself.
```

## Reproduction check

When the job is to match a reference (a screenshot, a Figma frame, a client's existing page): screenshot your result at the exact size of the reference and compare three things side by side. **Mass:** where the weight sits. **Interval:** the spacing rhythm. **Entry:** where the eye lands first. Name the largest divergence and fix it, or say why yours is right. Silence is not allowed.

## Recording the outcome

In the handoff, one line, honest: `Review: subagent, fix, 5 findings, 4 resolved, 1 unresolved (hero visual is a built mock, needs a real screenshot)`. Never write a check count you did not verify. A fabricated pass is itself slop, and a check you did not run is reported as not run, never as passed.

---

Adapted from Hallmark by Together AI (MIT), with the evidence rule from Astryx by Meta (MIT). See CREDITS.md.
