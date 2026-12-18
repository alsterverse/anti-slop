# Patterns: the review pass

Read this after the first draft exists, and go through the draft once. Where a pattern was measured, it says how often it occurred in the English part of the corpus (`tools/copy-corpus`): in Claude's texts, in four other models' texts, and in human texts written before 2022 in the same genres. (L) means `copycheck.py` checks it. One hit proves little; a cluster is the tell. When a pattern is right for the text, keep it and say why in the handoff.

## 1. The chat around the text

Today's Claude models leave the conversation in the work: 46 % of their texts had at least one of these, and no human text did.

- **A reply at the top** (L, FAIL): "Here's a draft:", "Sure! Here is a post". Claude 33 %, other models 6 %, people 0 %. Delete it; the text starts with its own first line.
- **An offer at the end** (L, FAIL): "Want me to make a shorter version?", "Let me know if you'd like a more formal tone". Claude 17 %, people 0 %. Delete it; offers go in the chat.
- **Notes about the text inside it** (L, WARN): "Fill in the bracketed parts", "Anything in [brackets] is a placeholder", "I made up a few features". Claude 35 %, people 0 %. Move them to the handoff.
- **A notes or tips block after a rule** ("A few notes on tone", "Tips for posting"). Same fix.
- **A subject line** where nobody asked for an email: Claude 21 %, people 6 %. Keep it when the text is an email the person will send.
- **Several versions** when one was asked for. Write the one; offer others in the chat.

## 2. Slots and claims

- **Brackets where facts go** (L, WARN, each one listed): `[Name]`, `[N]`, `[X %]`, `[launch month]`. Claude 73 %, people 2 % (an editorial insertion in a quote). Ask for the fact before writing. If it cannot be had, one slot per missing fact, each listed in the handoff, and never a slot for something the material holds.
- **A claim built around a slot**: "Bookings rose by [X] %". The sentence is a claim waiting for data: ask for the number or cut the claim.
- **The opposite failure**: an invented figure, a customer quote nobody said, "up to 30 % faster". Worse than a slot. Remove it.
- **Claims nobody can check** (L, WARN): `Trusted by 10,000+ teams`, `10x faster`, `99.9 % uptime`, five stars, a testimonial without a name. Keep only what the client confirmed, with a source, set quietly; otherwise remove it and ask in the handoff.
- **A change without a reference**: `+12 %!!`. Write `+12 % vs last month`.

## 3. Shape

- **"Label: explanation" lines**: "Client: Pulse, a gym chain in Denver", "The challenge: members booked by phone". Claude 46 %, people 16 %. Write sentences; keep labels in forms, specs, CVs and metadata, where they belong.
- **Bold at the start of every paragraph or bullet**: "**Find a class.** Members filter by…". In 38 % of Claude's texts. Not measured against people, because web text loses its markup. Bold a term a reader scans for, or nothing.
- **Count announcements**: "Three things we learned". Claude 15 %, people 0 %. Give the things; the count adds nothing.
- **Headings and bullets on a short text**: a 200-word email with three headings, reasons broken into bullets. Paragraphs carry an argument; bullets carry items.
- **A row of hashtags**: 4 % of Claude's texts, no human text. In a post, one to three real tags the audience follows, at the end.
- **Repetition**: the same fact in four sections, a section's last line restating its heading. Say it once.
- **A stray line in another language** (L, WARN): a Swedish note in an English text. Translate it, or delete it if it was a note to yourself.

## 4. Cadence

- **Short sentences** (L, together with colons: rhythm WARN, in DOCX, Markdown and text of 150 words or more): median 13 words in Claude's texts against 19 for people, shorter in every genre measured. Claude 27 %, people 0 %. Join sentences that share a subject or a cause.
- **The colon reveal**: "The result: fewer calls." Claude 54 %, people 29 %. Make it a sentence: "Front-desk calls fell by half."
- **Staccato runs**: "Fast. Simple. Yours." In copy it is a slogan generator; in a bedtime story ("Bump. Bump. Bump.") it can be right.
- **Even paragraphs**: every paragraph three sentences long. Let the content set the length.

## 5. How the reader is framed

- **Relief framing**: "so you don't have to phone them", "no one has to search the cab". Claude 12 %, people 0 %. Once is fine; as the pattern of every benefit it reads as a template. Say what the reader gets.
- **"You" everywhere**: 90 % of Claude's texts address the reader, against 63 % of people's, and Claude does it even in CEO letters, where people never did. A company that did something says "we".

## 6. The older models' set pieces

Measured on gpt-4o-mini, gpt-4.1-nano, gemini-2.5-flash-lite and grok-4-fast. Claude's own texts had almost none of these, but text from other tools, colleagues and clients does.

- **"Not just X but Y"** (L, REFLEX): other models 31 % (75 % in essays), people 2 %. Say Y.
- **Signpost endings** (L, REFLEX): "In conclusion", "In summary", "To sum up". 33 %, people 0 %. End on the last real point.
- **Inflated significance** (L, REFLEX): "plays a pivotal role", "a testament to", "underscores the importance", "in today's fast-paced world", "ever-evolving landscape". 35 %, people 0 %. Say what it does, with the fact.
- **A cluster of favorite words** (L, REFLEX at three distinct): delve, tapestry, realm, foster, leverage, pivotal, vibrant, intricate, meticulous, showcase, holistic, multifaceted, landscape, transformative, underscore, testament, paramount, bolster, garner, nuanced, commendable, invaluable, unwavering, synergy, resonate, navigate. 37 %, people 2 %. The plain word, or the fact.
- **Hype words** (L, REFLEX): seamless, robust, empower, unlock, elevate, streamline, cutting-edge, game-changing. Other models 32 %, people 22 %: human marketing uses them too, so this is a hype check, not a machine check.
- **Even sentence lengths**: 65 % of other models' texts, 20 % of people's. Vary them.
- **Trailing significance clauses**: ", highlighting the need for", ", ensuring that", ", making it". Cut the clause or make it a sentence with a subject.
- **Stock openers and frames** (L partly): "Whether you're X or Y", "Imagine a world where", "Say goodbye to", "Click here", colon titles (`Speed: Built for teams`), `AI-powered` on everything, "journey" as a metaphor (the UX term is fine), a version string in marketing copy. Start with the subject.
- **The rebuttal cadence**: `Not a tool. A platform.` Once per page at most.

## 7. Interface copy

The targets are in [interface.md](interface.md); these are the misses to look for.

- **A greeting as the title** (L, REFLEX): `Welcome back, Anna!`. The page, the period or the object as the title.
- **A headline that would fit any product**: `Supercharge your workflow with AI`. What this product does for whom, in its own nouns.
- **Category section heads**: `Features`, `Why us`, `How it works`, `Our story`. What the visitor sees or gets.
- **Stock second actions by reflex**: `Learn more`, `Get started`, `Book a demo`. The verb of the real action, or one action only.
- **Wordy placeholders** (L, WARN): `Search anything...`. `Search`.

## 8. House style, not tells

**Exclamation marks** (people 29 %, Claude 6 %) and **dashes as punctuation** (people 39 %, Claude 2 %) are more common in human text than in Claude's. They are style. The linter reports both as REFLEX, and emoji in a text file too, because the default house style has none of them; for a client whose style uses them, waive them with that reason. A dash becomes a comma or a period, or two sentences.

## 9. Over-correction

The other way to fail is a text so careful it says nothing.

- Every specific sanded off, every claim hedged ("may help to potentially improve").
- Every sentence short and safe; no opinion, no "we", no joke where the genre has one.
- A launch post with the energy of a memo.

Fix it with the material: a number, a name, a scene, a verb that does something. Quiet frame, rich moments.
