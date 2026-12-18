# Documents and PDF

For reports, memos, proposals, one-pagers, briefs and any long-form document: DOCX (the docx library, python-docx, Word), Google Docs, Markdown that becomes a document, and PDF however it is produced (from DOCX, HTML, LaTeX or a PDF library). The universal floor and [craft.md](craft.md) apply; this file adds what is specific to documents. For DOCX, also read [office.md](office.md): fonts that survive on the client's machine, language, real heading styles. For file mechanics, use the format's own skill if one is installed (docx, pdf); this file decides the design.

## Structure

- **Conclusion first.** The document opens with the answer: an executive summary of three to five findings, each with its number and what it means, then the recommendation. Not background, not method.
- **Heading test.** Read only the headings: they should tell the story. Headings that state a finding (`Support drops cases after 4 pm`) beat category headings (`Analysis`) in reports; reference documents may use plain topic headings.
- At most three heading levels. Numbered headings only in long or contractual documents.
- One idea per paragraph; paragraphs of two to five sentences.
- Lists for parallel items only, at most about seven, parallel grammar. Not everything is a bullet; arguments are prose.
- Every number has a source and a date; every figure and table is referenced in the text.

## Styles are the token system

- All formatting comes from styles: Normal, Heading 1 to 3, List, Caption, Quote, Table. Define them once; never format by hand. A client template (`.dotx`) is the locked system.
- Never a bold paragraph standing in for a heading: screen readers, the table of contents and PDF bookmarks all depend on real heading styles.
- Never empty paragraphs for spacing; use space before and after in the style.
- Two families at most: one for body (a text serif or a sans chosen for the character), one for headings or the same family in another weight.

## Page and type

| Use | Value |
| --- | --- |
| Page size | A4 for Swedish and European clients (Letter only for US readers) |
| Margins | about 2.5 cm, so the line holds 60 to 75 characters |
| Body | 10 to 12 pt, line spacing 1.15 to 1.35 |
| Headings | from about 1.2x body (H3) to 1.8 to 2.2x body (H1), bold or the family's semibold if it is installed on the reader's machine |
| Captions, footnotes | 8 to 9 pt, never under 8 |
| Space after paragraphs | about 0.5 to 0.8 of a line, no first-line indent with it |

- Sentence case headings. No Title Case, no all-caps headings, no tracked capitals.
- Running header or footer with the document title and the client, page numbers (`3 of 12` or `3`), the date in the language's format.
- Left-aligned, ragged right. Justified text only with hyphenation turned on and the right language set.

## Tables, figures and callouts

- Tables: horizontal rules only (a heavier one under the header), no full grid, no zebra stripes in color, numbers right-aligned in tabular figures, units in the header, the header row repeats on every page.
- Figures: numbered captions (`Figure 3. Cases per hour, October 2026`), a source line, charts per [data-viz.md](data-viz.md).
- Callout boxes sparingly, one style, for the few things a skimming reader must not miss. Not a colored box per section, not an icon next to every heading.

## Document tells

- A summary with no numbers; recommendations as loose bullets instead of a table with an owner and a date in every row.
- Emoji in headings or bullets; checkmark bullets; colored heading text in five colors.
- Bold sprinkled through paragraphs; underlined text that is not a link; highlight colors.
- A cover page with a stock photo or a gradient; a table of contents in a two-page memo.
- Letter size and US date format in a Swedish deliverable.

## PDF

- Export from the source with fonts embedded, as a tagged PDF (headings become bookmarks and structure), document title set in the metadata (never `Microsoft Word - Dokument1`), language set, links clickable.
- Images at 150 dpi for screen, 300 for print; charts as vectors when the tool allows.
- Check the PDF itself, not only the source: fonts substitute, pages break mid-table, headings strand at the bottom of a page. A heading never sits alone at the foot of a page (keep with next).
- A PDF built from HTML uses print CSS: `@page` size and margins, `break-inside: avoid` on figures and table rows, `print-color-adjust: exact` where background colors carry meaning, no web navigation or buttons in the print.
- A dashboard or wide app view exported to PDF: landscape A4 (or 16:9 pages for a deck-like export), the content scaled to fit the page width rather than cut off, one view per page, a header with what it shows and the date or period of the data, interactive controls (filters, menus, tooltips) removed or replaced by the values they were set to.

## One-pagers

One message, one visual, one action. About 250 words at most, on a grid, the headline stating the offer or the finding, the contact or next step at the end. Everything else goes in an appendix.

## Check

- Run `slopcheck.py` on the `.docx` or `.pdf` (and on the generator script while building).
- Render the pages (`scripts/render.py report.pdf`) and look at spreads at thumbnail size for rhythm and stranded headings, then at full size.
- Read the headings alone; read the summary alone. Each must stand on its own.
