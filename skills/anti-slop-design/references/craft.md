# Craft

The rules for every screen, slide and page, grouped as nine passes. When unslopping, run them in this order and finish a pass across the whole piece before starting the next. When building, they are simply the rules the work must meet. They are written in screen units; in another medium, use that medium's units and values from its reference (decks, documents, spreadsheets, graphics), and skip what cannot apply there (hover, focus, scroll). Exact screen values live in [tokens.md](tokens.md).

Spacing comes first because everything reads differently once the rhythm is right. Copy comes before type and layout because the length of a headline decides its size and where it sits. Visuals and motion come last because they should fit a screen that already works without them.

## 1. Spacing

- Everything sits on a 4px grid. 2px only for nudges inside small controls; an odd value that exactly centers something stays. Replace one-off values like `mt-[13px]` or `py-[11px]`.
- Same thing, same size. All rows in a list share one height and gap; all cards in a row share one padding.
- Space shows grouping. Space inside a group is smaller than space between groups. **Test:** remove every border in your head. If you cannot name the groups from spacing alone, the gaps are too uniform.
- Space before containment. Grouping by space comes before adding a card, a border or a background. A card is for a self-contained widget or a hard boundary, never the default wrapper.
- Things line up on one content line. Icons in one column, labels on one line, numbers right-aligned in one column. **Test:** draw one vertical line down the left of a region; every label touches it, only hover and selected backgrounds cross it.
- Space above a heading is at least twice the space below it, so the heading belongs to what follows.
- Padding follows density: compact panels and sidebars around 16, cards 20 to 24, page edges 24 to 32. Landing cards 32 to 40.
- Navigation is the densest part of an app and where spacing breaks most often: rows 32 to 36, gaps 2 to 4, section labels 24 above and 8 below. Measure it after the pass.
- An empty-looking page is fixed with bigger elements, never with smaller gaps. Space is earned by mass.

## 2. Color

- One neutral ramp, tinted toward the world from the direction. Background, surfaces, borders and text all come from it. Every color is a token; no literal hex, and no `#000` or `#fff`, past the token block.
- Apps and dashboards keep surfaces neutral; the content carries the color. A screen whose background reads as orange, brown, blue or green has gone too far. Landing pages may tint further toward the world.
- Three text roles (primary, secondary, muted), not ten slightly different lavenders. Never grey text on a colored surface; use a shade of that surface's own hue or the on-color token.
- In the chrome, one accent, used rarely: the primary action, the selection, the one number that matters. It covers under 5% of any viewport. A larger color presence is allowed only as a declared posture (one color carries 30 to 60% of the surface, or the surface is the color) written in the direction.
- The moments are the exception. Inside them color can be rich (several hues in a chart, an object with real materials, an image with its own light) as long as each color means something.
- A real brand color becomes the accent and leaves the surfaces. Otherwise take the accent from the world, not from the category: blue for software and green for health are already spent, and so are the framework's stock swatches (Tailwind `indigo-500`, `violet-600`, `slate-900` used as-is).
- Also spent: near-black with one neon accent; a pale ground with one timid accent; cream paper with a high-contrast serif and a terracotta accent. Use one only when the direction argues for it.
- Contrast: text 4.5:1 (body ideally 7:1). Accent with text on it reaches 4.5:1, or darken it, or use dark text. The cue that identifies a control or state needs 3:1 (see the suppression test in [states.md](states.md)).
- Semantic colors only carry meaning and are toned to sit inside the palette. Never red and green as the only signal; pair them with an icon, a sign or a word.
- Remove hue-to-hue gradients on surfaces, gradient text, colored glows and colored shadows, radial washes and blobs behind content, neon borders. A gradient is allowed only as a small tone shift inside one neutral, or a sparkline fade.
- Borders are hairlines: the primary text color at 6 to 10%. On dark themes depth comes from surface steps and hairlines, not shadows.
- Theme the browser surfaces too: `::selection`, `caret-color`, `scrollbar-color`, `color-scheme`.

## 3. Icons

- Every emoji used as an icon, bullet or label decoration becomes a line icon from one set (the project's, else lucide), or nothing.
- One stroke everywhere (1.5), sizes by role from [tokens.md](tokens.md) on the set's grid, never scaled to odd sizes.
- Icons take the color of their text role. Never their own colors, never inside a colored circle or tile.
- Fixed icon box width and a fixed 8 to 10 gap to the label, so labels align.
- Most section headings, stat cards and feature titles get no icon. Before adding an icon, look at the whole container: if the neighbours already have one, it is confetti.
- A decorative icon always sits next to text and is `aria-hidden`. An icon-only button has an accessible name.
- Categories that need color get a small status dot only when the dot means a state; never decorative dots.

## 4. Copy and fit

This pass covers what the layout decides: length, fit, and what surrounds the words.

- **Instead of an eyebrow** above a heading: nothing (a heading that announces itself), a lead-in sentence after it, a rule or a change of surface between sections, a caption below, or one large numeral used once per page. Never a smaller label restyled to dodge the rule.
- Budgets on landing pages: hero headline 7 words or fewer (50 characters), one supporting sentence of 12 words or fewer, section heads 6 words or fewer, paragraphs two short sentences, lists 4 items, tables 5 rows, about 80 words per screen and 450 per page. **Check:** read only the headings and the hero. If they tell the story, the length is right.
- Headlines, labels, buttons and captions end without a period. Only paragraphs keep theirs.
- Mock data in a prototype looks real: plausible numbers, names and dates, never `[X]`, `123,456`, `John Doe` or `Acme`. In anything a client will see, mark sample data as sample data.
- Badges like `PRO`, `New`, `Beta` go unless the product truly needs them, and then they are quiet text. Badges are for counts and enumerated states only.

## 5. Type

- Choose type for the character in the direction ([tokens.md](tokens.md) has families and the faces nobody chose). Keep the project's font when it is part of a real brand.
- A few sizes from a scale, generated from a base and a ratio (1.125 to 1.2 for apps, about 1.25 for landing pages). Weights: 400 and 500 in apps, 600 for rare emphasis.
- Hierarchy comes from size and color, not from weight and not from ever smaller text. The hero head is about 1.5x the section head; the section head about 2x the item title. On a landing page at 1440, a section h2 under 40px is the most common reason a page looks unfinished.
- Sentence case everywhere. No labels in tracked capitals or small caps: labels, captions, table heads, tags and nav links are the body face, a step smaller, untracked.
- One style per heading: never one italic word inside a roman heading, and never one word picked out by color, weight or highlight.
- Small text never gets negative letter spacing. Tight tracking is only for large display text.
- Numbers use `tabular-nums` and one format across the screen.
- No italic for emphasis in the interface. No running text under 12px, no functional text under 11px, no prose line height under 1.3.
- `font-synthesis: none`, and a non-breaking space inside number and unit pairs.

## 6. Layout

Keep the sections and their order when unslopping; inside a section, alignment and proportions may change. The numbers and patterns for landing pages, app screens and components are in [layout.md](layout.md). The rules that apply everywhere:

- Frame first. Pick the shell and give each region a width budget before writing content. Content-first layouts drift into a padded column of cards.
- Records render as rows (a table or a list), never one card per record.
- One lead element and one primary action per region. Never two filled buttons side by side.
- Everything stacked and centered is the template default. Long headlines align left; centered text works for one or two short lines. Never more centered heading groups than left-aligned ones.
- The first screen is composed as a whole: no dead band of nothing under the hero, no content stopping above an empty half.
- On small screens everything stacks in reading order. A dense preview gets simpler, not zoomed down. Nothing goes below 11px. Clickable text never wraps.

## 7. Details

- Nested radius: inner = outer - padding, never below 4. Not everything is a pill. Accents follow the geometry: no thick colored side stripe on a rounded card.
- One edge language per surface: a border or a shadow, never both at full strength (never a border plus a wide soft shadow). Elevation by what a surface covers: cards in flow get none. No card inside a card. No white cards on a tinted page.
- Counts and meta become quiet text, often mono and muted, instead of glowing pills. Keyboard shortcuts become small keycaps.
- At most two button sizes on a screen. Inputs match the height of the button beside them. Delete uses the secondary style, not a red filled button, until the confirm step.
- Pricing: emphasise a tier with its button and one word, never a different card color. Buttons align at the bottom across tiers.
- Tables: sentence-case heads that never wrap, horizontal rules only, no outer border or card around them, figures right-aligned in tabular numerals.
- Features and metadata are a `<dl>`, not a grid of icon cards.
- No orphan item alone on a grid's last row; logo rows split evenly.
- Active state is a small surface step with a hairline highlight, not a gradient with a glow. Hover and pressed are translucent overlays on the existing fill (5% and 10%).
- The logo is the product name in the main family plus a simple mark if there is one. No gradient wordmark, no sparkle tile, no glossy orb. Never redraw a real logo.
- The signature detail from the direction appears where it belongs and nowhere else.
- Charts follow [data-viz.md](data-viz.md). Forms, states and controls follow [states.md](states.md).

## 8. Visuals

- Decorative filler goes: glossy blobs, orbs, nebulas, floating cubes, glowing grids, holographic brains, robots, stock illustrations (unDraw, Humaaans), isometric scenes, empty gradient boxes, grids or stripes over nothing.
- **Deletion test:** remove the picture. If the page loses no fact, cut it.
- Show the real thing: the client's material, screenshots of the real product, the product built in code at full fidelity, or one generated scene from the world. Priority and recipes are in [visuals.md](visuals.md); read it before this pass.
- Dashboards and app screens almost never need images. Their moments come from the product: a chart drawn with care, figures set beautifully, real content, a status that feels alive.

## 9. Motion

- Motion has a job or it is cut. Ask: what would be lost if this were instant?
- Remove motion that loops for no reason (`animate-pulse` or `animate-ping` on things that are not live, shimmer on headings, breathing glows, floating elements, parallax), `transition-all`, bouncy springs, `hover:scale` on cards and anything that moves more than a few pixels on hover. No images that zoom on hover.
- Keep motion that explains: a hover is a quick color or surface change, a press is a tiny scale down, a menu fades and rises a few pixels from its trigger, a changed number tweens.
- Transition `color`, `background-color`, `border-color`, `opacity` and `transform`, named explicitly. Never animate `width`, `height`, `top`, `left`, margins, paddings or large blurs.
- One easing curve and a few durations from the tokens. At most three motion primitives per page.
- At most one entrance on load: a short fade and rise for the main content with a small stagger. Content is visible by default; a reveal hides content only under a `.js` class, so nothing is invisible when scripts fail.
- Any loop longer than 5 seconds has a visible pause control and pauses off-screen, on hover and on focus.
- Every animation has a `prefers-reduced-motion: reduce` fallback: no travel, at most a 200ms cross-fade.

## Do not

- Rename the product, change what it does, or drop features, content or section order unless asked. Placeholder content that means nothing may be replaced with content that does.
- Replace removed decoration with new decoration, or swap one trend for another (glass, grain, noise, neon, bento grids, aurora, beams, spotlight).
- Invent features, claims, data, logos, quotes or metrics.
- Fall back to the same look for every product. The direction decides the palette tint, type and visual, not habit.

---

Adapted from unslop by Damir Sokolovsky ([@heydamir](https://x.com/heydamir), CC BY 4.0), Hallmark by Together AI (MIT) and Astryx by Meta (MIT). Changes: merged into one rule set, reconciled, Alster defaults added. See CREDITS.md.
