#!/usr/bin/env python3
"""slopcheck: a deterministic linter for the tells of AI-generated design.

Scans HTML, CSS, JSX/TSX, Vue, Svelte and Astro source (including Tailwind
class strings), PPTX, DOCX, XLSX, PDF and generator scripts. It checks how the
work looks; what the words say is out of its scope.
Reports findings in three tiers:

  FAIL    the floor. Never ships. Fix it.
  REFLEX  a default models fall into. Fix it, or waive it with a reason.
  WARN    needs a human look. Confirm or dismiss.

Waivers, written in a comment in the file:
  slop-ignore: <check-id> <reason of at least three words>   (whole file)
  slop-ignore-line: <check-id>                               (that line only)

Usage:
  python3 slopcheck.py <file-or-dir> [...] [--json] [--strict] [--quiet]

Exit code 1 when any FAIL remains (with --strict, also any REFLEX).
Standard library only.
"""

from __future__ import annotations

import argparse
import colorsys
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from html import unescape
from dataclasses import dataclass, asdict

EXTENSIONS = {".html", ".htm", ".css", ".scss", ".jsx", ".tsx", ".js", ".ts", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".mdx", ".svg",
              ".pptx", ".docx", ".xlsx", ".pdf", ".py"}
OFFICE = {".pptx", ".docx", ".xlsx"}
SCRIPTS = {".js", ".ts", ".mjs", ".cjs", ".py", ".jsx", ".tsx"}
SKIP_DIRS = {"node_modules", ".git", ".next", "dist", "build", "out", ".turbo", ".vercel", "coverage", ".svelte-kit", "vendor"}
MARKUP = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".mdx", ".svg"}
PROSE = {".md", ".markdown", ".txt"}
# a selector whose rule reaches body text: the page, an article, paragraphs, list items, headings, prose wrappers
BODY_TEXT_RE = re.compile(r"(?:^|[\s>+~])(?:html|body|main|article|section|p|li|dd|blockquote|h[1-6]|\*|\.(?:prose|article|content|body|text|copy|post|entry)[\w-]*)(?=$|[\s:.#\[>+~])", re.I)  # text files have no design to check; this linter skips them

# --------------------------------------------------------------------------
# Findings


@dataclass
class Finding:
    tier: str
    check: str
    file: str
    line: int
    message: str
    fix: str


TIER_ORDER = {"FAIL": 0, "REFLEX": 1, "WARN": 2}

# --------------------------------------------------------------------------
# Source handling


def strip_comments(src: str, ext: str) -> str:
    """Blank out comments but keep line numbers and offsets stable."""

    def blank(m: re.Match) -> str:
        text = m.group(0)
        # keep waiver comments visible to the waiver parser, blank the rest
        if "slop-ignore" in text:
            return text
        return re.sub(r"[^\n]", " ", text)

    src = re.sub(r"<!--.*?-->", blank, src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", blank, src, flags=re.S)
    if ext not in {".css", ".html", ".htm"}:
        # line comments in script files, not URLs: // must follow start of line or whitespace
        def blank_line(m: re.Match) -> str:
            if "slop-ignore" in m.group(0):
                return m.group(0)
            return m.group(1) + " " * (len(m.group(0)) - len(m.group(1)))

        src = re.sub(r"(?m)(^|[ \t])//[^\n]*", blank_line, src)
    return src


def line_of(src: str, index: int) -> int:
    return src.count("\n", 0, index) + 1


def text_nodes(src: str, ext: str):
    """Yield (offset, text) for visible text: markup text nodes and UI attributes."""
    if ext not in MARKUP:
        return
    # drop script and style bodies so their code is not read as copy
    masked = re.sub(r"<(script|style)\b.*?</\1>", lambda m: re.sub(r"[^\n]", " ", m.group(0)), src, flags=re.S | re.I)
    for m in re.finditer(r">([^<>{}]*[A-Za-zÅÄÖåäöÀ-ɏ][^<>{}]*)<", masked):
        text = m.group(1)
        if text.strip():
            yield m.start(1), text
    for m in re.finditer(r"\b(?:placeholder|aria-label|title|alt|label)\s*=\s*[\"']([^\"']+)[\"']", masked):
        yield m.start(1), m.group(1)
    if ext in {".jsx", ".tsx", ".vue", ".svelte", ".astro"}:
        # copy kept in string literals (feature arrays, props); skip class strings and code-like values
        for m in re.finditer(r"(?<![\w$])([\"'])((?:(?!\1)[^\\\n]){6,})\1", masked):
            value = m.group(2)
            words = value.split()
            if len(words) < 2 or not re.search(r"[A-ZÅÄÖ]", value):
                continue
            classy = sum(1 for w in words if re.fullmatch(r"[a-z0-9:\[\]/.#%!_-]+", w) and re.search(r"[-:\[]", w))
            if classy * 2 >= len(words) or re.search(r"[<>{}=;]|https?:|\.(?:png|jpe?g|svg|webp|tsx?|jsx?)\b", value):
                continue
            yield m.start(2), value


# --------------------------------------------------------------------------
# Colour helpers


TW_CHROMATIC = "red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose"
TW_AI_HUES = {"indigo", "violet", "purple", "fuchsia"}


def parse_color(token: str):
    """Return (h_degrees, s, l) for hex, rgb() or hsl(), else None."""
    token = token.strip().lower()
    m = re.fullmatch(r"#([0-9a-f]{3,8})", token)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            r, g, b = (int(c * 2, 16) for c in h[:3])
        elif len(h) in (6, 8):
            r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        else:
            return None
        hh, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        return hh * 360, ss, ll
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+).*\)", token)
    if m:
        r, g, b = (float(x) for x in m.groups())
        hh, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        return hh * 360, ss, ll
    m = re.fullmatch(r"hsla?\(\s*([\d.]+)(?:deg)?[\s,]+([\d.]+)%[\s,]+([\d.]+)%.*\)", token)
    if m:
        return float(m.group(1)), float(m.group(2)) / 100, float(m.group(3)) / 100
    return None


COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)")


def chromatic(hsl) -> bool:
    h, s, l = hsl
    return s >= 0.25 and 0.12 <= l <= 0.92


def is_ai_hue(h: float) -> bool:
    return 235 <= h <= 320  # indigo, violet, purple, magenta


NAMED_COLORS = {"white": (255, 255, 255), "black": (0, 0, 0)}


def parse_opaque_color(value: str):
    """An opaque color as (r, g, b), or None for anything it cannot be sure of (alpha, gradients, keywords)."""
    v = value.strip().lower().replace("!important", "").strip()
    if v in NAMED_COLORS:
        return NAMED_COLORS[v]
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8) or (len(h) == 8 and h[6:] != "ff"):
            return None
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*([\d.]+%?)[\s,]+([\d.]+%?)[\s,]+([\d.]+%?)(?:\s*[,/]\s*([\d.]+)(%?))?\s*\)", v)
    if m:
        if m.group(4) and float(m.group(4)) / (100 if m.group(5) else 1) < 1:
            return None
        return tuple(round(float(x[:-1]) * 2.55) if x.endswith("%") else round(float(x)) for x in m.groups()[:3])
    m = re.fullmatch(r"hsla?\(\s*([\d.]+)(?:deg)?[\s,]+([\d.]+)%[\s,]+([\d.]+)%(?:\s*[,/]\s*([\d.]+)(%?))?\s*\)", v)
    if m:
        if m.group(4) and float(m.group(4)) / (100 if m.group(5) else 1) < 1:
            return None
        r, g, b = colorsys.hls_to_rgb(float(m.group(1)) / 360, float(m.group(3)) / 100, float(m.group(2)) / 100)
        return (round(r * 255), round(g * 255), round(b * 255))
    return None


def resolve_color(value: str, tokens: dict, depth: int = 0):
    """A color through var() chains, with fallbacks; None when it cannot be resolved for sure."""
    v = value.strip()
    m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)", v, re.S)
    if m:
        if depth > 8:
            return None
        if m.group(1) in tokens:
            return resolve_color(tokens[m.group(1)], tokens, depth + 1)
        return resolve_color(m.group(2), tokens, depth + 1) if m.group(2) else None
    return parse_opaque_color(v)


def contrast_ratio(a, b) -> float:
    def lum(c):
        ch = [x / 255 for x in c]
        ch = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in ch]
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def split_outside_parens(value: str):
    parts, depth, cur = [], 0, ""
    for ch in value:
        depth += {"(": 1, ")": -1}.get(ch, 0)
        if ch.isspace() and depth == 0:
            if cur:
                parts.append(cur)
            cur = ""
        else:
            cur += ch
    return parts + ([cur] if cur else [])


def hue_gap(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return min(d, 360 - d)


# --------------------------------------------------------------------------
# Word lists

# mock data in a prototype
PLACEHOLDER = [r"lorem ipsum", r"\bjohn doe\b", r"\bjane doe\b", r"\bacme\b", r"\b123,456\b", r"\$123"]

# a visible tag starts with a capital; "placeholder: string" is a type annotation
# {{i.qty}} or {% for %} left in a deck, document or PDF; in source code and generator strings they are the template
TEMPLATE_TOKEN_RE = re.compile(r"\{\{\s*[^{}\n]{1,60}?\s*\}\}|\{%\s*[^%\n]{1,60}?%\}")
PLACEHOLDER_TAG_RE = re.compile(r"\b(?:Placeholder|PLACEHOLDER|Platsh\u00e5llare|PLATSH\u00c5LLARE)\s*(?:\u00b7|:|\|)")
def normalize_text(text: str) -> str:
    """NFKC, so ligatures from PDF extraction (fi, fl, ff) read as letters."""
    return unicodedata.normalize("NFKC", text)


def around(text: str, m, before: int = 25, after: int = 35) -> str:
    """The text around a match, whitespace squeezed: PDF lines merge columns, so the start of the line is often elsewhere."""
    start, end = max(0, m.start() - before), min(len(text), m.end() + after)
    snippet = re.sub(r"\s+", " ", text[start:end]).strip()
    return ("..." if start > 0 else "") + snippet + ("..." if end < len(text) else "")

EMOJI_RE = re.compile(
    "["
    "\U0001F000-\U0001FAFF"  # pictographs, emoticons, transport, symbols and pictographs extended
    "\u2600-\u26FF"          # misc symbols (sun, star, warning, ...)
    "\u2700-\u27BF"          # dingbats (sparkles, check marks, ...)
    "\u2B50\u2B55\u231A\u231B\u23E9-\u23FA"
    "]"
)


SYMBOL_FONTS = {"wingdings", "wingdings 2", "wingdings 3", "webdings", "symbol", "marlett", "segoe ui symbol", "segoe ui emoji",
                "apple color emoji", "noto color emoji", "cambria math", "ms gothic", "ms mincho", "arial unicode ms",
                "zapf dingbats", "zapfdingbats", "glyphless", "ms reference specialty", "bookshelf symbol 7"}
SOFT_SYMBOLS = set("\u2610\u2611\u2612\u2713\u2714\u2717\u2718\u2605\u2606")
STOCK_SLIDE_RE = re.compile(r"^(?:thank you|thanks|tack|tack s\w+ mycket|questions|any questions|frågor|några frågor|q\s*&\s*a)[\s!?.]*$", re.I)
NUMBER_RE = re.compile(
    r"\d+(?:[,.]\d+)?\s?%"
    r"|(?<![\w.,])\d{1,3}(?:[\s\u00a0]\d{3})+(?!\d)"          # 15 000, never Q3 2027
    r"|(?<![\w.,])\d{1,3}(?:,\d{3})+(?!\d)"                   # 50,000
    r"|\d+(?:[,.]\d+)?\s?(?:kr|SEK|MSEK|mkr|tkr|MEUR|EUR|USD|mn|mdr)\b"
    r"|\b(?:SEK|EUR|USD|NOK|DKK|GBP)\s?\d|[$\u20ac\u00a3]\s?\d")  # SEK 2.4M, \u20ac40k
CURRENCY_RE = re.compile(r"(?:\b(?:SEK|EUR|USD|NOK|DKK|GBP)\s?|[$\u20ac\u00a3]\s?)\d[\d\s\u00a0,.]*(?:[kKmM]\b|bn\b|mn\b)?"
                         r"|\d[\d\s\u00a0,.]*\s?(?:kr|SEK|MSEK|mkr|tkr|MEUR|EUR|USD|mn|mdr)\b")
PRICING_RE = re.compile(r"\b(?:price|prices|pricing|fixed price|investment|fee|fees|excl\.? VAT|incl\.? VAT|pris|priser|fast pris|investering|arvode|exkl\.? moms|inkl\.? moms)\b", re.I)
SOURCE_RE = re.compile(r"\b(?:källa|källor|source|sources|not|notes?|data|underlag)\s*:", re.I)
STRING_RE = re.compile(r"(?<![\w$])([rRbBuUfF]{0,2})([\"'`])((?:(?!\2)[^\\\n]|\\.){2,400})\2")
CONSOLE_RE = re.compile(r"(?:\bprint|console\.\w+|logger\.\w+|logging\.\w+|\blog|\bwarn|\bdebug|\binfo|sys\.std\w+\.write|\braise\s+\w+|\bthrow\s+new\s+\w+|\bError)\s*\(\s*[rRbBuUfF]{0,2}$")
GENERATOR_IMPORT_RE = re.compile(
    r"pptxgenjs|python-pptx|from\s+pptx\b|import\s+pptx\b|from\s+['\"]docx['\"]|require\(\s*['\"]docx['\"]\s*\)|"
    r"from\s+docx\b|import\s+docx\b|openpyxl|xlsxwriter|exceljs|reportlab|weasyprint|jspdf|pdfkit|@react-pdf/renderer|"
    r"docxtemplater|pdf-lib|puppeteer|playwright")
GENERATOR_OUTPUT_RE = re.compile(
    r"\.writeFile\s*\(|\.save\s*\(|\.toFile\s*\(|Packer\.to(?:Buffer|Blob|Base64String|Stream)|\.pdf\s*\(\s*\{|\.build\s*\(|"
    r"writeBuffer|write_pdf\s*\(|renderToFile|\.output\s*\(|createWriteStream|workbook\.close\(\)|wb\.close\(\)|\.write\s*\(\s*[\"'][^\"']+\.(?:pptx|docx|xlsx|pdf)")


def is_generator_source(text: str) -> bool:
    """True for a script that imports a deck, document, workbook or PDF library and writes a file with it."""
    return bool(GENERATOR_IMPORT_RE.search(text) and GENERATOR_OUTPUT_RE.search(text))


def _local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _attr(el, name, default=None):
    if el is None:
        return default
    for key, value in el.attrib.items():
        if key == name or key.endswith("}" + name):
            return value
    return default


def _first(el, name):
    if el is None:
        return None
    for d in el.iter():
        if d is not el and _local(d.tag) == name:
            return d
    return None


def _all(el, name):
    return [d for d in el.iter() if d is not el and _local(d.tag) == name] if el is not None else []


def _parse_xml(text: str):
    """Parse OOXML, keeping only the mc:Choice branch of alternate content."""
    text = re.sub(r"<mc:Fallback\b.*?</mc:Fallback>", "", text, flags=re.S)
    return ET.fromstring(text)


def parse_pdffonts(output: str):
    """Rows of (name, type, emb) from pdffonts output; columns are counted from the right."""
    rows = []
    for line in output.splitlines()[2:]:
        parts = line.split()
        if len(parts) < 7:
            continue
        rows.append((parts[0], " ".join(parts[1:-6]), parts[-5]))
    return rows


def pdf_font_family(name: str):
    name = re.sub(r"^[A-Z]{6}\+", "", name)
    if re.match(r"^(?:\[none\]|font[0-9a-f]+|F\d+|CIDFont\+F\d+|T3Font_?\d*|Type3|Glyphless\w*)$", name, re.I):  # CIDFont+F1: Microsoft Print to PDF
        return None
    fam = re.split(r"[-,]", name)[0]
    fam = re.sub(r"(?:Regular|Bold|Italic|Oblique|Medium|Light|Semibold|SemiBold|DemiBold|Black|Heavy|Thin|Book|Display|Text|Condensed)+$", "", fam)
    fam = re.sub(r"(?:MT|PS|Std|Pro)$", "", fam)
    return fam or None


def text_findings(text: str, context: str = "interface text"):
    """What text shows in the layout: emoji and symbols, glyphs as decoration, mock data, open tags and template
    variables; not what the words say. Returns (tier, check, message, fix)."""
    out = []
    short = text.strip()[:60]
    if re.search(r"(?:\u2192|->|\u203a|\u00bb|\u27f6)\s*$", text) and len(text.strip()) > 2:
        out.append(("REFLEX", "arrow-link", f"Arrow glued to link text: \"{short}\"", "Let the link be the words; an arrow only where it shows direction"))
    pats = PLACEHOLDER + ([TEMPLATE_TOKEN_RE.pattern] if context not in ("interface text", "generated text") else [])
    for pat in pats:
        m = re.search(pat, text, re.I)
        if m:
            out.append(("WARN", "placeholder", f"Placeholder content: \"{around(text, m)}\"", "Plausible, specific sample data, marked as sample, or the real thing"))
            break
    m = PLACEHOLDER_TAG_RE.search(text)
    if m:
        out.append(("WARN", "placeholder-tag", f"Open placeholder tag: \"{around(text, m, 0, 70)}\"", "Fill it with the real material, or remove it, before the work is sent"))
    if re.search(r"\s\u00b7\s.*\s\u00b7\s", text):
        out.append(("WARN", "dot-meta", "Middle-dot meta string", "Separate the facts with layout, not glyphs"))
    for m in EMOJI_RE.finditer(text):
        if m.group(0) in SOFT_SYMBOLS:
            out.append(("WARN", "symbol", f"Check mark, box or star glyph in {context} (U+{ord(m.group(0)):04X})", "Fine in a form or checklist; never as a bullet icon or rating"))
        else:
            out.append(("FAIL", "emoji", f"Emoji in {context} (U+{ord(m.group(0)):04X})", "A line icon from one set, or nothing"))
    return out


def title_case(text: str) -> bool:
    words = [w for w in re.findall(r"[A-Za-zÅÄÖåäö][\wÅÄÖåäö'-]*", text) if len(w) > 3]
    return len(words) >= 3 and all(w[0].isupper() for w in words) and not text.isupper()


def hue_family(hsl) -> int:
    return int(((hsl[0] + 15) % 360) // 30)

# --------------------------------------------------------------------------
# Checks


class Linter:
    def __init__(self):
        self.findings: list[Finding] = []
        self.literal_exempt = False
        self.file_tokens = {}
        self._token_cache = {}
        self.project = {
            "interactive": [],
            "focus_visible": False,
            "outline_none": [],
            "keyframes": [],
            "reduced_motion": False,
            "hex_literals": set(),
            "tw_families": {},
            "font_families": set(),
            "icon_sets": set(),
            "motion": [],
        }

    def add(self, tier, check, path, src, index, message, fix):
        self.findings.append(Finding(tier, check, path, line_of(src, index), message, fix))

    # ---- per file -------------------------------------------------------

    def add_at(self, tier, check, path, line, message, fix):
        self.findings.append(Finding(tier, check, path, line, message, fix))

    def lint_file(self, path: str):
        ext = os.path.splitext(path)[1].lower()
        if ext in PROSE:
            return
        if ext in OFFICE or ext == ".pdf":
            before = len(self.findings)
            try:
                {".pptx": self.lint_pptx, ".docx": self.lint_docx, ".xlsx": self.lint_xlsx, ".pdf": self.lint_pdf}[ext](path)
            except (zipfile.BadZipFile, KeyError, OSError, ValueError, ET.ParseError, subprocess.SubprocessError) as e:
                self.add_at("WARN", "unreadable", path, 0, f"Could not read the file: {e}", "Check that it is a valid file")
            sidecar = ""
            if os.path.exists(path + ".slopignore"):
                sidecar = "\n".join("slop-ignore: " + ln.strip() for ln in open(path + ".slopignore", encoding="utf-8") if ln.strip() and not ln.startswith("#"))
            self.apply_waivers(path, sidecar, before)
            return
        try:
            raw = open(path, encoding="utf-8", errors="replace").read()
        except OSError as e:
            print(f"slopcheck: cannot read {path}: {e}", file=sys.stderr)
            return
        src = strip_comments(raw, ext)
        before = len(self.findings)
        if "slop-ignore-file" in raw:
            return
        generator = ext in SCRIPTS and is_generator_source(raw)
        if ext == ".py" and not generator:
            return
        self.literal_exempt = ext == ".svg" or (ext in {".html", ".htm"} and bool(re.search(r"<!--\[if\s+mso|mso-[a-z]|urn:schemas-microsoft-com:vml|\bbgcolor=", raw, re.I)))
        if generator:
            self.check_generator(path, src)
        if ext == ".py":
            self.apply_waivers(path, raw, before)
            return

        self.check_tailwind(path, src)
        self.check_css(path, src, ext)
        self.check_markup(path, src, ext)
        if ext not in {".css", ".scss"}:
            self.check_access(path, src, ext)
        if ext == ".svg":
            self.check_svg(path, src)
        self.check_copy(path, src, ext)
        self.collect_project(path, src, ext)

        self.apply_waivers(path, raw, before)

    def apply_waivers(self, path, raw, start):
        file_waivers = {}
        for m in re.finditer(r"slop-ignore:\s*([a-z0-9-]+)\s*([^\n*>]*)", raw):
            file_waivers[m.group(1)] = (m.group(2).strip(), line_of(raw, m.start()))
        line_waivers = {}
        for m in re.finditer(r"slop-ignore-line:\s*([a-z0-9-]+)\s*([^\n*>]*)", raw):
            line_waivers.setdefault(line_of(raw, m.start()), {})[m.group(1)] = m.group(2).strip()

        kept = self.findings[:start]
        for f in self.findings[start:]:
            if f.check in line_waivers.get(f.line, {}):
                reason = line_waivers[f.line][f.check]
                if f.tier == "FAIL":
                    kept.append(Finding("FAIL", f.check, f.file, f.line, f.message + " (floor checks cannot be waived)", f.fix))
                elif len(reason.split()) < 3:
                    kept.append(Finding("REFLEX", "waiver-without-reason", f.file, f.line, f"Waiver for {f.check} has no real reason", "Write why this product needs it, in at least three words"))
                continue
            if f.check in file_waivers:
                reason, ln = file_waivers[f.check]
                if f.tier == "FAIL":
                    kept.append(Finding("FAIL", f.check, f.file, f.line, f.message + " (floor checks cannot be waived)", f.fix))
                    continue
                if len(reason.split()) < 3:
                    kept.append(Finding("REFLEX", "waiver-without-reason", f.file, ln, f"Waiver for {f.check} has no real reason", "Write why this product needs it, in at least three words"))
                continue
            kept.append(f)
        # cap repeats: keep the first five of a check per file, then one summary line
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
                out.append(Finding(group[0].tier, check, group[0].file, group[4].line,
                                   f"...and {n - 5} more of {check} in this file" + (f", at {at}" if at else ""), group[0].fix))
        self.findings = out

    # ---- Tailwind -------------------------------------------------------

    def check_tailwind(self, path, src):
        def each(pattern, flags=0):
            return re.finditer(pattern, src, flags)

        B = r"(?<![\w-])"
        E = r"(?![\w-])"

        # Gradients by hue family on one line
        for m in each(B + r"(?:bg-gradient-to-[trbl]{1,2}|bg-linear-to-[trbl]{1,2}|bg-linear-\d+|bg-radial|bg-conic)" + E):
            line_start = src.rfind("\n", 0, m.start()) + 1
            line_end = src.find("\n", m.end())
            line = src[line_start: line_end if line_end != -1 else len(src)]
            fams = re.findall(r"(?<![\w-])(?:from|via|to)-(" + TW_CHROMATIC + r")-\d{2,3}", line)
            if len(set(fams)) >= 2 and set(fams) & TW_AI_HUES:
                self.add("FAIL", "ai-gradient", path, src, m.start(),
                         f"Purple/violet hue-to-hue gradient ({' to '.join(dict.fromkeys(fams))})",
                         "One neutral surface; the accent only where it means something")
            elif len(set(fams)) >= 2:
                self.add("FAIL", "hue-gradient", path, src, m.start(),
                         f"Hue-to-hue gradient ({' to '.join(dict.fromkeys(fams))})",
                         "Solid surface, or a small tone shift inside one neutral")

        for m in each(B + r"bg-clip-text" + E):
            self.add("FAIL", "gradient-text", path, src, m.start(), "Gradient text (bg-clip-text)", "Solid primary text color")

        for m in each(B + r"break-all" + E):
            if re.search(r"word-?break\s*:\s*[\"'`]?$", src[max(0, m.start() - 20):m.start()], re.I):
                continue  # a CSS or style-object value, checked with the CSS
            line_start = src.rfind("\n", 0, m.start()) + 1
            line = src[line_start:src.find("\n", m.end()) if src.find("\n", m.end()) != -1 else len(src)]
            tag = re.search(r"<(\w+)\b[^<]*$", src[line_start:m.start()])
            if not tag or not re.fullmatch(r"p|h[1-6]|li|blockquote|dd|figcaption", tag.group(1)) or \
                    re.search(r"mono|url|href|link|domain|host|token|hash|email|mail|key|uuid|(?<![\w])id(?![\w])|path|code", line, re.I):
                continue  # URLs, IDs and code may break anywhere; this is about body text
            self.add("REFLEX", "break-all", path, src, m.start(), "break-all splits ordinary words mid-letter", "break-words or overflow-wrap: anywhere on the element that holds URLs or IDs")
        for m in each(B + r"transition-all" + E):
            self.add("FAIL", "transition-all", path, src, m.start(), "transition-all", "Name the properties: transition-colors, transition-[transform,opacity]")
        for m in each(B + r"transition-\[[^\]]*\b(?:all|width|height|top|left|margin|padding)\b[^\]]*\]"):
            self.add("FAIL", "layout-animation", path, src, m.start(), f"Transition on all or a layout property ({m.group(0)})", "Animate transform and opacity only")
        for m in each(r"cubic-bezier\(\s*[-\d.]+\s*,\s*([-\d.]+)\s*,\s*[-\d.]+\s*,\s*([-\d.]+)\s*\)"):
            if any(float(y) > 1.05 or float(y) < -0.05 for y in m.groups()):
                self.add("REFLEX", "overshoot", path, src, m.start(), f"Overshooting easing {m.group(0)}", "One decelerating curve, no bounce on UI")
        for m in each(B + r"(?:[\w-]+:)*(?:bg|text|border|from|via|to|fill|stroke|ring|shadow|outline|decoration)-\[(?:#[0-9a-fA-F]{3,8}|rgba?\(|hsla?\(|oklch\()"):
            self.add("FAIL", "literal-color", path, src, m.start(), f"Literal color in a class ({m.group(0)}...)", "Declare it as a token in the theme and use the token")
        for m in each(B + r"font-\[['\"]?[A-Za-z]"):
            self.add("FAIL", "literal-font", path, src, m.start(), f"Literal font family in a class ({m.group(0)}...)", "A font token in the theme")
        for m in each(r"style=\{\{[^}]*?(?:color|background|border)[^}]*?['\"](?:#[0-9a-fA-F]{3,8}|rgba?\(|hsla?\()"):
            self.add("FAIL", "literal-color", path, src, m.start(), "Literal color in an inline style object", "Use a token")

        for m in each(B + r"(?:hover:|group-hover:)?shadow-(?:" + TW_CHROMATIC + r")-\d{2,3}(?:/\d+)?" + E):
            self.add("FAIL", "colored-shadow", path, src, m.start(), f"Colored shadow or glow ({m.group(0)})", "Neutral soft shadow on light themes; surface steps and hairlines on dark")
        for m in each(B + r"(?:hover:)?(?:drop-)?shadow-\[0_0_[^\]]*\]"):
            self.add("FAIL", "glow", path, src, m.start(), f"Glow shadow ({m.group(0)[:48]})", "Remove; depth from surface steps and hairlines")

        for m in each(B + r"blur-(?:2xl|3xl|\[\d{2,}px\])" + E):
            self.add("FAIL", "blur-blob", path, src, m.start(), f"Large blur ({m.group(0)}), usually a decorative blob or wash", "Remove the blob; plain background or one real visual")

        for m in each(B + r"animate-(pulse|ping|bounce)" + E):
            line_end = src.find("\n", m.end())
            line = src[src.rfind("\n", 0, m.start()) + 1: line_end if line_end != -1 else len(src)]
            if m.group(1) != "bounce" and re.search(r"skeleton|aria-busy|loading|live|recording", line, re.I):
                continue
            self.add("REFLEX", "looping-motion", path, src, m.start(), f"Looping animation ({m.group(0)})", "Static unless the thing is live or loading")

        for m in each(B + r"(?:group-)?hover:(?:scale-(?:10[2-9]|1[1-9]\d)|-translate-y-(?:[1-9]|\[\d+px\]))" + E):
            self.add("REFLEX", "hover-lift", path, src, m.start(), f"Hover scale or lift ({m.group(0)})", "Hover is a color or surface step; press is a tiny scale down")

        for m in each(B + r"font-(?:extrabold|black)" + E):
            self.add("REFLEX", "heavy-weight", path, src, m.start(), f"Weight 800 to 900 ({m.group(0)})", "400 to 500, hierarchy from size and color; 600 at most")

        for m in re.finditer(r"[^\n]*", src):
            line = m.group(0)
            if re.search(B + r"uppercase" + E, line) and re.search(B + r"tracking-(?:wide|wider|widest|\[0?\.\d+em\]|\[\d+(?:\.\d+)?px\])" + E, line):
                self.add("FAIL", "tracked-caps", path, src, m.start(), "Uppercase label with wide tracking", "Sentence case, normal tracking, a step smaller in the body face")
            elif re.search(B + r"uppercase" + E, line) and re.search(B + r"text-(?:xs|sm|\[(?:9|1[0-5])px\])" + E, line) and not re.search(r"logo|brand|wordmark", line):
                self.add("FAIL", "tracked-caps", path, src, m.start(), "Small uppercase label", "Sentence case in the body face, a step smaller")

        sides = r"(?:m|p|gap|space-[xy]|gap-[xy]|inset|top|right|bottom|left|[mp][trblxyse]|w|h|min-w|min-h|max-w|max-h|size|leading|rounded(?:-[a-z]{1,2})?)"
        for m in each(B + r"-?" + sides + r"-\[(\d+(?:\.\d+)?)px\]"):
            n = float(m.group(1))
            if n > 2 and n % 2 != 0:
                self.add("REFLEX", "off-grid", path, src, m.start(), f"Off-grid value {m.group(0)}", "A step on the 4px scale (2px only for nudges inside small controls)")
            elif n > 2 and n % 4 != 0:
                self.add("WARN", "half-step", path, src, m.start(), f"Half step {m.group(0)}", "Fine as a nudge inside a small control; otherwise a step on the 4px scale")

        for m in each(B + r"w-screen" + E):
            self.add("REFLEX", "viewport-width", path, src, m.start(), "w-screen (100vw) overflows when a scrollbar exists", "w-full, with overflow-x: clip on html and body")

        for m in each(B + r"backdrop-blur(?:-\w+)?" + E):
            line_end = src.find("\n", m.end())
            line = src[src.rfind("\n", 0, m.start()) + 1: line_end if line_end != -1 else len(src)]
            if re.search(r"bg-white/(?:5|10|15|20)\b|bg-black/(?:5|10|20)\b", line):
                self.add("WARN", "glass", path, src, m.start(), "Glass card (backdrop-blur on translucent white)", "Plain raised surface with a hairline, unless glass is the deliberate material")

        for m in each(B + r"(?:bg|text|border|ring|from|via|to|fill|stroke|shadow|outline|decoration)-(" + TW_CHROMATIC + r")-(\d{2,3})" + E):
            self.project["tw_families"].setdefault(m.group(1), (path, line_of(src, m.start())))

        for m in each(B + r"(?:focus-visible:)"):
            self.project["focus_visible"] = True
            break
        for m in each(B + r"outline-none" + E):
            self.project["outline_none"].append((path, line_of(src, m.start())))
        for m in each(B + r"(?:motion-reduce:|motion-safe:)"):
            self.project["reduced_motion"] = True
            break

    # ---- CSS ------------------------------------------------------------

    TOKEN_RULE = re.compile(r"(?:^|[};])\s*((?::root|html|@theme)(?:\s*,\s*(?::root|html|:host))*)\s*\{([^{}]*)\}")

    def collect_tokens(self, files):
        """Custom properties from :root, html and @theme rules (outside media queries), so var() can be resolved in any file."""
        for path in files:
            ext = os.path.splitext(path)[1].lower()
            if ext not in {".css", ".scss", ".html", ".htm", ".vue", ".svelte", ".astro"}:
                continue
            try:
                src = open(path, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            found = {}
            for _, css in self.css_blocks(src, ext):
                css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
                for m in self.TOKEN_RULE.finditer(css):
                    for d in re.finditer(r"(--[\w-]+)\s*:\s*([^;]+)", m.group(2)):
                        found[d.group(1)] = d.group(2).strip()
            if found:
                self.file_tokens[os.path.abspath(path)] = found

    def tokens_for(self, path):
        """The tokens a file sees: its own first, then its folder and the folders above it,
        then names every file in the run defines the same way. Never a name another site defines differently."""
        path = os.path.abspath(path)
        if path in self._token_cache:
            return self._token_cache[path]
        values = {}
        for toks in self.file_tokens.values():
            for k, v in toks.items():
                values.setdefault(k, set()).add(v)
        tokens = {k: next(iter(v)) for k, v in values.items() if len(v) == 1}
        here = os.path.dirname(path)
        chain = []
        while True:
            chain.append(here)
            parent = os.path.dirname(here)
            if parent == here:
                break
            here = parent
        for folder in reversed(chain):
            for f, toks in self.file_tokens.items():
                if os.path.dirname(f) == folder and f != path:
                    tokens.update(toks)
        tokens.update(self.file_tokens.get(path, {}))
        self._token_cache[path] = tokens
        return tokens

    def contrast(self, path, src, selector, body, at):
        """Floor 5 where it can be seen: a rule that sets both the text color and the background."""
        if re.search(r":disabled|\[disabled|aria-disabled|\.disabled|::?placeholder|::selection|dark", selector, re.I):
            return
        fg_decl = list(re.finditer(r"(?<![\w-])color\s*:\s*([^;]+)", body))
        bg_decl = list(re.finditer(r"(?<![\w-])background(?:-color)?\s*:\s*([^;]+)", body))
        if not fg_decl or not bg_decl:
            return
        tokens = self.tokens_for(path)
        fg = resolve_color(fg_decl[-1].group(1), tokens)
        bg_value = bg_decl[-1].group(1)
        if fg is None or re.search(r"url\(|gradient\(|image-set\(", bg_value):
            return
        bg = resolve_color(bg_value, tokens)
        if bg is None and bg_decl[-1].group(0).startswith("background:"):
            for part in split_outside_parens(bg_value):
                bg = resolve_color(part, tokens)
                if bg is not None:
                    break
        if bg is None:
            return
        size = None
        fs = list(re.finditer(r"(?<![\w-])font-size\s*:\s*([^;]+)", body)) or list(re.finditer(r"(?<![\w-])font\s*:\s*([^;]+)", body))
        if fs:
            n = re.search(r"([\d.]+)(px|rem)\b", fs[-1].group(1))
            if n:
                size = float(n.group(1)) * (16 if n.group(2) == "rem" else 1)
        fw = list(re.finditer(r"(?<![\w-])font-weight\s*:\s*([^;]+)", body))
        bold = bool(fw) and (fw[-1].group(1).strip() in ("bold", "bolder") or (fw[-1].group(1).strip().isdigit() and int(fw[-1].group(1).strip()) >= 700))
        need = 3.0 if size and (size >= 24 or (size >= 18.66 and bold)) else 4.5
        box = body
        base_cls = re.match(r"\s*\.([\w-]+)[.:\[]", selector.strip().split(",")[-1].strip() + " ")
        if base_cls and not re.search(r"(?<![\w-])width\s*:", body):
            # a modifier (.bubble.ok) takes its size from the base rule (.bubble)
            b = re.search(r"(?:^|[}\s,])\." + re.escape(base_cls.group(1)) + r"\s*\{([^{}]*)\}", src)
            box = b.group(1).lower() if b else body
        w = re.search(r"(?<![\w-])width\s*:\s*(\d+(?:\.\d+)?)px", box)
        h = re.search(r"(?<![\w-])height\s*:\s*(\d+(?:\.\d+)?)px", box)
        icon = bool(w and h and float(w.group(1)) <= 48 and abs(float(w.group(1)) - float(h.group(1))) <= 2)
        if icon:
            need = 3.0  # a small square box holds an icon or one glyph: the non-text threshold
        ratio = contrast_ratio(fg, bg)
        if ratio < need:
            hexes = ["#%02x%02x%02x" % c for c in (fg, bg)]
            what = "Icon or glyph contrast" if icon else "Text contrast"
            self.add("FAIL", "contrast", path, src, at, f"{what} {ratio:.2f}:1 ({hexes[0]} on {hexes[1]}), below {need:g}:1",
                     "Darken the text or lighten the background: 4.5:1, or 3:1 for text from 24px or 18.7px bold and for icons")

    def css_blocks(self, src, ext):
        if ext in {".css", ".scss"}:
            yield 0, src
        for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", src, flags=re.S | re.I):
            yield m.start(1), src[m.start(1):m.end(1)]
        # inline style attributes and style objects are short; read them as one block each
        for m in re.finditer(r"style\s*=\s*\"([^\"]*)\"", src):
            yield m.start(1), "x{" + m.group(1) + "}"

    def check_css(self, path, src, ext):
        for base, css in self.css_blocks(src, ext):
            dark = []
            for m in re.finditer(r"@media[^{]*prefers-color-scheme\s*:\s*dark[^{]*\{", css):
                depth, i = 1, m.end()
                while i < len(css) and depth:
                    depth += {"{": 1, "}": -1}.get(css[i], 0)
                    i += 1
                dark.append((m.start(), i))
            for rule in re.finditer(r"([^{}]*)\{([^{}]*)\}", css):
                selector, body = rule.group(1), rule.group(2)
                at = base + rule.start(2)
                lower = body.lower()
                if not any(a <= rule.start() < b for a, b in dark) and not re.search(r"@keyframes|^\s*(?:\d+%|from|to)\s*$", selector):
                    self.contrast(path, src, selector, lower, at)

                def decl(name):
                    return re.search(r"(?<![\w-])" + name + r"\s*:\s*([^;]+)", lower)

                if decl(r"(?:-webkit-)?background-clip") and "text" in decl(r"(?:-webkit-)?background-clip").group(1):
                    self.add("FAIL", "gradient-text", path, src, at, "Gradient text (background-clip: text)", "Solid primary text color")

                t = decl(r"transition(?:-property)?")
                if t and re.search(r"(?<![\w-])all(?![\w-])", t.group(1)):
                    self.add("FAIL", "transition-all", path, src, at, "transition: all", "Name the properties: color, background-color, border-color, opacity, transform")
                if t and re.search(r"(?<![\w-])(?:width|height|top|left|right|bottom|margin[\w-]*|padding[\w-]*)(?![\w-])", t.group(1)):
                    self.add("FAIL", "layout-animation", path, src, at, f"Transition on a layout property ({t.group(1).strip()[:40]})", "Animate transform and opacity only")

                wb = decl("word-break")
                if wb and "break-all" in wb.group(1) and BODY_TEXT_RE.search(selector) and \
                        not re.search(r"(?<![\w-])(?:code|pre|kbd|samp)(?![\w-])|hash|token|uuid|guid|sha|url|link|mono|id(?![\w])", selector, re.I):
                    self.add("REFLEX", "break-all", path, src, at, "word-break: break-all splits ordinary words mid-letter", "overflow-wrap: anywhere on the element that holds URLs, IDs or user content; body text wraps at word boundaries")
                if re.search(r"(?:maplibregl|mapboxgl)-ctrl-(?:attrib|logo)|leaflet-control-attribution|ol-attribution", selector) and \
                        re.search(r"(?<![\w-])(?:display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?![.\d]))", lower):
                    self.add("REFLEX", "map-attribution", path, src, at, "Map attribution hidden with CSS", "Keep the data and tile attribution visible; a compact (i) control that opens it is fine, a hidden one breaks the tile licence")

                tt = decl("text-transform")
                ls = decl("letter-spacing")
                if tt and "uppercase" in tt.group(1) and ls and not re.match(r"\s*(?:0|normal|-)", ls.group(1)):
                    spacing = ls.group(1).strip()
                    fs = decl("font-size")
                    display = fs and (re.search(r"clamp|display|hero|\b(?:[3-9]\d|\d{3})px|\b(?:[2-9](?:\.\d+)?)rem", fs.group(1)))
                    opaque_var = spacing.startswith("var(") and not re.search(r"wide|caps|label|eyebrow|kicker|overline", spacing)
                    if not display and not opaque_var:
                        self.add("FAIL", "tracked-caps", path, src, at, f"Uppercase with letter-spacing {spacing}", "Sentence case, normal tracking")

                fv = decl(r"font-variant(?:-caps)?")
                if fv and "small-caps" in fv.group(1):
                    self.add("FAIL", "tracked-caps", path, src, at, "Small caps label", "Sentence case in the body face")

                token_block = ext in {".css", ".scss"} and re.search(r"(?:^|/)(?:tokens|theme|variables)\.s?css$", path) or \
                    all(re.fullmatch(r"\s*(?::root|html|\.dark|\.light|@theme(?:\s+\w+)*|@font-face|(?::root|html)?\[data-[\w-]+(?:=[^\]]*)?\](?:\s*:root)?)\s*", part) for part in selector.split(",") if part.strip())
                if not token_block and not self.literal_exempt:
                    for d in re.finditer(r"(?<![\w-])(color|background(?:-color)?|border(?:-[a-z]+)?(?:-color)?|outline(?:-color)?|fill|stroke|caret-color|accent-color|text-decoration-color)\s*:\s*([^;]+)", lower):
                        val = re.sub(r"var\([^()]*(?:\([^()]*\))?[^()]*\)", "", d.group(2))
                        if COLOR_RE.search(val):
                            self.add("FAIL", "literal-color", path, src, base + rule.start(2) + d.start(), f"Literal color in {d.group(1)}: {d.group(2).strip()[:40]}", "Declare it as a token at :root and use var()")
                    for d in re.finditer(r"(?<![\w-])font-family\s*:\s*([^;]+)", lower):
                        val = d.group(1).strip()
                        fams = [f.strip().strip("\"'") for f in val.split(",")]
                        generic = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace", "ui-rounded", "emoji", "math", "inherit", "initial", "unset", "revert"}
                        if not val.startswith("var(") and any(f and f not in generic for f in fams):
                            self.add("FAIL", "literal-font", path, src, base + rule.start(2) + d.start(), f"Literal font-family: {val[:40]}", "A font token at :root, used with var()")

                if re.search(r"(?:^|[\s,>])(?:h1|h2|\.?(?:title|hero|display|headline)[\w-]*)\s*$", selector.strip()):
                    hf = decl("font-family")
                    if hf:
                        fam = hf.group(1).split(",")[0].strip().strip("\"'").lower().replace("-", " ")
                        if fam in {"inter", "roboto", "open sans", "poppins", "lato", "system ui", "arial", "helvetica", "montserrat", "dm sans"}:
                            self.add("WARN", "generic-display-font", path, src, at, f"Display face nobody chose ({fam})", "Pick a display face for the character in the direction, or state why this one")

                fw = decl("font-weight")
                if fw and re.match(r"\s*(?:800|900|black|extra-?bold)", fw.group(1)):
                    self.add("REFLEX", "heavy-weight", path, src, at, f"font-weight {fw.group(1).strip()}", "400 to 500, 600 at most")

                for prop in ("background", "background-image"):
                    d = decl(prop)
                    if d and "gradient(" in d.group(1):
                        cols = [parse_color(c) for c in COLOR_RE.findall(d.group(1))]
                        chrom = [c for c in cols if c and chromatic(c)]
                        if len(chrom) >= 2:
                            hues = [c[0] for c in chrom]
                            spread = max(hue_gap(a, b) for a in hues for b in hues)
                            if spread > 25 and any(is_ai_hue(h) for h in hues):
                                self.add("FAIL", "ai-gradient", path, src, at, "Purple/violet hue-to-hue gradient", "One neutral surface; the accent only where it means something")
                            elif spread > 25:
                                self.add("FAIL", "hue-gradient", path, src, at, "Hue-to-hue gradient", "Solid surface, or a small tone shift inside one neutral")
                        if "radial-gradient(" in d.group(1) and chrom and "mask" not in prop:
                            self.add("FAIL", "color-wash", path, src, at, "Radial color wash", "Remove; plain background or one real visual")

                for prop in ("box-shadow", "text-shadow", "filter"):
                    d = decl(prop)
                    if not d:
                        continue
                    val = d.group(1)
                    if prop == "filter":
                        b = re.search(r"blur\(\s*(\d+)px", val)
                        if b and int(b.group(1)) >= 24:
                            self.add("FAIL", "blur-blob", path, src, at, f"filter: blur({b.group(1)}px), usually a decorative blob", "Remove the blob")
                        ds = re.search(r"drop-shadow\(([^()]*(?:\([^()]*\))?[^()]*)\)", val)
                        if ds and any(c and chromatic(c) for c in (parse_color(x) for x in COLOR_RE.findall(ds.group(1)))):
                            self.add("FAIL", "glow", path, src, at, "Colored drop-shadow glow", "Remove; depth from surface steps and hairlines")
                        continue
                    cols = [parse_color(c) for c in COLOR_RE.findall(val)]
                    if any(c and chromatic(c) for c in cols) and re.search(r"(?:^|,)\s*0(?:px)?\s+0(?:px)?\s+\d", val):
                        self.add("FAIL", "glow", path, src, at, f"Colored glow ({prop})", "Remove; depth from surface steps and hairlines")

                an = decl("animation")
                if an and "infinite" in an.group(1):
                    self.add("WARN", "looping-motion", path, src, at, "Infinite animation", "Static unless it shows something live or loading")

                for d in re.finditer(r"(?<![\w-])(?:width|min-width|max-width)\s*:\s*100vw", lower):
                    self.add("REFLEX", "viewport-width", path, src, base + rule.start(2) + d.start(), "100vw width overflows when a scrollbar exists", "width: 100%, overflow-x: clip on html and body")

                if any(part.strip() in ("html", "body", ":root") for part in selector.split(",")):
                    ox = decl(r"overflow(?:-x)?")
                    if ox and "hidden" in ox.group(1):
                        self.add("REFLEX", "overflow-hidden", path, src, at, "overflow hidden on html/body breaks position: sticky", "overflow-x: clip")

                o = decl("outline")
                if o and re.match(r"\s*(?:none|0)\b", o.group(1)) and ":focus-visible" not in selector:
                    self.project["outline_none"].append((path, line_of(src, at)))

                gd = re.search(r"--font-(?:display|heading|title|hero)[\w-]*\s*:\s*([^;]+)", body)
                if gd:
                    fam = gd.group(1).split(",")[0].strip().strip("\"'").lower().replace("-", " ")
                    if fam in {"inter", "roboto", "open sans", "poppins", "lato", "system ui", "arial", "helvetica", "montserrat", "dm sans"}:
                        self.add("WARN", "generic-display-font", path, src, at, f"Display face nobody chose ({fam})", "Pick a display face for the character in the direction, or state why this one")
                for d in re.finditer(r"(?<![\w-])font-family\s*:\s*([^;]+)", body):
                    first = d.group(1).split(",")[0].strip().strip("\"'").lower()
                    if first and not first.startswith("var(") and first not in {"inherit", "initial", "unset"}:
                        self.project["font_families"].add(first)

                for d in re.finditer(r"(?<![\w-])(?:margin|padding|gap|row-gap|column-gap)(?:-[a-z]+)?\s*:\s*([^;]+)", lower):
                    for n in re.findall(r"(?<![\d.])(\d+)px", d.group(1)):
                        if int(n) > 2 and int(n) % 2 != 0:
                            self.add("REFLEX", "off-grid", path, src, base + rule.start(2) + d.start(), f"Off-grid spacing {n}px", "A step on the 4px scale")
                            break

            for m in re.finditer(r"@keyframes\s+[\w-]+\s*\{((?:[^{}]*\{[^{}]*\})*)[^{}]*\}", css):
                self.project["keyframes"].append((path, line_of(src, base + m.start())))
                if re.search(r"(?<![\w-])(?:width|height|top|left|right|bottom)\s*:", m.group(1)):
                    self.add("FAIL", "layout-animation", path, src, base + m.start(), "Keyframes animate a layout property", "Animate transform and opacity only")

            if "prefers-reduced-motion" in css:
                self.project["reduced_motion"] = True
                self.reduced_motion_gaps(path, src, css, base)
            if ":focus-visible" in css:
                self.project["focus_visible"] = True
            # literal colors outside token declarations
            for line in css.splitlines():
                if re.match(r"\s*--[\w-]+\s*:", line):
                    continue
                for c in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", line):
                    self.project["hex_literals"].add(c.lower())

    # ---- markup structure ----------------------------------------------

    def check_access(self, path, src, ext):
        """Zoom turned off, and a web map's attribution turned off without a replacement."""
        for m in re.finditer(r"<meta\b[^>]*\bname\s*=\s*[\"']viewport[\"'][^>]*>", src, re.I):
            if re.search(r"user-scalable\s*=\s*(?:no|0)(?![\w.])|maximum-scale\s*=\s*1(?:\.0+)?(?![\d.])", m.group(0), re.I):
                self.add("REFLEX", "zoom-disabled", path, src, m.start(), "Zoom turned off in the viewport meta", "width=device-width, initial-scale=1 and nothing more: people with low vision zoom in")
        for m in re.finditer(r"(?<![\w-])(?:userScalable\s*:\s*false|maximumScale\s*:\s*1(?:\.0+)?(?![\d.]))", src):
            self.add("REFLEX", "zoom-disabled", path, src, m.start(), f"Zoom turned off in the viewport ({m.group(0)})", "Leave maximumScale and userScalable out: people with low vision zoom in")
        if re.search(r"maplibre|mapbox|leaflet|(?<![\w-])ol/|openlayers", src, re.I):
            readded = re.search(r"AttributionControl|control\.attribution|new\s+Attribution\b|attributionControl\s*:\s*\{|customAttribution", src)
            if not readded:
                for m in re.finditer(r"(?<![\w-])(?:attributionControl|attribution)\s*:\s*false(?![\w-])", src):
                    self.add("REFLEX", "map-attribution", path, src, m.start(), f"Map attribution turned off ({m.group(0)})", "Keep the data and tile attribution visible, or add a compact attribution control back")

    def check_markup(self, path, src, ext):
        if ext not in MARKUP:
            return
        for m in re.finditer(r"<(button|a|input|select|textarea|summary)\b|onClick=", src):
            self.project["interactive"].append((path, line_of(src, m.start())))
            break

        # italic word inside a roman heading
        for m in re.finditer(r"<h[1-3]\b[^>]*>(?:(?!</h[1-3]>).)*?<(em|i)\b", src, flags=re.S):
            self.add("REFLEX", "italic-word", path, src, m.start(), "One italic word inside a roman heading", "One style per heading; emphasis from size, color or order")

        # eyebrow: a short label element directly before the main heading
        for m in re.finditer(r"<h[12]\b", src):
            before = src[max(0, m.start() - 600):m.start()]
            prev = re.search(r"<(p|span|div|small|strong|Badge|Pill|Chip|Tag|Eyebrow|Kicker)\b([^>]*)>\s*([^<]{1,60}?)\s*</\1>\s*(?:<(?:div|header|hgroup)\b[^>]*>\s*)*$", before)
            if not prev:
                continue
            tag, attrs, text = prev.groups()
            if len(text.split()) > 7 or re.search(r"\d{2,}", text):
                continue
            component = tag[0].isupper()
            styled = re.search(r"(?<![\w-])(?:uppercase|tracking-(?:wide|wider|widest)|eyebrow|kicker|overline|badge|pill|chip)(?![\w-])|rounded-full", attrs)
            announce = re.match(r"(?:introducing|new\b|nyhet|ny\b|now available|features|pricing|faq|how it works|why\b|about\b|our\b)", text.strip(), re.I)
            if component or styled or announce:
                self.add("FAIL", "eyebrow", path, src, prev.start() + max(0, m.start() - 600), f"Eyebrow or badge above the heading: \"{text.strip()}\"", "Remove it; the heading carries itself. Real news becomes a quiet text link")

        for m in re.finditer(r"pravatar\.cc|api\.dicebear\.com|randomuser\.me|thispersondoesnotexist\.com|ui-avatars\.com|placehold\.co|via\.placeholder\.com|dummyimage\.com|placekitten|source\.unsplash\.com", src):
            self.add("REFLEX", "placeholder-media", path, src, m.start(), f"Placeholder image service ({m.group(0)})", "The client's real images, a real product screenshot, or an empty slot of the right size")
        for m in re.finditer(r"images\.unsplash\.com|picsum\.photos|images\.pexels\.com", src):
            self.add("WARN", "stock-photo", path, src, m.start(), f"Stock photo hotlink ({m.group(0)})", "Does the picture pass the deletion test? Prefer the client's own images; host what you keep")
        for m in re.finditer(r"<video\b[^>]*>", src, flags=re.I):
            tag = m.group(0)
            if re.search(r"autoplay", tag, re.I) and not re.search(r"\bmuted\b", tag, re.I):
                self.add("FAIL", "autoplay-sound", path, src, m.start(), "Autoplaying video without muted", "Add muted and playsinline, and a pause control past 5 seconds")
        first = re.search(r"<(section|header)\b[^>]*>", src)
        if first and re.search(r"(?<![\w-])(?:min-)?h-screen(?![\w-])|h-\[\d+vh\]", first.group(0)):
            self.add("WARN", "vh-hero", path, src, first.start(), "Hero sized to 100vh", "Size the hero to its content and the fold; use svh or dvh if it must track the viewport")
        for lib, pat in (("lucide", r"lucide"), ("heroicons", r"@heroicons|heroicon"), ("react-icons", r"react-icons"), ("phosphor", r"phosphor"), ("tabler", r"@tabler/icons"), ("fontawesome", r"fontawesome|fa-solid|fa-regular"), ("material", r"material-icons|material-symbols|@mui/icons")):
            if re.search(pat, src):
                self.project["icon_sets"].add(lib)

        # emoji anywhere in markup or string literals
        for m in EMOJI_RE.finditer(src):
            ch = m.group(0)
            self.add("FAIL", "emoji", path, src, m.start(), f"Emoji in the interface (U+{ord(ch):04X})", "A line icon from one set, or nothing")

    # ---- copy -----------------------------------------------------------

    def check_copy(self, path, src, ext):
        for off, text in text_nodes(src, ext):
            for tier, check, message, fix in text_findings(text):
                if check != "emoji":
                    self.add(tier, check, path, src, off, message, fix)


    # ---- OOXML helpers ----------------------------------------------------

    @staticmethod
    def _theme_colors(z, theme_path):
        colors = {}
        try:
            xml = z.read(theme_path).decode("utf-8", "replace")
        except KeyError:
            return colors
        for name in ("dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"):
            m = re.search(r"<a:" + name + r">.*?(?:srgbClr val|sysClr[^>]*lastClr)=\"([0-9A-Fa-f]{6})\"", xml, re.S)
            if m:
                colors[name] = "#" + m.group(1)
        for alias, real in {"tx1": "dk1", "bg1": "lt1", "tx2": "dk2", "bg2": "lt2"}.items():
            if real in colors:
                colors[alias] = colors[real]
        return colors

    @staticmethod
    def _theme_font_map(z, theme_path):
        fonts = {}
        try:
            xml = z.read(theme_path).decode("utf-8", "replace")
        except KeyError:
            return fonts
        for tag, key in (("majorFont", "major"), ("minorFont", "minor")):
            m = re.search(r"<a:" + tag + r">\s*<a:latin typeface=\"([^\"]+)\"", xml)
            if m and m.group(1):
                fonts[key] = m.group(1)
        return fonts

    def _drawing_effects(self, path, xml, line, where, theme):
        """Gradients, glows and colored shadows in DrawingML (slides, document drawings, charts)."""
        for g in re.finditer(r"<a:gradFill\b.*?</a:gradFill>", xml, re.S):
            cols = ["#" + c for c in re.findall(r"<a:srgbClr val=\"([0-9A-Fa-f]{6})\"", g.group(0))]
            cols += [theme[c] for c in re.findall(r"<a:schemeClr val=\"(\w+)\"", g.group(0)) if c in theme]
            chrom = [c for c in (parse_color(x) for x in cols) if c and chromatic(c)]
            if len(chrom) >= 2:
                hues = [c[0] for c in chrom]
                spread = max(hue_gap(a, b) for a in hues for b in hues)
                if spread > 25 and any(is_ai_hue(h) for h in hues):
                    self.add_at("FAIL", "ai-gradient", path, line, f"{where}: purple/violet hue-to-hue gradient fill", "A solid fill from the theme")
                elif spread > 25:
                    self.add_at("FAIL", "hue-gradient", path, line, f"{where}: hue-to-hue gradient fill", "A solid fill from the theme")
        if re.search(r"<a:glow\b|<w14:glow\b", xml):
            self.add_at("FAIL", "glow", path, line, f"{where}: glow effect", "Remove it")
        for sh in re.finditer(r"<a:outerShdw\b.*?</a:outerShdw>", xml, re.S):
            cols = ["#" + c for c in re.findall(r"<a:srgbClr val=\"([0-9A-Fa-f]{6})\"", sh.group(0))]
            if any(c and chromatic(c) for c in (parse_color(x) for x in cols)):
                self.add_at("FAIL", "colored-shadow", path, line, f"{where}: colored shadow", "No shadow, or a soft neutral one where something floats")

    def _charts(self, path, z, prefix, chart_to_unit, unit_name):
        for name in sorted(n for n in z.namelist() if re.match(prefix + r"charts/chart\d+\.xml$", n)):
            xml = z.read(name).decode("utf-8", "replace")
            unit = chart_to_unit.get(os.path.basename(name), 0)
            where = f"{unit_name} {unit}" if unit else os.path.basename(name)
            if re.search(r"<c:(?:bar3DChart|pie3DChart|line3DChart|area3DChart|surface3DChart)\b", xml):
                self.add_at("REFLEX", "3d-chart", path, unit, f"{where}: 3D chart", "A flat chart; see data-viz.md")
            if re.search(r"<c:(?:pieChart|doughnutChart|ofPieChart|pie3DChart)\b", xml):
                self.add_at("REFLEX", "pie-chart", path, unit, f"{where}: pie or donut chart", "A stacked bar, a ranked list with bars, or the number itself")
            series = len(re.findall(r"<c:ser>", xml))
            if re.search(r"<c:barChart\b", xml) and re.search(r"<c:varyColors val=\"1\"", xml) and series == 1:
                self.add_at("REFLEX", "rainbow-series", path, unit, f"{where}: one series in many colors", "One color, the accent only on the bar that matters")
            if series == 1 and re.search(r"<c:legend>", xml) and not re.search(r"<c:pieChart|<c:doughnutChart", xml):
                self.add_at("WARN", "single-series-legend", path, unit, f"{where}: a legend on a single series", "Drop the legend; the title or a direct label names the series")
            for t in re.findall(r"<a:t>(.*?)</a:t>", xml, re.S):
                for tier, check, message, fix in text_findings(unescape(t), "chart text"):
                    self.add_at(tier, check, path, unit, f"{where}: {message}", fix)

    def _font_and_palette(self, path, fonts, colors, where_label):
        fams = set()
        for f in fonts:
            if not f or f.startswith("+"):
                continue
            fam = re.sub(r"(?:\s+(?:display|text|bold|italic|light|medium|semibold|semilight|black|regular|condensed|narrow|heavy|thin))+$", "", f.strip(), flags=re.I)
            if fam.lower() not in SYMBOL_FONTS:
                fams.add(fam)
        if len(fams) > 3:
            self.add_at("FAIL", "font-sprawl", path, 0, f"{len(fams)} font families in use in the {where_label}: {', '.join(sorted(fams))}", "Two families at most plus one for code or figures, set in the theme or styles")
        chrom = [c for c in (parse_color(x) for x in colors) if c and chromatic(c)]
        if len({hue_family(c) for c in chrom}) > 3:
            self.add_at("REFLEX", "palette-sprawl", path, 0, f"{len({hue_family(c) for c in chrom})} hue families in the {where_label}", "Neutrals, one accent, status colors only for meaning")
        if chrom:
            counts = {}
            for c in chrom:
                counts[hue_family(c)] = counts.get(hue_family(c), 0) + 1
            top = max(counts, key=counts.get)
            if any(is_ai_hue(c[0]) and hue_family(c) == top for c in chrom):
                self.add_at("WARN", "ai-accent", path, 0, f"The main accent in the {where_label} is in the purple-violet family", "Keep only if it is the client's real brand color")

    def reduced_motion_gaps(self, path, src, css, base):
        """A reduced-motion rule that leaves classes out (*:not(.hint)) while those classes still animate."""
        for m in re.finditer(r"@media[^{]*prefers-reduced-motion\s*:\s*reduce[^{]*\{", css):
            depth, i = 1, m.end()
            while i < len(css) and depth:
                depth += {"{": 1, "}": -1}.get(css[i], 0)
                i += 1
            block = css[m.end():i]
            left_out = {c for sel in re.findall(r"([^{}]+)\{", block) for inner in re.findall(r":not\(([^)]*)\)", sel) for c in re.findall(r"\.([\w-]+)", inner)}
            for cls in sorted(left_out):
                moving = re.search(r"\." + re.escape(cls) + r"(?![\w-])[^{}]*\{[^{}]*(?:animation(?:-name)?|transition)\s*:\s*(?!none\b)[\w.-]", src)
                if moving:
                    self.add("REFLEX", "reduced-motion-gap", path, src, base + m.start(), f"The reduced-motion rule leaves out .{cls}, which still moves",
                             "One rule that stops all motion; give the cue a static form. Waive only for motion that is essential, such as a loading indicator")

    def _unsourced(self, path, line, where, text, has_chart=False):
        if PRICING_RE.search(text):
            text = CURRENCY_RE.sub(" ", text)  # a price page: the sender's own prices need no source, other figures still do
        if (NUMBER_RE.search(text) or has_chart) and not SOURCE_RE.search(text):
            self.add_at("WARN", "unsourced-numbers", path, line, f"{where}: numbers without a source line", "Add the source and period on the same slide or page, or confirm the figures are your own (prices, plans) or the client's")

    # ---- PPTX -------------------------------------------------------------

    def lint_pptx(self, path):
        z = zipfile.ZipFile(path)
        names = set(z.namelist())
        theme_path = next((n for n in sorted(names) if re.match(r"ppt/theme/theme\d+\.xml$", n)), "")
        theme = self._theme_colors(z, theme_path) if theme_path else {}
        theme_fonts = self._theme_font_map(z, theme_path) if theme_path else {}
        slide_h = 6858000
        if "ppt/presentation.xml" in names:
            m = re.search(r"<p:sldSz[^>]*cy=\"(\d+)\"", z.read("ppt/presentation.xml").decode("utf-8", "replace"))
            if m:
                slide_h = int(m.group(1))
        for master in sorted(n for n in names if re.match(r"ppt/slideMasters/slideMaster\d+\.xml$", n)):
            mx = z.read(master).decode("utf-8", "replace")
            ts = re.search(r"<p:titleStyle>.*?</p:titleStyle>", mx, re.S)
            if ts and re.search(r"cap=\"all\"", ts.group(0)):
                self.add_at("WARN", "template-caps", path, 0, "The slide master sets titles in capitals", "Sentence case, unless the client's template requires it; say so in the handoff")
        fonts, colors, uses_theme_font, en_swedish = set(), [], False, 0
        slides = sorted((int(m.group(1)), n) for n in names for m in [re.match(r"ppt/slides/slide(\d+)\.xml$", n)] if m)
        chart_to_slide, diagram_to_slide = {}, {}
        animated = []
        for num, name in slides:
            raw = z.read(name).decode("utf-8", "replace")
            root = _parse_xml(raw)
            where = f"Slide {num}"
            try:
                rels = z.read(f"ppt/slides/_rels/slide{num}.xml.rels").decode("utf-8", "replace")
            except KeyError:
                rels = ""
            slide_charts = re.findall(r"charts/(chart\d+\.xml)", rels)
            for c in slide_charts:
                chart_to_slide[c] = num
            for d in re.findall(r"diagrams/(data\d+\.xml)", rels):
                diagram_to_slide[d] = num

            shapes = []
            for el in root.iter():
                kind = _local(el.tag)
                if kind not in ("sp", "graphicFrame"):
                    continue
                ph = _first(el, "ph")
                phtype = None if ph is None else _attr(ph, "type", "body")
                off = _first(el, "off")
                y = int(_attr(off, "y", "0")) if off is not None else None
                paras = []
                containers = [_first(el, "txBody")] if kind == "sp" else _all(el, "tc")
                for cont in containers:
                    if cont is None:
                        continue
                    for p in _all(cont, "p"):
                        runs = [r for r in p if _local(r.tag) == "r"]
                        text = "".join((t.text or "") for r in runs for t in r if _local(t.tag) == "t")
                        ppr = _first(p, "pPr")
                        bulleted = ppr is not None and any(_local(c.tag) in ("buChar", "buAutoNum") for c in ppr)
                        paras.append((text, bulleted, kind == "graphicFrame", runs))
                if not any(t.strip() for t, _, _, _ in paras):
                    continue
                sizes = [int(_attr(_first(r, "rPr"), "sz", "0") or 0) for _, _, _, runs in paras for r in runs if _first(r, "rPr") is not None]
                body = phtype in ("body", "obj") or (ph is not None and phtype not in ("title", "ctrTitle", "subTitle", "sldNum", "dt", "ftr"))
                shapes.append({"kind": kind, "phtype": phtype, "y": y, "max_sz": max(sizes) if sizes else 0, "paras": paras, "body": body, "el": el})

            titles = [s for s in shapes if s["phtype"] in ("title", "ctrTitle")]
            if not titles:
                top = [s for s in shapes if s["kind"] == "sp" and s["y"] is not None and s["y"] < slide_h * 0.25
                       and sum(len(t.split()) for t, _, _, _ in s["paras"]) <= 25 and s["max_sz"] >= 2000]
                if top:
                    titles = [max(top, key=lambda s: s["max_sz"])]
            title = " ".join(t.strip() for s in titles for t, _, _, _ in s["paras"] if t.strip())
            words, bullets, all_text = 0, 0, []
            for s in shapes:
                is_title = s in titles
                for text, bulleted, in_table, runs in s["paras"]:
                    if not text.strip():
                        continue
                    words += len(text.split())
                    all_text.append(text)
                    if not is_title and not in_table and (bulleted or s["body"]):
                        bullets += 1
                    for tier, check, message, fix in text_findings(text, "slide text"):
                        self.add_at(tier, check, path, num, f"{where}: {message}", fix)
                    for r in runs:
                        rpr = _first(r, "rPr")
                        rtext = "".join((t.text or "") for t in r if _local(t.tag) == "t")
                        latin = _first(rpr, "latin") if rpr is not None else None
                        face = _attr(latin, "typeface") if latin is not None else None
                        if face and not face.startswith("+"):
                            fonts.add(face)
                        elif rtext.strip():
                            uses_theme_font = True
                        if rpr is None:
                            continue
                        sz, spc, cap, lang = _attr(rpr, "sz"), _attr(rpr, "spc"), _attr(rpr, "cap"), _attr(rpr, "lang", "")
                        letters = len(re.findall(r"[A-Za-zÅÄÖåäö]", rtext))
                        acronym = len(rtext.split()) == 1 and len(rtext.strip()) <= 5
                        if letters >= 3 and not acronym and (cap in ("all", "small") or (rtext.isupper() and spc and int(spc) > 0)):
                            self.add_at("FAIL", "tracked-caps", path, num, f"{where}: capitals or small caps on \"{rtext.strip()[:40]}\"", "Sentence case, normal tracking")
                        if sz and int(sz) < 800 and len(rtext.strip()) >= 20:
                            self.add_at("REFLEX", "small-text", path, num, f"{where}: text at {int(sz) / 100:g} pt", "At least 8 pt for sources, more for body; see decks.md")
                        if lang.lower().startswith("en") and re.search(r"[åäöÅÄÖ]", rtext):
                            en_swedish += 1
                        fill = _first(rpr, "srgbClr")
                        if fill is not None:
                            colors.append("#" + _attr(fill, "val", "000000"))
                if s["kind"] == "sp":
                    autofit = _first(s["el"], "normAutofit")
                    if autofit is not None and _attr(autofit, "fontScale"):
                        self.add_at("FAIL", "text-shrunk", path, num, f"{where}: text shrunk to fit its box", "Cut the text until it fits at its real size")
                    elif autofit is not None:
                        self.add_at("REFLEX", "auto-shrink", path, num, f"{where}: shrink-to-fit is on", "Turn it off and make the text fit at its real size")
                    sppr = _first(s["el"], "spPr")
                    if sppr is not None:
                        solid = _first(sppr, "solidFill")
                        clr = _first(solid, "srgbClr") if solid is not None else None
                        if clr is not None:
                            colors.append("#" + _attr(clr, "val", "000000"))
            self._drawing_effects(path, raw, num, where, theme)

            plain = re.sub(r"[\d\s]+", " ", " ".join(all_text)).strip()
            if STOCK_SLIDE_RE.match(title.strip()) or (words <= 6 and STOCK_SLIDE_RE.match(plain)):
                self.add_at("REFLEX", "stock-slide", path, num, f"{where}: filler slide \"{(title or plain).strip()}\"", "End on the recommendation or next steps with owners and dates")
            elif re.match(r"^agenda$", title.strip(), re.I):
                self.add_at("WARN", "stock-slide", path, num, f"{where}: agenda slide", "Only in a long deck, as a tracker that recurs between sections")
            elif num > 1 and words > 0 and not title:
                self.add_at("WARN", "untitled-slide", path, num, f"{where}: no title found", "An action title that states the slide's conclusion, ideally in the title placeholder")
            elif num > 1 and title and len(title.split()) <= 3:
                self.add_at("WARN", "topic-title", path, num, f"{where}: topic title \"{title}\"", "An action title: a sentence that states the conclusion")
            if title and title_case(title):
                self.add_at("WARN", "title-case", path, num, f"{where}: Title Case \"{title[:50]}\"", "Sentence case")
            if words > 120:
                self.add_at("REFLEX", "wall-of-text", path, num, f"{where}: {words} words", "One point per slide; move detail to notes or an appendix")
            if bullets > 7:
                self.add_at("REFLEX", "bullet-wall", path, num, f"{where}: {bullets} bullets", "At most five bullets, or split the slide")
            if num > 1:
                self._unsourced(path, num, where, " ".join(all_text), has_chart=bool(slide_charts))
            if re.search(r"<p:timing>.*?<p:anim", raw, re.S):
                animated.append(num)
            tr = re.search(r"<p:transition[^>]*>(.*?)</p:transition>", raw, re.S)
            if tr and re.search(r"<p:(?!fade\b)\w+", tr.group(1)):
                self.add_at("WARN", "transition", path, num, f"{where}: slide transition", "None, or one quiet fade used throughout")
        if animated:
            self.add_at("WARN", "animation", path, animated[0], f"Animations on {len(animated)} slide(s): {', '.join(map(str, animated[:8]))}", "None, or one quiet build where it explains something")
        if en_swedish >= 3:
            self.add_at("WARN", "wrong-language", path, 0, f"{en_swedish} runs of Swedish text are marked as English", "Set the text language to sv-SE (pptxgenjs: lang: 'sv-SE') so spellcheck works")
        for name in sorted(n for n in names if re.match(r"ppt/diagrams/data\d+\.xml$", n)):
            unit = diagram_to_slide.get(os.path.basename(name), 0)
            for t in re.findall(r"<a:t>(.*?)</a:t>", z.read(name).decode("utf-8", "replace"), re.S):
                for tier, check, message, fix in text_findings(unescape(t), "SmartArt text"):
                    self.add_at(tier, check, path, unit, f"Slide {unit}: {message}" if unit else message, fix)
        self._charts(path, z, "ppt/", chart_to_slide, "Slide")
        if uses_theme_font:
            fonts |= set(theme_fonts.values())
        self._font_and_palette(path, fonts, colors, "deck")

    # ---- DOCX -------------------------------------------------------------

    def lint_docx(self, path):
        z = zipfile.ZipFile(path)
        names = set(z.namelist())
        raw = z.read("word/document.xml").decode("utf-8", "replace")
        root = _parse_xml(raw)
        parent = {c: p for p in root.iter() for c in p}

        def up(el, name):
            el = parent.get(el)
            while el is not None:
                if _local(el.tag) == name:
                    return el
                el = parent.get(el)
            return None

        theme = self._theme_colors(z, "word/theme/theme1.xml")
        tfonts = self._theme_font_map(z, "word/theme/theme1.xml")

        def theme_font(rfonts):
            if rfonts is None:
                return None
            face = _attr(rfonts, "ascii") or _attr(rfonts, "hAnsi")
            if face:
                return face
            th = _attr(rfonts, "asciiTheme") or _attr(rfonts, "hAnsiTheme") or ""
            return tfonts.get("major" if th.startswith("major") else "minor") if th else None

        styles, default_font = {}, tfonts.get("minor")
        if "word/styles.xml" in names:
            sroot = _parse_xml(z.read("word/styles.xml").decode("utf-8", "replace"))
            dd = _first(sroot, "rPrDefault")
            if dd is not None:
                default_font = theme_font(_first(dd, "rFonts")) or default_font
            for st in _all(sroot, "style"):
                sid = _attr(st, "styleId", "")
                name_el, based, lvl = _first(st, "name"), _first(st, "basedOn"), _first(st, "outlineLvl")
                styles[sid] = {
                    "name": _attr(name_el, "val", "") if name_el is not None else "",
                    "based": _attr(based, "val") if based is not None else None,
                    "lvl": int(_attr(lvl, "val", "9")) if lvl is not None else 9,
                    "font": theme_font(_first(st, "rFonts")),
                }

        def style_chain(sid):
            seen = []
            while sid and sid in styles and sid not in seen:
                seen.append(sid)
                sid = styles[sid]["based"]
            return [styles[s] for s in seen]

        def is_heading_style(sid):
            if sid and re.match(r"(?:heading|rubrik|title|titel|\u00fcberschrift)", sid, re.I):
                return True
            return any(re.match(r"(?:heading|rubrik|title|titel|überschrift)", s["name"], re.I) or s["lvl"] < 9 for s in style_chain(sid))

        fonts = {default_font} if default_font else set()
        colors, used_styles = [], set()
        runs_by_p, texts_by_p = {}, {}
        for t in root.iter():
            if _local(t.tag) == "t":
                p = up(t, "p")
                if p is not None:
                    texts_by_p.setdefault(p, []).append(t.text or "")
            elif _local(t.tag) == "r":
                p = up(t, "p")
                if p is not None:
                    runs_by_p.setdefault(p, []).append(t)
        paras = [el for el in root.iter() if _local(el.tag) == "p"]
        empty_run, has_heading, total_words = 0, False, 0
        for i, p in enumerate(paras, 1):
            where = f"Paragraph {i}"
            ppr = _first(p, "pPr")
            pstyle = _first(ppr, "pStyle") if ppr is not None else None
            sid = _attr(pstyle, "val", "") if pstyle is not None else ""
            if sid:
                used_styles.add(sid)
            plvl = _first(ppr, "outlineLvl") if ppr is not None else None
            heading = is_heading_style(sid) or (plvl is not None and int(_attr(plvl, "val", "9")) < 9)
            has_heading = has_heading or heading
            in_table = up(p, "tc") is not None
            text = "".join(texts_by_p.get(p, []))
            if not text.strip():
                own = [d for d in p.iter() if _local(d.tag) in ("drawing", "pict", "sectPr", "object") or (_local(d.tag) == "br" and _attr(d, "type") == "page")]
                if not own and not in_table:
                    empty_run += 1
                    if empty_run == 2:
                        self.add_at("REFLEX", "spacer-paragraphs", path, i, f"{where}: empty paragraphs used for spacing", "Space before and after in the paragraph style")
                continue
            empty_run = 0
            total_words += len(text.split())
            for tier, check, message, fix in text_findings(text, "document text"):
                self.add_at(tier, check, path, i, f"{where}: {message}", fix)
            runs = [r for r in runs_by_p.get(p, []) if any(_local(c.tag) == "t" for c in r)]

            def has_prop(r, prop):
                rpr = _first(r, "rPr")
                el = _first(rpr, prop) if rpr is not None else None
                return el is not None and _attr(el, "val", "true") not in ("0", "false", "none")

            if not heading and not in_table and runs and all(has_prop(r, "b") for r in runs) and len(text.split()) <= 12 and not text.strip().endswith((".", ":", "?", "!")):
                self.add_at("REFLEX", "fake-heading", path, i, f"{where}: bold paragraph used as a heading \"{text.strip()[:40]}\"", "Use a heading style")
            if heading:
                if title_case(text):
                    self.add_at("WARN", "title-case", path, i, f"{where}: Title Case heading \"{text.strip()[:50]}\"", "Sentence case")
                if len(re.findall(r"[A-ZÅÄÖ]", text)) >= 6 and text.isupper():
                    self.add_at("REFLEX", "caps-heading", path, i, f"{where}: all-caps heading", "Sentence case; hierarchy from size and weight")
                if text.strip().endswith(".") and len(text.split()) < 15:
                    self.add_at("WARN", "heading-period", path, i, f"{where}: heading ends with a period", "No period on headings")
            for r in runs:
                rpr = _first(r, "rPr")
                rtext = "".join((t.text or "") for t in r if _local(t.tag) == "t")
                letters = len(re.findall(r"[A-Za-zÅÄÖåäö]", rtext))
                acronym = len(rtext.split()) == 1 and len(rtext.strip()) <= 5
                spacing = _first(rpr, "spacing") if rpr is not None else None
                tracked = spacing is not None and int(_attr(spacing, "val", "0") or 0) > 0
                if letters >= 3 and not acronym and (has_prop(r, "caps") or has_prop(r, "smallCaps") or (rtext.isupper() and tracked)):
                    self.add_at("FAIL", "tracked-caps", path, i, f"{where}: capitals or small caps on \"{rtext.strip()[:40]}\"", "Sentence case, normal tracking")
                if rpr is None:
                    continue
                sz = _first(rpr, "sz")
                if sz is not None and int(_attr(sz, "val", "24")) < 16 and len(rtext.strip()) >= 20:
                    self.add_at("REFLEX", "small-text", path, i, f"{where}: text at {int(_attr(sz, 'val')) / 2:g} pt", "At least 8 pt for footnotes, 10 to 12 for body")
                if _first(rpr, "highlight") is not None:
                    self.add_at("WARN", "highlight", path, i, f"{where}: highlighted text", "Emphasis from structure, not highlighter")
                face = theme_font(_first(rpr, "rFonts"))
                if face:
                    fonts.add(face)
                col = _first(rpr, "color")
                if col is not None and re.fullmatch(r"[0-9A-Fa-f]{6}", _attr(col, "val", "")):
                    colors.append("#" + _attr(col, "val"))
        for sid in used_styles:
            for st in style_chain(sid):
                if st["font"]:
                    fonts.add(st["font"])
        self._drawing_effects(path, raw, 0, "Document drawing", theme)
        for part in sorted(n for n in names if re.match(r"word/(?:header\d*|footer\d*|footnotes|endnotes)\.xml$", n)):
            label = os.path.basename(part)[:-4].rstrip("0123456789").capitalize()
            for t in re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", z.read(part).decode("utf-8", "replace"), re.S):
                for tier, check, message, fix in text_findings(unescape(t), f"{label.lower()} text"):
                    self.add_at(tier, check, path, 0, f"{label}: {message}", fix)
        if total_words > 600 and not has_heading:
            self.add_at("WARN", "no-structure", path, 0, f"{total_words} words and no heading styles", "Real heading styles: they drive navigation, the table of contents and PDF bookmarks")
        if re.search(r"<w:pgSz[^>]*w:w=\"12240\"", raw):
            self.add_at("WARN", "letter-size", path, 0, "US Letter page size", "A4 for Swedish and European readers")
        if "docProps/core.xml" in names and not re.search(r"<dc:title>\s*[^<\s]", z.read("docProps/core.xml").decode("utf-8", "replace")):
            self.add_at("WARN", "no-title", path, 0, "No document title in the file properties", "Set the title; it becomes the PDF title and the tab name")
        self._charts(path, z, "word/", {}, "Chart")
        self._font_and_palette(path, fonts, colors, "document")

    # ---- XLSX -------------------------------------------------------------

    def lint_xlsx(self, path):
        z = zipfile.ZipFile(path)
        names = set(z.namelist())
        if "xl/workbook.xml" in names:
            wb = z.read("xl/workbook.xml").decode("utf-8", "replace")
            for i, sheet in enumerate(re.findall(r"<sheet\b[^>]*name=\"([^\"]+)\"", wb), 1):
                if re.match(r"^(?:Sheet|Blad|Ark|Feuil|Tabelle)\d+$", unescape(sheet)):
                    self.add_at("WARN", "default-sheet-name", path, i, f"Sheet {i} is still called \"{unescape(sheet)}\"", "A plain name for what the sheet holds")
        strings = []
        if "xl/sharedStrings.xml" in names:
            ss = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
            strings = [unescape("".join(re.findall(r"<t(?:\s[^>]*)?>(.*?)</t>", si, re.S))) for si in re.findall(r"<si>(.*?)</si>", ss, re.S)]
        header_idx, data_idx, used_xf = set(), set(), set()
        sheet_files = sorted(n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        for name in sheet_files:
            sx = z.read(name).decode("utf-8", "replace")
            for c in re.finditer(r"<c\b([^>]*)>(.*?)</c>", sx, re.S):
                attrs, inner = c.group(1), c.group(2)
                s_attr = re.search(r"\bs=\"(\d+)\"", attrs)
                if s_attr:
                    used_xf.add(int(s_attr.group(1)))
                if re.search(r"\bt=\"s\"", attrs):
                    v = re.search(r"<v>(\d+)</v>", inner)
                    row = re.search(r"\br=\"[A-Z]+(\d+)\"", attrs)
                    if v:
                        (header_idx if row and int(row.group(1)) <= 3 else data_idx).add(int(v.group(1)))
            merges = sx.count("<mergeCell ")
            if merges > 20:
                num = re.search(r"sheet(\d+)", name).group(1)
                self.add_at("WARN", "merged-cells", path, int(num), f"Sheet {num}: {merges} merged cells", "No merged cells in data tables; they break sorting and filtering")
        for i, text in enumerate(strings):
            if len(text.strip()) < 2:
                continue
            labels = i in header_idx or i not in data_idx
            for tier, check, message, fix in text_findings(text, "header or label text" if labels else "cell data"):
                if check == "exclamation":
                    continue
                if not labels:
                    if check != "emoji":
                        continue
                    tier = "WARN"
                    fix = "Fine in exported data; never in headers, labels or as decoration"
                self.add_at(tier, check, path, 0, message, fix)
        fonts, colors = set(), []
        if "xl/styles.xml" in names:
            st = z.read("xl/styles.xml").decode("utf-8", "replace")
            font_list = re.findall(r"<font\b[^>]*>(.*?)</font>", st, re.S)
            fill_list = re.findall(r"<fill\b[^>]*>(.*?)</fill>", st, re.S)
            xfs = re.search(r"<cellXfs\b[^>]*>(.*?)</cellXfs>", st, re.S)
            xf_entries = re.findall(r"<xf\b([^>]*)", xfs.group(1)) if xfs else []
            used = [xf_entries[i] for i in sorted(used_xf) if i < len(xf_entries)] or xf_entries[:1]
            for xf in used:
                fid = re.search(r"fontId=\"(\d+)\"", xf)
                if fid and int(fid.group(1)) < len(font_list):
                    fonts |= set(re.findall(r"<name val=\"([^\"]+)\"", font_list[int(fid.group(1))]))
                lid = re.search(r"fillId=\"(\d+)\"", xf)
                if lid and int(lid.group(1)) < len(fill_list):
                    colors += ["#" + c[-6:] for c in re.findall(r"<fgColor rgb=\"([0-9A-Fa-f]{8})\"", fill_list[int(lid.group(1))])]
            if not sheet_files:
                fonts |= set(re.findall(r"<name val=\"([^\"]+)\"", st))
            for g in re.finditer(r"<gradientFill\b.*?</gradientFill>", st, re.S):
                cols = ["#" + c[-6:] for c in re.findall(r"rgb=\"([0-9A-Fa-f]{8})\"", g.group(0))]
                chrom = [c for c in (parse_color(x) for x in cols) if c and chromatic(c)]
                if len(chrom) >= 2 and max(hue_gap(a[0], b[0]) for a in chrom for b in chrom) > 25:
                    self.add_at("FAIL", "hue-gradient", path, 0, "Hue-to-hue gradient fill in a cell style", "A solid fill, only where it means something")
        self._charts(path, z, "xl/", {}, "Chart")
        self._font_and_palette(path, fonts, colors, "workbook")

    # ---- PDF --------------------------------------------------------------

    def lint_pdf(self, path):
        if not shutil.which("pdftotext"):
            self.add_at("WARN", "pdf-not-inspected", path, 0, "PDF text not inspected: pdftotext (poppler) is not installed", "Install poppler (brew install poppler), or lint the source file")
            return
        deck = False
        if shutil.which("pdfinfo"):
            info = subprocess.run(["pdfinfo", path], capture_output=True, text=True, timeout=60).stdout
            title = re.search(r"^Title:\s*(.*)$", info, re.M)
            if not title or not title.group(1).strip() or re.match(r"(?:Microsoft Word - |Untitled|Dokument\d|Document\d)", title.group(1).strip()):
                self.add_at("WARN", "no-title", path, 0, "No real document title in the PDF metadata", "Set the title in the source before exporting")
            size = re.search(r"^Page size:\s*([\d.]+) x ([\d.]+) pts", info, re.M)
            if size:
                w, h = float(size.group(1)), float(size.group(2))
                deck = w / h > 1.5
                if abs(w - 612) < 2 and abs(h - 792) < 2:
                    self.add_at("WARN", "letter-size", path, 0, "US Letter page size", "A4 for Swedish and European readers")
        out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, timeout=60)
        for page_no, page in enumerate(normalize_text(out.stdout).split("\f"), 1):
            if not page.strip():
                continue
            for line in page.splitlines():
                if line.strip():
                    for tier, check, message, fix in text_findings(line, "PDF text"):
                        if check not in ("arrow-link", "dot-meta"):  # columns merge and diagram arrows survive extraction
                            self.add_at(tier, check, path, page_no, f"Page {page_no}: {message}", fix)
            if deck:
                words = len(page.split())
                plain = re.sub(r"[\d\s]+", " ", page).strip()
                if words <= 6 and STOCK_SLIDE_RE.match(plain):
                    self.add_at("REFLEX", "stock-slide", path, page_no, f"Page {page_no}: filler slide \"{plain}\"", "End on the recommendation or next steps with owners and dates")
                if words > 160:
                    self.add_at("REFLEX", "wall-of-text", path, page_no, f"Page {page_no}: {words} words on a slide", "One point per slide; move detail to an appendix")
                if page_no > 1:
                    self._unsourced(path, page_no, f"Page {page_no}", page)
        if shutil.which("pdffonts"):
            rows = parse_pdffonts(subprocess.run(["pdffonts", path], capture_output=True, text=True, timeout=60).stdout)
            families, unembedded, unknown = set(), set(), 0
            for name, ftype, emb in rows:
                fam = pdf_font_family(name)
                if fam is None or "Type 3" in ftype:
                    unknown += 1
                    continue
                families.add(fam)
                if emb == "no":
                    unembedded.add(fam)
            if len(families) > 3:
                self.add_at("FAIL", "font-sprawl", path, 0, f"{len(families)} font families in the PDF: {', '.join(sorted(families))}", "Two families at most plus one for code or figures")
            if unembedded:
                self.add_at("WARN", "font-not-embedded", path, 0, f"Fonts not embedded: {', '.join(sorted(unembedded))}", "Export with fonts embedded")
            if unknown and not families:
                self.add_at("WARN", "fonts-unknown", path, 0, "Font names are obfuscated or Type 3; families could not be counted", "Check the type visually in the rendered pages")

    # ---- generator scripts --------------------------------------------------

    def check_generator(self, path, src):
        """Scripts that build decks, documents, workbooks or PDFs: judge the copy and the design calls before rendering."""
        fonts, swedish = set(), False
        for m in STRING_RE.finditer(src):
            value = m.group(3)
            before = src[max(0, m.start() - 40):m.start()]
            if CONSOLE_RE.search(before):
                continue
            if m.group(2) == "`" or "f" in m.group(1).lower():
                value = re.sub(r"\$\{[^}]*\}|\{[^{}]*\}", " ", value)
            if re.search(r"[åäöÅÄÖ]", value):
                swedish = True
            for tier, check, message, fix in text_findings(value, "generated text"):
                if check == "emoji" or (len(value.split()) >= 2 and re.search(r"[A-Za-zÅÄÖåäö]{3}", value)):
                    self.add(tier, check, path, src, m.start(3), message, fix)
            if STOCK_SLIDE_RE.fullmatch(value.strip()):
                self.add("REFLEX", "stock-slide", path, src, m.start(3), f"Filler slide text \"{value.strip()}\"", "End on the recommendation or next steps with owners and dates")
        for m in re.finditer(r"(?:fontFace|font_face|fontFamily|headFontFace|bodyFontFace|font\.name|font_name|fontName)\s*[:=]\s*[\"']([^\"']+)[\"']", src):
            fonts.add(m.group(1).split(",")[0].strip())
        fams = {f for f in fonts if f.lower() not in SYMBOL_FONTS}
        if len(fams) > 3:
            self.add("FAIL", "font-sprawl", path, src, 0, f"{len(fams)} font families set in the script: {', '.join(sorted(fams))}", "Two families at most, defined once as constants")
        for m in re.finditer(r"\bglow\s*[:=]\s*(?!\s*(?:false|False|None|null|undefined|0)\b)", src):
            self.add("FAIL", "glow", path, src, m.start(), "Glow effect set in the script", "Remove it")
        for m in re.finditer(r"\bfit\s*:\s*[\"']shrink[\"']|MSO_AUTO_SIZE\.TEXT_TO_FIT_SHAPE|\.fit_text\(", src):
            self.add("REFLEX", "auto-shrink", path, src, m.start(), "Text set to shrink to fit", "Cut the text until it fits at its real size")
        for m in re.finditer(r"\.gradient\(\)|gradient_stops|type\s*:\s*[\"']gradient[\"']|GradientFill\(|gradientFill", src):
            self.add("WARN", "gradient", path, src, m.start(), "Gradient fill in the script", "A solid fill from the theme unless it is a tone shift within one neutral")
        if "pptxgenjs" in src and swedish and not re.search(r"\blang\s*:", src):
            self.add("WARN", "wrong-language", path, src, 0, "Swedish text without a language set; pptxgenjs marks every run en-US", "Set lang: 'sv-SE' on text options (or in a shared text style)")
        hexes = re.findall(r"[\"']#?([0-9A-Fa-f]{6})[\"']", src)
        chrom = [c for c in (parse_color("#" + h) for h in hexes) if c and chromatic(c)]
        if chrom and sum(1 for c in chrom if is_ai_hue(c[0])) >= max(2, len(chrom) // 2):
            self.add("WARN", "ai-accent", path, src, 0, "The script's palette leans on purple-violet", "Keep only if it is the client's real brand color")
        if len({hue_family(c) for c in chrom}) > 4:
            self.add("REFLEX", "palette-sprawl", path, src, 0, f"{len({hue_family(c) for c in chrom})} hue families in the script's colors", "Neutrals, one accent, status colors only for meaning")

    # ---- SVG ----------------------------------------------------------------

    def check_svg(self, path, src):
        for g in re.finditer(r"<(linearGradient|radialGradient)\b.*?</\1>", src, re.S):
            cols = re.findall(r"stop-color\s*[=:]\s*\"?\s*(#[0-9A-Fa-f]{3,8}|rgba?\([^)]*\)|hsla?\([^)]*\))", g.group(0))
            chrom = [c for c in (parse_color(x) for x in cols) if c and chromatic(c)]
            if len(chrom) >= 2:
                hues = [c[0] for c in chrom]
                spread = max(hue_gap(a, b) for a in hues for b in hues)
                if spread > 25:
                    tier_check = "ai-gradient" if any(is_ai_hue(h) for h in hues) else "hue-gradient"
                    self.add("FAIL", tier_check, path, src, g.start(), "Hue-to-hue gradient in the SVG", "Solid fills from the palette")
        for m in re.finditer(r"<feGaussianBlur[^>]*stdDeviation=\"(\d+(?:\.\d+)?)", src):
            if float(m.group(1)) >= 20:
                self.add("FAIL", "blur-blob", path, src, m.start(), f"Large blur in the SVG (stdDeviation {m.group(1)})", "Remove the blob or glow")

    # ---- project level --------------------------------------------------

    def collect_project(self, path, src, ext):
        if re.search(r"prefers-reduced-motion|useReducedMotion|reducedMotion\s*=|motion-reduce:|motion-safe:", src):
            self.project["reduced_motion"] = True
        m = re.search(r"(?<![\w-])animate-(?!none\b|spin\b)[a-z]|(?<![\w-])animation(?:-name)?\s*:\s*(?!none)|transition[^;\n]*transform|from\s+['\"](?:framer-motion|motion/react)['\"]|@keyframes", src)
        if m:
            self.project["motion"].append((path, line_of(src, m.start())))
        if ":focus-visible" in src:
            self.project["focus_visible"] = True

    def finish(self):
        p = self.project
        if p["interactive"] and not p["focus_visible"]:
            f, ln = p["interactive"][0]
            self.findings.append(Finding("FAIL", "focus-visible", f, ln, "Interactive elements but no :focus-visible style anywhere", "A visible focus ring in the palette on every control (focus-visible: in Tailwind)"))
        if p["outline_none"] and not p["focus_visible"]:
            f, ln = p["outline_none"][0]
            self.findings.append(Finding("FAIL", "outline-removed", f, ln, f"Outline removed in {len(p['outline_none'])} place(s) with no :focus-visible replacement", "Add a focus-visible ring"))
        if p["motion"] and not p["reduced_motion"]:
            f, ln = p["motion"][0]
            self.findings.append(Finding("FAIL", "reduced-motion", f, ln, "Animations without a prefers-reduced-motion fallback", "@media (prefers-reduced-motion: reduce) that stops them, or motion-safe: in Tailwind"))
        ai = sorted(set(p["tw_families"]) & TW_AI_HUES)
        if ai:
            f, ln = p["tw_families"][ai[0]]
            self.findings.append(Finding("WARN", "ai-accent", f, ln, f"Default AI accent family in use: {', '.join(ai)}", "Keep only if it is the client's real brand color; otherwise take the accent from the product's world"))
        if len(p["tw_families"]) > 4:
            fams = list(p["tw_families"])
            f, ln = p["tw_families"][fams[0]]
            self.findings.append(Finding("WARN", "palette-sprawl", f, ln, f"{len(fams)} chromatic color families ({', '.join(fams)})", "One neutral ramp, one accent, semantic colors only for meaning"))
        if len(p["hex_literals"]) > 16:
            self.findings.append(Finding("WARN", "color-literals", "(project)", 0, f"{len(p['hex_literals'])} distinct literal hex colors outside token declarations", "Declare colors as tokens in :root and use them everywhere"))
        if len(p["icon_sets"]) > 1:
            self.findings.append(Finding("WARN", "icon-sets", "(project)", 0, f"More than one icon library: {', '.join(sorted(p['icon_sets']))}", "One set, one stroke"))
        if len(p["font_families"]) > 3:
            self.findings.append(Finding("WARN", "font-sprawl", "(project)", 0, f"{len(p['font_families'])} font families: {', '.join(sorted(p['font_families']))}", "Two families at most, one for the interface and one partner"))


# --------------------------------------------------------------------------


def walk(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
            for name in files:
                if os.path.splitext(name)[1].lower() in EXTENSIONS and not name.startswith("~$") and not name.endswith((".min.js", ".min.css", ".d.ts", ".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx", "_test.py")) and not name.startswith("test_"):
                    yield os.path.join(root, name)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find the tells of AI-generated design in code, documents, decks, workbooks and PDFs.")
    ap.add_argument("paths", nargs="+", help="files or folders")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--strict", action="store_true", help="exit 1 on REFLEX as well as FAIL")
    ap.add_argument("--quiet", action="store_true", help="hide WARN")
    ap.add_argument("--no-project", action="store_true", help="skip project-wide checks (for linting a single file, e.g. from a hook)")
    args = ap.parse_args(argv)

    linter = Linter()
    files = list(walk(args.paths))
    linter.collect_tokens(files)
    for f in files:
        linter.lint_file(f)
    if not args.no_project:
        linter.finish()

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

    failed = counts["FAIL"] > 0 or (args.strict and counts["REFLEX"] > 0)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
