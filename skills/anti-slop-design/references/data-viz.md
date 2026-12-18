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
- Tooltips show the exact value with its unit and period, in the screen's number format.

## Honesty

- A truncated axis says so (`Axis starts at 94%`).
- Sample data adds up and sequences correctly: segments sum to the total, months follow each other, a growth rate matches the figures.
- Placeholder noise is replaced with data that tells something real, or the chart is removed.
- Numbers in one format across the screen, with `tabular-nums`, right-aligned in tables. Swedish screens follow [swedish.md](swedish.md).

---

Adapted from Hallmark by Together AI (MIT) and unslop by Damir Sokolovsky (CC BY 4.0). See CREDITS.md.
