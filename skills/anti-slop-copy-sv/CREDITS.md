# Credits and licenses

The Swedish copy skill is Alster's work under the MIT License (`LICENSE` at the repository root), except text adapted from the sources below, which keeps its license. Its patterns are measured on Alster's own corpus (`tools/copy-corpus`), Swedish half: 54 texts by Claude and 45 texts written by people before 2022. Most of its structure (principles, drafting targets, floor, review) follows the English skill, anti-slop-copy, translated and rewritten for Swedish.

## unslop

- By Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), <https://github.com/heydamir/unslop>
- License: Creative Commons Attribution 4.0 International (CC BY 4.0), <https://creativecommons.org/licenses/by/4.0/>
- Used: the copy rules for interface and web text (headlines that say what the product does, section heads, buttons, placeholders, greetings, claims, repetition) in `references/interface.md` and section 7 of `references/patterns.md`, by way of anti-slop-copy.
- Changes: translated into Swedish, with Swedish examples, rewritten as targets with reasons and shortened.

## Hallmark

- By Together AI and the Hallmark contributors, <https://github.com/nutlope/hallmark>
- License: MIT, Copyright (c) 2026 Hallmark contributors (the full license text is in anti-slop-copy's CREDITS.md and the repository's `LICENSE`)
- Used: the tier model (floor, reflex, warn) with waivers, never inventing facts, and the fresh-context reviewer with verdict words, by way of anti-slop-copy.
- Changes: reimplemented for Swedish in `scripts/copycheck_sv.py` with Swedish patterns calibrated on the corpus; the reviewer prompt is written in Swedish.

## slop-forensics

- By Sam Paech, <https://github.com/sam-paech/slop-forensics>, MIT
- Used: the method of measuring over-representation against a human baseline. No text copied, and no Swedish texts from its datasets.

## stop-slop, humanizer, avoid-ai-writing

- stop-slop by Hardik Pandya, humanizer by blader and contributors, avoid-ai-writing by Conor Bronsdon, all MIT
- Used by way of anti-slop-copy: families of structures as candidates for measurement, the "keep" case for every pattern and what an edit must protect, and a deterministic detector checked against human text kept out of the repository. No text copied.
