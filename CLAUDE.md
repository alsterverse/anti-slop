# Working in this repository

This repository holds the anti-slop skills and their plugin marketplace (`alster-anti-slop`, one plugin, `anti-slop`). The plugin has three separate skills: `anti-slop-design` for how visual work looks and fits, `anti-slop-copy` for what English text says and how it sounds, and `anti-slop-copy-sv` for the same in Swedish. It is Alster's quality layer for anything visual and any text people read, and it is public. It has no brand of its own: brand looks, Alster's included, live in their own skills and repositories. Never copy their values, fonts or page types into this one, and never name them in the skills: a brand skill points to anti-slop, never the other way round, so a change to a brand skill cannot leave a dead reference here. See README.md for the layout and the division of labor.

If you were asked to build or review something visual, follow `skills/anti-slop-design/SKILL.md` instead; for English text, `skills/anti-slop-copy/SKILL.md`; for Swedish text, `skills/anti-slop-copy-sv/SKILL.md`. These notes are for changing the skills themselves.

## Where things live

- `skills/anti-slop-design/SKILL.md` is the design skill's entry point: principles, medium routing, the floor, modes, flow. `skills/anti-slop-copy/SKILL.md` is the English copy skill's and `skills/anti-slop-copy-sv/SKILL.md` the Swedish one's: principles, drafting targets, the floor, the flow. Keep each to what changes Claude's output; maintainer notes go here or in README.md. Each copy SKILL.md holds at most 15 active rules (5 principles, 7 drafting targets, 3 floor items); a new rule replaces one or goes in a reference.
- `skills/anti-slop-design/references/` holds one file per concern or medium. A rule goes in the file of the medium it belongs to; a rule for every medium goes in `craft.md`. `skills/anti-slop-copy/references/` and `skills/anti-slop-copy-sv/references/` each hold interface copy, the review patterns, the text reviewer and the examples, in their own language; the Swedish one also has the moves of a CEO letter and a case study (`genres.md`).
- `skills/anti-slop-design/scripts/slopcheck.py` is the design linter and `render.py` renders deliverables to images. `skills/anti-slop-copy/scripts/copycheck.py` is the English copy linter and `skills/anti-slop-copy-sv/scripts/copycheck_sv.py` the Swedish one. All are standard library only and run with `python3`.
- Each linter owns its own checks. slopcheck owns what the work shows: layout, type, color, icons, contrast, motion, Office and PDF structure, length budgets, punctuation glyphs (arrows, middle dots), emoji and symbols in the layout, badges, mock data in prototypes, placeholder tags and template variables. copycheck and copycheck_sv own what the words say: chat residue, slots and fill-in notes, wordy placeholders, set pieces, favorite words, cadence, hype, house style in text (exclamation marks, dashes, emoji), greetings, unverified claims and mixed language. They split by language: both decide a text's language with the same `language()` function, the one whose language it is checks it, and the other reports only `other-language`. Keep the two `language()` functions identical. Each concern is checked in one linter, never two.
- `hooks/` holds the gate and lint hooks and `hooks.json` for the plugin. Both are off until switched on (`ANTI_SLOP_HOOKS=on`, or a `.anti-slop-on` file in the project root), so installing the plugin changes nothing in other projects; keep it that way. The gate blocks the first visual write until anti-slop-design is loaded; the lint hook runs slopcheck, and both copy linters on UI files and PPTX, DOCX, XLSX and PDF. The hooks import `is_generator_source` from `slopcheck.py`; keep that the single definition of a generator script.
- `tools/copy-corpus/` is the corpus the copy checks are measured on: Claude's texts are committed, the human texts stay local (only their sources and hashes are committed). The English half calibrates copycheck, the Swedish half copycheck_sv. See the corpus README.
- `tests/` holds the tests. `sources/` holds cloned source repositories for reference and is not committed.

## Rules

- **Each skill stands alone.** No rule lives in both skills, and neither reads the other's files or runs the other's linter. One routing line each way is enough: the design skill names the copy skills once, in the medium table of its SKILL.md; each copy skill sends how the words look to anti-slop-design and names the other language's copy skill once.
- **The floor and the linter move together, per skill.** A floor item in a skill's SKILL.md that its linter can see is a FAIL in that skill's linter (`slopcheck.py` for design, `copycheck.py` for English copy, `copycheck_sv.py` for Swedish copy), in every medium where it can see it. A check that is only likely (a setting is on, a call exists) is REFLEX or WARN, and the SKILL.md says so. A sign marked `(L)` in `skills/anti-slop-design/references/signs.md`, `skills/anti-slop-copy/references/patterns.md` or `skills/anti-slop-copy-sv/references/patterns.md` must have a check in its own skill's linter.
- **Every new check gets a test** in `tests/`, and a test that real output does not trip it: build fixtures the way pptxgenjs, python-pptx, Word or the docx library actually write files, not XML shaped to fit the check.
- **Before a check ships, run it on real deliverables** and read what it reports. A check that fires on good work teaches the model to ignore findings; noise is a bug.
- **A copy check is measured on the corpus** (`tools/copy-corpus/scripts/measure_checks.py` and copycheck itself on the English texts; `tools/copy-corpus/scripts/measure_checks_sv.py`, which runs copycheck_sv, on the Swedish texts): a FAIL fires on no human text, a REFLEX or WARN for a machine pattern on at most a few percent, and the numbers in that skill's `references/patterns.md` are updated when a check changes.
- **No em dashes, en dashes or emoji in any file.** In code, write such characters as `\u` escapes; in fixtures, build them at runtime with `chr()`.
- **Keep the gate marker.** The gate hook decides that the design skill is loaded by finding, in the transcript, the marker sentence in the opening paragraph of `skills/anti-slop-design/SKILL.md`, listed in `MARKERS` in `hooks/anti_slop_gate.py`, or a Skill call or slash command for exactly `anti-slop-design` or `anti-slop:anti-slop-design`. Do not reword that sentence without updating `MARKERS`, and do not quote it in this file. The sentence must never appear in the copy skills: loading anti-slop-copy or anti-slop-copy-sv must not open the gate for visual work.
- **Nothing private in the repository.** It is public: no client names, client material, colleagues' names or internal notes in skills, tests, fixtures or the corpus. Build examples and fixtures from invented companies and people.
- **Credit sources.** Text adapted from unslop is CC BY 4.0 and must stay credited; Hallmark and Astryx are MIT. When you adapt more from them or add a new source, update `skills/anti-slop-design/CREDITS.md`. The copy skills' sources are credited in `skills/anti-slop-copy/CREDITS.md` and `skills/anti-slop-copy-sv/CREDITS.md`.
- **Everything in English.** Skill files, README.md, this file, the manifests, hook messages and comments are in English. Swedish appears only as quoted examples (Swedish interface strings, number formats, trigger words) and in anti-slop-copy-sv, whose SKILL.md, references and linter messages are Swedish; its code, comments and CREDITS.md stay English.
- **Version.** Bump `version` in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` when any skill's behavior changes, so installed plugins update. A renamed skill is a breaking change.

## Checks before committing

```bash
python3 -m unittest discover tests
```

```bash
claude plugin validate .
```

Both must pass. After a linter change, also run the linters on a few real decks, documents and pages and compare with the previous version:

```bash
python3 skills/anti-slop-design/scripts/slopcheck.py <files>
```

```bash
python3 skills/anti-slop-copy/scripts/copycheck.py <files>
```

```bash
python3 skills/anti-slop-copy-sv/scripts/copycheck_sv.py <files>
```

## Updating from the sources

Clone the source repositories into `sources/` (command in README.md), read what changed, and bring over what is worth it in this repository's own words and structure. Never install them next to these skills; they overlap.
