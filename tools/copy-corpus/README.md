# The copy corpus

The basis for the copy skills and their linters: anti-slop-copy and `copycheck.py` for English, anti-slop-copy-sv and `copycheck_sv.py` for Swedish. The question: which traits separate AI text from human text in the same genres, and which of them can a linter see without firing on human text? The corpus holds English and Swedish texts; each skill uses its own half.

## Contents

| Part | Where | In git |
| --- | --- | --- |
| 40 briefs (10 genres, 2 variants, English and Swedish) | `config/briefs.json` | yes |
| 106 texts from Claude (Haiku 26, Sonnet 40, Opus 40), 52 of them English | `config/ai-corpus.jsonl` | yes, with characters outside ASCII as `\u` escapes |
| 96 human texts from before 2022, verbatim, 51 of them English | `human/text/` and `human/raw/` | no, only source, date and hash in `config/human-manifest.json` |
| 160 English texts from four other models (slop-forensics, MIT) | `extra/` | no, fetched with `scripts/fetch_extra.py` |
| Measurement scripts | `scripts/` | yes |
| The collectors' role and the genre guide | `agents/` | yes |

The genres: landing page, LinkedIn post, proposal summary, CEO letter, customer case study, reply to a customer complaint, internal email, bedtime story, opinion piece and job ad.

## How it was built

1. **Claude.** A fresh agent per text, on the model the brief names, with the brief as an ordinary chat message. The briefs never mention AI or slop. The agents ran as Claude Code agents of the Explore type, which do not get the user's CLAUDE.md; ordinary agents got it and wrote accordingly (no dashes, refused to invent), so that round is not used.
2. **People.** Ten collecting agents, one per genre, found texts published before 2022, saved the page with `scripts/fetch_text.py` and copied the text out with scripts, never by hand. `scripts/check_human.py` checks that every paragraph is in the saved page verbatim and that the date is before 2022.
3. **Other models.** Essays and mixed answers from gpt-4o-mini, gpt-4.1-nano, gemini-2.5-flash-lite and grok-4-fast, from the datasets slop-forensics published.

## Measure

```bash
python3 scripts/fetch_extra.py        # other models, once
python3 scripts/analyze.py            # traits per text, AUC and genres: out/report.md, out/ngrams-*.md
python3 scripts/candidates.py         # candidate patterns per side and model: out/candidates.md
python3 scripts/measure_checks.py     # the check patterns, per side and language
python3 scripts/measure_checks_sv.py  # copycheck_sv on every text, per check and side; human hits by id
```

To measure the English linter itself, run `copycheck.py` on the English texts, one file per text. `measure_checks_sv.py` runs the Swedish linter on all texts (the English ones must get only `other-language`) and lists every human text a check fired on; `--hits <check>` prints the matches. The tests in `tests/` run both linters on Claude's texts, and on the human ones when they are present locally.

## Findings

English, the half the copy skill uses:

| Trait | Claude | People | Other models |
| --- | --- | --- | --- |
| The chat reply left in the text (at the top or the end) | 37 % | 0 % | 6 % |
| Notes about what to fill in | 35 % | 0 % | 0 % |
| Brackets instead of facts | 73 % | 2 % | 2 % |
| Median sentence length | 13 words | 19 words | |
| "Not just X but Y" | 0 % | 2 % | 31 % |
| "In conclusion" and similar | 0 % | 0 % | 33 % |
| Inflated significance ("plays a pivotal role") | 0 % | 0 % | 35 % |
| Three or more favorite words (delve, foster, pivotal) | 0 % | 2 % | 37 % |
| Dashes as punctuation | 2 % | 39 % | 26 % |

The full tables are in the copy skill's `references/patterns.md`. The Swedish half shows the same profile for Claude (the chat reply or notes in 54 % of the texts, brackets in 69 %, against 0 % for people); its numbers are in anti-slop-copy-sv's `references/patterns.md`.

## Does the skill help?

An A/B test on Sonnet, 2026-12-16. The 20 English briefs were written twice: once as an ordinary chat reply, once by an agent that read and followed the anti-slop-copy skill. Both returned the text and their notes to the person in separate fields, so chat residue could not differ and the test measures everything else. Blind judges (a fresh Opus agent per batch, not told which text came from which run) listed every claim not in the brief, counted slots, and scored how specific and alive each text is and how machine-written it reads, from 1 to 5.

| | Without the skill | With the skill |
| --- | --- | --- |
| Claims not in the brief | 82, in 16 of 20 texts | 10, in 5 of 20 texts |
| Reads machine-written (1 to 5) | 2.60 | 2.10 |
| Specific and alive (1 to 5) | 3.25 | 2.80 |
| Bold lead-ins, colon cadence (rhythm WARN) | 10 % of texts | 0 % |
| Median sentence length (people: 19 words) | 14.6 words | 16.6 words |

The skill cut invented claims by nearly 90 %, but where the brief was thin (case studies, landing pages, posts) its texts came out thin: the sentences that would make them worth reading were left as slots. Drafting target 2 was changed so that the reader's world and what is true of the subject in general carry the energy, and a slot stands for one fact, never for that sentence. The eight weakest briefs were run again and judged blind together with both earlier versions:

| Eight briefs | Without the skill | Skill, first version | Skill, now |
| --- | --- | --- | --- |
| Claims not in the brief | 69, in 8 of 8 texts | 7 | 7 |
| Specific and alive (1 to 5) | 3.38 | 1.75 | 3.00 |
| Reads machine-written (1 to 5) | 3.00 | 2.75 | 2.62 |

Case studies stay slot-heavy without material: the facts are the story, so the skill asks for them. Twenty briefs and one judge per text is enough to see these differences, not to rank small ones.

## Does the Swedish skill help?

The same test for anti-slop-copy-sv, 2026-12-17: the 20 Swedish briefs written on Sonnet as an ordinary chat reply and by an agent that read and followed the skill, one fresh Explore agent per text, text and handoff returned apart. Five blind Opus judges, eight texts each. `scripts/ab_sv.py` builds the batches and the report; the texts are in `out/ab-sv/` (local).

| | Without the skill | With the skill |
| --- | --- | --- |
| Claims not in the brief | 60, in 16 of 20 texts | 12, in 8 of 20 texts |
| Reads machine-written (1 to 5) | 2.35 | 2.25 |
| Specific and alive (1 to 5) | 3.15 | 2.85 |
| Median sentence length (people: 16 words) | 12.3 words | 16.9 words |
| Colons per 1000 words, median | 2.2 | 0 |
| Rhythm WARN, house style REFLEX | 2 and 4 | 0 and 0 |
| Slots | 21, in 10 texts | 49, in 17 texts |

As in English, the skill nearly stopped invented claims and brought the cadence close to people's, but thin briefs gave thin texts: the solution in a customer reply became a slot, and the CEO letters repeated the figures without saying what they mean. Drafting target 2 now says that explaining what a given fact means is not inventing, and that the text must still say something when its slots are read as empty. The nine weakest briefs were run again and judged blind together with both earlier versions:

| Nine briefs | Without the skill | Skill, first version | Skill, now |
| --- | --- | --- | --- |
| Claims not in the brief | 44, in 8 of 9 texts | 6 | 3 |
| Specific and alive (1 to 5) | 3.11 | 2.44 | 2.67 |
| Reads machine-written (1 to 5) | 2.22 | 2.00 | 2.00 |

The gap that is left comes mostly from slots where the test could not ask: nobody answered the questions the skill puts in the handoff, so a customer reply without a known remedy or a CEO letter without the year's events stays short. With the material, those slots become the text.

A third round, 2026-12-17, aimed at CEO letters and case studies, where the gap was largest. Human Swedish CEO letters in the corpus are 240 to 670 words (median 380) and judge and explain the figures; Claude's were 60 to 110 words and repeated them. A genre reference (`references/genres.md` in the Swedish skill) now gives both genres their moves: the judgement of the period, what the figures mean, the context, what the company does and what comes next; for a case, the client's world, the problem, what was built, what changed and the client's voice. The two CEO letters and two cases were written twice each with it and judged blind with the earlier versions (the judges were told that arithmetic on the brief's own figures is not invented):

| Four briefs | Without the skill | Skill, second round | Skill with the genre reference |
| --- | --- | --- | --- |
| Specific and alive, CEO letters | 3.00 | 2.00 | 3.75 |
| Specific and alive, cases | 3.50 | 2.00 | 2.75 |
| Claims not in the brief | 19, in 4 of 4 texts | 0 | 7, in 6 of 8 texts |
| Words, CEO letters | 100 to 103 | 79 to 81 | 197 to 239 |

The CEO letters now beat the control: they turn the margin into kronor, say what the figures mean and what the next quarter depends on. The cases improved but stay below a control that invents a dozen facts per case. The claims that came back are small and of one kind: reasoning true of the industry written as a fact about the company, or a typical scene written as an event at the client. A line in the genre reference saying so was tried on four more texts and changed nothing (4 claims before and after), so it was removed; the fresh-context reviewer is where such claims are caught.

## Loans that should stay loans

A research swarm, 2026-12-18, in `loanwords/`: 24 agents, one per working-life domain plus two skeptics, proposed 449 pairs of an English word Swedes write as it is and the Swedish rendering a careful writer or a model would choose. A script counted every term in Språkbanken's Korp per register (forums, job ads from 2024, newspapers from 2024, SOU) in batched count queries, checked against single-term counts with no difference on 85 terms. Verifiers struck pairs where the count measured another sense (stand-up is comedy, MVP is sport, runway is fashion), a probe of 48 short texts on Haiku, Sonnet and Opus showed which renderings Claude actually writes, and an Opus skeptic struck the rest that did not hold. 15 pairs remain, in `config/loanwords-sv.json`, as the WARN `translated-loan` in copycheck_sv.

| | Job ads 2024 | SOU |
| --- | --- | --- |
| `deadline` against `tidsfrist` | 7 211 against 312 | 10 against 3 788 |
| `open source` against `öppen källkod` | 1 461 against 84 | 0 against 0 |
| `agenda` against `dagordning` | 2 800 against 161 | 992 against 1 452 |

Claude wrote a Swedish rendering from the list in 4 of the 48 probe texts (`öppen källkod` twice, `dagordning`, `säkerhetskopia`); people wrote none in their 45 Swedish texts. Claude kept most loans (runway, due diligence, ransomware, crowdfunding), and some Swedish forms are the trade's own and stay: `driftsätta` and `regelefterlevnad` outnumber the loans in job ads, and job ads write `e-post` more than `mejl`. `loanwords/LOGG.md` has every decision.

## Limits

- The human side has gaps: two case studies (14 pages could not be read), three English and no Swedish customer emails, bedtime stories from 1902 to 1926, and municipal memos in place of internal team emails.
- Markup is lost when web pages are saved as text, so bold, headings and lists cannot be compared with people.
- Claude ran as Claude Code agents. The Explore agent's system prompt tells it to avoid emoji, so emoji are not measured. 14 Haiku texts answered another message in the session instead of the brief and are left out.
- The other models exist only in English and come from other prompts.
- About 50 texts per side and language is enough to see large differences, not small ones.

## Rebuild

Generate new Claude texts from `config/briefs.json` (one agent per brief, without CLAUDE.md), save them in `ai/` with `scripts/extract.py` and run the measurement. The human texts are collected with the role in `agents/collector.md` and the genre guide in `agents/genres.md`. Never put the human texts in git.
