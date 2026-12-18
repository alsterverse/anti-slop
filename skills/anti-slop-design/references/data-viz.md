# Charts and figures

Read this for dashboards, reports and any screen that shows numbers. If a dataviz or charting skill is also loaded, use it for chart mechanics and palette validation; this file's form, hierarchy and honesty rules still apply, and the accent is this screen's accent.

## Pick the form from the data

| Data | Form |
| --- | --- |
| One value | a stat: label, figure and change. Never a one-bar chart or a gauge |
| 2 to 5 values | a stat row or horizontal bars |
| A series over time | a line (or a sparkline inside a table row) |
| A comparison between categories | bars, sorted unless the order means something |
| Parts of a whole | one stacked horizontal bar, or a ranked list with thin bars. Never a pie, donut or gauge |
| More than about 7 categories | a table |
| A single goal | a progress bar |
| Values against their targets | a bullet bar per row: the value as a bar, the target as a tick, ranges in neutral steps |
| How a total moves from start to end | a waterfall: start, each change, end |
| How values spread | a histogram or a box plot; a strip of dots for a small sample |
| Whether two measures move together | a scatter plot, one dot per item, labelled where it matters |
| A forecast | the actual series solid, the forecast dashed from the last actual point, the uncertainty as a faint band |
| Values by place | a map (see Maps below) |

## Hierarchy

- One main chart is clearly the biggest thing on the screen, drawn with care (a smooth line, a mirrored comparison against last period in neutral). Anything else is smaller and different in kind: a ranked list, a short table. Never two charts of the same size side by side.
- The dashboard bar: one hero figure, one supporting chart, one table. The KPI wall with six gauges is the tell.
- Stat cards hold no sparklines, tallies, mini bars or icons as filler. A card may hold a real-looking object only when it is the very thing its number counts.

## Construction

- One accent series: the thing that matters (this month, the tracked line, the plan that grew). Everything else in neutral steps of the ramp. Several hues only when series must be told apart, and then a lightness ramp on the accent hue in a fixed order, one leading.
- Text never wears the data color; use a small swatch beside the label. Direct labels on the line beat a legend.
- Gridlines 1px solid in the hairline color, never dashed, three to five of them. The axis is the first gridline, not a heavier stroke. Labels muted, in tabular or mono figures, sentence case (`Mon`, not `MON`).
- Bars 24px or thinner with 2 to 4 gaps, always from zero, rounded only at the data end (2px at most). Lines 2px; markers only at annotated points.
- One y-axis, never dual. Use small multiples instead.
- No shadows, 3D, glows, gradients or rainbow fills in marks. The only exception is a faint fade under a sparkline.
- Tooltips show the exact value with its unit and period, in the screen's number format, and open on focus and tap as well as hover.
- **Every chart says its finding in words and has its numbers in a table.** The title or a caption is one sentence with the finding; the figures behind it sit in a table that is visible or one click away. A canvas or SVG chart gets `role="img"` and that sentence as its accessible name.

## Maps

- **Fill regions with rates, never raw counts:** per inhabitant, per km2, share of the total. Raw counts make large regions look important for their size; show totals as symbols whose area, not radius, follows the value.
- **One ordered color ramp.** Single-hue sequential for amounts; diverging only around a midpoint that means something (zero, the national average). Never a rainbow. The basemap stays muted so the data layer carries the color, and categories get a second cue besides hue (a shape, a pattern, a label).
- **The attribution stays visible.** Map data and tiles (OpenStreetMap, Mapbox, Lantmäteriet) carry a licence that requires it on screen; a compact control that opens it is fine, a hidden one is not.
- **The map can be read without seeing or dragging it.** The map region has a name, a sentence that says what it shows and a list or table of its key features; pan, zoom and selection work with the keyboard and with buttons.
- **Heavy data stays fast and safe.** Thousands of points cluster at low zoom; large layers are served as vector tiles; text from the data goes into popups as text, never as HTML.
- Camera flights and spinning globes stop under `prefers-reduced-motion`.

## Honesty

- A truncated axis says so (`Axis starts at 94%`).
- Sample data adds up and sequences correctly: segments sum to the total, months follow each other, a growth rate matches the figures.
- Placeholder noise is replaced with data that tells something real, or the chart is removed.
- Numbers in one format across the screen, with `tabular-nums`, right-aligned in tables. Swedish screens follow [swedish.md](swedish.md).

---

Adapted from Hallmark by Together AI (MIT), unslop by Damir Sokolovsky (CC BY 4.0) and UI UX Pro Max by Next Level Builder (MIT). See CREDITS.md.
