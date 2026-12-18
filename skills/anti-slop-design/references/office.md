# Office files built in code

Mechanics that decide whether a PPTX, DOCX or XLSX looks the way it was designed when the client opens it. Read with [decks.md](decks.md), [documents.md](documents.md) or [spreadsheets.md](spreadsheets.md). The file mechanics themselves (APIs, conversion) belong to the format skill if one is installed; these are the design consequences.

## Fonts that survive

An editable file is opened on the client's machine. A font that is not installed there is substituted: the text reflows, titles wrap, boxes overflow. A render on your own Mac hides this, because your fonts are installed.

- Use, in this order: the client template's fonts; fonts every Office install has (Aptos, the Microsoft 365 default; Calibri; Arial; Georgia; Cambria); a brand font only when the delivery is a PDF with it embedded, or the client confirms they have it.
- Avoid platform-only faces in editable files: Helvetica Neue and SF exist only on Macs, Segoe UI only on Windows.
- Office renders regular and bold. A semibold or medium only works when that named cut is installed and referenced by its own name; otherwise Office fakes it or falls back. Build hierarchy from size and color.
- `slopcheck.py` lists the families a file actually uses. Compare that list with what the client has before you ship.

## Language

Set the proofing language on all text, or the client gets Swedish spellchecked as English. pptxgenjs marks every run `en-US` unless you pass `lang: 'sv-SE'`; put it in one shared text-options helper so no call can forget it. In docx and python-docx, set the language in the default run properties and the styles. `slopcheck.py` warns when Swedish text is marked as English.

## Structure that tools can read

- **Real titles and headings.** In decks, put the title in the layout's title placeholder (pptxgenjs: define it in `defineSlideMaster` and fill it with `{ placeholder: 'title' }`; python-pptx: `slide.shapes.title`). In documents, use heading styles (`HeadingLevel.HEADING_1`, `doc.add_heading`), never bold text. Outline view, the table of contents, screen readers, PDF bookmarks and the linter's title checks all depend on it.
- **A master, not per-slide formatting.** pptxgenjs: `pres.layout = 'LAYOUT_WIDE'`, `pres.theme = { headFontFace, bodyFontFace }`, and `defineSlideMaster` for the few slide types (cover, content, section, appendix) with the title, the source line and the slide number in fixed places. python-pptx: start from a template `.pptx` whose layouts carry the design. docx: define `styles` (default run font and size, paragraph styles, table style) once. openpyxl and xlsxwriter: named styles for input, header, total and output.
- **No shrink-to-fit.** pptxgenjs `fit: 'shrink'` and python-pptx `fit_text` hide overflow until the client opens the file. Size the box for the copy and cut the copy until it fits.
- **Reading order.** Add shapes in the order a screen reader should read them: title, body, visual, source.

## Charts and tables

- Native charts (pptxgenjs `addChart`, python-pptx chart data, openpyxl charts), never a picture of a chart: the client can update them, and they stay sharp.
- Override the defaults, which are slop out of the box: no legend on a single series (`showLegend: false`, `chart.has_legend = False`), explicit colors (neutrals plus one accent, never the Office palette), light or no gridlines, labels in the body font at a readable size, number formats set (`dataLabelFormatCode`), no 3D chart types, no pie or donut.
- Tables as native tables: borders only under the header and between rows, header row marked as a header (docx `tableHeader: true` so it repeats across pages), numbers right-aligned.
- In Excel, store number formats in the file's notation (`#,##0`, `0.0%`); Excel shows them with the client's Swedish separators.

## Pages and delivery

- Decks 16:9 (`LAYOUT_WIDE`, 13.33 x 7.5 in) unless the template says otherwise. Documents A4 (docx: width 11906, height 16838 twips, margins about 1418 twips for 2.5 cm).
- Alt text on every image and chart (pptxgenjs `altText`, docx `altText`), saying what it shows, not "image".
- File properties: title, author (the client-facing sender), language.
- File names a client can sort: `Kund_Amne_v3_2026-12-15.pptx`. Version and draft status in the file name or footer, never as a diagonal watermark in a final.
- Nothing baked into images: text, tables and charts stay editable.

## Check

1. `python3 <skill dir>/scripts/slopcheck.py <file>`: fonts in use, language, shrink-to-fit, titles, bullets, charts, gradients, caps, filler slides, numbers without a source.
2. `python3 <skill dir>/scripts/render.py <file>`: every slide or page as an image (needs LibreOffice; without it the first page only, or pass `--keynote` on a Mac with Keynote to export through Keynote).
3. If the client's fonts differ from yours, render once with only the fonts they have, or deliver a PDF alongside the editable file.
