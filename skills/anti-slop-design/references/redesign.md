# Unslop and redesign

For work that already exists: a screen, a site, a deck, a document, a workbook, a graphic. Only when the user asked for the look to change (unslop, polish, clean up, redesign, make it not look AI-made). Any other change to an existing app, like adding a feature, follows the project's own system as it is; the floor still applies to the new code.

## Get the screen

- **Code in the project:** find the files that render it, run it, screenshot it at the widths in SKILL.md.
- **Only a live URL:** save the page as static HTML (with Playwright if available: load, scroll to the bottom so lazy content loads, save the DOM with inlined styles, plus a full-page screenshot of the live page). Work on a copy. Script-drawn backgrounds do not survive; describe them from the live screenshot. The result is a redesigned page in code that the user hands to whoever owns the site; say that in the report.
- **Only a screenshot:** rebuild it as one static HTML file that matches closely, and treat that as the original.
- **A deck, document, workbook or PDF:** work on a copy of the file, never the original. Render it with `scripts/render.py` before touching it, so the before images exist.

## Inventory before touching anything

Unslop only; an audit skips this.


Record what must survive. For code: every link and its `href`, every form, field and `name`, every event handler, every `id`, `key` and `data-testid`, every selector the code queries, every heading, every figure, price, claim and quote. For a deck: every slide's point, every number and its source, the speaker notes, links and the order. For a document: every heading, figure, table, reference, footnote and number. For a workbook: every formula, named range, input and output. Keep it as a list in the working notes; it is checked at the end.

Check that the git tree is clean. If it is not, say so in the stop message below and suggest committing or stashing; never do it for them.

## Read it

Look at the screenshots before reading the linter output, so the linter does not write the verdict. Then write a four-line read:

1. What the page is for
2. What works and stays (at least one thing)
3. What reads as generated
4. What is broken

Then the audit: go through [signs.md](signs.md) and run `slopcheck.py`, and list every sign with where it lives, one line each.

## Audit

An audit stops after the read and the audit list and edits nothing. Report findings grouped by tier (FAIL, REFLEX, WARN, then the signs only eyes can see), each with file:line, the fix, and the lightest depth that would settle it (polish, restyle or full). For a folder with many routes, audit the three to five most-used screens, name them, and list the rest as not inspected.

## Decide the depth

Read the audit honestly before planning. Depths are never blended.

- **Heavy slop** (many signs across color, type, icons and copy): **full**. Run every pass in [craft.md](craft.md). Content and wiring stay; system and layout may change.
- **Mostly designed, a few signs left:** **polish**. Fix only what the audit found. Take the direction from the existing brand instead of inventing one; keep palette, type, layout and visuals. Bigger ideas (a missing moment, a hero scene) go in the report as suggestions, never smuggled in.
- **The user says "keep the layout":** **restyle**. Tokens, color, type, icons, copy fit and details change; structure and section order do not.
- **No slop:** say so plainly and suggest two or three small refinements with exact values. Apply them only if the user agrees. Never change a good screen just to make it different.

## Direction, then stop

Write the direction (SKILL.md § Direction). Show the read, the audit, the depth and the direction to the user, and wait for an answer before editing, since a changed direction means redoing everything. Use the question tool if there is one. Skip the wait only when the user already said to just do it.

For a full redesign, the same message also shows a short plan: which files will be edited, created and deleted. Nothing is deleted without that plan approved. This is the only stop.

## What a redesign keeps

- **Content:** every fact, claim, price and quote. Existing figures are carried over and listed for the owner to verify, never silently changed.
- **Wiring:** every link, form, handler, id, `name`, `key`, `href` and test hook.
- **Files:** nothing deleted without an approved plan. Never edit a test to make the redesign pass.
- **Brand:** read from the project's files (logo, tokens, fonts). A framework default or Inter is not a brand. A violet-to-blue gradient or a sparkle in the logo tile is not a brand unless the user says it is. Never redraw a real logo; when the logo itself is slop (an emoji, a sparkle in a gradient tile), offer a flat version: the wordmark alone in the new type, or a simple glyph in one solid color.
- **Words,** as they are: this is a redesign of the look. The one exception is an eyebrow, which is folded into its heading, not just deleted. Legal and consent text is never reworded. Show every reworded line before and after in the report.
- **The product name,** even when it has AI in it.

## After

- Diff the inventory: a missing link, form, field, handler or test hook is a FAIL; restore it. A missing heading, figure or id is a WARN: restore it or record it as dropped with a reason.
- Run the project's typecheck, build and tests.
- Run `slopcheck.py` and fix what it finds.
- Render again and compare before and after side by side at the same sizes.
- Fresh-context review with the before screenshots too ([review.md](review.md)); it also answers what the old page did better.

## Report

- The direction, the depth, and a few lines per pass about what changed
- The kept tally: `Kept 14/14 links, 5/5 fields, 3/3 handlers, 9/9 headings`
- Reworded lines, before and after
- Claims and figures the owner must verify
- Suggestions that were out of scope for the chosen depth
- Any image prompt written and the slot it belongs to

## Multi-page work

Propose locking the system (tokens, type, components) in a `design.md` at the project root. Once the user agrees, every page shares it and pages differ only in shape. With more than three pages, give each page to its own subagent with the locked system as input.

---

Adapted from Hallmark by Together AI (MIT) and unslop by Damir Sokolovsky (CC BY 4.0). See CREDITS.md.
