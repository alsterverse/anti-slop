#!/usr/bin/env python3
"""copycheck: a deterministic linter for the tells of AI-written English copy.

Reads Markdown and plain text when they are named on the command line, text piped in with "-",
the visible text of HTML, JSX/TSX, Vue, Svelte, Astro, MDX and SVG, and the text of DOCX, PPTX,
XLSX and PDF (PDF needs poppler's pdftotext). A text that is mostly Swedish is not checked here; it gets
one WARN that says so. Reports findings in three tiers:

  FAIL    the floor of the anti-slop-copy skill. Never ships. Fix it.
  REFLEX  a default models fall into. Fix it, or waive it with a reason.
  WARN    needs a human look. Confirm or dismiss.

Waivers, in a comment in the file (or, for a DOCX, PPTX, XLSX or PDF, one per line in <file>.slopignore):
  slop-ignore: <check-id> <reason of at least three words>   (whole file)
  slop-ignore-line: <check-id>                               (that line only)

The checks are calibrated on tools/copy-corpus: English text by Claude, by four other models and
by people, before 2022. The FAIL checks fired on no human text. Standard library only.

Usage:
  python3 copycheck.py <file-or-dir> [...] [--json] [--strict] [--quiet]
  python3 copycheck.py - <<'EOF'
  ...text...
  EOF
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from html import unescape

PROSE = {".md", ".markdown", ".txt"}
MARKUP = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".mdx", ".svg"}
DOCS = {".docx", ".pptx", ".xlsx", ".pdf"}
SKIP_DIRS = {"node_modules", ".git", ".next", "dist", "build", "out", ".turbo", ".vercel", "coverage", ".svelte-kit", "vendor"}
TIER_ORDER = {"FAIL": 0, "REFLEX": 1, "WARN": 2}

APOS = "['" + chr(0x2019) + "]"
EM_DASH, EN_DASH = chr(0x2014), chr(0x2013)


@dataclass
class Finding:
    tier: str
    check: str
    file: str
    line: int
    message: str
    fix: str


# --------------------------------------------------------------------------
# Patterns

HYPE = [
    "supercharge", "seamless", "seamlessly", "unlock", "unleash", "revolutionize", "revolutionise", "revolutionary",
    "game-changing", "game changer", "game-changer", "next-level", "next level", "cutting-edge", "cutting edge",
    "effortless", "effortlessly", "empower", "elevate", "elevates", "embark", "embarks", "embarking", "click here",
    "harness the power", "world-class", "best-in-class", "ai-powered", "magical", "10x", "blazing fast", "blazing-fast",
    "lightning fast", "lightning-fast", "state-of-the-art", "unparalleled", "transform your", "to the next level",
    "all-in-one", "robust", "industry-leading", "mission-critical", "future-proof", "next-generation", "streamline",
    "streamlined", "enterprise-grade", "built for the modern", "in today's", "whether you're", "say goodbye to",
    "reimagine", "reimagined", "everything you need to", "all in one place", "quietly trusted",
]
HYPE_RE = re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(w).replace("'", APOS) for w in sorted(HYPE, key=len, reverse=True)) + r")(?![\w-])", re.I)
GREETINGS = [r"welcome back", r"\bhey there\b", r"\bhi there\b", r"good (?:morning|afternoon|evening),"]
SOCIAL_PROOF = [
    r"\b(?:trusted|loved) by\b",
    r"\bused by\s+(?:over\s|more than\s|\d|thousands|millions|hundreds|leading|top\s|teams|companies|businesses|developers|designers|brands|people|the world)",
    r"\b\d[\d,. ]*\s*k?\+\s*(?:teams|users|customers|companies|developers|businesses|creators)\b",
    chr(0x2605) + "{4,}", r"\b5[- ]star\b", r"\b\d+(?:\.\d+)?\s*[x" + chr(0xD7) + r"]\s*faster\b",
    r"\b99[.,]9+\s*%", r"\b\d+(?:[.,]\d+)?\s*%\s*(?:faster|uptime|conversion|accuracy|retention|growth|fewer|less|more)\b",
    r"\bsaves?\s+\d+\s+hours?\b",
]
WORDY_PLACEHOLDER_RE = re.compile(r"\bsearch anything\b", re.I)

# a bracketed slot where a fact should be: [Name], [N], [X %], [08.00], up to a long sentence. Not citations ([12]),
# page markers ([Pg 25]), single letters other than N, X, Y and Z ([R]), editorial marks ([sic]), footnotes, links,
# route segments (/insights/[slug]) or brackets with no Latin letter in them
SLOT_RE = re.compile(r"(?<!/)\[(?=[^\]\n]*[A-Za-z])(?!(?:sic|redacted|email protected|removed|inaudible|laughter|applause)\])(?!\d+(?:\s*[,;-]\s*\d+)*\])"
                     r"(?!(?:pg|p|page)\.?\s*\d+\])(?![a-mo-w]\])(?!\^)(?=[^\]\s])[^\[\]\n]{1,120}\](?![(\[:])", re.I)

# a reply to the person who asked, left at the top: "Here's a draft:", "Sure! Here is a post". The artifact noun
# must follow within three words, so a memo that opens "Here are the options we considered" is left alone
_ARTIFACT = r"(?:drafts?|versions?|suggestions?|posts?|copy|templates?|rewrites?|first pass|text)"
RESIDUE_OPENER_RE = re.compile(
    r"^(?:(?:sure|absolutely|certainly|of course)[,!.]\s"
    r"|(?:here" + APOS + r"s|here is|here are|below is|below are)\s+(?:a|an|the|your|my|some)?\s*(?:[\w-]+\s+){0,3}?" + _ARTIFACT + r"\b"
    r"|[^\n]{0,40}\bdraft\b[^\n]{0,60}:$)", re.I)
# an offer to rework the text, at the end: "Want me to make a shorter version?"
_TEXTREF = (r"(?:version|draft|tone|shorter|longer|rewrite|adjust|tweak|post|copy|wording|variants?|headlines?|subject lines?|"
            r"more formal|more casual|placeholders?|brackets?|hashtags?)")
RESIDUE_CLOSER_RE = re.compile(
    r"\b(?:want me to|would you like me to|shall i|should i|i can|i" + APOS + r"d be happy to|happy to|let me know if|"
    r"if you" + APOS + r"d like|if you would like)\b[^.\n]{0,90}\b" + _TEXTREF + r"\b", re.I)
# a note about what to fill in, anywhere: "Fill in the bracketed parts", "Anything in [brackets] is a placeholder"
RESIDUE_NOTES_RE = re.compile(
    r"\b(?:fill in|replace|swap out|update)\b[^.\n]{0,40}\b(?:brackets?|bracketed|placeholders?)\b"
    r"|\b(?:anything|everything|whatever|parts?|items?|details?|those|numbers|names|figures)\b[^.\n]{0,30}\bin \[?brackets\]?"
    r"|\bi (?:made up|invented) (?:a few|some|the|a couple of) (?:features|names|numbers|details|figures|quotes|facts)\b", re.I)

# the older models' set pieces (gpt-4o-mini, gpt-4.1-nano, gemini-2.5-flash-lite, grok-4-fast): 31 to 37 % of their texts
NOT_JUST_RE = re.compile(r"\bnot (?:just|only|merely) [^.?!\n]{1,60}\bbut\b", re.I)
SUMMARY_OPENER_RE = re.compile(r"^\s*(?:in conclusion|in summary|to sum up|to summarize|in essence|all in all)\b", re.I)
INFLATION_RE = re.compile(
    r"\bplays? an? (?:crucial|pivotal|vital|key|critical|central|significant|important) role\b"
    r"|\b(?:stands|serves) as a (?:testament|reminder|beacon)\b|\ba testament to\b"
    r"|\bunderscor(?:e|es|ing) (?:the|its|our|their|how)\b"
    r"|\bin today" + APOS + r"s (?:fast-paced|digital|ever-changing|rapidly)\b|\bever-(?:evolving|changing) (?:landscape|world)\b", re.I)
# words those models lean on; one proves nothing, three distinct in one text is a pattern (hype words are their own check)
AI_WORDS = ("delve", "delves", "delving", "tapestry", "realm", "foster", "fosters", "fostering", "leverage", "leverages", "leveraging",
            "pivotal", "vibrant", "intricate", "meticulous", "meticulously", "showcase", "showcases", "showcasing", "holistic",
            "multifaceted", "ever-evolving", "landscape", "transformative", "underscore", "underscores", "testament", "paramount",
            "bolster", "garner", "nuanced", "commendable", "invaluable", "unwavering", "synergy", "resonate", "resonates",
            "navigate", "navigating")
AI_WORDS_RE = re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(w) for w in sorted(AI_WORDS, key=len, reverse=True)) + r")(?![\w-])", re.I)

EMOJI_RE = re.compile("[" + chr(0x1F000) + "-" + chr(0x1FAFF) + chr(0x2600) + "-" + chr(0x27BF) + "]")
SV_FUNCTION = frozenset("och att är för på med inte det som har vi oss här jag ni eller också när så kan finns vår våra vårt detta denna sig".split())
EN_FUNCTION = frozenset("the and of to is in for with that on are it this be we you your our not or by from as at an".split())


# --------------------------------------------------------------------------
# Helpers


def line_of(src: str, index: int) -> int:
    return src.count("\n", 0, index) + 1


def around(text: str, m, before: int = 25, after: int = 35) -> str:
    start, end = max(0, m.start() - before), min(len(text), m.end() + after)
    snippet = re.sub(r"\s+", " ", text[start:end]).strip()
    return ("..." if start > 0 else "") + snippet + ("..." if end < len(text) else "")


def lang_counts(text: str):
    words = re.findall(r"[a-zåäöé]+", text.lower())
    return sum(w in EN_FUNCTION for w in words), sum(w in SV_FUNCTION for w in words)


def language(texts) -> str:
    """'sv' or 'en' for a whole text, from function words and words with å, ä or ö. The Swedish linter has the same
    function, so each text is checked by exactly one of them."""
    words = re.findall(r"[a-zåäöé]+", " ".join(texts).lower())
    en = sum(w in EN_FUNCTION for w in words)
    sv = sum(w in SV_FUNCTION or bool(re.search("[åäö]", w)) for w in words)
    return "sv" if sv > en else "en"


def strip_comments(src: str, ext: str) -> str:
    """Blank out comments in markup and script, keeping waiver comments and line numbers."""

    def blank(m):
        return m.group(0) if "slop-ignore" in m.group(0) else re.sub(r"[^\n]", " ", m.group(0))

    src = re.sub(r"<!--.*?-->", blank, src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", blank, src, flags=re.S)
    if ext not in {".html", ".htm"}:
        src = re.sub(r"(?m)(^|[ \t])//[^\n]*", lambda m: m.group(0) if "slop-ignore" in m.group(0) else m.group(1) + " " * (len(m.group(0)) - len(m.group(1))), src)
    return src


def text_nodes(src: str, ext: str):
    """(offset, text) for visible text: markup text nodes, UI attributes, and copy kept in string literals."""
    masked = re.sub(r"<(script|style)\b.*?</\1>", lambda m: re.sub(r"[^\n]", " ", m.group(0)), src, flags=re.S | re.I)
    for m in re.finditer(r">([^<>{}]*[A-Za-z][^<>{}]*)<", masked):
        if m.group(1).strip():
            yield m.start(1), m.group(1)
    for m in re.finditer(r"\b(?:placeholder|aria-label|title|alt|label)\s*=\s*[\"']([^\"']+)[\"']", masked):
        yield m.start(1), m.group(1)
    if ext in {".jsx", ".tsx", ".vue", ".svelte", ".astro"}:
        for m in re.finditer(r"(?<![\w$])([\"'])((?:(?!\1)[^\\\n]){6,})\1", masked):
            value, words = m.group(2), m.group(2).split()
            if len(words) < 2 or not re.search(r"[A-Z]", value):
                continue
            classy = sum(1 for w in words if re.fullmatch(r"[a-z0-9:\[\]/.#%!_-]+", w) and re.search(r"[-:\[]", w))
            if classy * 2 >= len(words) or re.search(r"[<>{}=;]|https?:|\.(?:png|jpe?g|svg|webp|tsx?|jsx?)\b", value):
                continue
            yield m.start(2), value


def quoted(text: str, m) -> bool:
    """The match stands alone inside quotation marks: a word being mentioned, not used."""
    marks = "\"'" + chr(0x201C) + chr(0x201D) + chr(0x2018) + chr(0x2019) + chr(0xAB) + chr(0xBB)
    return 0 < m.start() and m.end() < len(text) and text[m.start() - 1] in marks and text[m.end()] in marks


def word_findings(text: str, context: str):
    """Checks on one unit of text (a paragraph, a line, a text node). Returns (tier, check, message, fix)."""
    out = []
    short = text.strip()[:60]
    if re.search(r"(?<![\w-])magic(?![\w-])(?!\s+link)", text, re.I):
        out.append(("REFLEX", "hype", "Hype word \"magic\"", "Say what the thing actually does, with its own nouns"))
    for h in HYPE_RE.finditer(text):
        if quoted(text, h):
            continue
        out.append(("REFLEX", "hype", f"Hype word \"{h.group(0)}\"", "Say what the thing actually does, with its own nouns"))
    if context != "cell text" and re.search(r"(?<=[\w)])!(?=\s|$|[\"'])", text):
        out.append(("REFLEX", "exclamation", f"Exclamation mark in {context}: \"{short}\"", "A plain statement; waive it for a client whose style uses them"))
    if context != "cell text" and (EM_DASH in text or re.search(r"[A-Za-z]\s" + EN_DASH + r"\s[A-Za-z]", text)):
        out.append(("REFLEX", "em-dash", f"Dash as punctuation in {context}: \"{short}\"", "A comma or a period, or two sentences; waive it for a client whose style uses them"))
    for g in GREETINGS:
        if re.search(g, text, re.I):
            out.append(("REFLEX", "greeting", f"Greeting as a title: \"{short}\"", "The page, period or subject as the title"))
            break
    for pat in SOCIAL_PROOF:
        m = re.search(pat, text, re.I)
        if m:
            out.append(("WARN", "unverified-claim", f"Claim or metric to verify: \"{around(text, m)}\"", "Keep it only if the client confirmed it, with a source; otherwise remove it"))
            break
    m = NOT_JUST_RE.search(text)
    if m:
        out.append(("REFLEX", "not-just-but", f"\"Not just X but Y\": \"{around(text, m, 0, 50)}\"", "Say Y and what it is for; the contrast with X is set up to be knocked down"))
    if SUMMARY_OPENER_RE.search(text):
        out.append(("REFLEX", "summary-opener", f"Signpost closer: \"{short}\"", "End on the last real point; the reader does not need \"In conclusion\""))
    m = INFLATION_RE.search(text)
    if m:
        out.append(("REFLEX", "inflation", f"Inflated significance: \"{m.group(0)}\"", "Say what it does, with the fact that shows it"))
    if context == "interface text":
        m = WORDY_PLACEHOLDER_RE.search(text)
        if m:
            out.append(("WARN", "wordy-placeholder", f"Wordy placeholder: \"{around(text, m)}\"", "A format or one word: Search"))
    else:
        for m in SLOT_RE.finditer(text):
            out.append(("WARN", "slot", f"Slot to fill: \"{m.group(0)[:60]}\"", "The real fact from the material; if it is missing, keep the slot and list it in the handoff"))
    if context == "text":
        for m in EMOJI_RE.finditer(text):
            out.append(("REFLEX", "emoji-in-text", f"Emoji in text (U+{ord(m.group(0)):04X})", "None in the default house style; waive it with the reason when a tone of voice guide uses them"))
    return out


def _stem(word: str) -> str:
    w = word.lower()
    for s in ("ing", "es", "s", "ly"):
        if w.endswith(s) and len(w) - len(s) >= 4:
            return w[: -len(s)]
    return w


def sentence_stats(text: str):
    """(mean words per sentence, number of sentences), over lines that end a sentence; headings and list fragments are not prose."""
    text = re.sub(r"(?<![.!?:;])\n(?=[ \t]*[a-z])", " ", text)
    lens = []
    for line in text.splitlines():
        line = line.strip()
        if not line or not re.search(r"[.!?][\"" + chr(0x201D) + chr(0x2019) + r")]?$", line):
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[\"" + chr(0x201C) + chr(0x201D) + r"A-Z0-9])", line):
            n = len(re.findall(r"[A-Za-z0-9]+", s))
            if n:
                lens.append(n)
    return (sum(lens) / len(lens) if lens else 0.0), len(lens)


def prose_findings(entries, full_text: str, rhythm: bool = True):
    """Checks that need the whole text. entries: [(line, where, text)] in reading order.
    Returns (tier, check, line, where, message, fix)."""
    out = []
    entries = [e for e in entries if e[2].strip()]
    if not entries:
        return out
    fix = "Delete it: the text starts with its own first line and ends with its own last. Notes and offers to the person who asked go in the chat"
    line, where, first = entries[0]
    if len(first.split()) <= 45 and RESIDUE_OPENER_RE.search(first.strip()):
        out.append(("FAIL", "chat-residue", line, where, f"A reply to the person who asked, left at the top: \"{first.strip()[:60]}\"", fix))
    for line, where, text in [e for e in entries if len(e[2].split()) >= 4][-3:]:
        m = RESIDUE_CLOSER_RE.search(text)
        if m:
            out.append(("FAIL", "chat-residue", line, where, f"An offer to rework the text, left in it: \"{around(text, m, 10, 40)}\"", fix))
            break
    for line, where, text in entries:
        m = RESIDUE_NOTES_RE.search(text)
        if m:  # a WARN, like an open slot: a draft may carry notes until it is sent
            out.append(("WARN", "fill-in-note", line, where, f"A note about what to fill in, left in the text: \"{around(text, m, 10, 40)}\"",
                        "Fill in what it asks for and delete the note before the text is sent"))
            break
    words = {}
    for line, where, text in entries:
        for m in AI_WORDS_RE.finditer(text):
            words.setdefault(_stem(m.group(0)), (line, where, m.group(0).lower()))
    if len(words) >= 3:
        line, where, _ = min(words.values(), key=lambda v: v[0])
        listed = ", ".join(sorted(v[2] for v in words.values()))
        out.append(("REFLEX", "ai-words", line, where, f"{len(words)} words generated text leans on: {listed}", "Use the plain word or the fact; keep a word only where it is the exact term"))
    n_words = len(full_text.split())
    if rhythm and n_words >= 150:
        mean, n_sent = sentence_stats(full_text)
        # colons in lines of eight words or more: "Email: x" and "Due: 9 Dec" lines are forms, not cadence
        prose = [ln for ln in full_text.splitlines() if len(ln.split()) >= 8]
        colons = sum(len(re.findall(r"(?<![\d:]):(?![\d/])", ln)) for ln in prose) * 1000 / n_words
        if n_sent >= 6 and mean < 14 and colons >= 5:
            out.append(("WARN", "rhythm", 0, "Text", f"Short sentences (mean {mean:.0f} words) and {colons:.0f} colons per 1000 words: the cadence of generated text",
                        "Join related sentences, and turn \"label: explanation\" lines into sentences; keep colons for lists and times"))
    return out


def _local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


# --------------------------------------------------------------------------
# Linter


class Linter:
    def __init__(self):
        self.findings: list[Finding] = []

    def add(self, tier, check, path, line, message, fix):
        self.findings.append(Finding(tier, check, path, line, message, fix))

    def units(self, path, entries, context, prose=True, rhythm=True, mixed=True):
        """Word checks on every unit, then the whole-text checks. entries: [(line, where, text)]."""
        if entries and language(e[2] for e in entries) != "en":
            self.add("WARN", "other-language", path, 0, "Swedish text, not checked: this linter reads English",
                     "Swedish copy has its own skill, anti-slop-copy-sv")
            return
        for line, where, text in entries:
            for tier, check, message, fix in word_findings(text, context):
                self.add(tier, check, path, line, f"{where}: {message}" if where else message, fix)
        if mixed:
            self.mixed_language(path, entries)
        if prose:
            for tier, check, line, where, message, fix in prose_findings(entries, "\n".join(e[2] for e in entries), rhythm):
                self.add(tier, check, path, line, f"{where}: {message}" if where != "Text" else message, fix)

    def mixed_language(self, path, entries):
        """WARN on Swedish lines in a text that is otherwise English."""
        counted = [(line, where, text) + lang_counts(text) for line, where, text in entries]
        en, sv = sum(c[3] for c in counted), sum(c[4] for c in counted)
        if en < 30 or en < 4 * sv:
            return
        for line, where, text, e, s in counted:
            if s >= 2 and s > e:
                snippet = re.sub(r"\s+", " ", text).strip()[:60]
                self.add("WARN", "mixed-language", path, line, f"{where}: Swedish text in an English text: \"{snippet}\"",
                         "Translate it, or remove it if it is a note to yourself")

    def lint_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        before = len(self.findings)
        if ext in DOCS:
            try:
                {".docx": self.lint_docx, ".pptx": self.lint_pptx, ".xlsx": self.lint_xlsx, ".pdf": self.lint_pdf}[ext](path)
            except (zipfile.BadZipFile, KeyError, OSError, ValueError, ET.ParseError, subprocess.SubprocessError) as e:
                self.add("WARN", "unreadable", path, 0, f"Could not read the file: {e}", "Check that it is a valid file")
            sidecar = ""
            if os.path.exists(path + ".slopignore"):
                with open(path + ".slopignore", encoding="utf-8") as fh:
                    sidecar = "\n".join("slop-ignore: " + ln.strip() for ln in fh if ln.strip() and not ln.startswith("#"))
            self.apply_waivers(path, sidecar, before)
            return
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
        except OSError as e:
            print(f"copycheck: cannot read {path}: {e}", file=sys.stderr)
            return
        if ext in PROSE:
            self.lint_prose(path, raw)
        elif ext in MARKUP:
            self.lint_markup(path, raw, ext)

    def lint_prose(self, path, raw):
        before = len(self.findings)
        if "slop-ignore-file" in raw:
            return
        text = re.sub(r"\A---\n.*?\n---\n", lambda m: "\n" * m.group(0).count("\n"), raw, flags=re.S)  # front matter
        text = re.sub(r"```.*?```|<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
        entries, buf, start = [], [], 0
        for i, line in enumerate(text.split("\n") + [""], 1):
            if line.strip():
                if not buf:
                    start = i
                line = re.sub(r"^\s{0,3}#{1,6}\s*", "", line)
                line = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?", "", line)
                line = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", line)
                line = re.sub(r"`[^`]*`", " ", line).replace("**", "").replace("__", "")
                buf.append(line.strip())
            elif buf:
                entries.append((start, f"Line {start}", " ".join(buf)))
                buf = []
        self.units(path, entries, "text")
        self.apply_waivers(path, raw, before)

    def lint_markup(self, path, raw, ext):
        before = len(self.findings)
        if "slop-ignore-file" in raw:
            return
        src = strip_comments(raw, ext)
        entries = [(line_of(src, off), "", unescape(text)) for off, text in text_nodes(src, ext)]
        self.units(path, entries, "interface text", rhythm=False, mixed=False)  # residue too: a page can open with "Here's the copy:"
        self.apply_waivers(path, raw, before)

    def lint_docx(self, path):
        z = zipfile.ZipFile(path)
        xml = z.read("word/document.xml").decode("utf-8", "replace")
        xml = re.sub(r"<mc:Fallback>.*?</mc:Fallback>", "", xml, flags=re.S)  # Word writes text boxes twice
        root = ET.fromstring(xml)
        parent = {c: p for p in root.iter() for c in p}
        paras = [el for el in root.iter() if _local(el.tag) == "p"]
        texts = {}
        for t in root.iter():
            if _local(t.tag) != "t":
                continue
            p = parent.get(t)
            while p is not None and _local(p.tag) != "p":
                p = parent.get(p)
            if p is not None:  # each run belongs to its nearest paragraph, so a text box is not read again in its anchor
                texts.setdefault(p, []).append(t.text or "")
        entries = []
        for i, p in enumerate(paras, 1):
            text = "".join(texts.get(p, []))
            if text.strip():
                entries.append((i, f"Paragraph {i}", text))
        self.units(path, entries, "document text")

    def lint_xlsx(self, path):
        z = zipfile.ZipFile(path)
        entries = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for i, si in enumerate((el for el in root.iter() if _local(el.tag) == "si"), 1):
                text = "".join(t.text or "" for t in si.iter() if _local(t.tag) == "t")
                if text.strip():
                    entries.append((i, f"String {i}", text))
        for name in sorted(n for n in z.namelist() if n.startswith("xl/worksheets/") and n.endswith(".xml")):
            root = ET.fromstring(z.read(name))
            for c in (el for el in root.iter() if _local(el.tag) == "is"):
                text = "".join(t.text or "" for t in c.iter() if _local(t.tag) == "t")
                if text.strip():
                    entries.append((0, "Cell", text))
        self.units(path, entries, "cell text", prose=False, mixed=False)

    def lint_pptx(self, path):
        z = zipfile.ZipFile(path)
        slides = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n).group(0)))
        entries = []
        for n, name in enumerate(slides, 1):
            root = ET.fromstring(z.read(name))
            for p in (el for el in root.iter() if _local(el.tag) == "p"):
                text = "".join(t.text or "" for t in p.iter() if _local(t.tag) == "t")
                if text.strip():
                    entries.append((n, f"Slide {n}", text))
        self.units(path, entries, "slide text", rhythm=False)

    def lint_pdf(self, path):
        if not shutil.which("pdftotext"):
            self.add("WARN", "pdf-not-inspected", path, 0, "PDF text not inspected: pdftotext (poppler) is not installed", "Install poppler (brew install poppler)")
            return
        out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, timeout=60).stdout
        entries = []
        for n, page in enumerate(unicodedata.normalize("NFKC", out).split("\f"), 1):
            entries += [(n, f"Page {n}", line) for line in page.splitlines() if line.strip()]
        # residue only: PDF text comes out wrapped and in columns, so sentence lengths and colons are not reliable
        self.units(path, entries, "PDF text", rhythm=False)

    def apply_waivers(self, path, raw, start):
        file_waivers = {m.group(1): (m.group(2).strip(), line_of(raw, m.start())) for m in re.finditer(r"slop-ignore:\s*([a-z0-9-]+)\s*([^\n*>]*)", raw)}
        line_waivers = {}
        for m in re.finditer(r"slop-ignore-line:\s*([a-z0-9-]+)\s*([^\n*>]*)", raw):
            line_waivers.setdefault(line_of(raw, m.start()), {})[m.group(1)] = m.group(2).strip()
        kept = self.findings[:start]
        for f in self.findings[start:]:
            waiver = line_waivers.get(f.line, {}).get(f.check)
            if waiver is None and f.check in file_waivers:
                waiver = file_waivers[f.check][0]
            if waiver is None:
                kept.append(f)
            elif f.tier == "FAIL":
                kept.append(Finding("FAIL", f.check, f.file, f.line, f.message + " (floor checks cannot be waived)", f.fix))
            elif len(waiver.split()) < 3:
                kept.append(Finding("REFLEX", "waiver-without-reason", f.file, f.line, f"Waiver for {f.check} has no real reason", "Write why this text needs it, in at least three words"))
        out, seen = self.findings[:start], {}
        for f in kept[start:]:
            seen[f.check] = seen.get(f.check, 0) + 1
            if seen[f.check] <= 5:
                out.append(f)
        for check, n in seen.items():
            if n > 5:
                group = [f for f in kept[start:] if f.check == check]
                hidden = sorted({f.line for f in group[5:] if f.line})
                at = ", ".join(str(x) for x in hidden[:12]) + (", ..." if len(hidden) > 12 else "")
                out.append(Finding(group[0].tier, check, group[0].file, group[4].line, f"...and {n - 5} more of {check} in this file" + (f", at {at}" if at else ""), group[0].fix))
        self.findings = out


def walk(paths):
    """Named files of any kind; in folders, the documents and markup files (never Markdown, so READMEs stay quiet)."""
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
            for name in files:
                if os.path.splitext(name)[1].lower() in DOCS | MARKUP and not name.startswith("~$"):
                    yield os.path.join(root, name)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find the tells of AI-written English copy in text, documents, decks, PDFs and markup.")
    ap.add_argument("paths", nargs="+", help="files or folders; .md and .txt only when named; - reads text from stdin")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--strict", action="store_true", help="exit 1 on REFLEX as well as FAIL")
    ap.add_argument("--quiet", action="store_true", help="hide WARN")
    args = ap.parse_args(argv)

    linter = Linter()
    files = list(walk([p for p in args.paths if p != "-"]))
    for f in files:
        linter.lint_file(f)
    if "-" in args.paths:
        linter.lint_prose("(stdin)", sys.stdin.read())
        files.append("(stdin)")

    findings = sorted(linter.findings, key=lambda f: (TIER_ORDER[f.tier], f.file, f.line))
    if args.quiet:
        findings = [f for f in findings if f.tier != "WARN"]
    counts = {t: sum(1 for f in findings if f.tier == t) for t in TIER_ORDER}
    if args.json:
        print(json.dumps({"files": len(files), "counts": counts, "findings": [asdict(f) for f in findings]}, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            loc = f"{f.file}:{f.line}" if f.line else f.file
            print(f"{f.tier:<7} {f.check:<18} {loc}\n        {f.message}\n        fix: {f.fix}")
        print(f"\n{counts['FAIL']} FAIL, {counts['REFLEX']} REFLEX, {counts['WARN']} WARN in {len(files)} file(s)")
    return 1 if counts["FAIL"] > 0 or (args.strict and counts["REFLEX"] > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
