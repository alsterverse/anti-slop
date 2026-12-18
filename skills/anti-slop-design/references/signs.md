# Signs of slop

The audit catalog for screens, and the universal signs for every medium. Decks, documents, spreadsheets and graphics have their own tells at the end of their reference files; read those too. Go through every group and note each sign you find with where it lives. Each line pairs the sign with its fix. Signs marked **(L)** are also caught by `scripts/slopcheck.py`; the rest need eyes on a rendered screen.

## Surfaces and color

- Purple-to-blue, violet-to-pink or any hue-to-hue gradient on backgrounds, cards, buttons or the active nav item (L) → one neutral surface, the accent only where it means something
- Gradient text in headings, numbers or the logo (L) → solid primary text color
- Colored glows and colored shadows, glowing pills, drop-shadow on icons (L) → remove; depth from surface steps and hairlines
- Radial color washes or blurred blobs behind content (L) → remove
- Neon or high-contrast colored borders → hairline at 6 to 10%
- Tinted pills and badges with colored text below 4.5:1 (green on pale green, red on pink, white on amber) (L) → a darker text step of the same hue, or neutral text
- Five near-identical tints of one hue for text → three text roles from one neutral ramp
- Every element highlighted, so nothing stands out → one accent, once or twice per screen, under 5% of the viewport
- Glass cards with a white inner highlight and a colored shadow (L) → plain raised surface with a hairline
- The framework's stock swatches used as the palette, like Tailwind indigo-500 or violet-600 as the accent (L for the purple family) → an accent from the product's world, declared as a token
- A hue picked for the category (blue for software, green for health) → a hue from this product's world
- Spent looks: near-black with one neon accent; a pale ground with one timid accent; cream paper with a high-contrast serif and terracotta → choose deliberately or not at all
- Literal colors scattered through the code (L) → tokens
- White cards on a tinted page → one surface family, or the tint inside the card

## Type

- Headings at weight 800 or 900 (L) → 400 to 500, size for hierarchy
- Uppercase labels with wide tracking, small caps labels (L) → sentence case, normal tracking, the body face a step smaller
- One italic or colored word inside a roman heading (L for italic) → one style per heading
- Too many sizes and weights on one screen → a few sizes from a generated scale
- Mixed number formats (`$48,210` next to `$124,860.40`) → one format, tabular figures
- Negative letter spacing on small text → zero or slightly positive
- Italic for emphasis in the interface → color or weight
- Mono on labels when the content is not code or a figure → the body face
- The display face nobody chose (Inter, Poppins, Montserrat as the headline) (L) → a face for the character
- Wordmark set in the body face at 600 → a deliberate wordmark
- Section h2 under 40px on a landing page → about 52 at 1440

## Icons

- Emoji as icons, bullets, labels or status (L) → one line icon set, or nothing
- Emoji inside pills and counts → plain number
- A sparkle for anything AI → remove, or a plain icon only where it explains
- Icons in many sizes and colors → one size per role, one stroke, text-role color
- Icons inside colored circles or tiles → the bare icon beside its text
- An icon on every section heading, stat and feature title → none
- Two icon libraries in one project (L) → one

## Spacing and layout

- Arbitrary values like `mt-[13px]`, `ml-[7px]` (L) → steps on the 4px scale
- Rows in one list with different heights or gaps → one height, one gap
- Groups closer to their neighbours than to their own items → smaller gaps inside groups, bigger between
- Uneven padding inside sibling cards → one padding
- A padded column of cards; every record its own card → frame first, records as rows in a table or list
- Card inside a card → remove one; group with space
- A border plus a wide soft shadow on one surface → one edge language
- Shadows on surfaces that overlap nothing → elevation none
- Everything stacked and centered → asymmetric composition, left-aligned long text
- Equal cards side by side with the same content → varied widths, one lead
- The KPI wall: six stat cards, gauges, sparklines in every tile → one hero figure, one chart, one table
- A dead band of nothing under the hero; a first screen that stops halfway → compose the first screen as a whole
- Hero sized to `100vh` (L) → sized to content and the fold, `svh`/`dvh` if needed
- Zoom turned off in the viewport (L) → `width=device-width, initial-scale=1` and nothing more
- `word-break: break-all` on body text (L) → `overflow-wrap: anywhere` on the URLs and IDs that need it
- Card text, button labels or errors clipped to make cards equal → let them wrap; full text reachable without hover
- An app squeezed into a narrow centered column → full-width shell with real proportions
- A third section that quietly becomes a card grid on white → a composition with mass
- An orphan item alone on a grid's last row → rebalance

## Copy in the layout

This list covers what the layout shows:

- Arrows glued to link text (`Learn more ->`) (L) → the words alone
- Middle-dot strings that chain three or more items as decoration (`Fast · Secure · Simple`) (L) → layout, not glyphs. One separator in metadata (`Today · 30 min`) is a normal convention: keep it, and never swap it for a comma
- Trailing periods on labels and buttons → none
- `Lorem ipsum`, `John Doe`, `Acme`, `$123,456` in a prototype (L) → plausible, specific sample data, marked as sample
- Unrendered template variables (`{{i.qty}}`, `{% for %}`) or a screen shown without data (L in decks, documents and PDFs; on screens, eyes) → render with real or sample data, or fix the binding
- The same figure, date, phase or price saying different things on different pages, or totals that do not add up → one number, checked everywhere
- `PRO`, `New`, `Beta` badges everywhere → removed, or one quiet text badge

## Components and details

- A pill badge above the headline (`Introducing X 2.0`), or an eyebrow label above every heading (L) → removed; real news becomes a quiet text link
- Every element a full pill, from search to cards → radius by size, nested radius math
- Glowing pills for counts, plans, shortcuts or status → quiet mono text or a keycap
- Two filled buttons side by side; three or more buttons in a hero → one primary, at most one secondary
- Chips, avatar rows or star ratings stacked under the hero buttons → removed
- Feature cards: an emoji or icon tile, a bold title, a vague line, three in a row → fewer features, as a `<dl>` or rows
- A thick colored stripe down the side of a rounded card → accents follow the geometry
- Floating labels in forms → a visible label above the field
- A form that shows success with nothing behind it → honest unconnected state
- Decorative status dots; rotated vertical labels; scroll cues; `01 / 04` counters; weather or locale strips → removed
- Hand-drawn browser or OS window chrome around a fake screen → a real screenshot, framed simply, or the product built at full fidelity
- Styled-div "product UI" that shows nothing true → the real product, or a slot
- The stock AI nav (wordmark, four links, a button, a hairline) and stock AI footer (four link columns, a social row, a copyright) by reflex → only what the site needs
- Logo as a gradient tile with a sparkle, a glossy orb or a glowing dot → wordmark in the main family plus a flat mark in one color
- Registry components (21st.dev, Magic UI, Aceternity, v0) with their shimmer, aurora, beams, spotlight, meteors or animated borders still on → restyled to the project's tokens, effects stripped

## Charts

- Rainbow bars in one series, glowing or pill-shaped bars, uppercase day labels → one accent series, muted grid and labels
- Every chart in several shades of the accent so nothing leads → neutral steps, accent on the one thing
- Pie, donut and gauge charts → a stacked bar, a ranked list or a figure
- Two charts of the same size side by side → one main chart, one smaller thing of a different kind
- Dual y-axes → small multiples
- Placeholder data that sums to nothing → real-looking data that adds up
- A chart with no sentence that says its finding and no table behind it → a caption with the finding, the figures in a table
- A map filled by raw counts or a rainbow ramp → rates or shares, one ordered ramp
- A map with its attribution hidden (L) → the attribution visible, compact if it must be

## Visuals

- Glossy 3D blobs, orbs, liquid chrome, a purple nebula as the hero visual → the product itself, or one concrete scene from its world
- Robots, glowing brains, circuit lines or holograms for anything AI → show what the AI produces
- Illustration kits (unDraw, Humaaans), isometric scenes, drawn SVG filler → a real picture or nothing
- An empty gradient box, or a grid or stripe pattern with nothing on it → remove
- Text, fake buttons or a fake logo baked into an image → real text on the page
- An image with a hard edge and a different black from the page → matched background and a soft mask
- A visual on every section; photos covering most of the page → one visual where it helps
- Placeholder image services (pravatar, placehold.co, dummyimage) (L) → real images or an honest slot
- A row of 24 identical icons standing for a quantity → the number, set well

## Motion

- `animate-pulse`, `animate-ping`, breathing glows on things that are not live (L) → static
- `transition-all` (L), `hover:scale` and lift-on-hover on cards (L) → a color or surface step on hover, a tiny scale down on press
- Bouncy springs and overshoot on simple UI (L) → one decelerating curve
- Everything flying in on load from different directions → one short fade and rise with a small stagger
- Content hidden until a scroll animation runs → visible by default, reveal only under a `.js` class
- Parallax and floating loops → static
- Animating width, height, top, left, margin or padding (L) → transform and opacity
- No reduced-motion fallback (L) → a 200ms cross-fade at most
- A reduced-motion rule that leaves some elements out (`*:not(.hint)`) while they still animate (L) → one rule that stops all motion, and a static form for the cue
- Shimmering gradient text on "thinking" → a quiet one-line status

## Template look

Not slop, but what a cleaned-up screen falls back to when nobody made a decision. Check after the passes.

- A tight grotesk at 600 on near-white, one blue accent, a 1px border under a soft shadow
- A pure grey #161616 page, Inter, white text and the old brand color on one button, for a product whose world is warm or bright → a ramp tinted toward the world and an accent from it
- A hero visual that is an empty box or a generic picture → a product view or an image from the world
- Every product getting the same layout, type and palette → let the direction choose

---

Adapted from unslop by Damir Sokolovsky ([@heydamir](https://x.com/heydamir), CC BY 4.0), Hallmark by Together AI (MIT) and Astryx by Meta (MIT). See CREDITS.md.
