"""Tests for slopcheck, the design linter, on decks, documents, workbooks, PDF, generator scripts, email and SVG.

What the words say (hype, dashes, claims, slots, chat residue, mixed language) is copycheck's: see test_copy.py."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "anti-slop-design", "scripts", "slopcheck.py")
SPARKLES = chr(0x2728)
EM = chr(0x2014)


def run(path):
    out = subprocess.run([sys.executable, "-I", SCRIPT, path, "--json", "--no-project"], capture_output=True, text=True)
    return json.loads(out.stdout)


def checks(data, tier=None):
    return {f["check"] for f in data["findings"] if tier is None or f["tier"] == tier}


def sp(text, title=False, rpr='lang="sv-SE"', extra="", bullets=False):
    ph = '<p:nvSpPr><p:cNvPr id="2" name="t"/><p:cNvSpPr/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>' if title else '<p:nvSpPr><p:cNvPr id="3" name="b"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
    ppr = '<a:pPr><a:buChar char="&#8226;"/></a:pPr>' if bullets else ""
    paras = "".join(f'<a:p>{ppr}<a:r><a:rPr {rpr}/><a:t>{t}</a:t></a:r></a:p>' for t in (text if isinstance(text, list) else [text]))
    return f'<p:sp>{ph}<p:spPr>{extra}</p:spPr><p:txBody><a:bodyPr/>{paras}</p:txBody></p:sp>'


def slide(*shapes, timing=""):
    return ('<?xml version="1.0"?><p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree>'
            + "".join(shapes) + "</p:spTree></p:cSld>" + timing + "</p:sld>")


def write_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)


class MediaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_sloppy_deck(self):
        grad = '<a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="7C3AED"/></a:gs><a:gs pos="100000"><a:srgbClr val="2563EB"/></a:gs></a:gsLst></a:gradFill>'
        files = {
            "ppt/slides/slide1.xml": slide(sp("Supercharge Your Growth Strategy", title=True), sp(f"Welcome {SPARKLES}")),
            "ppt/slides/slide2.xml": slide(sp("Agenda", title=True), sp(["Intro", "Analys"])),
            "ppt/slides/slide3.xml": slide(sp("Resultat", title=True), sp([f"Punkt {i} med lite text" for i in range(9)], rpr='lang="sv-SE" cap="all" spc="200"', bullets=True), sp("box", extra=grad + '<a:effectLst><a:glow rad="100"/></a:effectLst>')),
            "ppt/slides/slide4.xml": slide(sp("Tack!", title=True)),
            "ppt/slides/slide5.xml": slide(sp("Leveranstiden har ökat med tre dagar sedan Q2", title=True), sp("Mycket text " * 70)),
            "ppt/charts/chart1.xml": '<c:chartSpace xmlns:c="c"><c:chart><c:plotArea><c:pie3DChart/></c:plotArea></c:chart></c:chartSpace>',
        }
        p = os.path.join(self.d, "deck.pptx")
        write_zip(p, files)
        data = run(p)
        found = checks(data)
        for c in ["emoji", "title-case", "stock-slide", "topic-title", "tracked-caps", "bullet-wall", "ai-gradient", "glow", "wall-of-text", "3d-chart", "pie-chart"]:
            self.assertIn(c, found, c)

    def test_clean_deck(self):
        files = {
            "ppt/slides/slide1.xml": slide(sp("Ledtiderna i lagret", title=True), sp("Bergström Bygg AB, december 2026")),
            "ppt/slides/slide2.xml": slide(sp("Leveranstiden har ökat med tre dagar sedan Q2", title=True), sp(["Plockfelen står för hälften av ökningen", "Källa: WMS-export, okt 2026"])),
        }
        p = os.path.join(self.d, "clean.pptx")
        write_zip(p, files)
        data = run(p)
        self.assertEqual([f for f in data["findings"] if f["tier"] in ("FAIL", "REFLEX")], [])

    def test_document(self):
        body = (
            '<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>Bakgrund och syfte</w:t></w:r></w:p>'
            '<w:p/><w:p/>'
            f'<w:p><w:r><w:t>I dagens snabbrörliga värld erbjuder vi en sömlös lösning {EM} helt revolutionerande!</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:rPr><w:caps/></w:rPr><w:t>Resultat Och Analys Av Datan</w:t></w:r></w:p>'
            '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr>'
        )
        files = {"word/document.xml": f'<w:document xmlns:w="w"><w:body>{body}</w:body></w:document>', "docProps/core.xml": "<cp:coreProperties><dc:title></dc:title></cp:coreProperties>"}
        p = os.path.join(self.d, "report.docx")
        write_zip(p, files)
        found = checks(run(p))
        for c in ["fake-heading", "spacer-paragraphs", "tracked-caps", "title-case", "letter-size", "no-title"]:
            self.assertIn(c, found, c)

    def test_workbook(self):
        files = {
            "xl/workbook.xml": '<workbook><sheets><sheet name="Sheet1" sheetId="1"/></sheets></workbook>',
            "xl/sharedStrings.xml": f"<sst><si><t>Revenue {SPARKLES}</t></si><si><t>Trusted by 10,000+ teams</t></si></sst>",
            "xl/styles.xml": '<styleSheet><fonts><font><name val="Arial"/></font><font><name val="Comic Sans MS"/></font><font><name val="Impact"/></font><font><name val="Papyrus"/></font></fonts>'
                             '<fills><fill><gradientFill><stop><color rgb="FF7C3AED"/></stop><stop><color rgb="FF2563EB"/></stop></gradientFill></fill></fills></styleSheet>',
        }
        p = os.path.join(self.d, "model.xlsx")
        write_zip(p, files)
        found = checks(run(p))
        for c in ["default-sheet-name", "emoji", "font-sprawl", "hue-gradient"]:
            self.assertIn(c, found, c)

    def test_generator_script(self):
        p = os.path.join(self.d, "build_deck.js")
        with open(p, "w", encoding="utf-8") as f:
            f.write('const pptxgen = require("pptxgenjs");\n'
                    'const pres = new pptxgen();\n'
                    f's.addText("Unlock seamless growth {SPARKLES}", {{ fontFace: "Arial", glow: {{ size: 8 }}, fit: "shrink" }});\n'
                    's.addText("Tack!", { fontFace: "Georgia" });\n'
                    'const a = { fontFace: "Impact" }; const b = { fontFace: "Papyrus" };\n'
                    'console.log("Klar ' + "\U0001F680" + '");\n'
                    'pres.writeFile({ fileName: "deck.pptx" });\n')
        found = checks(run(p))
        for c in ["emoji", "glow", "auto-shrink", "stock-slide", "font-sprawl"]:
            self.assertIn(c, found, c)
        # an emoji in console output is not a finding: only the one in slide text is
        self.assertEqual(sum(1 for f in run(p)["findings"] if f["check"] == "emoji"), 1)

    def test_plain_python_is_ignored(self):
        p = os.path.join(self.d, "etl.py")
        with open(p, "w") as f:
            f.write('print("Supercharge everything!")\n')
        self.assertEqual(run(p)["findings"], [])

    def test_email_inline_styles_allowed(self):
        p = os.path.join(self.d, "mail.html")
        with open(p, "w") as f:
            f.write('<!--[if mso]><![endif]--><table bgcolor="#ffffff"><tr><td style="color:#1f1b16;font-family:Arial,sans-serif">Din faktura för december</td></tr></table>\n')
        found = checks(run(p), "FAIL")
        self.assertNotIn("literal-color", found)
        self.assertNotIn("literal-font", found)

    def test_svg_gradient(self):
        p = os.path.join(self.d, "hero.svg")
        with open(p, "w") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g"><stop stop-color="#7c3aed"/><stop stop-color="#2563eb"/></linearGradient>'
                    '<filter id="f"><feGaussianBlur stdDeviation="40"/></filter></defs><rect fill="url(#g)"/></svg>\n')
        found = checks(run(p), "FAIL")
        self.assertIn("ai-gradient", found)
        self.assertIn("blur-blob", found)

    @unittest.skipUnless(shutil.which("pdftotext"), "poppler not installed")
    def test_pdf(self):
        text = "Supercharge your workflow (and more)!"
        content = f"BT /F1 18 Tf 72 720 Td ({text}) Tj ET".encode()
        objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
                b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
        pdf, offsets = b"%PDF-1.4\n", []
        for i, o in enumerate(objs, 1):
            offsets.append(len(pdf))
            pdf += b"%d 0 obj\n" % i + o + b"\nendobj\n"
        xref = len(pdf)
        pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
        pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
        p = os.path.join(self.d, "doc.pdf")
        with open(p, "wb") as f:
            f.write(pdf)
        found = checks(run(p))
        for c in ["letter-size", "no-title"]:
            self.assertIn(c, found, c)


class RealShapesTest(unittest.TestCase):
    """Regressions for real Office output: tables, text-box titles, diagrams, nested text boxes."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def deck(self, *slides):
        p = os.path.join(self.d, "real.pptx")
        write_zip(p, {f"ppt/slides/slide{i}.xml": x for i, x in enumerate(slides, 1)})
        return run(p)

    def box(self, text, y, sz):
        return (f'<p:sp><p:nvSpPr><p:cNvPr id="9" name="Text"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="457200" y="{y}"/>'
                f'<a:ext cx="8000000" cy="600000"/></a:xfrm></p:spPr><p:txBody><a:bodyPr/><a:p><a:r><a:rPr lang="sv-SE" sz="{sz}"/><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>')

    def test_table_text_is_scanned(self):
        table = ('<p:graphicFrame><a:graphic><a:graphicData><a:tbl><a:tr><a:tc><a:txBody><a:bodyPr/><a:p><a:r><a:rPr lang="sv-SE"/>'
                 f'<a:t>Support {SPARKLES}</a:t></a:r></a:p></a:txBody></a:tc></a:tr></a:tbl></a:graphicData></a:graphic></p:graphicFrame>')
        data = self.deck(slide(self.box("Omslag", 300000, 4000)), slide(self.box("Supporten löser fler ärenden än i fjol", 300000, 3200), table))
        self.assertIn("emoji", checks(data))

    def test_text_box_title_is_found(self):
        data = self.deck(slide(self.box("Omslag", 300000, 4000)), slide(self.box("Analys", 300000, 3200), self.box("Brödtext här", 3000000, 1600)))
        self.assertIn("topic-title", checks(data))
        self.assertNotIn("untitled-slide", checks(data))

    def test_diagram_labels_are_not_bullets(self):
        labels = "".join(self.box(f"Steg {i}", 2000000 + i * 100000, 1400) for i in range(10))
        data = self.deck(slide(self.box("Omslag", 300000, 4000)), slide(self.box("Processen har tio steg från order till leverans", 300000, 3200), labels))
        self.assertNotIn("bullet-wall", checks(data))

    def test_docx_tables_and_text_boxes(self):
        cell = lambda inner: f"<w:tc><w:p>{inner}</w:p></w:tc>"
        bold_header = cell('<w:r><w:rPr><w:b/></w:rPr><w:t>Kund</w:t></w:r>')
        box_text = "Text i rutan " + chr(0x1F680)
        textbox = (f'<w:p><w:r><w:t>Lösning i ankaret {SPARKLES}</w:t></w:r><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><w:txbxContent>'
                   f'<w:p><w:r><w:t>{box_text}</w:t></w:r></w:p></w:txbxContent></w:drawing></mc:Choice><mc:Fallback><w:pict><w:txbxContent><w:p><w:r><w:t>{box_text}</w:t></w:r></w:p>'
                   '</w:txbxContent></w:pict></mc:Fallback></mc:AlternateContent></w:r></w:p>')
        body = f"<w:tbl><w:tr>{bold_header}{cell('')}{cell('')}</w:tr></w:tbl>{textbox}"
        xml = f'<w:document xmlns:w="w" xmlns:mc="mc" xmlns:wps="wps"><w:body>{body}</w:body></w:document>'
        p = os.path.join(self.d, "t.docx")
        write_zip(p, {"word/document.xml": xml})
        data = run(p)
        found = checks(data)
        self.assertNotIn("fake-heading", found)
        self.assertNotIn("spacer-paragraphs", found)
        emoji = [f for f in data["findings"] if f["check"] == "emoji"]
        self.assertEqual(len(emoji), 2, "anchor and text box counted once each, fallback ignored")

    def test_python_fstring_and_console(self):
        p = os.path.join(self.d, "make.py")
        with open(p, "w", encoding="utf-8") as f:
            f.write('from pptx import Presentation\nprs = Presentation()\nyear = 2026\n'
                    f'title = f"Tillväxt {{year}} {SPARKLES}"\n'
                    'print(f"Klart ' + chr(0x1F680) + '")\nprs.save("out.pptx")\n')
        emoji = [f for f in run(p)["findings"] if f["check"] == "emoji"]
        self.assertEqual([f["line"] for f in emoji], [4], "the f-string title, not the console line")

    def test_checkbox_glyph_is_warn(self):
        p = os.path.join(self.d, "form.docx")
        write_zip(p, {"word/document.xml": '<w:document xmlns:w="w"><w:body><w:p><w:r><w:t>\u2610 Godkänd</w:t></w:r></w:p></w:body></w:document>'})
        data = run(p)
        self.assertNotIn("emoji", checks(data))
        self.assertIn("symbol", checks(data, "WARN"))

    def test_pdffonts_columns(self):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import slopcheck
        out = ("name                                 type              encoding         emb sub uni object ID\n"
               "------------------------------------ ----------------- ---------------- --- --- --- ---------\n"
               "ABCDEF+Inter-Regular                 CID TrueType      Identity-H       yes no  yes     12  0\n"
               "Inter-Bold                           TrueType          WinAnsi          no  no  no      14  0\n"
               "font0000000028a0cbd1                 Type 3            Custom           yes no  no      16  0\n")
        rows = slopcheck.parse_pdffonts(out)
        self.assertEqual([r[2] for r in rows], ["yes", "no", "yes"])
        self.assertEqual({slopcheck.pdf_font_family(r[0]) for r in rows}, {"Inter", None})


class AuditFindingsTest(unittest.TestCase):
    """Noise and misses found by auditing a real Alster proposal deck (a Google Slides PDF)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import slopcheck
        cls.sc = slopcheck

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def found(self, text):
        return {c for _, c, _, _ in self.sc.text_findings(text, "slide text")}

    def deck(self, name, paragraphs_per_slide, lang='lang="en-US"'):
        files = {f"ppt/slides/slide{i}.xml": slide(sp(f"Slide {i} states its point", title=True), sp(paras, rpr=lang))
                 for i, paras in enumerate(paragraphs_per_slide, 1)}
        path = os.path.join(self.d, name)
        write_zip(path, files)
        return checks(run(path))

    def test_number_formats(self):
        n = self.sc.NUMBER_RE
        for text in ("Pilot live Q3 2027", "Concept Feb to Mar 2027", "Storgatan 8, 111 38 Stockholm", "System access by week 2"):
            self.assertIsNone(n.search(text), text)
        for text in ("Saves SEK 2.4M a year", "From about SEK 40k a month", "Free up to 50,000 monthly users", "15 000 kr", "12 %", "€40k"):
            self.assertIsNotNone(n.search(text), text)

    def test_own_prices_need_no_source(self):
        intro = ["Our proposal"]
        prices = ["Fixed price per step, excl. VAT.", "Step 1 costs SEK 0.4M and step 2 costs SEK 2.0M."]
        claim = ["Fixed price per step, excl. VAT.", "Entra External ID is free up to 50,000 monthly users."]
        self.assertNotIn("unsourced-numbers", self.deck("prices.pptx", [intro, prices]))
        self.assertIn("unsourced-numbers", self.deck("claim.pptx", [intro, claim]))

    def test_pdf_ligatures_are_letters(self):
        self.assertEqual(self.sc.normalize_text("pro\ufb01le"), "profile")
        self.assertEqual(self.sc.normalize_text("e\ufb00ortless \ufb02ow"), "effortless flow")

    def test_bracketed_slots_are_copycheck_s(self):
        # mock data is a design finding; a slot to fill is a copy finding (test_copy.py)
        self.assertIn("placeholder", self.found("Lorem ipsum dolor sit amet"))
        for text in ("Onboarding from [weeks] to [days].", "[X] % of errands now self-service.", "items[index]"):
            self.assertNotIn("placeholder", self.found(text), text)

    def test_template_tokens(self):
        self.assertIn("placeholder", self.found("{{i.qty}} {{i.name}}"))
        self.assertIn("placeholder", {c for _, c, _, _ in self.sc.text_findings("{% for s in steps %}", "PDF text")})
        for context in ("interface text", "generated text"):
            self.assertNotIn("placeholder", {c for _, c, _, _ in self.sc.text_findings("Hej {{ user.name }}", context)}, context)

    def test_snippet_shows_the_match(self):
        line = "much of the code; people own it." + " " * 30 + "Nordvik   Fifteen years in Sweden and Denmark. Acme Corp runs it all."
        msgs = [m for _, c, m, _ in self.sc.text_findings(line, "PDF text") if c == "placeholder"]
        self.assertIn("Acme", msgs[0])
        self.assertNotIn("much of the code", msgs[0])

    def test_open_placeholder_tags(self):
        self.assertIn("placeholder-tag", self.found("Placeholder · Maria: confirm the flow"))
        self.assertIn("placeholder-tag", self.found("Platshållare: bild på teamet"))
        self.assertNotIn("placeholder-tag", self.found("Use a placeholder image until the shoot"))
        self.assertNotIn("placeholder-tag", self.found("placeholder: string; min?: ISODateString"))
        p = os.path.join(self.d, "form.html")
        with open(p, "w") as f:
            f.write('<!doctype html><html lang="en"><body><label for="q">Search</label><input id="q" placeholder="Search"></body></html>')
        self.assertNotIn("placeholder-tag", checks(run(p)))

    def test_summary_follows_its_group(self):
        p = os.path.join(self.d, "page.html")
        with open(p, "w") as f:
            f.write('<!doctype html><html lang="en"><body>\n' + "\n".join(f"<p>Acme order number {i}</p>" for i in range(7)) + "\n</body></html>")
        mock = [f for f in run(p)["findings"] if f["check"] == "placeholder"]
        self.assertEqual(len(mock), 6)
        self.assertTrue(mock[-1]["message"].startswith("...and 2 more of placeholder"))
        self.assertIn(", at ", mock[-1]["message"])
        self.assertGreaterEqual(mock[-1]["line"], mock[4]["line"])


class LessonsFromAPrototypeTest(unittest.TestCase):
    """A reduced-motion rule with an exception, and web captures without Playwright."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def page(self, name, css):
        p = os.path.join(self.d, name)
        with open(p, "w") as f:
            f.write('<!doctype html><html lang="en"><head><style>button:focus-visible{outline:2px solid var(--focus)}' + css[0] + '</style></head>'
                    '<body><style>' + css[1] + '</style><button class="hint">Next</button></body></html>')
        return checks(run(p))

    def test_reduced_motion_exception_is_found(self):
        gap = self.page("gap.html", ("@media (prefers-reduced-motion:reduce){*:not(.hint),*::before{animation:none!important}}",
                                     ".hint{animation:pulse 1.9s ease-out infinite}@keyframes pulse{to{opacity:.5}}"))
        self.assertIn("reduced-motion-gap", gap)

    def test_reduced_motion_without_gap(self):
        whole = self.page("whole.html", ("@media (prefers-reduced-motion:reduce){*,*::before{animation:none!important}}",
                                         ".hint{animation:pulse 1.9s ease-out infinite}@keyframes pulse{to{opacity:.5}}"))
        still = self.page("still.html", ("@media (prefers-reduced-motion:reduce){*:not(.static){animation:none!important}}",
                                         ".hint{animation:pulse 1.9s ease-out infinite}.static{color:var(--ink)}@keyframes pulse{to{opacity:.5}}"))
        self.assertNotIn("reduced-motion-gap", whole)
        self.assertNotIn("reduced-motion-gap", still)

    def test_web_capture_without_playwright_skips_phone_width(self):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import render
        if not render.chrome():
            self.skipTest("no Chrome, Chromium, Edge or Brave on this machine")
        page = os.path.join(self.d, "p.html")
        with open(page, "w") as f:
            f.write('<!doctype html><html lang="en"><body><h1>Rapport</h1></body></html>')
        images, skipped = render.chrome_shots(render.chrome(), "file://" + page, self.d, [(390, 844), (1280, 800)])
        self.assertEqual(skipped, [390])
        self.assertEqual([os.path.basename(i) for i in images], ["screen-1280.png"])


class ContrastTest(unittest.TestCase):
    """Floor 5 where the linter can see it: a rule that sets both the text color and the background."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def css(self, text, name="s.css"):
        p = os.path.join(self.d, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
        return p

    def contrast(self, path):
        return [f for f in run(path)["findings"] if f["check"] == "contrast"]

    def test_tinted_pill_through_tokens(self):
        p = self.css(":root{--mint:#e1eae6;--g:#008457}\n.pill{background:var(--mint);color:var(--g);font-size:12px}\n")
        found = self.contrast(p)
        self.assertEqual(len(found), 1)
        self.assertIn("3.86:1", found[0]["message"])

    def test_large_bold_text_needs_three(self):
        self.assertEqual(self.contrast(self.css(".hn{background:#fff;color:#d25c38;font-size:30px;font-weight:700}\n")), [])

    def test_what_it_cannot_be_sure_of_is_skipped(self):
        p = self.css(".b:disabled{background:#e1eae6;color:#008457}\n"
                     ".scrim{background:rgba(0,0,0,.4);color:#fff}\n"
                     ".hero{background:linear-gradient(#000,#333);color:#111}\n"
                     ".t{background:var(--unknown);color:#777}\n"
                     "@media (prefers-color-scheme:dark){.card{background:#111;color:#333}}\n")
        self.assertEqual(self.contrast(p), [])

    def test_icon_boxes_need_three(self):
        p = self.css(".bubble{width:40px;height:40px;background:#fcebee;color:#e2001a}\n"
                     ".bubble.ok{background:#e2f3e8;color:#1b8a4b}\n"
                     ".badge{background:#e2f3e8;color:#1b8a4b;font-size:12px}\n")
        found = self.contrast(p)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["line"], 3)

    def test_tokens_never_leak_between_sites(self):
        self.css(":root{--ink:#111111;--paper:#ffffff}\n", "a/tokens.css")
        self.css(":root{--ink:#eeeeee;--paper:#fafafa}\n", "b/tokens.css")
        page = self.css("body{background:var(--paper);color:var(--ink)}\n", "a/page.css")
        self.assertEqual([f for f in run(self.d)["findings"] if f["check"] == "contrast" and f["file"].endswith(os.path.join("a", "page.css"))], [])
        self.assertEqual(self.contrast(page), [])

    def test_token_file_in_a_sibling_folder(self):
        self.css(":root{--pill-bg:#e2f3e8;--pill-fg:#1b8a4b}\n", "src/styles/tokens.css")
        self.css(".pill{background:var(--pill-bg);color:var(--pill-fg)}\n", "src/components/pill.css")
        found = [f for f in run(self.d)["findings"] if f["check"] == "contrast"]
        self.assertEqual(len(found), 1)



class PdfFontNamesTest(unittest.TestCase):
    """Microsoft Print to PDF names every font CIDFont+F1, CIDFont+F2: anonymous, never four families."""

    def test_cidfont_names_are_anonymous(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("slopcheck_fonts", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod  # dataclasses look their module up here
        spec.loader.exec_module(mod)
        self.assertIsNone(mod.pdf_font_family("CIDFont+F1"))
        self.assertEqual(mod.pdf_font_family("ABCDEF+Arial-BoldMT"), "Arial")

if __name__ == "__main__":
    unittest.main()
