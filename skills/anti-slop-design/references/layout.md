# Layout

Read the part for the scope you are in. Rules that apply everywhere are in [craft.md](craft.md) § 6.

## App screens and dashboards

The bar is earned familiarity: standard patterns beat invented ones. Marketing rules are off (no hero, fold, word budget, section rhythm, stand-in photos or scroll reveals).

- **Frame first.** Pick the shell (sidebar, top bar, split, full-bleed canvas) and give each fixed region a width budget before any content exists. Sidebar only with more than about seven destinations; otherwise a top bar.
- Real app proportions: the shell fills the viewport, sidebar 240 to 280, content fluid and capped around 1440 to 1600, the page as long as its content. Never shrink an app into a narrow centered column. If the original is a window on a backdrop, keep it visibly a window with desktop proportions inside.
- **Tables before cards.** Records are rows. A card is for a self-contained widget or a hard boundary.
- **The dashboard bar:** one hero figure or main chart, one supporting chart or ranked list, one table. The KPI wall (six stat cards, gauges, sparklines in every tile) is the tell. The main chart is clearly the biggest thing on screen; anything else that shows data is smaller and different in kind.
- **Signature object.** An app screen still owes one memorable thing taken from the product: the ledger, the timeline, the queue, the map, the diff.
- Stat cards are numbers: a label, a big figure and its change. No icon tile, no sparkline filler. Vary their widths against the chart below; equal cards in a row with the same content read as a template.
- Accent only on the primary action and the current selection or state. A second neutral may separate sidebars and toolbars from content.
- Density matches how often the region is used ([tokens.md](tokens.md) § Controls and density). One control size per row.
- Every data region has four states: loading (a skeleton shaped like the content), empty, error, full. The full state is only a quarter of the design ([states.md](states.md)).
- State lives in the URL (filters, tabs, selected record) so it survives reload and sharing.
- A modal is the last answer, after inline editing and disclosure. Destructive actions are undoable or confirmed.
- Motion is state only: a row updates, a panel opens, a value changes.
- Below about 60rem the sidebar collapses into a menu button; tables keep the row name and action columns visible and scroll the rest.
- Type scale fixed at a 1.125 to 1.2 ratio, no fluid headings. A system face or a neutral sans is allowed.

## Landing pages and marketing sites

### Build from the visitor's job

Name what a visitor comes to do (sign up, book, buy, hire, subscribe, visit, attend, try, join) and build the page from where real sites in that category put the action and what they are made of. The generic run (text beside a picture, a figure row, three steps, an email band) is how software pages look and almost nothing else.

- **Sign up / try** (SaaS, tools): the action (`Start free`, or the install command for a developer tool) in the nav and the hero, its terms in one line underneath. The product shown doing its one job. Pricing as a table. Never close on a newsletter.
- **Hire** (consultancies, studios, agencies): a plain contact in the nav. The work is the page: cases with real outcomes, the people, how an engagement runs. Close on a direct contact, not a form farm.
- **Book / visit / attend**: the date, place and price on the first screen; the booking control early and repeated at the end.
- **Buy**: the product big, the price and the add action together.
- The nav carries the job's own verb (`Book`, `Tickets`, `Start free`, `Contact`). Proof comes in the category's own form (the menu, the lineup, the case, the changelog), never a generic band of numbers.
- A mailing list closes at most one page in five. The page ends on the job.

### Set aside the page you would make anyway

Before planning, list the defaults and avoid them. Two of these in a plan means start again:

- Split hero with the headline left and a picture right
- Three numbered steps, or three icon cards in a row
- Label and value rows between hairlines
- A closing band with a form
- A dark footer under a huge wordmark
- Small grey labels above every heading
- A pale ground with one careful accent
- Two clipped fragments as the headline (`Ship faster. Sleep better.`)

Sketch two or three directions as far apart as possible, two lines each, and build the one a design lead would fight for, not the safest. An idea that stops at the hero is a template with a good hero.

### Numbers at 1440

- Container about 1440 with 64 gutters (about 1312 of content), held at 1920: the gutters grow, the grid and measure do not. 12 columns, 32 gaps.
- The outer section owns the background and vertical padding; the inner container only `padding-inline`.
- Type: hero display 56 to 84 by headline length ([tokens.md](tokens.md)), section h2 about 52 (never under 40), item title about 24, lead about 20, body 16 to 18.
- Head to its line 16 to 24; head block to content 48 to 64; section gaps 96 to 160, varied, never all equal.
- **Every section needs mass:** a visual of 360 or taller, a set of three or four across, a list or table of three or more rows across most of the grid, a working control, or a statement at section size. A head and a paragraph are a head block, never a section. The body reaches about 10 of 12 columns.
- Six to nine sections including hero and footer; five on a thin brief. Never more than two neighbouring sections with the same skeleton. A dense section is followed by a quiet one.
- Use three to six different compositions per page (split, showcase, rows, table, rail, switcher, pinned, schedule, offer), never the same twice in a row. Mirror a split at most once; never zigzag down the page.

### Hero

- The hero is the first screen and only the first screen. Headline, one sentence and the primary action are visible at 1280x800 without scrolling.
- Headline 7 words or fewer, one sentence of 12 words or fewer, one primary and at most one secondary action. Nothing stacked under the buttons (no chips, avatar rows, star ratings).
- The strongest hero is a scene: one image from the product's world fills the hero edge to edge, its subject on one side, the headline on the calm empty part, the product view rising from the bottom edge. Without a scene: an asymmetric composition with the visual at least half the width and about 60% of the screen height, or text over a large product view below it.
- Compose the screen as a whole: space below the content 1.0 to 1.5 times the space above; no dead band (more than about 160 of nothing) under the lowest content. If content is short, let the product view start low and run past the fold.
- Don't size the hero with `100vh`: size it to its content and the fold, with `svh` or `dvh` if it must track the viewport.
- Navigation stays quiet: logo, the existing links, one button. Log in is a quiet text link. Avoid the stock AI nav (wordmark, four links, a button, a hairline under it) and the stock AI footer (four link columns, a social row, a copyright line) when nothing in the brief asks for them.

### Ship check

Scroll one screen at a time and ask: is something big enough to be this screen's reason? Then squint with the words blurred: is there a clear lead on every screen?

## Components

When the request names one element (a button, input, card, modal, nav, table, tab strip) or says "just the X":

- Skip hero, nav, imagery and page layout rules.
- Ship every state ([states.md](states.md) § Controls), plus a preview that stacks every state side by side with labels, forced with state classes alongside the real pseudo-classes.
- Use the project's tokens; if there are none, declare the minimal token set from [tokens.md](tokens.md).

**Components from registries** (21st.dev, shadcn blocks, Magic UI, Aceternity, v0 or any generated snippet) arrive with their own effects and palette. Keep the behavior and accessibility, then restyle to the project's tokens and strip the effects: shimmer, aurora, beams, spotlight, meteors, sparkles, glowing or animated borders, gradient text, marquee for its own sake. Never paste a registry block's colors or fonts next to the project's own.

## Responsive and overflow

- Check at 390 (phone), 768, 1280x800 and 1440x900, and 1920 for landing pages. No horizontal overflow at 320 to 390.
- `overflow-x: clip` on both `html` and `body`, never `hidden` (it breaks `position: sticky`) and never `100vw` widths (they overflow when a scrollbar exists).
- Grid tracks that hold images use `minmax(0, 1fr)`, not bare `1fr`. Display headings carry `overflow-wrap: break-word; min-width: 0`, plus `hyphens: auto` with the right `lang`.
- Leave room for strings 30 to 40% longer than English; Swedish and German compounds break naive layouts.
- **Never turn zoom off.** The viewport is `width=device-width, initial-scale=1` and nothing more: no `user-scalable=no`, no `maximum-scale=1` (or `userScalable: false` in a framework's viewport export). People with low vision zoom in.
- **Long tokens break, words do not.** URLs, IDs, email addresses and user content get `overflow-wrap: anywhere` inside a flex or grid child with `min-width: 0`. Body text never gets `word-break: break-all`, which splits ordinary words mid-letter.
- **Meaning is never clipped to make cards equal.** Headings, button labels, error messages, safety text and the names that tell items apart wrap or get the room they need. Where a value must be cut (a long file name in a chip), the full text is reachable by keyboard and touch, not only on hover. A chip or badge stays on one line; a row of filter chips wraps, or ends in an operable `+3`.
- Use `(hover: hover)` and `(pointer: coarse)` instead of width to decide hover effects and target sizes. Touch targets 44 to 48.
- Clickable text never wraps. Fix in this order: shorten the label, then `white-space: nowrap`, then move the links behind a menu.
- On phones everything stacks in reading order; the visual comes after the actions; tables keep the row name and action columns visible and scroll the rest.
- Never two `position: sticky; top: 0` elements fighting for the same edge.
- Safe-area gutters: `max(16px, env(safe-area-inset-left))`.

---

Adapted from Hallmark by Together AI (MIT), unslop by Damir Sokolovsky (CC BY 4.0), Astryx by Meta (MIT) and UI UX Pro Max by Next Level Builder (MIT). See CREDITS.md.
