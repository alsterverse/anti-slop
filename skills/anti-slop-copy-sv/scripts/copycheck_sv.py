#!/usr/bin/env python3
"""copycheck_sv: a deterministic linter for the tells of AI-written Swedish copy.

The Swedish counterpart of anti-slop-copy's English linter, owned by the anti-slop-copy-sv skill. It reads
Markdown and plain text when they are named on the command line, text piped in with "-", the visible text of
HTML, JSX/TSX, Vue, Svelte, Astro, MDX and SVG, and the text of DOCX, PPTX, XLSX and PDF (PDF needs poppler's
pdftotext). A text that is mostly English is not checked here; it gets one WARN that says so. Findings come in
three tiers, with messages in Swedish:

  FAIL    the floor of the anti-slop-copy-sv skill. Never ships. Fix it.
  REFLEX  a default models fall into, or the default house style. Fix it, or waive it with a reason.
  WARN    needs a human look. Confirm or dismiss.

Waivers, in a comment in the file (or, for a DOCX, PPTX, XLSX or PDF, one per line in <file>.slopignore):
  slop-ignore: <check-id> <reason of at least three words>   (whole file)
  slop-ignore-line: <check-id>                               (that line only)

The checks are calibrated on tools/copy-corpus: 54 Swedish texts by Claude and 45 Swedish texts written by
people before 2022. The FAIL checks fired on no human text. Standard library only.

Usage:
  python3 copycheck_sv.py <file-or-dir> [...] [--json] [--strict] [--quiet]
  python3 copycheck_sv.py - <<'EOF'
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

EM_DASH, EN_DASH = chr(0x2014), chr(0x2013)
QUOTES = "\"'" + chr(0x201D) + chr(0x201C) + chr(0xBB) + chr(0x2019)
W = r"[\wåäöÅÄÖ]"
NW_BEFORE, NW_AFTER = r"(?<![\wåäöÅÄÖ-])", r"(?![\wåäöÅÄÖ-])"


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

# Hype and literal English. Claude's Swedish texts in the corpus had none of these and people's had some (about one
# text in ten), so this is a house style check and a check on text from other tools, not a sign of Claude.
HYPE = [
    "revolutionerande", "revolutionera", "revolutionerar", "banbrytande", "sömlös", "sömlöst", "sömlösa",
    "kraftfull", "kraftfullt", "kraftfulla", "i världsklass", "världsledande", "marknadsledande", "branschledande",
    "helhetslösning", "helhetslösningar", "helhetslösningen", "superladda", "superladdar", "superladdad", "superladdade",
    "ai-driven", "ai-drivet", "ai-drivna", "toppmodern", "toppmodernt", "toppmoderna", "nästa generations",
    "framtidssäker", "framtidssäkert", "framtidssäkra", "oslagbar", "oslagbart", "oslagbara", "allt-i-ett",
    "innovativ", "innovativt", "innovativa", "till nästa nivå", "spelväxlare", "game changer", "game-changer",
    "gamechanger", "har dig täckt", "har er täckt", "upptäck kraften", "i slutet av dagen", "gör skillnad på riktigt",
    "säg adjö till", "säg hejdå till", "säg hej då till", "föreställ dig en värld",
]
HYPE_RE = re.compile(NW_BEFORE + r"(?:" + "|".join(re.escape(w) for w in sorted(HYPE, key=len, reverse=True))
                     + r"|lås(?:er)? upp (?:din|ditt|dina|er|ert|era|potentialen|kraften))" + NW_AFTER, re.I)
# Loans people in working life write as they are, rendered in Swedish. Measured in Språkbanken's Korp: in job ads from
# 2024 "deadline" stands 7 211 times against 312 for "tidsfrist", in SOU the other way round. The list and its counts
# are in tools/copy-corpus/config/loanwords-sv.json. (pattern, what people write, where the Swedish form is right)
TRANSLATED_LOANS = [
    (r"öpp(?:en|na|et) källkod\w*", "open source", "offentlig sektor"),
    (r"tidsfrist\w*", "deadline", "myndighetstext, avtal och juridik"),
    (r"dagordning\w*", "agenda", "styrelsemöten, stämmor och protokoll"),
    (r"säkerhetskopi\w*", "backup", "gränssnitt som följer Windows och macOS"),
    (r"smarttelefon\w*", "mobil", ""),
    (r"utpressningsprogram\w*", "ransomware", ""),
    (r"företagsgranskning\w*", "due diligence", ""),
    (r"gräsrotsfinansier\w*", "crowdfunding", ""),
    (r"lagbyggande\w*", "teambuilding", ""),
    (r"innehållsskapar\w*", "content creator", ""),
    (r"utkontrakter\w*", "outsourcing", "finansiell reglering"),
    (r"medveten närvaro", "mindfulness", "vård"),
    (r"överanpassning\w*", "overfitting", ""),
    (r"gränssnittsutvecklar\w*", "frontend-utvecklare", ""),
    (r"svarta fredagen", "Black Friday", ""),
]
TRANSLATED_LOAN_RES = [(re.compile(NW_BEFORE + pat + NW_AFTER, re.I), write, right) for pat, write, right in TRANSLATED_LOANS]
GREETINGS = [r"\bvälkommen tillbaka\b", r"\bhej där\b", r"^\s*god (?:morgon|eftermiddag|kväll),"]
SOCIAL_PROOF = [
    r"\b(?:betrodd|betrott|betrodda|älskad|älskat|älskade) av\b",
    r"\banvänds (?:redan )?av (?:över |mer än |fler än |\d|tusentals|miljontals|hundratals|ledande|team|företag|kunder)",
    r"\b\d[\d  .]*\s*k?\+\s*(?:nöjda\s+)?(?:kunder|användare|företag|team|organisationer)\b",
    r"\b\d[\d  .]*\s+nöjda (?:kunder|användare)\b",
    chr(0x2605) + "{4,}", r"\b(?:5|fem) stjärnor\b", r"\b\d+(?:[.,]\d+)?\s*(?:x|gånger) snabbare\b",
    r"\b99[.,]9+\s*%", r"\bupp till \d+(?:[.,]\d+)?\s*%", r"\bsparar? (?:upp till )?\d+ timmar\b",
]
WORDY_PLACEHOLDER_RE = re.compile(r"\bsök (?:efter )?(?:vad som helst|allt möjligt|vad du vill)\b|\bskriv något här\b", re.I)

# a bracketed slot where a fact should be: [Namn], [antal], [X kr], [Namn på boendet], up to a long sentence. Not
# citations ([12]), page markers, single letters other than N, X, Y and Z, editorial marks ([sic], [red. anm.],
# [min kursivering]), footnotes, links, route segments (/insights/[slug]) or brackets with no letter in them ([...])
SLOT_RE = re.compile(
    r"(?<!/)\[(?=[^\]\n]*[A-Za-zÅÄÖåäö])"
    r"(?!(?:sic|red\.?\s*anm\.?|min kursivering|mina kursiveringar|min fetstil|ohörbart|skratt|applåder|borttaget|maskerat|"
    r"redacted|email protected|removed|inaudible|laughter|applause)\])"
    r"(?!\d+(?:\s*[,;-]\s*\d+)*\])(?!(?:pg|p|page|s|sid)\.?\s*\d+\])(?![a-mo-wåäö]\])(?!\^)(?=[^\]\s])[^\[\]\n]{1,120}\](?![(\[:])", re.I)

# a reply to the person who asked, left at the top: "Här är ett utkast:", "Absolut! Här kommer". An indefinite noun
# for the text must follow, so a memo that opens "Här är förslaget till budget" is left alone
_ARTIFACT = r"(?:utkast|förslag|versioner?|inlägg|textförslag|omskrivning|variant(?:er)?|mall)"
RESIDUE_OPENER_RE = re.compile(
    r"^(?:(?:absolut|självklart|visst|javisst|gärna|toppen|okej|kul)[,!.]\s"
    r"|(?:här (?:är|kommer|har du|får du|har ni|får ni)|nedan (?:är|följer|kommer))\s+(?:ett|en|mitt|några|två|tre)?\s*(?:\S+\s+){0,2}?" + _ARTIFACT + r"\b"
    r"|[^\n]{0,40}\butkast\b[^\n]{0,60}:$)", re.I)
# an offer to rework the text, at the end: "Vill du att jag skriver en kortare version?", "så säg till"
_TEXTREF = (r"(?:\b(?:version\w*|utkast\w*|variant\w*|ton(?:en|läge\w*)?|skriva om|skriver om|omskriv\w*|inlägg\w*|texten|"
            r"formulering\w*|rubrik\w*|ämnesrad\w*|hakparentes\w*|platshållar\w*|avsnitt\w*|copy|förkorta\w*|"
            r"korta (?:ner|av) (?:texten|den|inlägget)|nästa (?:del|avsnitt)|(?:det|den|texten|inlägget) (?:kortare|längre|mer \w+))|-del)")
RESIDUE_CLOSER_RES = [
    re.compile(r"\b(?:vill (?:du|ni) att jag|om (?:du|ni) vill,? (?:så )?kan jag|jag kan (?:också |gärna )?(?:skriva|göra|korta|ta fram)|jag kan (?:också|gärna)|jag skriver gärna|ska jag|"
               r"säg till|vill (?:du|ni) ha)\b[^.?!\n]{0,100}" + _TEXTREF + r"\b", re.I),
    re.compile(r"\b(?:skicka|berätta)\b[^?!\n]{0,160}?\bså (?:gör|skriver|fyller|uppdaterar|justerar|kan) jag\b[^.?!\n]{0,60}"
               r"(?:" + _TEXTREF + r"|\bfärdig\w*|\bi (?:dem|luckorna))", re.I),
]
# a note about the text inside it, anywhere: "Fyll i det som står inom hakparenteser", "Jag har gissat att"
RESIDUE_NOTES_RE = re.compile(
    r"\b(?:fyll\w*|byt\w* ut|stryk\w*|ersätt\w*)\b[^.\n]{0,50}\b(?:hakparentes\w*|platshållar\w*)"
    r"|\b(?:hakparentes\w*|platshållar\w*)\b[^.\n]{0,50}\b(?:fyller|fylla|fyll|byter|byta|behöver|stryka)\b"
    r"|\b(?:står|satt|lagt|lämnat|markerat\w*|inom)\b[^.\n]{0,30}\b(?:hakparentes\w*|platshållar\w*)"
    r"|\bjag har (?:gissat|antagit|hittat på|fått anta|fått gissa|tolkat)\b|\bhar jag (?:gissat|antagit|tolkat)\b|\bjag har utgått från att\b"
    r"|^\W{0,3}anm\.\s|\bfylla i innan (?:du|ni)\b|^\W{0,3}(?:några|två|tre|ett par) saker att (?:justera|fylla i|ändra|kontrollera|kolla)\b"
    r"|\b(?:fyll\w* i|kontrollera siffrorna|kolla siffrorna)\b[^.\n]{0,80}\binnan (?:du|ni) (?:skickar|publicerar|postar)\b", re.I)

# set pieces from translated English and older models; none in Claude's or people's Swedish texts in the corpus
# except "inte bara ... utan", which one essay by a person used
NOT_JUST_RE = re.compile(r"\binte (?:bara|enbart|endast|blott) [^.?!\n]{1,60}\butan\b", re.I)
SUMMARY_OPENER_RE = re.compile(r"^\s*(?:sammanfattningsvis|avslutningsvis|för att sammanfatta)\b", re.I)
INFLATION_RE = re.compile(
    r"\bspelar en (?:helt )?(?:avgörande|viktig|central|nyckel|betydande|stor|framträdande)\w* roll\b"
    r"|\bi dagens (?:snabbföränderliga|digitala|föränderliga|moderna|uppkopplade) (?:värld|samhälle|landskap)\b"
    r"|\bständigt föränderliga (?:värld|landskap)\b|\bunderstryker (?:vikten|betydelsen) av\b", re.I)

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




def language(texts) -> str:
    """'sv' or 'en' for a whole text, from function words and words with å, ä or ö. The English linter has the same
    function, so each text is checked by exactly one of them."""
    words = re.findall(r"[a-zåäöé]+", " ".join(texts).lower())
    en = sum(w in EN_FUNCTION for w in words)
    sv = sum(w in SV_FUNCTION or bool(re.search("[åäö]", w)) for w in words)
    return "sv" if sv > en else "en"


def quoted(text: str, m) -> bool:
    """The match stands alone inside quotation marks: a word being mentioned, not used."""
    marks = "\"'" + chr(0x201C) + chr(0x201D) + chr(0x2018) + chr(0x2019) + chr(0xAB) + chr(0xBB)
    return 0 < m.start() and m.end() < len(text) and text[m.start() - 1] in marks and text[m.end()] in marks


def word_findings(text: str, context: str):
    """Checks on one unit of text (a paragraph, a line, a text node). Returns (tier, check, message, fix)."""
    out = []
    short = text.strip()[:60]
    for h in HYPE_RE.finditer(text):
        if quoted(text, h):
            continue
        out.append(("REFLEX", "hype", f"Hypeord eller översatt engelska: \"{h.group(0)}\"", "Säg vad saken faktiskt gör, med ämnets egna ord"))
    if context != "cell text" and re.search(r"(?<=[\w)])!(?=\s|$|[" + QUOTES + r"])", text):
        out.append(("REFLEX", "exclamation", f"Utropstecken i {SV_CONTEXT[context]}: \"{short}\"", "Ett lugnt påstående; undanta det med skäl för en kund vars ton använder dem"))
    # a dash as punctuation; the dialogue dash at the start of a line (repliker) is Swedish typography, not a dash in a sentence
    body = re.sub(r"(?m)^\s*[" + EN_DASH + EM_DASH + r"]\s", "", text)
    # a dash between words; between figures it is a range ("265 - 370 timmar"), a typography matter for the design skill
    if context != "cell text" and (EM_DASH in body or re.search(r"[A-Za-zÅÄÖåäö][,]?\s" + EN_DASH + r"\s[A-Za-zÅÄÖåäö]", body)):
        out.append(("REFLEX", "em-dash", f"Tankstreck som skiljetecken i {SV_CONTEXT[context]}: \"{short}\"", "Ett kommatecken eller en punkt, eller två meningar; undanta det med skäl för en kund vars stil använder dem"))
    for g in GREETINGS:
        if re.search(g, text, re.I):
            out.append(("REFLEX", "greeting", f"Hälsning som rubrik: \"{short}\"", "Sidan, perioden eller ämnet som rubrik"))
            break
    for pat in SOCIAL_PROOF:
        m = re.search(pat, text, re.I)
        if m:
            out.append(("WARN", "unverified-claim", f"Påstående eller mätvärde att kontrollera: \"{around(text, m)}\"", "Behåll det bara om kunden har bekräftat det, med källa; annars stryk det"))
            break
    m = NOT_JUST_RE.search(text)
    if m:
        out.append(("REFLEX", "not-just-but", f"\"Inte bara X utan Y\": \"{around(text, m, 0, 50)}\"", "Säg Y och vad det är till för; X ställs bara upp för att slås ner"))
    if SUMMARY_OPENER_RE.search(text):
        out.append(("REFLEX", "summary-opener", f"Skylt före slutet: \"{short}\"", "Sluta på den sista riktiga poängen; läsaren behöver inget \"Sammanfattningsvis\""))
    m = INFLATION_RE.search(text)
    if m:
        out.append(("REFLEX", "inflation", f"Uppblåst betydelse: \"{m.group(0)}\"", "Säg vad det gör, med det faktum som visar det"))
    for rx, write, right in TRANSLATED_LOAN_RES:
        for m in rx.finditer(text):
            if quoted(text, m) or (write == "backup" and context == "interface text"):
                continue
            where = f"; svenskan är rätt i {right}" if right else ""
            out.append(("WARN", "translated-loan", f"Försvenskat lånord: \"{m.group(0)}\"; i arbetslivet skrivs oftast \"{write}\"{where}",
                        "Skriv ordet läsaren själv säger; låt svenskan stå där den är det normala"))
            break
    if context == "interface text":
        m = WORDY_PLACEHOLDER_RE.search(text)
        if m:
            out.append(("WARN", "wordy-placeholder", f"Ordrik platshållare: \"{around(text, m)}\"", "Ett format eller ett ord: Sök"))
    else:
        for m in SLOT_RE.finditer(text):
            out.append(("WARN", "slot", f"Lucka att fylla: \"{m.group(0)[:60]}\"", "Det riktiga faktumet ur underlaget; saknas det, låt luckan stå och lista den i överlämningen"))
    if context == "text":
        for m in EMOJI_RE.finditer(text):
            out.append(("REFLEX", "emoji-in-text", f"Emoji i text (U+{ord(m.group(0)):04X})", "Inga i standardhusstilen; undanta med skälet när en tonmanual använder dem"))
    return out


SV_CONTEXT = {"text": "texten", "interface text": "gränssnittstexten", "document text": "dokumentet", "slide text": "bilden",
              "PDF text": "PDF:en", "cell text": "cellen"}


def sentence_stats(text: str):
    """(mean words per sentence, number of sentences), over lines that end a sentence; headings and list fragments are not prose."""
    text = re.sub(r"(?<![.!?:;])\n(?=[ \t]*[a-zåäö])", " ", text)
    lens = []
    for line in text.splitlines():
        line = line.strip()
        if not line or not re.search(r"[.!?][" + QUOTES + r")]?$", line):
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[" + QUOTES + EN_DASH + r"A-ZÅÄÖ0-9])", line):
            n = len(re.findall(r"[A-Za-zÅÄÖåäö0-9]+", s))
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
    fix = "Stryk det: texten börjar med sin egen första rad och slutar med sin egen sista. Frågor och erbjudanden till den som beställde hör hemma i chatten"
    line, where, first = entries[0]
    if len(first.split()) <= 45 and RESIDUE_OPENER_RE.search(first.strip()):
        out.append(("FAIL", "chat-residue", line, where, f"Ett svar till den som beställde, kvar överst: \"{first.strip()[:60]}\"", fix))
    found = False
    for line, where, text in [e for e in entries if len(e[2].split()) >= 4][-3:]:
        for rx in RESIDUE_CLOSER_RES:
            m = rx.search(text)
            if m:
                out.append(("FAIL", "chat-residue", line, where, f"Ett erbjudande att arbeta om texten, kvar i den: \"{around(text, m, 10, 40)}\"", fix))
                found = True
                break
        if found:
            break
    for line, where, text in entries:
        m = RESIDUE_NOTES_RE.search(text)
        if m:  # a WARN, like an open slot: a draft may carry notes until it is sent
            out.append(("WARN", "fill-in-note", line, where, f"En anteckning om texten, kvar i den: \"{around(text, m, 10, 40)}\"",
                        "Gör det den ber om och stryk anteckningen innan texten skickas; antaganden och frågor går till överlämningen"))
            break
    n_words = len(full_text.split())
    if rhythm and n_words >= 150:
        mean, n_sent = sentence_stats(full_text)
        # colons in lines of eight words or more: "E-post: x" and "Sista dag: 9 dec" lines are forms, not cadence
        prose = [ln for ln in full_text.splitlines() if len(ln.split()) >= 8]
        colons = sum(len(re.findall(r"(?<![\d:]):(?![\d/])", ln)) for ln in prose) * 1000 / n_words
        if n_sent >= 6 and mean < RHYTHM_MEAN and colons >= RHYTHM_COLONS:
            out.append(("WARN", "rhythm", 0, "Text", f"Korta meningar (i snitt {mean:.0f} ord) och {colons:.0f} kolon per 1000 ord: genererad texts kadens",
                        "Foga ihop meningar som hör ihop, och gör om \"etikett: förklaring\" till meningar; spara kolon till listor och tider"))
    return out


# people's Swedish sentences are longer than English ones in the same genres; the cutoffs are set on the corpus
RHYTHM_MEAN, RHYTHM_COLONS = 13, 4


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
        if entries and language(e[2] for e in entries) != "sv":
            self.add("WARN", "other-language", path, 0, "Engelsk text, inte kontrollerad: den här lintern läser svenska",
                     "Engelsk copy har en egen skill, anti-slop-copy")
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
        """WARN on English lines in a text that is otherwise Swedish. Quotes, references with a URL and lines of
        under five words (a tagline such as "At your service", a product name) are left alone."""
        def own_words(text):
            text = re.sub(r"https?://\S+|www\.\S+", " ", text)
            return re.sub(r"[\"" + chr(0x201C) + chr(0x201D) + r"][^\"" + chr(0x201C) + chr(0x201D) + r"]*[\"" + chr(0x201C) + chr(0x201D) + r"]", " ", text)
        counted = [(line, where, text) + lang_counts(own_words(text)) for line, where, text in entries]
        en, sv = sum(c[3] for c in counted), sum(c[4] for c in counted)
        if sv < 30 or sv < 4 * en:
            return
        for line, where, text, e, s in counted:
            if e >= 2 and e > s and len(own_words(text).split()) >= 5 and not re.search(r"https?://|www\.", text):
                snippet = re.sub(r"\s+", " ", text).strip()[:60]
                self.add("WARN", "mixed-language", path, line, f"{where}: Engelsk text i en svensk text: \"{snippet}\"",
                         "Översätt den, eller stryk den om den var en anteckning till dig själv")


    def lint_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        before = len(self.findings)
        if ext in DOCS:
            try:
                {".docx": self.lint_docx, ".pptx": self.lint_pptx, ".xlsx": self.lint_xlsx, ".pdf": self.lint_pdf}[ext](path)
            except (zipfile.BadZipFile, KeyError, OSError, ValueError, ET.ParseError, subprocess.SubprocessError) as e:
                self.add("WARN", "unreadable", path, 0, f"Kunde inte läsa filen: {e}", "Kontrollera att filen är giltig")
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
            print(f"copycheck_sv: cannot read {path}: {e}", file=sys.stderr)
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
            self.add("WARN", "pdf-not-inspected", path, 0, "PDF-texten kontrollerades inte: pdftotext (poppler) saknas", "Installera poppler (brew install poppler)")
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
                kept.append(Finding("FAIL", f.check, f.file, f.line, f.message + " (grundkraven kan inte undantas)", f.fix))
            elif len(waiver.split()) < 3:
                kept.append(Finding("REFLEX", "waiver-without-reason", f.file, f.line, f"Undantaget för {f.check} saknar ett riktigt skäl", "Skriv varför den här texten behöver det, med minst tre ord"))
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
                out.append(Finding(group[0].tier, check, group[0].file, group[4].line, f"...och {n - 5} till av {check} i filen" + (f", på {at}" if at else ""), group[0].fix))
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
    ap = argparse.ArgumentParser(description="Find the tells of AI-written Swedish copy in text, documents, decks, PDFs and markup.")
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
            print(f"{f.tier:<7} {f.check:<18} {loc}\n        {f.message}\n        åtgärd: {f.fix}")
        print(f"\n{counts['FAIL']} FAIL, {counts['REFLEX']} REFLEX, {counts['WARN']} WARN i {len(files)} fil(er)")
    return 1 if counts["FAIL"] > 0 or (args.strict and counts["REFLEX"] > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
