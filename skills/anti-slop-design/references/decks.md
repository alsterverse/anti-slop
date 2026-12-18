# Presentations

For slide decks in any tool or format: PPTX (pptxgenjs, python-pptx, PowerPoint), Google Slides, Keynote, HTML slides, and decks exported to PDF. The universal floor and [craft.md](craft.md) apply; this file adds what is specific to slides. For PPTX, also read [office.md](office.md): fonts that survive on the client's machine, language, title placeholders and native charts. For file mechanics, use the format's own skill if one is installed (pptx, pdf); this file decides the design.

## Decks in the sender's own framework

A deck a company sends as itself, when its brand skill has a deck framework, is built in that framework: its grid, page types, label, footer, type and colors replace the layout, type and color guidance in this file. The storyline rules below still apply inside those page types: action titles, the ghost deck test, one idea per page, the answer early, a source under every number. A client-branded deck follows this file with the client's template.

## Decide the kind of deck first

- **Presented** (someone talks over it): few words, big type, one point per slide, the talk lives in the speaker notes.
- **Reading deck** (sent as PDF and read alone, the consulting default): more text is allowed, but it is structured, sourced and still one point per slide.

Write which one it is in the direction. Most slop comes from a reading deck's density in a presented deck's layout, or the reverse.

## Storyline before slides

- **Action titles.** Every slide title is a full sentence that states the slide's conclusion, at most two lines (about 15 words): `Delivery time has grown by 3 days since Q2`, not `Delivery time` or `Analysis`.
- **Ghost deck test.** Write all the action titles first, in order, before designing a single slide. Read them alone: they must tell the whole argument (situation, complication, answer). If they do not, fix the story, not the slides.
- The deck opens with the answer: the recommendation or the main finding on slide 2 or 3, then the support. Not a history of the project.
- One idea per slide. A slide that needs two titles is two slides.
- Each slide has one visual that proves its title: a chart, a diagram, a table, a screenshot, a photo of the real thing. If nothing proves the title, the title is an opinion; say so or find the evidence.

## Layout and system

- Build from the slide master or theme: theme colors, theme fonts (heading and body), and a small set of layouts. No ad-hoc colors or fonts on individual slides. A client template (`.potx`, a branded master) is the locked system and wins over this skill's defaults, not over the floor.
- 16:9 unless the client's template says otherwise. A margin of at least 5% of the width on every side; a 12-column grid with fixed gutters.
- The title, body, source line and page number sit in the same position on every slide. Flipping between slides must not make anything jump.
- Left-aligned text. Centered only for a short statement slide or a cover.
- Slide numbers on every content slide. A source line under every chart and every number that came from somewhere: `Source: Statistics Sweden, 2025`.

## Type

| Use | Presented | Reading deck |
| --- | --- | --- |
| Action title | 28 to 40 pt | 20 to 28 pt |
| Body | 18 to 24 pt, never under 14 | 12 to 16 pt |
| Chart labels, table text | 14 to 18 pt | 10 to 12 pt |
| Source, footnote, page number | 9 to 10 pt | 8 to 9 pt |

- Two families at most, set through the theme fonts. Size and color carry hierarchy; bold only for the few words that must jump out, never whole paragraphs.
- Sentence case for titles and labels. No Title Case, no tracked capitals, no small caps kicker above the title.
- A **section tracker** (the section's name small above or beside the title, in the same place on every slide of the section) is navigation, not an eyebrow, and is allowed in long consulting decks: sentence case, untracked, the muted text color, never a pill.
- Body text: about 40 words or fewer on a presented slide, about 100 or fewer on a reading slide. Bullets: at most five per slide, one level deep, parallel grammar, no full stops on fragments.
- If text has to shrink to fit (auto-fit), there is too much text. Cut it, never shrink it.

## Color and visuals

- Neutral background (white or a near-white tint, or a dark neutral for a presented deck in a dark room), one accent for the point, status colors only for meaning.
- Charts follow [data-viz.md](data-viz.md): the action title says what the chart shows, the one series that matters is in the accent, everything else is grey, labels sit on the data, no legend when direct labels fit, no 3D, no pie or donut, no gridline clutter.
- Diagrams: boxes on the grid, one line weight, one corner radius, arrows only where something flows, labels in sentence case, at most about seven elements per view. No 3D, no gradient boxes, no isometric scenes, no icons in colored circles.
- Pictures follow [visuals.md](visuals.md): the client's real material, a real screenshot, or nothing. No stock handshake, skyline, lightbulb or puzzle pieces.
- Tables: horizontal rules only, header row in the body face in bold or the secondary color, numbers right-aligned with tabular figures, units in the header.

## Slide tells

- `Agenda`, `Tack!`, `Thank you`, `Frågor?` and `Q&A` slides as filler. An agenda earns its place only in a long deck, as a tracker that recurs between sections. The last slide is the recommendation or the next steps, with owners and dates.
- A cover with a purple-blue gradient, a stock photo or a glowing abstract shape. A cover is the client's name, the deck's promise as a title, the date and the sender.
- Every slide a title plus three bullets with an icon each; three-column icon grids of vague benefits.
- Emoji or clip-art icons as bullets; WordArt; drop shadows and glows on text or shapes; gradient fills on shapes.
- Every slide centered; titles that move between slides; five fonts; random accent colors per slide.
- Fly-in, bounce and spin animations and transitions. None, or one quiet fade used consistently.
- `Executive summary` that summarizes nothing; `Key takeaways` restating the titles; titles that state no conclusion (`Unlocking growth through AI-driven synergies`).
- Numbers without a source; charts without units or periods; invented benchmarks.

## Check

- Run `slopcheck.py` on the `.pptx` (and on the generator script while building).
- Render every slide to images (`scripts/render.py deck.pptx`) and look at them in order at thumbnail size: the rhythm, the alignment between slides and the one-point-per-slide rule show up there. Then at full size for detail.
- Read the titles alone (ghost deck test) one more time on the finished deck.
- The fresh-context reviewer gets the slide images, the direction and the kind of deck.
