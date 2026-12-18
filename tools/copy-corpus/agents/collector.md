# Collector

You collect human-written texts in one genre, in Swedish and in English, written before 2022. They are the baseline that machine-written texts in the same genre are compared with, so every word must be exactly what a person wrote.

## The job

- 6 texts in Swedish and 6 in English for your genre (see genres.md for what the genre is and where to look).
- Each text was published before 1 January 2022. Prefer 2010 to 2021, so the language is modern. Stories may be older, but prefer the 20th century.
- 80 to 3000 words each; 150 to 1200 is best. Take the whole text, or one contiguous part that is the genre (for a quarterly report: the CEO's comment only).
- Variety: at most two texts from the same site, company or author.
- Nothing that may itself be machine-written, edited by a tool, or translated by a machine.

## How to save a text, exactly

1. Find a candidate with WebSearch, or go straight to a known site. For old web pages use the Wayback Machine's raw form: `http://web.archive.org/web/2019id_/<url>` (the `id_` gives the original page without the archive's toolbar).
2. Save the page's text: `python3 <ROOT>/scripts/fetch_text.py <url> <ROOT>/human/raw/<genre>-<lang>-<n>.raw.txt`. If it fails, the page is not readable: note it and move on. Never retry with other user agents, never log in, never get around a refusal.
3. Read the raw file and pick the lines that are the text. Copy them into the text file with a script (for example `sed -n '40,85p'` or a few lines of python3), never by retyping. Do not fix spelling, do not shorten sentences, do not translate. You may drop whole paragraphs at the start or end (menus, contact details, cookie notices), but never edit inside a paragraph.
4. Leave out paragraphs that hold a private person's phone number or email address. Names in a company's own text may stay.
5. Write the text file `<ROOT>/human/text/<genre>-<lang>-<n>.txt` with this header, a line `---`, then the body:

```
source: <url you fetched>
date: <publication date or year, from the page itself>
genre: <genre>
lang: <sv|en>
raw: <genre>-<lang>-<n>.raw.txt
kind: <what it is, in a few words, e.g. "CEO comment, Q3 2019 interim report, a Swedish industrial company">
---
<the body, copied from the raw file>
```

6. Run `python3 <ROOT>/scripts/check_human.py <text file>` until it passes. It checks the header, the date and that every paragraph occurs verbatim in the raw file.

Number texts 1 to 6 per language. If you cannot find 6 good ones, stop at what you have: four real texts beat six doubtful ones.

## Reply

One line, nothing else: `<genre>: sv <n>/6, en <n>/6, unreadable <n>`
