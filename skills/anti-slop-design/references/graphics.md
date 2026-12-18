# Graphics, social, diagrams and email

For everything visual that is not a screen, a deck, a document or a spreadsheet: social images, link preview cards, banners, posters, ads, infographics, diagrams, illustrations made in code, and HTML email. The universal floor applies in full; colors and fonts come from the brand or project tokens.

## Social images, cards and banners

| Format | Size |
| --- | --- |
| Link preview (Open Graph) | 1200 x 630 |
| LinkedIn post | 1200 x 627 or 1080 x 1080 |
| LinkedIn or Instagram portrait | 1080 x 1350 |
| Story, reel cover | 1080 x 1920 |
| Presentation-style banner | 1920 x 1080 |

- One message of about eight words or fewer, readable at feed size: text at least about 5% of the image height, high contrast, never over a busy part of a picture.
- Safe margins of about 10% on every side; platforms crop and overlay buttons.
- The picture is real (the product, the people, the place) or there is none; type on a calm brand surface beats a generic image. Generated imagery follows [visuals.md](visuals.md).
- Logo small and in one corner, not centered and glowing.
- Export at the exact size (or 2x), PNG for type and flat color, JPG or WebP for photos, under about 1 MB.
- Tells: purple-blue gradient backgrounds, glowing orbs, 3D chrome text, robot or brain imagery for anything AI, emoji, five fonts, `NEW!` bursts, stock smiles.

## Posters, ads and print

- One focal element, one headline, one action, generous margins; type sized for the viewing distance.
- Print: CMYK or the printer's profile, 3 mm bleed, text at least 5 mm inside the trim, 300 dpi images, fonts outlined or embedded.

## Diagrams and infographics

- Prefer an editable source (SVG, a diagram tool, or HTML and CSS) over a flat image.
- Elements on a grid, one line weight, one corner radius, one shape per kind of thing, labels in sentence case inside or right beside their element.
- Arrows only where something flows, all in one style; no crossing lines where a rearrangement avoids them.
- At most about seven elements per view; a bigger system is split into an overview and details.
- Color only for meaning (the one path that matters in the accent, the rest neutral). No 3D, no isometric blocks, no gradients, no icons in colored circles, no drop shadows.
- An infographic is a chart with context: one finding, the data honest per [data-viz.md](data-viz.md), the source at the bottom.

## Illustration in code

When drawing in SVG, canvas or CSS: a deliberate, limited style tied to the direction (one stroke weight, a palette from the tokens), or no illustration at all. Never the generic blob people, floating cubes, sparkles and wavy dividers that every generator produces. The deletion test from [visuals.md](visuals.md) applies.

## HTML email

- 600 to 640 px wide, table-based layout, styles inlined: email clients require it, so inline colors and fonts are the exception to the token floor here (keep them consistent with the brand tokens anyway).
- System or web-safe font stacks with the brand face first; it often will not load.
- One message and one primary action, as a real button (bulletproof button markup), not an image of a button. Never an image-only email.
- Alt text on every image; a written preheader; a plain-text alternative; works in dark mode (no dark text on transparent images, logos with a light outline or a version for each mode).
- Test in at least one dark-mode client and on a phone width.

## Check

- Lint SVG and HTML sources with `slopcheck.py`; email HTML is detected and judged with its inline-style exception.
- Render and look at the result at its real display size (a feed-sized thumbnail for social images, the phone width for email) before judging it at full size.
