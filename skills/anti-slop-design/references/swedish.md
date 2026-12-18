# Swedish

Read this when the work is in Swedish, or should be: an interface, a deck, a report, a workbook, an email. This file covers the build side of Swedish: the language setting, long compounds, numbers, money, dates and mock data. These rules win over the general type rules where they differ.

## Language setting

- Set the language wherever the medium has one; it drives spellcheck, hyphenation, quotes and screen readers. Web: `<html lang="sv">`. PPTX: `lang: 'sv-SE'` on text in pptxgenjs (it defaults every run to en-US), the proofing language in PowerPoint. DOCX: the document and style language `sv-SE`. PDF: the language set in the source before export.
- One language per screen, slide or document. A Swedish page with `Get started`, `Dashboard` and `Sign in` left in English reads as unfinished. Keep English only for real product names and terms the audience actually uses.
- Swedish compounds are long (`leveransförseningsavisering`). On the web, display heads carry `overflow-wrap: break-word; hyphens: auto;` and a `min-width: 0` on their grid or flex child. On slides and in documents, leave room in titles and table columns and check the render for words that overflow or break badly. Everything is tested with the real Swedish strings, never with English or lorem.

## Numbers, money and dates

Format with a locale, not by hand, so separators are consistent: `Intl.NumberFormat('sv-SE')` and `Intl.DateTimeFormat('sv-SE')` in JavaScript, `babel.numbers` or `locale` in Python, the `sv-SE` number formats in Excel (`# ##0` with a space separator).

| Thing | Write | Not |
| --- | --- | --- |
| Thousands | `48 210` with a non-breaking space (U+00A0 or thin U+202F) | `48,210`, `48.210` |
| Decimals | `3,5` | `3.5` |
| Money in UI | `1 250 kr` | `SEK 1,250`, `1250:-` (retail only) |
| Money in tables | `1 250 kr` or a column header `Belopp (kr)` with bare figures | mixed `kr`, `SEK` and `:-` on one screen |
| Percent | `12 %` with a non-breaking space | `12%` |
| Change | `+12 % mot förra månaden` | `+12%!!` |
| Date, prose | `15 december 2026` | `December 15, 2026`, `15/12/2026` |
| Date, tables and meta | `2026-12-15` or `15 dec. 2026`, one of them per screen | `12/15/26` |
| Time | `14.30` or `14:30`, one of them per screen | `2:30 PM` |
| Phone | `08-123 456 78`, `070-123 45 67` | `+46812345678` in body text |
| Postal code | `123 45 Stockholm` | `12345` |
| Org number | `556677-8899` | |

Figures in tables use `font-variant-numeric: tabular-nums` and align right. One format per screen: if one amount has öre, all do.

## Forms

Accept what people type, normalize it, and store one format.

| Field | Accept | Store or show |
| --- | --- | --- |
| Phone | `070-123 45 67`, `0701234567`, `+46 70 123 45 67` | one format per screen, `070-123 45 67` in text |
| Personnummer | `121212-1212`, `1212121212`, `19121212-1212`, `191212121212`; `+` for people over 100 | twelve digits with a hyphen, `19121212-1212` (Skatteverket's test number, never a real one in mocks) |
| Postal code | `12345`, `123 45` | `123 45` |
| Org number | `5566778899`, `556677-8899` | `556677-8899` |
| Names | å, ä, ö, é, ü, hyphens and apostrophes (`Ann-Sofie Öhrn`, `D'Angelo`) | as typed |

## Mock data

Plausible Swedish data, never `[Namn]`, `Lorem ipsum` or `123 456 kr`.

- Names that match the audience: Anna Lindqvist, Erik Johansson, Sara Nilsson, Mohammed Ali, Johanna Berg. Not only the five most common surnames on one screen.
- Real-looking places: Göteborg, Umeå, Malmö, Södermalm. Addresses with a street number and postal code.
- Company names in Swedish form: `Bergström Bygg AB`, `Norrlandsfrakt AB`.
- Amounts that look like real business: `18 640 kr`, not round `20 000 kr` everywhere.
- Never present mock numbers as the client's real metrics in anything that leaves the building. Mark them as example data in the handoff.
