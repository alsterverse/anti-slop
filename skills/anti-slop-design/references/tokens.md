# Tokens

Starting values. When the project already has a working system (a `design.md`, a theme, Tailwind config, a component library), keep its values and only fix how they are used. These are starting points, not a house style: the direction moves them.

## Token skeleton

Declare every color, font, radius, shadow and duration once, named by role. Nothing literal past the token block. The `--color-*`, `--font-*`, `--radius-*`, `--shadow-*` and `--ease-*` prefixes work as plain CSS and as a Tailwind v4 `@theme` without collisions.

```css
:root {
  /* surfaces, low to high */
  --color-bg; --color-surface; --color-card; --color-popover; --color-raised;
  /* text and icons */
  --color-ink; --color-ink-secondary; --color-ink-muted; --color-ink-disabled; --color-on-accent;
  /* edges */
  --color-line;          /* hairline, ink at 6 to 10% */
  --color-line-control;  /* stronger, for inputs that need a 3:1 boundary */
  /* one accent */
  --color-accent; --color-accent-hover; --color-accent-muted;
  /* status, each with a muted surface */
  --color-positive; --color-positive-muted; --color-negative; --color-negative-muted; --color-warning; --color-warning-muted;
  /* interaction overlays, composited over whatever surface is below */
  --color-overlay-hover;   /* black 5% on light, white 5% on dark */
  --color-overlay-pressed; /* black 10% on light, white 10% on dark */
  /* type, radius, depth, motion */
  --font-ui; --font-display; --font-mono;
  --radius-inner; --radius-control; --radius-card; --radius-panel;
  --shadow-low; --shadow-med; --shadow-high;
  --ease-out; --ease-in; --dur-fast; --dur-medium; --dur-slow;
}
```

## The same system in other media

Every medium has a place for its tokens; use it instead of formatting element by element.

- **Decks:** the slide master and theme: theme colors (dark and light text, background, six accents, of which you use one or two), theme fonts (heading and body), and layouts for the few slide types you need. In pptxgenjs, define the palette and fonts as constants once and build slides from a master (`defineSlideMaster`).
- **Documents:** styles (Normal, Heading 1 to 3, List, Caption, Table) and the theme colors and fonts. In the docx library or python-docx, define the styles once at document creation.
- **Spreadsheets:** the workbook theme and named cell styles (input, header, total, output). In openpyxl or exceljs, define named styles once.
- **Graphics and PDF from code:** a constants file or object with the palette, fonts and spacing, imported everywhere.

Screen pixels to points: 1pt = 1.333px. The ramps, accent rules and contrast values in this file hold in every medium.

## Fitting into an existing system

A project that already has tokens keeps its names. Map the roles above onto them instead of adding a parallel set.

- **shadcn/ui:** background is `--background`, ink is `--foreground`, secondary and muted ink is `--muted-foreground`, cards are `--card`, hairlines are `--border`, the focus ring is `--ring`, and the accent role is `--primary` with `--primary-foreground`. shadcn's own `--accent` means a hover surface, not the accent; never put the brand color there.
- **Tailwind v4:** tokens go in `@theme` (or `@theme inline` when they point at CSS variables). `--text-*` is the font-size namespace, so never name color tokens `--text-*`. Custom `--spacing-<name>` tokens collide with sizing utilities; use the spacing scale instead. Base element styles go in `@layer base` or they outrank utilities.
- **Tailwind v3:** extend `theme.colors`, `fontFamily`, `borderRadius` and `boxShadow` in the config with the roles, pointing at CSS variables.
- New imports go after the last existing `@import`; an `@import` after a rule is silently dropped.

## Light and dark

Build one mode unless the user asks for both. When both:

- Every color token gets a light and a dark value (`light-dark()` or a `[data-theme]` block), with `color-scheme: light dark` set.
- Derive dark, never invert: tinted surfaces stepping up in lightness with elevation, the accent slightly less saturated and lighter, the same hue. Shadows off; depth from surface steps and hairlines. Body text may drop one weight step on dark.
- The saved choice is read before first paint, so the page never flashes the wrong mode. Never `filter: invert()` on images.

## Spacing

Scale: 2, 4, 8, 12, 16, 20, 24, 28, 32, 40, 48, 64, 80, 96, 128. Any multiple of 4 is fine; 2 only for nudges inside small controls; an odd value that exactly centers something stays.

- Inside a control: 4 to 12
- Related items, like rows in a list: 2 to 8 (tight gaps bind at 4 to 8)
- Groups, like a label and its list or two cards: 12 to 24 (generous gaps separate at 16 to 24)
- Sections: 32 to 64 in apps, 96 to 160 on landing pages at 1440 (varied, never all equal), 80 to 120 under 60rem
- Hero: 96 to 128 from the navigation to the headline on desktop, 48 to 64 on mobile

**Content line.** Text in a region starts on one vertical line. `container padding = content line - the component's own inset`. Text has no inset, so its container pads fully (16). Lists (about 8 of inset) and table cells (12 to 16) own the line, so their container pads 0. Only hover and selected backgrounds cross the line, bleeding to the edge. One padding value across a region's header, body and footer.

## Layout

- App shell: sidebar 240 to 280, content fluid with page padding 24 to 32, capped around 1440 to 1600. Top bar or page header 56 to 64.
- Navigation rows 32 to 36, gap 2 to 4, section labels 24 above and 8 below.
- Measure: text and forms capped at about 640 (65 to 75 characters for running text), mixed content at about 960. A short form keeps its 640 column inside a wide frame. Data views take the full width of their region.
- Landing container capped and centered: at 1920 the gutters grow, the measure and the grids do not.
- The main chart spans at least two thirds of the content width, 280 to 360 tall.

## Controls and density

| Density | Use | Control height | Row height |
| --- | --- | --- | --- |
| Compact | logs, monitors, large tables | 28 | 32 |
| Balanced | most tables, lists, forms | 32 | 36 |
| Spacious | settings, short high-stakes lists, touch | 36 to 40 | 40 to 44 |

- One control size per row. Mixed controls in a row share a baseline and an apparent height.
- Visual size and hit target are separate: a compact control can have a 44 hit area.
- Hero buttons 44 to 48 tall, navigation buttons 32 to 36, side padding 16 to 20.
- Primary on dark: an off-white from the ramp with dark text, or the accent. Primary on light: the primary text color as a fill with white text, or the accent. Secondary: the raised surface with a hairline. One primary per action group.

## Neutral ramps

Apps and dashboards use graphite, or a ramp just as grey, for every surface: people look at them for hours and the content carries the color. Landing pages pick the ramp whose tint matches the world: warm for paper, wood, food, craft and anything human; ink for night, sky, water and anything technical. Tinting your own: keep saturation very low, so no surface reads as a color on its own.

### Dark

| Role | Graphite | Warm | Ink |
| --- | --- | --- | --- |
| Deepest surface, like a sidebar | #0f0f10 | #12110f | #07080d |
| Page background | #141415 | #161513 | #0b0d14 |
| Card | #19191b | #1c1a18 | #11141c |
| Raised, like an active row or input | #232325 | #262421 | #1a1e28 |
| Hairline | primary text at 8% | primary text at 8% | primary text at 8% |
| Primary text | #ededed | #efe9de | #eef0f5 |
| Secondary text | #a1a1a6 | #aaa398 | #a3a9b8 |
| Muted text and icons | #8b8b91 | #928c82 | #7f879b |

### Light

| Role | Graphite | Warm | Ink |
| --- | --- | --- | --- |
| Page background | #fafafa | #f7f4ee | #f5f7fa |
| Card | #ffffff | #fdfbf7 | #ffffff |
| Raised, like an active row or input | #f4f4f5 | #efe9df | #eceff4 |
| Hairline | primary text at 8% | primary text at 8% | primary text at 8% |
| Primary text | #171717 | #1f1b16 | #111827 |
| Secondary text | #525252 | #5e554a | #4b5565 |
| Muted text and icons | #6e6e6e | #70675b | #626b7e |

Every text value above reaches at least 4.5:1 on every surface of its ramp. Muted text is for meta and captions only; body text uses primary or secondary. Secondary text on a tinted or selected fill steps one shade darker (lighter on dark) to keep 4.5:1.

Semantic colors, toned to sit inside any ramp and checked at 4.5:1 as text on every surface above: positive #4cc38a on dark and #147238 on light, negative #ef5f63 on dark and #c81e1e on light. Status colors carry only their meaning and never double as the accent.

## Accent

- Keep a real brand color. A violet-to-blue glow gradient is slop, not a brand color, unless the client says otherwise.
- Without a brand color, take it from the world. Warm worlds: amber, coral, ember orange. Cool worlds: cobalt, teal, clear sky blue. Natural worlds: moss, sage. Avoid the purple-blue family unless the brand really is purple. A near-black accent (near-white on dark) is a strong, under-used choice for tools.
- Text on the accent reaches 4.5:1. Darken the accent or use dark text when it does not.
- The accent covers a few percent of the screen: the primary action, the selection, one key figure.

## Type

Pick by the character in the direction. Set the real headline in two or three candidates and decide by looking; a font's reputation is not a reason.

| Character | Interface family | Optional partner |
| --- | --- | --- |
| Precise, technical, calm | IBM Plex Sans, Hanken Grotesk, Public Sans, Onest | IBM Plex Mono, JetBrains Mono for figures and meta |
| Warm, friendly, human | Figtree, Manrope, General Sans | Newsreader or Source Serif 4 for headlines only |
| Editorial, literary, crafted | Switzer, Hanken Grotesk for the interface | Newsreader, Literata, Source Serif 4 for headlines |
| Playful, bold | Satoshi, Bricolage Grotesque | a mono for small labels |

- **Nobody chose these:** Inter, Roboto, Open Sans, Lato, Poppins, Montserrat, Nunito, Raleway, Work Sans, DM Sans, Plus Jakarta Sans, system-ui, Arial, Helvetica, and Merriweather, Lora or Georgia as a body serif. On landing pages they need a stated reason. App screens may use a neutral face or the system stack: familiarity is earned there.
- **These lists are for the web,** where fonts load with the page. In editable Office files portability wins: use the client template's fonts, or fonts the client's machines have (see [office.md](office.md)); in PDF, embed whatever you use.
- **Saturated, so they need an argument:** Playfair Display, Cormorant Garamond, DM Serif Display, Fraunces, Instrument Serif, Space Grotesk, Bebas Neue, Unbounded, and Geist or Instrument Sans as the body. They were fresh in 2024 and are now what every generated page reaches for.
- Two families at most, plus one outlier with exactly one job (the wordmark, a headline figure, code). A display serif belongs to large headlines only, never to labels or buttons. Labels are never mono unless mono is the material (a developer tool).
- A wordmark that is just the body face at 600 is the undesigned default.
- Load with a metric-matched fallback (`size-adjust`, `ascent-override`) so the layout does not jump.

| Use | Size | Line height | Weight |
| --- | --- | --- | --- |
| Small labels, meta, counts | 12 | 16 | 400 |
| Secondary text, captions | 13 to 14 | 20 | 400 |
| Body in apps, nav items | 14 to 15 desktop, 16 on phones | 20 to 22 | 400 to 500 |
| Body on landing pages | 16 to 18 | 1.5 to 1.6 | 400 |
| Logo wordmark | 16 to 18 | 1 | set deliberately: its own weight, tracking or face |
| Hero subhead | 18 to 20 | 28 to 30 | 400, secondary color, at most 36rem wide |
| Card figures | 28 to 32 | 1 | 500, tabular |
| Page title | 28 to 36 | 1.15 | 400 to 500 |
| Hero headline | 56 to 84 desktop by length, 36 to 44 mobile | 1.0 to 1.1 | 400 to 500 |

- Rank with size, weight 500 and secondary color, not with ever smaller text. In apps: weights 400 and 500, 600 for rare emphasis. On landing pages up to three weights, and a heavy display weight only when the direction calls for it and the face is drawn for it.
- Headline length sets its size. A hero headline stays at 50 characters or fewer: up to about 20 characters it takes the top of the range (72 to 84), 21 to 50 the middle (56 to 72). A longer head is a page title or section head, sized as one, or rewritten.
- `text-wrap: balance` on headings, `pretty` on body. Heading measure on the element: h1 about 20ch, h2 30ch, h3 40ch.
- Letter spacing 0 under 16px; small muted text may take +0.01em. Display from 40px may go to -0.02em, from 56px to -0.03em.
- Below 1024px wide, body and inputs are at least 16px (inputs under 16px make iOS zoom). Change the base, not the root font size.
- Line heights snap to the 4px grid in apps.

## Radius

| Element | Radius |
| --- | --- |
| Keycap, tag, small button | 4 to 6 |
| Row, input, button | 8 to 10 |
| Card | 12 to 16 |
| Panel or window | 14 to 20 |

Nested radius applies to surfaces nested close together, where the padding is smaller than the outer radius: inner = outer - padding, never below 4. A 16 card with 8 padding holds items at 8. When the padding is larger than the outer radius, the inner element keeps its own role radius. Pills only for toggles and the rare control that is a pill by design, not for every card, input and button. Accents follow the geometry: no thick colored side stripe on a rounded card.

## Icons

One set (the project's, else lucide), outlined, stroke 1.5. Sizes by role: 12 indicator, 16 standard control, 20 prominent control, 24 display. Filled only for an on state, a persistent status or legibility at 12 and below. Rules for use are in [craft.md](craft.md) § 3.

## Depth

Pick elevation by what a surface covers, never by taste.

| Level | Use | Light value |
| --- | --- | --- |
| none | the default: cards in a grid, banners, buttons, everything in flow | a hairline or nothing |
| low | in flow but distinct, like a sticky composer | `0 1px 1px rgb(0 0 0 / .06), 0 2px 8px rgb(0 0 0 / .06)` |
| med | over nearby content: popover, menu, dropdown | `0 1px 2px rgb(0 0 0 / .08), 0 2px 12px rgb(0 0 0 / .08)` |
| high | over the whole UI: modal, sheet | `0 2px 2px rgb(0 0 0 / .1), 0 8px 24px rgb(0 0 0 / .1)` |

- A surface that overlaps nothing is never med or high.
- One edge language per surface: a border or a shadow as its boundary, not both at full strength.
- On dark themes depth comes from surface steps and hairlines; shadows are for things floating over imagery. A soft top highlight like `inset 0 1px 0 rgb(255 255 255 / .12)` on dark buttons gives depth without a glow.
- Focus and validation rings are not elevation.

## Focus

`outline: 2px solid var(--color-accent)` (or the ink color) with `outline-offset: 2px`, on `:focus-visible`. Behavior is in [states.md](states.md) § Controls.

## Motion

One easing curve for entrances and changes, `cubic-bezier(0.22, 1, 0.36, 1)`. Exits use an ease-in at 60 to 75% of the entrance duration, or are instant for tooltips and menus. Linear only for progress and scroll scrubbing; never the browser's default `ease`.

| Use | Duration |
| --- | --- |
| Hover, press, toggles | 120 to 180ms |
| Menus, popovers, tooltips | 160 to 220ms |
| Entrances, sheets, layout changes | 300 to 500ms |
| Stagger between items | 40 to 60ms, at most six items |

- Rise distance on enter 6 to 12px. Press scale 0.97 to 0.98. Press highlight in at 0ms, out over 200ms.
- Transition color, background-color, border-color, opacity and transform only, named explicitly.
- Hover-to-reveal is debounced: tooltips open after 700 to 1000ms of hover, hover cards after about 300ms; keyboard focus opens instantly; moving to the next trigger in a group opens it instantly.
- No motion on high-frequency interactions like table row hover beyond a color step. Motion never blocks the next action.
- Reduced motion: no travel, scale or spring; at most an opacity cross-fade of 200ms or less; value changes are instant.
- Skeletons start pulsing only after about 1000ms, so fast loads never flicker.

---

Adapted from unslop by Damir Sokolovsky ([@heydamir](https://x.com/heydamir), CC BY 4.0) and Astryx by Meta (MIT). Changes: merged, values from both systems reconciled, Alster defaults added. See CREDITS.md.
