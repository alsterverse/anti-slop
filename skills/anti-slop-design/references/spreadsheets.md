# Spreadsheets

For Excel and Google Sheets deliverables: models, data exports, trackers, calculators (openpyxl, xlsxwriter, exceljs or by hand). The universal floor applies; slop in a spreadsheet is mostly noise that hides the numbers. For file mechanics, use the format's own skill if one is installed (xlsx).

## Structure

- A first sheet called `Om` or `Read me`: what the workbook is for, the sources and their dates, the owner, how to use it, what each sheet holds.
- Inputs, calculations and outputs on separate sheets, in that order. Inputs are marked with one input style used everywhere (for example blue text on a pale fill) and explained on the first sheet.
- Sheet names in sentence case and plain words (`Inputs`, `Calculation`, `Results`). Never `Sheet1` or `Blad1`.
- One table per area, starting at the top left, a header row, no blank rows or columns inside a table. No merged cells inside data tables; they break sorting and filtering. Use center-across-selection for a title instead.
- Freeze the header row and the label column; turn on filters on data tables; column widths fit their content.

## Numbers

- One number format per kind of value: thousands separators, a fixed number of decimals, percent as `%`, money with its unit in the header (`Amount (EUR)`) rather than in every cell. Swedish deliverables follow [swedish.md](swedish.md) and the sv-SE locale.
- Numbers right-aligned, text left-aligned, dates in one format (`2026-12-15`).
- No hard-coded numbers inside formulas; constants live on the input sheet with a label. Named ranges for key inputs.
- No visible errors (`#REF!`, `#DIV/0!`, `#N/A`); handle them or explain them.
- Totals visually distinct with a top border, not a color block.

## Style

- One font (the client's, or the default Aptos or Calibri), two sizes at most. Headers at weight 500 to 700 with a bottom border; no fill rainbow.
- Fills only for meaning: the input style, and conditional formatting that marks a state someone acts on. No traffic lights on every cell, no gradient fills, no colored banding unless it helps read a wide table.
- Gridlines off on output and dashboard sheets, with whitespace and rules doing the grouping; on in raw data.
- Charts follow [data-viz.md](data-viz.md): a title that states the finding, one accent series, no 3D, no pie or donut, no default chart style.
- Print setup on sheets someone may print: print area, landscape when wide, repeat header rows, fit to width.

## Tells

`Sheet1`; merged cells everywhere; every header in a different color; 3D pie charts; text in all caps; values pasted over formulas with no note; a dashboard sheet with twelve tiny charts; hard-coded totals; a model with no explanation of where its numbers come from.

## Check

Run `slopcheck.py` on the `.xlsx`. Open every sheet once and read it as the client will: start at the first sheet and see if you can tell what the workbook does without asking.
