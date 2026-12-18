---
name: anti-slop-copy
description: "Alster's copy skill for English text people will read: emails, posts, proposals, case studies, CEO letters, reports, job ads, web and interface copy. Also to unslop or audit English text that sounds AI-written. Not for code, commits, READMEs or chat answers."
---

# Anti-slop copy

This skill is for English. Machine-written English has two profiles, measured on 52 Claude texts, 160 texts from four other models and 51 human texts written before 2022, in nine genres (`tools/copy-corpus` in this repository).

- **Today's Claude models** give themselves away by the frame and the cadence, not by vocabulary: the chat reply or notes left around the text (in 46 % of their texts, never in the human ones), brackets where facts should be (73 %), "label: explanation" lines, and sentences of 13 words where people in the same genres write 19.
- **Other and older models** write the set pieces readers already recognize: staged contrasts, signposted endings, inflated significance and a cluster of favorite words.

This skill writes against both and keeps the text alive. The cure for slop is specifics, not blandness: a flat, careful text with every edge sanded off is the next tell.

This skill owns the words. How they look and how much room they get is the anti-slop-design skill's. Swedish copy has its own skill, anti-slop-copy-sv.

## Principles

1. **The text is the deliverable, not a reply.** It starts with its own first line and ends with its own last; questions, options, notes and offers go in the chat. Because a pasted reply around the text is the most common tell there is.
2. **Facts come from the person.** Because an invented fact is worse than a gap, and a text full of gaps is a form, not a draft.
3. **The sender speaks to this reader, in the subject's own nouns.** Because if a competitor's name fits the text unchanged, it says nothing.
4. **Sentences carry weight.** Mix long and short, and join sentences that belong together. Because the cadence of generated text is what readers feel before they can name it.
5. **Energy comes from the material and the reader's world, said plainly.** A real number, a named customer, a scene the reader knows, a verb that does something. Because borrowed energy (hype, staged contrasts, inflated adjectives) asks the reader to take the importance on trust, and removing it without adding specifics leaves a dull text.

## While drafting

Each target can be checked in the finished text.

1. The first line is the news, the point or the greeting the genre calls for. The last is the last real point or the next step, with an owner and a date where there is one.
2. Every fact about the sender, the client and their results is in the material. What is true of the subject in general and of the reader's own situation may be said, and it carries the energy when the facts are thin: the first slice of bread before the coffee, the dispatcher's call at ten at night. A missing fact becomes a slot, `[short label]`, for one fact, never for the sentence that makes the text worth reading; at most one per paragraph, each listed in the handoff. If the news itself is missing, ask and stop.
3. Average sentence length near people's in the genre: landing pages about 9 words, children's stories about 13, job ads about 15, everything else 18 to 23, LinkedIn posts included.
4. Colons introduce lists and times. A sentence that needs a colon to land its point is rewritten as a sentence.
5. Bullets for parallel items a reader scans; reasons, stories and arguments stay in sentences. Bold for a term a reader scans for; headings only where the text needs navigation.
6. Address the reader in landing pages, ads, job ads and replies to customers. A CEO letter speaks as "we" about the work (people never wrote "you" in one), and memos, proposals and posts use "you" sparingly.
7. Punctuation follows the register: parentheses and asides are welcome. House style decides the rest. Without one, this skill's default has no em dashes, exclamation marks or emoji.

## Modes

- **Write:** new text. The flow below.
- **Edit (unslop):** existing text that should stop sounding generated. Keep every fact, name, number, quote, date, claim and the writer's conclusion at its strength; quotations stay verbatim. Change only what the check and the review pass flag, and report the changed lines.
- **Audit:** a report only. Run the check and the review pass, list findings with quotes, change nothing.

**Fast mode,** when the person says quick, rough or snabbt: skip the fresh-context reviewer; keep the floor, the check and your own review pass.

## Flow

1. **Material.** What the text is for, who reads it, what it must make them do, and the facts it can use. Ask once, in one message, for what is missing and cannot be guessed.
2. **Read** [references/interface.md](references/interface.md) for the words on a page, a screen or an email template. Do not read the pattern list yet: a list of things to avoid primes them.
3. **Draft** to the targets above.
4. **Check** with this skill's linter: `python3 <skill dir>/scripts/copycheck.py <file>`, or for text that is not in a file, `python3 <skill dir>/scripts/copycheck.py - <<'EOF'` followed by the text and `EOF`. It reads Markdown, plain text, DOCX, PPTX, XLSX, PDF and the text in HTML and components. Fix every FAIL, fix or waive every REFLEX with a reason (`slop-ignore: <check> <reason>` in a comment, or a `<file>.slopignore` beside a DOCX, PPTX, XLSX or PDF), look at every WARN.
5. **Review pass.** Read [references/patterns.md](references/patterns.md) now and go through the draft once against it. For a text that matters (a proposal, a case, anything published), give a fresh-context reviewer the text, the brief, the material and [references/review.md](references/review.md), and act on its verdict.
When this skill runs inside another flow that already gathered the material and runs a reviewer, skip step 1 and give that reviewer [references/review.md](references/review.md).

6. **Hand off.** The text alone, ready to paste or saved as the file. Apart from it: the slots to fill and the facts to confirm, the check result in one line, and any pattern you kept on purpose and why.

## The floor

Never in work that is sent, in any mode and any medium.

1. No chat residue in the text: no reply to the person who asked at the top, no offer to rework it at the end. The linter reports it as FAIL in documents, decks, pages and text.
2. Never an invented fact about the sender, the client or their results: no number, quote, name, customer, result or source that the material does not hold. Sample data in a prototype, marked as sample, is a design matter and not a claim. The linter cannot tell a given figure from an invented one in text; the review pass checks every figure against the material.
3. No open slot or fill-in note in text that is sent. In a draft they are allowed and listed in the handoff; the linter lists each one as WARN, because it cannot know whether the text is final.

A tone of voice guide, the client's or the sender's own in its brand skill, is a locked system: follow it over the targets, never over the floor. [references/examples.md](references/examples.md) has before and after pairs from the corpus.

---

Built by Alster. Interface copy rules adapted from unslop by Damir Sokolovsky (CC BY 4.0) and Hallmark (MIT); patterns informed by stop-slop, humanizer and avoid-ai-writing (MIT) and measured with the method of slop-forensics (MIT). See [CREDITS.md](CREDITS.md).
