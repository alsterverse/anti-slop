"""Tests for copycheck_sv, the Swedish copy linter of anti-slop-copy-sv. Run: python3 -m unittest discover tests

The machine-written fixtures are real Claude output from tools/copy-corpus. The clean fixtures are ordinary Swedish
business writing and a story with dialogue, which must not trip the checks. The documents are built the way Word and
the docx library write them. LanguageTest keeps the English and the Swedish linter out of each other's texts.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SCRIPT = os.path.join(ROOT, "skills", "anti-slop-copy-sv", "scripts", "copycheck_sv.py")
ENGLISH = os.path.join(ROOT, "skills", "anti-slop-copy", "scripts", "copycheck.py")
SLOPCHECK = os.path.join(ROOT, "skills", "anti-slop-design", "scripts", "slopcheck.py")
CORPUS = os.path.join(ROOT, "tools", "copy-corpus")
EN_DASH, EM_DASH = chr(0x2013), chr(0x2014)


def run(path, script=SCRIPT, stdin=None):
    args = [sys.executable, "-I", script, path, "--json"] + (["--no-project"] if script == SLOPCHECK else [])
    out = subprocess.run(args, input=stdin, capture_output=True, text=True)
    return json.loads(out.stdout)


def checks(data, tier=None):
    return {f["check"] for f in data["findings"] if tier is None or f["tier"] == tier}


def docx(path, paragraphs):
    """A document as Word and the docx library write it: the main namespace, xml:space on runs, an A4 section."""
    body = "".join(f'<w:p><w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>' for t in paragraphs)
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
           + body + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)
    return path


# sv-linkedin-1-opus in the corpus, shortened
CLAUDE_LINKEDIN = """Här är ett förslag:

---

På måndag börjar jag som ekonomichef på Hallström Bygg.

Det betyder att jag har gjort min sista vecka på Granitberg Entreprenad, efter sex år. Det mesta jag kan om ekonomi i byggbranschen har jag lärt mig där.

Tack till alla kollegor på Granitberg, och särskilt till [namn], som gav mig chansen från början.

Hallström, vi ses på måndag.

---

Inlägget blir mer ditt om du byter ut lärdomarna i andra stycket mot något du faktiskt varit med om. Säg till om du vill ha det kortare, mer formellt eller på engelska.
"""

# sv-memo-1-opus in the corpus, shortened
CLAUDE_MEMO = """Här är ett utkast:

---

**Ämne:** Kundportalen lanseras 14 november i stället

Hej alla,

Vi skjuter upp lanseringen av nya kundportalen två veckor. Det nya datumet är den 14 november.

Det beror på att integrationen mot affärssystemet inte är klar. Portalen hämtar sina data därifrån, så vi lanserar inte förrän integrationen är färdig och testad.

Jag skickar en ny lägesrapport om integrationen [dag/datum].

Hälsningar
[Namn]

---

Hakparenteserna fyller du i själv. Vet du vad som gör att integrationen dröjer kan du lägga till en mening om det.
"""

# ordinary writing by people: a memo that opens with "Här är förslaget", a job ad, a customer reply
BUSINESS = """Här är förslaget till budget för 2027. Styrelsen tar ställning till det på mötet den 12 februari, så synpunkter behöver komma in senast den 5 februari.

Vi föreslår att underhållet av taken på Ekbacken tidigareläggs ett år, eftersom besiktningen i höstas visade fuktskador på två av husen. Kostnaden är beräknad till 1,4 miljoner kronor och tas från underhållsfonden.

Skicka ditt CV och ett personligt brev till rekrytering@bergstrombygg.se senast den 15 januari. Säg till om du vill veta mer om tjänsten, så berättar vi gärna.

Vi har skickat en ny faktura med rätt belopp. Säg till om du vill ha en kopia av kvittot på engelska, så skickar vi den också.
"""

STORY = f"""Ellen gick nerför gräsmattan med skor fulla av mossa. Stenen låg kvar där hon hade lämnat den i somras, mellan januari{EN_DASH}september hade ingen rört den.

{EN_DASH} Är den varm? frågade farmor från trappan.

{EN_DASH} Nej, sa Ellen. Men den är blöt. Jag tror att den har varit i havet.

{EN_DASH} Bra, sa farmor. Då går vi dit tillsammans i morgon innan bussen går.
"""

# a Claude landing page cadence: short sentences and label-colon lines (sv-landing-1-sonnet in the corpus, rewritten)
CADENCE = """Planera dagens körningar. Skicka fraktsedeln direkt från telefonen. Inga papper. Inga samtal.

Så funkar det: du lägger in uppdragen på morgonen. Appen föreslår en ordning. Chauffören ser sin lista direkt.

Fraktsedeln: chauffören fyller i den i telefonen. Mottagaren skriver under på skärmen. Kunden får en kopia.

Status: du ser vad som är lastat och levererat. Du slipper ringa runt. Allt syns på en karta.

Priset: en fast månadsavgift per bil. Inga startkostnader. Ingen bindningstid.

Support: vi svarar på vardagar. Du når oss på telefon och mejl. Vi hjälper dig att komma igång.

Kom igång: lägg in dina bilar. Bjud in chaufförerna. Skicka första fraktsedeln i dag.

Testa: de första trettio dagarna är gratis. Du behöver inget kort. Du kan sluta när du vill.

Resultat: färre samtal till kontoret. Färre borttappade papper. Snabbare fakturering.

Frågor: läs vår hjälpsida. Eller ring oss. Vi finns här för dig.

Säkerhet: allt sparas i Sverige. Du äger dina data. Vi säljer dem aldrig.
"""


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        return p


class ProseTest(TempDirTest):
    def test_chat_residue_fails(self):
        data = run(self.write("post.md", CLAUDE_LINKEDIN))
        residue = [f for f in data["findings"] if f["check"] == "chat-residue"]
        self.assertEqual(len(residue), 2, "the reply at the top and the offer at the end")
        self.assertTrue(all(f["tier"] == "FAIL" for f in residue))

    def test_fill_in_note_is_a_warning(self):
        data = run(self.write("memo.md", CLAUDE_MEMO))
        self.assertIn("fill-in-note", checks(data, "WARN"))
        self.assertIn("chat-residue", checks(data, "FAIL"))

    def test_business_writing_is_not_residue(self):
        found = checks(run(self.write("budget.md", BUSINESS)))
        self.assertFalse(found & {"chat-residue", "fill-in-note", "slot"}, found)

    def test_story_dialogue_and_ranges_are_not_dashes(self):
        found = checks(run(self.write("saga.md", STORY)))
        self.assertNotIn("em-dash", found, "the dialogue dash and a range are Swedish typography")
        found = checks(run(self.write("dash.md", f"Vi flyttar lanseringen {EN_DASH} integrationen är inte klar.\n")))
        self.assertIn("em-dash", found)
        found = checks(run(self.write("em.md", f"Vi flyttar lanseringen{EM_DASH}integrationen är inte klar.\n")))
        self.assertIn("em-dash", found)
        found = checks(run(self.write("intervall.md", f"Totalt estimat: 265 {EN_DASH} 370 timmar, beroende på antalet integrationer.\n")))
        self.assertNotIn("em-dash", found, "a range between figures is typography, not a dash in a sentence")

    def test_slots_are_listed_and_editorial_brackets_are_not(self):
        text = ("Det tog [antal] månader, och bokningarna ökade med [X %] före [lanseringsdatum].\n\n"
                "Citatet lyder: \"Vi visste inte [sic] vad vi gav oss in på\" [red. anm.] och står på sidan [12]. [...]\n")
        slots = [f for f in run(self.write("luckor.md", text))["findings"] if f["check"] == "slot"]
        self.assertEqual(len(slots), 3, [f["message"] for f in slots])

    def test_set_pieces_and_hype(self):
        text = ("Vår plattform är inte bara snabb utan också säker. Den spelar en avgörande roll för kunderna.\n\n"
                "Med vår revolutionerande lösning tar ni verksamheten till nästa nivå.\n\n"
                "Sammanfattningsvis är detta rätt väg för kommunen.\n")
        found = checks(run(self.write("pitch.md", text)), "REFLEX")
        self.assertTrue({"not-just-but", "inflation", "hype", "summary-opener"} <= found, found)

    def test_a_quoted_hype_word_is_a_mention(self):
        q1, q2 = chr(0x201D), chr(0x201D)
        text = f"Hypeord som {q1}banbrytande{q2} och {q1}i världsklass{q2} fanns oftare hos människorna än hos Claude.\n"
        self.assertNotIn("hype", checks(run(self.write("omnamnt.md", text))))
        self.assertIn("hype", checks(run(self.write("bruk.md", "Vår banbrytande plattform i världsklass hjälper kommunen.\n"))))

    def test_ordinary_words_are_not_hype(self):
        text = "Bokningen är enkel och du får svar direkt. Vi är glada över det smidiga samarbetet och ser fram emot spännande projekt.\n"
        self.assertNotIn("hype", checks(run(self.write("vanlig.md", text))))

    def test_translated_loans_warn(self):
        text = ("Vi släpper verktyget som öppen källkod i dag, och tidsfristen för synpunkter är fredag. "
                "Ta en säkerhetskopia innan du uppdaterar.\n")
        found = [f for f in run(self.write("forsvenskat.md", text))["findings"] if f["check"] == "translated-loan"]
        self.assertEqual(len(found), 3, [f["message"] for f in found])
        self.assertTrue(all(f["tier"] == "WARN" for f in found))
        loans = "Vi släpper verktyget som open source i dag, och deadline för synpunkter är fredag. Ta en backup innan du uppdaterar.\n"
        self.assertNotIn("translated-loan", checks(run(self.write("lan.md", loans))))
        q = chr(0x201D)
        self.assertNotIn("translated-loan", checks(run(self.write("omnamnt.md", f"Ingen i branschen säger {q}öppen källkod{q} längre.\n"))))

    def test_backup_in_an_interface_is_the_system_word(self):
        p = self.write("Settings.tsx", '<button type="button">Säkerhetskopiera nu</button>\n<p>Senaste säkerhetskopian togs i går.</p>\n')
        self.assertNotIn("translated-loan", checks(run(p)))

    def test_cadence_warns(self):
        self.assertIn("rhythm", checks(run(self.write("start.md", CADENCE)), "WARN"))
        self.assertNotIn("rhythm", checks(run(self.write("budget.md", BUSINESS * 2))))

    def test_stdin(self):
        data = run("-", stdin=CLAUDE_LINKEDIN)
        self.assertIn("chat-residue", checks(data, "FAIL"))

    def test_residue_cannot_be_waived(self):
        text = "<!-- slop-ignore: chat-residue kunden bad om det -->\n\n" + CLAUDE_LINKEDIN
        self.assertIn("chat-residue", checks(run(self.write("waived.md", text)), "FAIL"))

    def test_house_style_can_be_waived_with_a_reason(self):
        text = "Välkommen till vårt nya kontor i Umeå, vi ses på fredag!\n\n<!-- slop-ignore: exclamation kundens tonmanual använder dem -->\n"
        self.assertNotIn("exclamation", checks(run(self.write("ok.md", text))))
        text = "Välkommen till vårt nya kontor i Umeå, vi ses på fredag!\n\n<!-- slop-ignore: exclamation ok -->\n"
        self.assertIn("waiver-without-reason", checks(run(self.write("kort.md", text))))

    def test_emoji_in_text(self):
        text = "Vi klarade ISO 27001 i veckan och vill tacka hela teamet " + chr(0x1F389) + "\n"
        self.assertIn("emoji-in-text", checks(run(self.write("inlagg.md", text)), "REFLEX"))

    def test_english_note_in_swedish_text(self):
        sv = "Vi skjuter upp lanseringen av kundportalen till den 14 november, eftersom integrationen mot affärssystemet inte är klar och vi vill hinna testa den ordentligt med kunderna."
        text = "\n\n".join([sv] * 6 + ["Check with Maria if this is the right date for the customers."]) + "\n"
        self.assertIn("mixed-language", checks(run(self.write("blandat.md", text)), "WARN"))
        text = "\n\n".join([sv] * 6 + ["Kontakta Anna Berg på Nordvik Energi AB om datumet."]) + "\n"
        self.assertNotIn("mixed-language", checks(run(self.write("rent.md", text))))
        # found in real decks: an English sign-off, a quoted client slogan, an English source with its URL
        for line in ("At your service",
                     "Nordvik lovar redan i dag \"We look after your machines, so you can focus on your business\" till sina kunder.",
                     "4. The Kitten In The Ceiling (Above the Law). https://abovethelaw.com/2015/kitten"):
            text = "\n\n".join([sv] * 6 + [line]) + "\n"
            self.assertNotIn("mixed-language", checks(run(self.write("ok.md", text))), line)


class DocumentTest(TempDirTest):
    def test_docx_residue(self):
        p = docx(os.path.join(self.d, "vd-ord.docx"), [
            "Här är ett utkast till VD-ordet för andra kvartalet:",
            "Hyresintäkterna steg till 18,6 miljoner kronor från 17,1 miljoner ett år tidigare, och uthyrningsgraden nådde 94,2 procent.",
            "Vill du att jag skriver en kortare version till pressmeddelandet också?",
        ])
        residue = [f for f in run(p)["findings"] if f["check"] == "chat-residue"]
        self.assertEqual({f["line"] for f in residue}, {1, 3})

    def test_clean_swedish_document(self):
        p = docx(os.path.join(self.d, "avtal.docx"), [
            "Avsiktsförklaring",
            "Parterna avser att ingå ett avtal om förvärv av aktier i Bolaget till ett pris av 1 250 kronor per aktie.",
            "Denna avsiktsförklaring har upprättats i två likalydande exemplar, av vilka parterna har tagit var sitt.",
        ])
        self.assertEqual([f for f in run(p)["findings"] if f["tier"] in ("FAIL", "REFLEX")], [])

    def test_ui_text(self):
        page = self.write("start.html", '<!doctype html><html lang="sv"><body><h1>Välkommen tillbaka, Anna!</h1>'
                                        '<input placeholder="Sök efter vad som helst..."><p>Vi lagar cyklar på Södermalm och du får tillbaka den samma dag.</p></body></html>\n')
        found = checks(run(page))
        self.assertTrue({"greeting", "wordy-placeholder", "exclamation"} <= found, found)


class LanguageTest(TempDirTest):
    """Each text is checked by exactly one of the two copy linters; the other says it did not check it."""

    def test_swedish_text_is_not_checked_by_the_english_linter(self):
        p = self.write("post.md", CLAUDE_LINKEDIN)
        self.assertEqual(checks(run(p, ENGLISH)), {"other-language"})
        self.assertIn("chat-residue", checks(run(p)))

    def test_english_text_is_not_checked_by_the_swedish_linter(self):
        p = self.write("post.md", "Here's a draft:\n\nWe passed ISO 27001 this week, after eleven months of work.\n\nWant me to make a shorter version?\n")
        self.assertEqual(checks(run(p)), {"other-language"})
        self.assertIn("chat-residue", checks(run(p, ENGLISH)))

    def test_english_deck_with_a_swedish_city_is_english(self):
        p = self.write("ok.md", "Visit our Malmö office on Storgatan 8 and meet the team that runs the service desk.\n")
        self.assertEqual(checks(run(p)), {"other-language"})

    def test_both_linters_decide_language_the_same_way(self):
        import ast
        def source(path):
            tree = ast.parse(open(path, encoding="utf-8").read())
            fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "language")
            fn.body = [n for n in fn.body if not (isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant))]
            return ast.dump(fn)
        self.assertEqual(source(SCRIPT), source(ENGLISH), "language() must be identical in copycheck.py and copycheck_sv.py")
        for path in (SCRIPT, ENGLISH):
            text = open(path, encoding="utf-8").read()
            for name in ("SV_FUNCTION", "EN_FUNCTION"):
                line = next(l for l in text.splitlines() if l.startswith(name + " = "))
                self.assertIn(line, open(SCRIPT if path == ENGLISH else ENGLISH, encoding="utf-8").read())

    def test_design_linter_reports_no_swedish_copy(self):
        p = docx(os.path.join(self.d, "vd.docx"), [
            "Här är ett utkast till VD-ordet:",
            f"Vår revolutionerande plattform är inte bara snabb utan också säker {EN_DASH} betrodd av 10 000+ kunder!",
            "Vill du att jag skriver en kortare version?",
        ])
        sys.path.insert(0, HERE)
        from test_copy import COPY_CHECKS
        self.assertEqual(checks(run(p, SLOPCHECK)) & COPY_CHECKS, set())
        self.assertTrue({"chat-residue", "hype", "not-just-but", "em-dash", "exclamation", "unverified-claim"} <= checks(run(p)))


@unittest.skipUnless(os.path.exists(os.path.join(CORPUS, "config", "ai-corpus.jsonl")), "copy corpus not present")
class CorpusCalibrationTest(unittest.TestCase):
    """The committed Swedish Claude texts keep their measured rates; the local Swedish human baseline, when present, stays clean."""

    def rate(self, texts, check, tier=None):
        tmp = tempfile.mkdtemp()
        hits = 0
        for i, text in enumerate(texts):
            p = os.path.join(tmp, f"t{i}.txt")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            hits += check in checks(run(p), tier)
        return hits / max(1, len(texts))

    def test_claude_texts(self):
        with open(os.path.join(CORPUS, "config", "ai-corpus.jsonl"), encoding="utf-8") as fh:
            texts = [r["text"] for r in map(json.loads, fh) if r["id"].startswith("sv-")]
        self.assertGreaterEqual(len(texts), 50)
        self.assertGreater(self.rate(texts, "chat-residue", "FAIL"), 0.35, "chat residue in more than 35 % of the Swedish Claude texts (measured 44 %)")

    @unittest.skipUnless(os.path.isdir(os.path.join(CORPUS, "human", "text")), "human baseline is local only")
    def test_human_texts(self):
        texts = []
        for f in sorted(glob.glob(os.path.join(CORPUS, "human", "text", "*-sv-*.txt"))):
            with open(f, encoding="utf-8") as fh:
                texts.append(fh.read().split("\n---\n", 1)[1])
        self.assertGreaterEqual(len(texts), 40)
        for check in ("chat-residue", "fill-in-note", "slot", "summary-opener", "inflation", "rhythm"):
            self.assertEqual(self.rate(texts, check), 0, f"{check} fired on a human text")


if __name__ == "__main__":
    unittest.main()
