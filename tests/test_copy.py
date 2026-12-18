"""Tests for copycheck, the copy linter, on markup, decks, documents and PDF. Run: python3 -m unittest discover tests

The copy assertions that test_slopcheck.py and test_media.py made on slopcheck before the split live here, on the
same kinds of fixture. copycheck is English only, so the Swedish copy in those fixtures is English here. Prose
(Markdown, text and stdin) is in test_copy_prose.py. SeparationTest keeps the two linters out of each other's way.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
COPYCHECK = os.path.join(ROOT, "skills", "anti-slop-copy", "scripts", "copycheck.py")
SLOPCHECK = os.path.join(ROOT, "skills", "anti-slop-design", "scripts", "slopcheck.py")
SPARKLES = chr(0x2728)
EM = chr(0x2014)

# what the words say: copycheck reports these, slopcheck never does
COPY_CHECKS = {"hype", "exclamation", "em-dash", "greeting", "unverified-claim", "not-just-but", "summary-opener",
               "inflation", "chat-residue", "fill-in-note", "ai-words", "rhythm", "mixed-language", "slot",
               "wordy-placeholder", "emoji-in-text", "other-language"}
# what the layout does: slopcheck reports these, copycheck never does
DESIGN_CHECKS = {"ai-gradient", "gradient-text", "transition-all", "tracked-caps", "blur-blob", "colored-shadow", "hover-lift",
                 "looping-motion", "heavy-weight", "off-grid", "italic-word", "arrow-link", "placeholder-media", "eyebrow", "glow",
                 "layout-animation", "overflow-hidden", "focus-visible", "reduced-motion", "literal-color", "literal-font",
                 "contrast", "emoji", "symbol", "dot-meta", "placeholder-tag", "title-case", "stock-slide", "topic-title",
                 "bullet-wall", "wall-of-text", "3d-chart", "pie-chart", "fake-heading", "spacer-paragraphs", "letter-size",
                 "no-title", "vh-hero", "ai-accent", "palette-sprawl"}


def run(path, script=COPYCHECK, env=None):
    args = [sys.executable, "-I", script, path, "--json"] + (["--no-project"] if script == SLOPCHECK else [])
    out = subprocess.run(args, capture_output=True, text=True, env=env)
    return json.loads(out.stdout)


def checks(data, tier=None):
    return {f["check"] for f in data["findings"] if tier is None or f["tier"] == tier}


# the deck and PDF helpers are copies of the ones in test_media.py

def sp(text, title=False, rpr='lang="en-US"', extra="", bullets=False):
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


def docx(path, paragraphs, extra_body=""):
    body = "".join(f'<w:p><w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>' for t in paragraphs)
    write_zip(path, {"word/document.xml": '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                                          + body + extra_body + "</w:body></w:document>"})
    return path


def pdf_bytes(text):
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
    return pdf


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p


class MarkupTest(TempDirTest):
    """Interface text in HTML and JSX: from test_slopcheck.py."""

    def test_slop_fixture_copy_is_caught(self):
        found = checks(run(os.path.join(HERE, "fixtures", "slop")))
        expected = {"hype", "greeting", "unverified-claim", "exclamation"}
        self.assertTrue(expected <= found, f"missing: {sorted(expected - found)}")

    def test_clean_fixture_passes(self):
        data = run(os.path.join(HERE, "fixtures", "clean"))
        self.assertEqual([f for f in data["findings"] if f["tier"] in ("FAIL", "REFLEX")], [])

    def test_hype_false_positives(self):
        p = self.write("a.tsx", '<button className="focus-visible:ring">Send magic link</button>\n<p>Take your time</p>\n')
        self.assertNotIn("hype", checks(run(p)))

    def test_a_quoted_hype_word_is_a_mention(self):
        q1, q2 = chr(0x201C), chr(0x201D)
        p = self.write("post.md", f"Words like {q1}seamless{q2} and {q1}game-changing{q2} were more common in human text than in Claude's.\n")
        self.assertNotIn("hype", checks(run(p)))
        self.assertIn("hype", checks(run(self.write("use.md", "Our seamless platform is game-changing for every team.\n"))))

    def test_wordy_search_placeholder(self):
        p = self.write("search.tsx", '<input placeholder="Search anything..." />\n')
        self.assertIn("wordy-placeholder", checks(run(p), "WARN"))

    def test_brackets_in_interface_code_are_not_slots(self):
        p = self.write("list.tsx", '<input placeholder="Search" aria-label="Search orders" />\n'
                                   "const row = items[index]\n"
                                   "document.querySelector('[data-autofocus]')\n"
                                   '<p className="text-sm">Ships in [weeks]</p>\n')
        self.assertNotIn("slot", checks(run(p)))

    def test_plain_python_is_ignored(self):
        p = self.write("etl.py", 'print("Supercharge everything!")\n')
        self.assertEqual(run(p)["findings"], [])


class MediaCopyTest(TempDirTest):
    """Decks, documents and PDF: the copy half of test_media.py."""

    def test_sloppy_deck(self):
        files = {
            "ppt/slides/slide1.xml": slide(sp("Supercharge Your Growth Strategy", title=True), sp(f"Welcome {SPARKLES}")),
            "ppt/slides/slide2.xml": slide(sp("Agenda", title=True), sp(["Intro", "Analysis"])),
            "ppt/slides/slide3.xml": slide(sp("Thanks!", title=True)),
        }
        p = os.path.join(self.d, "deck.pptx")
        write_zip(p, files)
        found = checks(run(p))
        self.assertIn("hype", found)
        self.assertIn("exclamation", found)

    def test_clean_deck(self):
        for name, slides in (
            ("clean-sv.pptx", [[sp("Ledtiderna i lagret", title=True), sp("Bergström Bygg AB, december 2026", rpr='lang="sv-SE"')],
                               [sp("Leveranstiden har ökat med tre dagar sedan Q2", title=True), sp(["Plockfelen står för hälften av ökningen", "Källa: WMS-export, okt 2026"], rpr='lang="sv-SE"')]]),
            ("clean-en.pptx", [[sp("Lead times in the warehouse", title=True), sp("Bergstrom Construction, December 2026")],
                               [sp("Delivery time has risen by three days since Q2", title=True), sp(["Picking errors account for half of the rise", "Source: WMS export, Oct 2026"])]]),
        ):
            p = os.path.join(self.d, name)
            write_zip(p, {f"ppt/slides/slide{i}.xml": slide(*shapes) for i, shapes in enumerate(slides, 1)})
            self.assertEqual([f for f in run(p)["findings"] if f["tier"] in ("FAIL", "REFLEX")], [], name)

    def test_document(self):
        body = (
            '<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>Background and purpose</w:t></w:r></w:p>'
            '<w:p/><w:p/>'
            f"<w:p><w:r><w:t>In today's fast-paced world we offer a seamless solution {EM} completely revolutionary!</w:t></w:r></w:p>"
            '<w:p><w:r><w:t>Trusted by 10,000+ teams across the region.</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:rPr><w:caps/></w:rPr><w:t>Results And Analysis Of The Data</w:t></w:r></w:p>'
            '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr>'
        )
        p = os.path.join(self.d, "report.docx")
        write_zip(p, {"word/document.xml": f'<w:document xmlns:w="w"><w:body>{body}</w:body></w:document>'})
        found = checks(run(p))
        for c in ["hype", "em-dash", "exclamation", "inflation", "unverified-claim"]:
            self.assertIn(c, found, c)

    def test_table_text_is_scanned(self):
        table = ('<p:graphicFrame><a:graphic><a:graphicData><a:tbl><a:tr><a:tc><a:txBody><a:bodyPr/><a:p><a:r><a:rPr lang="en-US"/>'
                 '<a:t>Seamless support</a:t></a:r></a:p></a:txBody></a:tc></a:tr></a:tbl></a:graphicData></a:graphic></p:graphicFrame>')
        p = os.path.join(self.d, "table.pptx")
        write_zip(p, {"ppt/slides/slide1.xml": slide(sp("Cover", title=True)),
                      "ppt/slides/slide2.xml": slide(sp("Support solves more cases than last year", title=True), table)})
        self.assertIn("hype", checks(run(p)))

    def textbox_docx(self, anchor, box):
        cell = lambda inner: f"<w:tc><w:p>{inner}</w:p></w:tc>"
        bold_header = cell('<w:r><w:rPr><w:b/></w:rPr><w:t>Client</w:t></w:r>')
        textbox = (f'<w:p><w:r><w:t xml:space="preserve">{anchor} </w:t></w:r><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><w:txbxContent>'
                   f'<w:p><w:r><w:t>{box}</w:t></w:r></w:p></w:txbxContent></w:drawing></mc:Choice><mc:Fallback><w:pict><w:txbxContent><w:p><w:r><w:t>{box}</w:t></w:r></w:p>'
                   '</w:txbxContent></w:pict></mc:Fallback></mc:AlternateContent></w:r></w:p>')
        body = f"<w:tbl><w:tr>{bold_header}{cell('')}{cell('')}</w:tr></w:tbl>{textbox}"
        p = os.path.join(self.d, "t.docx")
        write_zip(p, {"word/document.xml": f'<w:document xmlns:w="w" xmlns:mc="mc" xmlns:wps="wps"><w:body>{body}</w:body></w:document>'})
        return [f for f in run(p)["findings"] if f["check"] == "hype"]

    def test_workbook_text(self):
        p = os.path.join(self.d, "kpi.xlsx")
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("xl/sharedStrings.xml", '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                       '<si><t>Region</t></si><si><t>Trusted by 10,000+ teams</t></si><si><t>Revenue</t></si></sst>')
            z.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>')
        found = {f["check"] for f in run(p)["findings"]}
        self.assertIn("unverified-claim", found)
        self.assertNotIn("chat-residue", found)

    def test_docx_text_box_anchor_counted_once(self):
        self.assertEqual(len(self.textbox_docx("Seamless solution in the anchor", "Text in the box")), 1, "anchor text counted once, fallback ignored")

    def test_docx_text_box_text_counted_once(self):
        # a text box sits inside its anchor paragraph; each run belongs to its nearest paragraph, so the box is read once
        self.assertEqual(len(self.textbox_docx("Our offer in the anchor", "Seamless text in the box")), 1)

    @unittest.skipUnless(shutil.which("pdftotext"), "poppler not installed")
    def test_pdf(self):
        p = os.path.join(self.d, "doc.pdf")
        with open(p, "wb") as f:
            f.write(pdf_bytes("Supercharge your workflow (and more)!"))
        found = checks(run(p))
        for c in ["hype", "exclamation"]:
            self.assertIn(c, found, c)


class AuditCopyTest(TempDirTest):
    """Noise and misses found by auditing a real Alster proposal deck: the copy half of test_media.py's AuditFindingsTest."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.dirname(COPYCHECK))
        import copycheck
        cls.cc = copycheck

    def found(self, text, context="slide text"):
        return {c for _, c, _, _ in self.cc.word_findings(text, context)}

    def deck(self, name, paragraphs_per_slide, lang='lang="en-US"'):
        files = {f"ppt/slides/slide{i}.xml": slide(sp(f"Slide {i} states its point", title=True), sp(paras, rpr=lang))
                 for i, paras in enumerate(paragraphs_per_slide, 1)}
        path = os.path.join(self.d, name)
        write_zip(path, files)
        return checks(run(path))

    def test_journey_is_a_ux_term(self):
        self.assertNotIn("hype", self.found("One journey from filter to order, with journey analytics from day one"))
        self.assertIn("hype", self.found("Embark on a journey of transformation"))

    def test_pdf_ligatures_are_letters(self):
        # a stand-in pdftotext that prints a ligature, as poppler does for many embedded fonts
        bin_dir = os.path.join(self.d, "bin")
        os.makedirs(bin_dir)
        fake = os.path.join(bin_dir, "pdftotext")
        with open(fake, "w") as f:
            f.write(f"#!{sys.executable}\nimport sys\n"
                    'sys.stdout.buffer.write("An e\\ufb00ortless setup\\n".encode("utf-8"))\n')
        os.chmod(fake, 0o755)
        p = os.path.join(self.d, "ligature.pdf")
        open(p, "wb").close()
        env = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ.get("PATH", ""))
        self.assertIn("hype", checks(run(p, env=env)))

    def test_bracketed_placeholders(self):
        self.assertIn("slot", self.found("Onboarding from [weeks] to [days]."))
        self.assertIn("slot", self.found("[X] % of errands now self-service."))
        for text in ("See note [1].", "He wrote [sic] twice.", "[Read more](https://alster.se)"):
            self.assertNotIn("slot", self.found(text), text)
        for text in ("items[index]", "querySelector('[data-autofocus]')"):
            self.assertNotIn("slot", self.found(text, "interface text"), text)

    def test_snippet_shows_the_match(self):
        line = "much of the code; people own it." + " " * 30 + "Nordvik   Fifteen years in Sweden and Denmark. [X] % of errands now self-service."
        msgs = [m for _, c, m, _ in self.cc.word_findings(line, "PDF text") if c == "slot"]
        self.assertIn("[X]", msgs[0])

    def test_used_by_needs_a_crowd(self):
        self.assertNotIn("unverified-claim", self.found("Published once and used by the portal, sales and AI agents"))
        self.assertIn("unverified-claim", self.found("Used by 10,000 teams"))
        self.assertIn("unverified-claim", self.found("Trusted by"))

    def test_summary_follows_its_group(self):
        p = self.write("page.html", '<!doctype html><html lang="en"><body>\n' + "\n".join(f"<p>A seamless thing number {i}</p>" for i in range(7)) + "\n</body></html>")
        hype = [f for f in run(p)["findings"] if f["check"] == "hype"]
        self.assertEqual(len(hype), 6)
        self.assertTrue(hype[-1]["message"].startswith("...and 2 more of hype"))
        self.assertIn(", at ", hype[-1]["message"])
        self.assertGreaterEqual(hype[-1]["line"], hype[4]["line"])

    def test_swedish_line_in_english_deck(self):
        en = ["The order is placed within the agreement and the technician gets a delivery time for the spare part in the machine."] * 2
        note = "Lägg in bild på oss / team / jobb här?"
        self.assertIn("mixed-language", self.deck("en.pptx", [en, en, en + [note]]))
        self.assertNotIn("mixed-language", self.deck("en-clean.pptx", [en, en, en + ["Visit our Malmö office on Storgatan 8"]]))
        sv = ["Ordern läggs inom avtalet och teknikern får en leveranstid för reservdelen, så att jobbet blir klart i tid."] * 2
        self.assertNotIn("mixed-language", self.deck("sv.pptx", [sv, sv, sv + ["We look after your machines, so you can focus on your business."]], lang='lang="sv-SE"'))

    def test_swedish_line_in_english_document(self):
        en = "The order is placed within the agreement and the technician gets a delivery time for the spare part in the machine."
        paras = [en] * 4 + ["Fråga Maria om det här är okej att visa."]
        body = "".join(f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>" for t in paras)
        p = os.path.join(self.d, "memo.docx")
        write_zip(p, {"word/document.xml": f'<w:document xmlns:w="w"><w:body>{body}</w:body></w:document>'})
        self.assertIn("mixed-language", checks(run(p)))


class SeparationTest(TempDirTest):
    """Each linter reports its own half: slopcheck the layout, copycheck the words."""

    def test_design_linter_reports_no_copy(self):
        doc = docx(os.path.join(self.d, "statement.docx"), [
            "Here is a draft CEO statement for Q2:",
            f"In today's fast-paced world we unlock seamless growth {EM} not just a report but a revolution!",
            "Onboarding went from [weeks] to [days], and we are trusted by 10,000+ teams.",
            "I can also write a shorter version for the press release if you want one.",
        ])
        page = self.write("hero.html", '<!doctype html><html lang="en"><body><h1>Welcome back, Anna!</h1>'
                                       "<p>Supercharge your workflow. Trusted by 10,000+ teams.</p></body></html>\n")
        for path in (doc, page):
            design = run(path, SLOPCHECK)
            self.assertEqual(checks(design) & COPY_CHECKS, set(), path)
            self.assertNotIn("placeholder", checks(design), "bracket slots are copycheck's")
            self.assertTrue({"hype", "unverified-claim"} <= checks(run(path)), "copycheck sees the same file")
        self.assertIn("chat-residue", checks(run(doc), "FAIL"))

    def test_copy_linter_reports_no_design(self):
        css = self.write("styles.css", ".card { transition: all .3s; box-shadow: 0 0 24px rgba(139, 92, 246, .6); }\n"
                                       ".title { font-weight: 900; background: linear-gradient(90deg, #7c3aed, #2563eb); }\n")
        page = self.write("gradient.html", '<!doctype html><html lang="en"><head><style>'
                                           ".hero { background: linear-gradient(135deg, #7c3aed, #2563eb); transition: all .3s; }"
                                           '</style></head><body><section class="hero bg-gradient-to-r from-purple-600 to-blue-500">'
                                           "<h1>Order history</h1></section></body></html>\n")
        for path in (css, page):
            self.assertIn("ai-gradient", checks(run(path, SLOPCHECK)), "slopcheck sees the gradient")
            self.assertEqual(run(path)["findings"], [], path)
        self.assertEqual(checks(run(os.path.join(HERE, "fixtures", "slop"))) & DESIGN_CHECKS, set())

    def test_design_linter_skips_markdown(self):
        p = self.write("post.md", "Here's a draft:\n\nWe unlock seamless growth " + chr(0x1F680) + "\n\nWant me to make a shorter version?\n")
        self.assertEqual(run(p, SLOPCHECK)["findings"], [])
        self.assertIn("chat-residue", checks(run(p), "FAIL"))

    def test_emoji_tiers(self):
        # an emoji in an interface or a deck is a design FAIL; copycheck only weighs it in text, as house style
        tsx = self.write("a.tsx", f'<button className="focus-visible:ring">Launch {SPARKLES}</button>\n')
        deck = os.path.join(self.d, "e.pptx")
        write_zip(deck, {"ppt/slides/slide1.xml": slide(sp("Order history", title=True), sp(f"Welcome {SPARKLES}"))})
        for path in (tsx, deck):
            self.assertIn("emoji", checks(run(path, SLOPCHECK), "FAIL"), path)
            self.assertNotIn("emoji", checks(run(path)), path)
        md = self.write("post.md", "We passed ISO 27001 this week " + chr(0x1F389) + "\n")
        self.assertIn("emoji-in-text", checks(run(md), "REFLEX"))



class FromTheVerificationTest(unittest.TestCase):
    """Residue in decks and pages, and three false positives found on real files."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_chat_residue_in_a_deck(self):
        p = os.path.join(self.d, "deck.pptx")
        write_zip(p, {
            "ppt/slides/slide1.xml": slide(sp("Here's a draft of the deck:", title=True), sp("Northlight passed ISO 27001 in eleven months.")),
            "ppt/slides/slide2.xml": slide(sp("Next steps", title=True), sp("Want me to make a shorter version of this deck?")),
        })
        residue = [f for f in run(p)["findings"] if f["check"] == "chat-residue"]
        self.assertEqual(len(residue), 2)

    def test_chat_residue_on_a_page(self):
        p = os.path.join(self.d, "page.html")
        with open(p, "w", encoding="utf-8") as f:
            f.write("<main><p>Here's the landing page copy:</p><h1>Fresh sourdough every Saturday</h1>"
                    "<p>Each week a loaf arrives from a Portland bakery.</p></main>\n")
        self.assertIn("chat-residue", checks(run(p), "FAIL"))

    def test_a_clean_page_has_no_residue(self):
        p = os.path.join(self.d, "clean.html")
        with open(p, "w", encoding="utf-8") as f:
            f.write("<nav><a href='/'>Crumb Club</a></nav><main><h1>Fresh sourdough every Saturday</h1>"
                    "<p>Let me know if the bread was not there by nine, and we send a new loaf.</p></main>\n")
        self.assertNotIn("chat-residue", checks(run(p)))

    def test_chosen_by_in_an_agreement_is_not_a_claim(self):
        cc = load_copycheck()
        found = {c for _, c, _, _ in cc.word_findings("Full refund or replacement, chosen by the customer.", "document text")}
        self.assertNotIn("unverified-claim", found)
        found = {c for _, c, _, _ in cc.word_findings("Trusted by 10,000+ teams.", "document text")}
        self.assertIn("unverified-claim", found)

    def test_route_segments_and_glosses_are_not_slots(self):
        cc = load_copycheck()
        for text in ("See /insights/[slug] for the article.", "The term [" + chr(0x7802) + chr(0x773C) + "] means trachoma."):
            self.assertNotIn("slot", {c for _, c, _, _ in cc.word_findings(text, "PDF text")}, text)
        self.assertIn("slot", {c for _, c, _, _ in cc.word_findings("It took [N] months.", "PDF text")})

    def test_a_care_label_in_a_workbook_is_not_copy(self):
        cc = load_copycheck()
        self.assertNotIn("exclamation", {c for _, c, _, _ in cc.word_findings("Wash!", "cell text")})


def load_copycheck():
    import importlib.util
    spec = importlib.util.spec_from_file_location("copycheck", COPYCHECK)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses look their module up here
    spec.loader.exec_module(mod)
    return mod

if __name__ == "__main__":
    unittest.main()
