# anti-slop

Work made with AI is easy to spot. Pages get a purple gradient and an emoji on every bullet, and Claude's texts arrive with a chat reply nobody deleted, brackets where the facts should be and one short sentence after another. anti-slop is three skills and three linters for Claude Code that catch these tells and fix them, in English and Swedish. Built by [Alster](https://alster.se), an AI-native product studio in Stockholm.

## What it changes

Measured on a corpus of 106 texts by Claude, 160 by four other models and 96 written by people before 2022, in ten genres, nine per language (see [The corpus](#the-corpus)):

| | Without anti-slop | With anti-slop |
| --- | --- | --- |
| Claims not in the brief, 20 English texts on Sonnet | 82 | 10 |
| Claims not in the brief, 20 Swedish texts on Sonnet | 60 | 12 |
| Median sentence length in Swedish (people write 16 words) | 12.3 words | 16.9 words |

The chat reply or notes left around the text, the tell the copy linters fail outright, turn up in 46 percent of Claude's English texts and 54 percent of its Swedish ones, and in none of the human texts.

The design linter on a hero section written the way models write them ([tests/fixtures/slop/Hero.tsx](tests/fixtures/slop/Hero.tsx)), three of its 20 findings:

```
FAIL    ai-gradient        tests/fixtures/slop/Hero.tsx:3
        Purple/violet hue-to-hue gradient (purple to blue)
        fix: One neutral surface; the accent only where it means something
FAIL    eyebrow            tests/fixtures/slop/Hero.tsx:5
        Eyebrow or badge above the heading: "Introducing Nova 2.0"
        fix: Remove it; the heading carries itself. Real news becomes a quiet text link
REFLEX  off-grid           tests/fixtures/slop/Hero.tsx:9
        Off-grid value mt-[13px]
        fix: A step on the 4px scale (2px only for nudges inside small controls)

10 FAIL, 7 REFLEX, 3 WARN in 1 file(s)
```

It reads HTML, CSS, JSX and TSX, Vue, Svelte and SVG, PowerPoint, Word and Excel files, PDF, and the scripts that generate them.

## The three skills

- **anti-slop-design** makes Claude create and clean up visual work so it looks designed, not AI-generated, in any medium, size or format: web and apps, presentations, reports and documents, PDF, Excel, email, social images, posters and diagrams. It also applies when a script generates the deliverable (pptxgenjs, python-pptx, docx, openpyxl, reportlab).
- **anti-slop-copy** makes English text sound written, not generated, in any medium: emails, LinkedIn posts, proposals, case studies, reports, CEO letters, job ads, web and interface copy.
- **anti-slop-copy-sv** does the same for Swedish text. It is written in Swedish and has its own Swedish linter.

Each skill stands alone, with its own rules, its own linter and its own tests. The design skill decides how the work looks and how much room the words get; the copy skills decide what the words say, each in its own language.

Built and maintained by Tom Murray ([@Tommurray44](https://github.com/Tommurray44)) at Alster. Questions and suggestions go in an [issue](https://github.com/alsterverse/anti-slop/issues). A finding on work that is fine is a bug: report it with the [false positive template](https://github.com/alsterverse/anti-slop/issues/new?template=false-positive.md).

The design skill merges three open-source projects and takes rules from a fourth:

| Source | What we took |
| --- | --- |
| [unslop](https://github.com/heydamir/unslop) (CC BY 4.0) | The process: audit, direction, nine passes. The slop catalog. The token tables. The image guide |
| [Hallmark](https://github.com/nutlope/hallmark) (MIT) | The floor and the FAIL/REFLEX/WARN tiers. Ask once for material. Never invent facts. Layout numbers. A reviewer in fresh context. A redesign that keeps all the wiring |
| [Astryx](https://github.com/meta/astryx) (MIT) | Frame-first layout. Rows instead of cards. Elevation by what actually overlaps. States for system, user and AI agents. The contrast test for non-text |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (MIT) | Rules only, rewritten: forms after an error, maps, charts with a finding and a table, zoom left on, long tokens and clipped text, WCAG 2.2 focus, dragging and target size, IME input in chat. Not its style databases, which pick a look by industry |
| [21st.dev](https://github.com/serafimcloud/21st) (MIT) | Nothing copied. A component registry, not an anti-slop source. It gave the rule on restyling registry components |

On top of that: rules per medium (presentations, documents, spreadsheets, graphics and email), rules for Swedish deliverables (language settings, long compounds, number, money and date formats, mock data), a deterministic linter that reads code, Office files and PDF, and a render script that turns everything into images for review.

The copy skill is built on Alster's own corpus (see [The corpus](#the-corpus)) and on ideas from [stop-slop](https://github.com/hardikpandya/stop-slop), [humanizer](https://github.com/blader/humanizer), [avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing) and [slop-forensics](https://github.com/sam-paech/slop-forensics), all MIT. It covers English. The Swedish copy skill, **anti-slop-copy-sv**, is built the same way on the Swedish half of the corpus.

## Install

anti-slop has no brand of its own. If you have a brand skill for what your company sends as itself (Alster uses its own for decks, proposals and case sheets), that skill decides the look and anti-slop sits on top as the quality layer. Prototypes, products and client work never take the sender's own look.

As a Claude Code plugin:

```bash
claude plugin marketplace add alsterverse/anti-slop
```

```bash
claude plugin install anti-slop@alster-anti-slop
```

The plugin installs the three skills and two hooks. The hooks stay off until you switch them on, so installing the plugin does not change how Claude Code behaves in your other projects (see [How it always starts right](#how-it-always-starts-right)).

Locally from cloned repositories, with links so changes show at once:

```bash
mkdir -p ~/.claude/skills && ln -sfn "$PWD/skills/anti-slop-design" ~/.claude/skills/anti-slop-design && ln -sfn "$PWD/skills/anti-slop-copy" ~/.claude/skills/anti-slop-copy && ln -sfn "$PWD/skills/anti-slop-copy-sv" ~/.claude/skills/anti-slop-copy-sv
```

Start a new Claude Code session afterwards.

Since version 1.0.0 the hooks are off by default. Set `ANTI_SLOP_HOOKS=on` to keep them, as below. They run through a POSIX shell, so on Windows they need Git Bash.

Version 0.5.0 renamed the skills: `anti-slop` is now `anti-slop-design`, and `anti-slop-writing` is now `anti-slop-copy`. Update any CLAUDE.md, AGENTS.md or hook setting that loads them by the old names.

### Codex, Cursor, Antigravity and other tools

All three skills follow the open [Agent Skills](https://agentskills.io/specification) format: a folder with `SKILL.md`, `references/` and `scripts/`. They work in any tool that reads the format, whatever the model. The linters and the render script are python3 with no dependencies and can be run by any agent.

Install with the GitHub CLI. Pick the tool with `--agent` (for example `cursor`, `codex` or `antigravity`); `--scope user` makes the skill available in every project. Install one skill or all; none needs another:

```bash
gh skill install alsterverse/anti-slop anti-slop-design --agent cursor --scope user
```

```bash
gh skill install alsterverse/anti-slop anti-slop-copy --agent cursor --scope user
```

```bash
gh skill install alsterverse/anti-slop anti-slop-copy-sv --agent cursor --scope user
```

Update with `gh skill update`.

The hooks and the marketplace exist only in Claude Code. Without them there is no gate that forces the design skill and no lint after every file. Two things replace them:

1. Rules in the project's `AGENTS.md`, which Codex and Cursor, among others, read:

   ```
   Before creating or changing anything visual (pages, apps, decks, documents, PDFs, spreadsheets, graphics), load the anti-slop-design skill and follow it. Run its scripts/slopcheck.py on what you made and fix every FAIL before handing off.
   Before writing English text other people will read, load the anti-slop-copy skill and follow it. Run its scripts/copycheck.py on the text and fix every FAIL before handing off.
   Before writing Swedish text other people will read, load the anti-slop-copy-sv skill and follow it. Run its scripts/copycheck_sv.py on the text and fix every FAIL before handing off.
   ```

2. The linters in pre-commit or CI. They exit with code 1 on a FAIL, and with `--strict` on a REFLEX too:

   ```bash
   python3 <path to anti-slop-design>/scripts/slopcheck.py <folder>
   ```

   ```bash
   python3 <path to anti-slop-copy>/scripts/copycheck.py <folder>
   ```

   ```bash
   python3 <path to anti-slop-copy-sv>/scripts/copycheck_sv.py <folder>
   ```

The skills are written and tested with Claude. Other models follow the rules with varying precision, but the linters give the same answer whichever model wrote the file. Tell us how they work in other tools.

## Use

The design skill triggers on its own when you ask for a new interface, deck or document, or want the AI look gone. Or call it directly:

```
/anti-slop-design a dashboard for delivery tracking
/anti-slop-design a board deck on Q4 for Bergström Bygg
/anti-slop-design unslop reports/final-report.docx
/anti-slop-design add a settings page to the app
/anti-slop-design unslop src/app/page.tsx
/anti-slop-design audit https://example.com
```

The copy skills trigger when you ask for English or Swedish text other people will read. Or call them directly:

```
/anti-slop-copy a LinkedIn post about passing ISO 27001
/anti-slop-copy unslop proposal/summary.docx
/anti-slop-copy audit draft.md
/anti-slop-copy-sv ett inlägg om att vi klarade ISO 27001
/anti-slop-copy-sv granska offert/sammanfattning.docx
```

Installed as a plugin, the same skills are also reachable as `/anti-slop:anti-slop-design`, `/anti-slop:anti-slop-copy` and `/anti-slop:anti-slop-copy-sv`.

The design skill has four modes: **Build** (new from scratch, one question about material first), **Extend** (a new part in something that exists: a screen in an app, slides in a deck, a section in a report; it reuses the system and asks nothing), **Unslop** (existing work, one stop to approve the direction) and **Audit** (a report only). The copy skills have three: **Write**, **Edit** (unslop) and **Audit**. Say "quick" or "prototype" for fast mode: no questions, no reviewer, and the floor still applies.

## How it always starts right

Three layers make sure the design skill is loaded before visual work is written, not only when someone remembers to ask for it. The two hooks are off until you switch them on:

- for yourself, in every project: `"env": { "ANTI_SLOP_HOOKS": "on" }` in `~/.claude/settings.json`
- for one project and everyone working in it: the same line in that project's `.claude/settings.json`, or an empty file `.anti-slop-on` in the project root

The layers:

1. **A rule in CLAUDE.md:** "load anti-slop-design before writing UI". It covers the intent, but it is still the model's choice.
2. **The gate hook** (`hooks/anti_slop_gate.py`, PreToolUse): the first write to a visual file in a session is denied until anti-slop-design is loaded. Visual files are UI files (`.tsx`, `.jsx`, `.css`, `.html`, `.vue`, `.svelte`, `.astro`, `.svg`) and scripts that build decks, documents, workbooks or PDFs. After that, everything passes. Loading anti-slop-copy or anti-slop-copy-sv does not open the gate.
3. **The lint hook** (`hooks/anti_slop_lint.py`, PostToolUse): runs `slopcheck.py` on every UI file and generator script that is written, and on every `.pptx`, `.docx`, `.xlsx` or `.pdf` a command just created. It also runs `copycheck.py` and `copycheck_sv.py` on UI files with text (HTML, JSX/TSX, Vue, Svelte, Astro, SVG) and on new `.pptx`, `.docx`, `.xlsx` and `.pdf` files; each checks only text in its own language. Floor violations (FAIL) go straight back to Claude. After an Edit, only the lines just written are judged.

With the plugin, both hooks come along (`hooks/hooks.json`), switched off until `ANTI_SLOP_HOOKS=on` or `.anti-slop-on`. If you installed the skills by hand, wire the hooks into `~/.claude/settings.json` and point them at the scripts in the repository. Do not have both at once, or every hook runs twice.

The hooks never touch the skills' own repository, tests and fixtures, or files with the marker `slop-ignore-file`. A script counts as a generator only if it both imports a document library and writes a file; a script that only reads a docx is left alone. After a Bash command, only files that a generator script or a conversion in that command created are linted, and each file version is reported once per session.

The copy skills have no gate: text is written everywhere, and a block on every Markdown file would be noise. To make them reliable, add a line to CLAUDE.md: "Before writing text other people will read, load anti-slop-copy for English and anti-slop-copy-sv for Swedish." The lint hook still runs the copy checks on every UI file and every `.pptx`, `.docx`, `.xlsx` and `.pdf` that is created.

Where the hooks are switched on, turn them off again for a project with an empty file `.anti-slop-off` in the project root, or turn one off with `ANTI_SLOP_GATE=off` or `ANTI_SLOP_LINT=off`.

## The linters

Each skill has its own linter. All are standard library only, report in the same three tiers and take waivers the same way.

- **FAIL:** the floor, never ships. Exit code 1.
- **REFLEX:** a default models fall into. Fix it, or waive it with a real reason: `slop-ignore: <check> <reason>` in a comment, or for a `.pptx`, `.docx`, `.xlsx` or `.pdf` a file beside it named `<file>.slopignore` with one `<check> <reason>` per line.
- **WARN:** needs a human look.

`--json` gives machine-readable output and `--strict` fails on REFLEX as well (good in CI).

### slopcheck.py, the design linter

`skills/anti-slop-design/scripts/slopcheck.py` finds the common AI tells in how the work looks: in HTML, CSS, JSX/TSX, Vue, Svelte, SVG, Tailwind classes and HTML email; in `.pptx`, `.docx` and `.xlsx` (gradients, glow, emoji, capitals, font sprawl, shrunk text, text walls, filler slides, fake headings, 3D and pie charts); in PDF through poppler; and in scripts that generate decks, documents and PDFs. Contrast is computed where a CSS rule sets both the text color and the background, with tokens resolved from the file, the folder and the project. In the text it sees only what the layout shows: emoji, arrows glued to links, middle-dot strings, mock data (`Lorem ipsum`, `John Doe`, `Acme`), open placeholder tags and unrendered template variables. For access it flags zoom turned off in the viewport, `word-break: break-all` on body text and a web map whose attribution is hidden. What the words say is left to copycheck.

```bash
python3 skills/anti-slop-design/scripts/slopcheck.py src/
```

`--no-project` lints a single file without the project-wide checks.

### copycheck.py, the copy linter

`skills/anti-slop-copy/scripts/copycheck.py` reads English text (a text that is mostly Swedish gets one WARN, `other-language`, and is left to copycheck_sv): Markdown and plain text when the file is named (not when a folder is walked), text from stdin with `-`, the visible text of HTML, JSX/TSX, Vue, Svelte, Astro, MDX and SVG, and the text of `.docx`, `.pptx`, `.xlsx` and PDF.

```bash
python3 skills/anti-slop-copy/scripts/copycheck.py proposal.docx
```

```bash
pbpaste | python3 skills/anti-slop-copy/scripts/copycheck.py -
```

The checks are measured on the corpus. On its English human texts the FAIL check never fires, and the checks for machine patterns fire on at most 2 percent of them:

- **FAIL `chat-residue`:** the chat reply left in the text, like "Here's a draft:" at the top or "Want me to make a shorter version?" at the end. In DOCX, PPTX, PDF, Markdown, text and HTML.
- **WARN `fill-in-note`** and **`slot`:** notes about what to fill in, and every bracketed slot where a fact should be.
- **WARN `wordy-placeholder`:** a field placeholder that gives an instruction (`Search anything...`) where a format or one word belongs.
- **REFLEX `not-just-but`, `summary-opener`, `inflation`, `ai-words`:** the older models' set pieces.
- **WARN `rhythm`:** short sentences and a colon in every other line, in DOCX, Markdown and text of 150 words or more.
- **REFLEX `hype`, `exclamation`, `em-dash`, `greeting`, `emoji-in-text`:** Alster's house style, not machine tells. People use dashes and exclamation marks more than Claude does; waive them for a client whose style uses them.
- **WARN `unverified-claim`** and **`mixed-language`:** a claim or metric to confirm, and a Swedish line in an English text.

`--quiet` hides WARN.

### copycheck_sv.py, the Swedish copy linter

`skills/anti-slop-copy-sv/scripts/copycheck_sv.py` reads Swedish text from the same files and in the same way, with the same check names and tiers and its messages in Swedish. A text that is mostly English gets one WARN, `other-language`, and is left to copycheck; both linters decide a text's language with the same function, so every text is checked by exactly one of them.

```bash
python3 skills/anti-slop-copy-sv/scripts/copycheck_sv.py offert.docx
```

Measured on the Swedish half of the corpus (54 Claude texts, 45 human texts):

- **FAIL `chat-residue`:** "Här är ett utkast:" at the top, "Vill du att jag skriver en kortare version?" or "Skicka gärna siffrorna så gör jag en färdig version" at the end. 44 percent of Claude's Swedish texts, no human text.
- **WARN `fill-in-note`** and **`slot`:** notes to the person who asked ("Fyll i det som står inom hakparenteser", "Jag har gissat att") in 48 percent, bracketed slots in 69 percent; neither in a human text.
- **WARN `rhythm`:** sentences under 13 words on average with four colons or more per 1000 words, in 28 percent of Claude's texts and no human text.
- **REFLEX `not-just-but`, `summary-opener`, `inflation`:** "inte bara X utan också Y", "Sammanfattningsvis", "spelar en avgörande roll". Rare in both Claude's and people's Swedish; there for text from other tools.
- **REFLEX `hype`, `exclamation`, `em-dash`, `greeting`, `emoji-in-text`:** Alster's house style. People used hype words and translated English ("i världsklass", "ta till nästa nivå") in 13 percent of their texts and Claude in 2, and dashes and exclamation marks in about a third against 7 percent. The dialogue dash and ranges are Swedish typography and are not reported.
- **WARN `unverified-claim`**, **`wordy-placeholder`** and **`mixed-language`:** a claim to confirm, an instruction in a field placeholder, and an English line in a Swedish text.
- **WARN `translated-loan`:** a loan people in working life write as it is, rendered in Swedish (`öppen källkod`, `tidsfrist`, `dagordning`, `säkerhetskopia` and eleven more). Measured in Språkbanken's Korp: in job ads from 2024 `deadline` stands 7 211 times against 312 for `tidsfrist`, in SOU the other way round. Claude wrote such a rendering in 4 of 48 probe texts, people in none of theirs. Built with a research swarm, described in `tools/copy-corpus/loanwords/`.

### Rendering

Render for review (PDF and Office files become one image per page, web pages become screenshots):

```bash
python3 skills/anti-slop-design/scripts/render.py report.pdf
```

Full rendering of PPTX and DOCX needs LibreOffice (`brew install --cask libreoffice`) or `--keynote` on a Mac with Keynote or Pages; without them only the first page is rendered, through Quick Look. Web screenshots are taken with Playwright. Without Playwright, headless Chrome is used, but only for the first screen and only at widths from 500 pixels, because headless Chrome never lays out a page narrower than that. Check the phone width in a browser with device emulation. `--size 1200x630` gives an exact size for social images and email.

Test the linters and the hooks:

```bash
python3 -m unittest discover tests
```

## The corpus

The copy checks rest on a measurement, not on lists from the internet. `tools/copy-corpus/` holds the tools and Claude's texts:

- **Claude:** 106 texts from Haiku, Sonnet and Opus, on 40 briefs in ten genres (landing page, LinkedIn post, proposal summary, CEO letter, case study, reply to a customer complaint, internal email, bedtime story, opinion piece, job ad), in English and Swedish; 52 of them are English. Each text was written by a fresh agent without the user's own instructions (CLAUDE.md).
- **People:** 96 texts in the same genres, 51 of them English, published before 2022, saved verbatim and checked against the source. They stay local; the repository holds their source, date and hash (`config/human-manifest.json`).
- **Other models:** 160 English texts from gpt-4o-mini, gpt-4.1-nano, gemini-2.5-flash-lite and grok-4-fast, from slop-forensics.

The main finding: today's Claude models write almost no classic slop. What gives them away in English is the chat reply or notes left in the text (46 percent of their texts, none of the human ones), brackets instead of facts (73 percent against 2), and the cadence: short sentences (a median of 13 words against 19) and colons. The classic phrases come from the other models (31 to 37 percent of their texts), and dashes and exclamation marks are more common in human text than in Claude's.

The limits:

- The human side has gaps: two case studies (14 pages could not be read), three English and no Swedish customer emails, bedtime stories from 1902 to 1926, and municipal memos in place of internal team emails.
- Markup is lost when web pages are saved as text, so bold, headings and lists cannot be compared with people.
- Claude ran as Claude Code agents. The Explore agent's system prompt tells it to avoid emoji, so emoji are not measured. 14 Haiku texts answered another message in the session instead of the brief and are left out.
- The other models exist only in English and come from other prompts.
- About 50 texts per side in English is enough to see large differences, not small ones.

The Swedish half calibrates anti-slop-copy-sv: Claude gives itself away the same way in Swedish (the chat reply or notes in 54 percent of the texts, brackets in 69, short sentences, "du" to the reader in 85 percent against 42), and people used more hype words, dashes and exclamation marks than Claude did. There is no Swedish text from other models yet. In an A/B test on Sonnet the Swedish skill cut claims not in the brief from 60 to 12 in 20 texts and moved the median sentence from 12 to 17 words, at the cost of somewhat thinner texts where the brief was thin; a genre reference for CEO letters and case studies closed most of that gap, and the CEO letters now score above the control (`tools/copy-corpus/README.md` has the numbers). `tools/copy-corpus/README.md` describes how to rebuild the corpus. The tests check that both copy linters keep their rates on Claude's texts and, when the human texts are present locally, that their FAIL checks never fire on them.

## Structure

```
skills/anti-slop-design/
  SKILL.md              principles, medium, the floor, modes, flows for build, unslop and audit
  references/
    craft.md            the nine passes: spacing, color, icons, copy and fit, type, layout, details, image, motion
    decks.md            presentations: storyline, action titles, master, type, slide tells
    documents.md        reports, memos, one-pagers, DOCX and PDF
    spreadsheets.md     Excel and Google Sheets
    graphics.md         social images, posters, diagrams, illustration in code, HTML email
    office.md           Office files built in code: fonts that survive, language, titles, charts
    tokens.md           starting values: ramps, type, radius, depth, motion, token skeleton
    layout.md           app screens, landing pages, components, responsive
    states.md           states, forms, dialogs, AI interfaces
    signs.md            the slop catalog for audits
    visuals.md          pictures: priority, the deletion test, generated images
    data-viz.md         charts and numbers
    redesign.md         unslop and redesign: inventory, depth, what is kept
    review.md           the reviewer in fresh context
    swedish.md          Swedish deliverables: language setting, compounds, numbers, dates, mock data
  scripts/slopcheck.py  the design linter
  scripts/render.py     rendering to images for review
  CREDITS.md            licenses and changes
skills/anti-slop-copy/
  SKILL.md              principles, drafting targets, the floor, the flow
  references/
    interface.md        interface and web copy
    patterns.md         the patterns for the review pass, with measurements from the corpus
    review.md           the reviewer in fresh context for text
    examples.md         before and after
  scripts/copycheck.py  the copy linter
  CREDITS.md            sources and licenses
skills/anti-slop-copy-sv/
  SKILL.md              the same for Swedish, in Swedish
  references/           interface copy, genre moves for CEO letters and cases, review patterns, reviewer and examples, in Swedish
  scripts/copycheck_sv.py  the Swedish copy linter
  CREDITS.md            sources and licenses
tools/copy-corpus/      the corpus: briefs, Claude's texts, measurement scripts
hooks/                  gate and lint hooks, off until switched on, hooks.json for the plugin
tests/                  tests for the linters and the hooks
sources/                cloned source repositories (ignored by git)
```

## Updating from the sources

The sources keep developing. Clone them again and compare when you want to bring in something new:

```bash
rm -rf sources && mkdir sources && cd sources && for r in meta/astryx heydamir/unslop nutlope/hallmark serafimcloud/21st hardikpandya/stop-slop blader/humanizer conorbronsdon/avoid-ai-writing sam-paech/slop-forensics; do git clone --depth 1 https://github.com/$r.git; done
```

## License

The repository is MIT licensed, copyright Alster: see [LICENSE](LICENSE). Text based on unslop is still covered by CC BY 4.0, and the parts from Hallmark and Astryx by their MIT licenses. Attribution and license texts are in [skills/anti-slop-design/CREDITS.md](skills/anti-slop-design/CREDITS.md) and [skills/anti-slop-copy/CREDITS.md](skills/anti-slop-copy/CREDITS.md) and [skills/anti-slop-copy-sv/CREDITS.md](skills/anti-slop-copy-sv/CREDITS.md), and must travel with any copy.
