"""copycheck on prose: chat residue, fill-in notes, the older models' set pieces, the cadence of generated text.

The machine-written fixtures are excerpts of real Claude output from tools/copy-corpus. The human fixtures are
public-domain text (Beatrix Potter, 1902) and ordinary business writing that must not trip the checks.
copycheck is English only, so every fixture and the corpus calibration are English.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SCRIPT = os.path.join(ROOT, "skills", "anti-slop-copy", "scripts", "copycheck.py")
CORPUS = os.path.join(ROOT, "tools", "copy-corpus")


def run(path, stdin=None):
    out = subprocess.run([sys.executable, "-I", SCRIPT, path, "--json"], input=stdin, capture_output=True, text=True)
    return json.loads(out.stdout)


def checks(data, tier=None):
    return {f["check"] for f in data["findings"] if tier is None or f["tier"] == tier}


CLAUDE_LINKEDIN = """Here's a draft:

---

Northlight Data is now ISO 27001 certified.

It took us [11] months to be able to write that sentence.

With 40 people, we don't have a separate security department to hand this kind of thing to, so everyone took part.

A big thank you to [Name], who led the project from start to finish.

---

Want me to make a shorter version, or one with more personality?
"""

CLAUDE_MEMO = """**Subject:** Customer portal launch moved to November 14

Hi all,

We're moving the launch of the new customer portal two weeks, from October 31 to November 14.

[Name] is leading the integration work. I'll send a status update on [date]. If anything changes before then, you'll hear it from me first.

Thanks,
[Your name]

---

I assumed the original date was October 31, since the new date is two weeks later. Correct that if it's wrong, and fill in the bracketed parts before you send it.
"""

PETER_RABBIT = """Once upon a time there were four little Rabbits, and their names were Flopsy, Mopsy, Cotton-tail, and Peter.

They lived with their Mother in a sand-bank, underneath the root of a very big fir-tree.

'Now my dears,' said old Mrs. Rabbit one morning, 'you may go into the fields or down the lane, but don't go into Mr. McGregor's garden: your Father had an accident there; he was put in a pie by Mrs. McGregor.'

'Now run along, and don't get into mischief. I am going out.'

Then old Mrs. Rabbit took a basket and her umbrella, and went through the wood to the baker's. She bought a loaf of brown bread and five currant buns.

Flopsy, Mopsy, and Cottontail, who were good little bunnies, went down the lane to gather blackberries: But Peter, who was very naughty, ran straight away to Mr. McGregor's garden, and squeezed under the gate!
"""

HUMAN_EMAIL = """Hi Sam,

Thanks for writing, and sorry the shoes arrived in the wrong size. That one is on us.

Here's what we have done: a pair in size 9 left our warehouse this morning by express courier, and it will reach you on Friday. Keep the size 11 pair until the new ones arrive, then send it back with the label in the box.

Let me know if you would rather have a refund instead, and I will sort it out today.

Best,
Maria, Stride Box
"""

HUMAN_MEMO = """Here are the options we considered for the portal launch.

We can keep the date and launch without the ERP link, or we can move the launch two weeks and launch with it.
"""

OLD_MODEL_ESSAY = """In today's fast-paced world, smartphones play a pivotal role in the lives of students. They are not just tools for communication but also gateways to learning.

Schools must navigate this landscape with care, fostering an environment where technology can showcase its benefits. This underscores the importance of a balanced policy.

In conclusion, a thoughtful approach serves as a testament to the value of education.
"""

CLAUDE_CADENCE = """Routewise is for small trucking companies. You add the day's orders. The app plans each route: stops, times and loads in one view. Drivers see their stops on their phones.

Plan tomorrow: type in the orders or import them from a spreadsheet, and the stops come out in order for each truck.

Send each driver their day: every stop shows the address, a contact name and notes such as the gate code.

Get notes back: the receiver signs on the driver's phone, and the signed note goes to your office.

Invoice the same day: no one has to search the cab for a missing slip. You save an hour. Your customers see it. The office stays calm.

Start with one truck: connect it in ten minutes and add the rest when the first week has gone well.

Pricing is per truck per month. There is no setup fee. You can stop at any time, and your delivery notes stay yours to export.
"""

LONG_PROSE = """We moved the launch of the customer portal to the fourteenth of November because the connection to the business system is not finished, and we would rather open a portal that shows the right stock levels than one that shows yesterday's.

The integration team found that the order numbers in the old system are reused after a year, which means that a customer who looks at an order from last spring may see somebody else's delivery, and that has to be fixed before anyone outside the company logs in.

Until the new date the support team keeps answering order questions by phone and email as before, and the two weeks give them time to try the portal with five of the largest customers, who have agreed to report anything that looks wrong.

The marketing team will hold the newsletter that announces the portal until the week of the launch, and the sales team can tell customers that the date has moved without giving a reason beyond the integration, which is the truth.

We will meet again on the seventh to decide whether the fourteenth still holds, and if the integration is ready earlier we will not move the date forward, because the customers have already planned their training around it.
"""


class ProseTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def test_chat_residue_fails(self):
        data = run(self.write("post.md", CLAUDE_LINKEDIN))
        residue = [f for f in data["findings"] if f["check"] == "chat-residue"]
        self.assertEqual(len(residue), 2, "the opener and the closing offer")
        self.assertTrue(all(f["tier"] == "FAIL" for f in residue))
        self.assertIn("slot", checks(data, "WARN"))

    def test_fill_in_note_is_a_warning(self):
        data = run(self.write("memo.md", CLAUDE_MEMO))
        self.assertIn("fill-in-note", checks(data, "WARN"))
        self.assertNotIn("chat-residue", checks(data))
        self.assertIn("slot", checks(data))

    def test_stdin(self):
        data = run("-", stdin=CLAUDE_LINKEDIN)
        self.assertIn("chat-residue", checks(data, "FAIL"))
        self.assertEqual(data["files"], 1)

    def test_public_domain_story_is_clean(self):
        found = checks(run(self.write("peter.txt", PETER_RABBIT)))
        for check in ("chat-residue", "fill-in-note", "rhythm", "ai-words", "not-just-but", "inflation", "summary-opener", "slot"):
            self.assertNotIn(check, found)

    def test_business_writing_is_not_residue(self):
        for name, text in (("email.txt", HUMAN_EMAIL), ("memo.md", HUMAN_MEMO), ("long.md", LONG_PROSE)):
            found = checks(run(self.write(name, text)))
            self.assertNotIn("chat-residue", found, name)
            self.assertNotIn("fill-in-note", found, name)
            self.assertNotIn("rhythm", found, name)

    def test_older_model_set_pieces(self):
        found = checks(run(self.write("essay.md", OLD_MODEL_ESSAY)), "REFLEX")
        for check in ("not-just-but", "inflation", "summary-opener", "ai-words", "hype"):
            self.assertIn(check, found)

    def test_two_ai_words_are_not_a_pattern(self):
        found = checks(run(self.write("two.md", "The landscape changed, and we had to navigate it with a smaller team than before.\n")))
        self.assertNotIn("ai-words", found)

    def test_cadence_warns(self):
        data = run(self.write("home.md", CLAUDE_CADENCE))
        self.assertIn("rhythm", checks(data, "WARN"))

    def test_markdown_is_read_only_when_named(self):
        self.write("README.md", CLAUDE_LINKEDIN)
        data = run(self.d)
        self.assertEqual(data["files"], 0, "a folder walk leaves Markdown alone")

    def test_task_list_and_links_are_not_placeholders(self):
        text = "Before launch:\n\n- [x] Check the order numbers\n- [ ] Train support\n\nSee [the plan](https://example.com/plan) for dates.\n"
        self.assertNotIn("slot", checks(run(self.write("todo.md", text))))

    def test_editorial_brackets_are_not_placeholders(self):
        text = "The contact was [email protected] and the minutes say the name was [redacted] at the time of the complaint.\n"
        self.assertNotIn("slot", checks(run(self.write("note.txt", text))))

    def test_every_slot_is_listed_and_never_filled_with_invented_data(self):
        text = ("It took [N] months, and bookings rose by [X %] before [launch date].\n\n"
                "[What the factory will make and what it means for capacity and costs.]\n\n"
                "See section [3] and the scan marker [Pg 25].\n")
        slots = [f for f in run(self.write("slots.md", text))["findings"] if f["check"] == "slot"]
        self.assertEqual(len(slots), 4, "[N], [X %], [launch date] and the sentence slot; not [3] or [Pg 25]")
        self.assertTrue(all("Plausible" not in f["fix"] for f in slots), "text is never told to invent data")

    def test_emoji_in_text_is_house_style(self):
        text = "We passed ISO 27001 this week " + chr(0x1F389) + "\n\n<!-- slop-ignore: emoji-in-text the client's tone of voice guide uses one emoji per post -->\n"
        found = run(self.write("post.md", text))
        self.assertNotIn("emoji-in-text", checks(found), "a text file may waive emoji with a reason")
        found = run(self.write("post2.md", "We passed ISO 27001 this week " + chr(0x1F389) + "\n"))
        self.assertIn("emoji-in-text", checks(found, "REFLEX"))

    def test_dash_fix_does_not_suggest_a_colon(self):
        data = run(self.write("dash.md", "We moved the launch " + chr(0x2014) + " the integration is not done.\n"))
        fixes = [f["fix"] for f in data["findings"] if f["check"] == "em-dash"]
        self.assertTrue(fixes and "colon" not in fixes[0])

    def test_docx_residue(self):
        para = lambda t: f'<w:p><w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>'
        body = "".join(para(t) for t in [
            "Here is a draft CEO statement for Q2:",
            "Rental income rose to 18.6 million dollars from 17.1 million a year earlier, and occupancy reached 94.2 percent.",
            "I can also write a shorter version for the press release if you want one.",
        ])
        xml = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
               + body + "</w:body></w:document>")
        p = os.path.join(self.d, "ceo.docx")
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("word/document.xml", xml)
        residue = [f for f in run(p)["findings"] if f["check"] == "chat-residue"]
        self.assertEqual({f["line"] for f in residue}, {1, 3})

    def test_residue_cannot_be_waived(self):
        text = "<!-- slop-ignore: chat-residue the client asked for it -->\n\n" + CLAUDE_LINKEDIN
        self.assertIn("chat-residue", checks(run(self.write("waived.md", text)), "FAIL"))


@unittest.skipUnless(os.path.exists(os.path.join(CORPUS, "config", "ai-corpus.jsonl")), "copy corpus not present")
class CorpusCalibrationTest(unittest.TestCase):
    """The committed English Claude texts keep their measured rates; the local English human baseline, when present, stays clean."""

    @staticmethod
    def english(name):
        return "-en-" in name or name.startswith("en-")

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
            rows = [json.loads(line) for line in fh]
        texts = [r["text"] for r in rows if self.english(r["id"])]
        self.assertGreaterEqual(len(texts), 50)
        self.assertGreater(self.rate(texts, "chat-residue", "FAIL"), 0.30, "chat residue in at least 30 % of the English Claude texts (measured 37 %)")

    @unittest.skipUnless(os.path.isdir(os.path.join(CORPUS, "human", "text")), "human baseline is local only")
    def test_human_texts(self):
        texts = []
        for f in sorted(glob.glob(os.path.join(CORPUS, "human", "text", "*.txt"))):
            if not self.english(os.path.basename(f)):
                continue
            with open(f, encoding="utf-8") as fh:
                texts.append(fh.read().split("\n---\n", 1)[1])
        self.assertGreaterEqual(len(texts), 40)
        for check in ("chat-residue", "fill-in-note", "summary-opener", "inflation"):
            self.assertEqual(self.rate(texts, check), 0, f"{check} fired on a human text")
        self.assertLess(self.rate(texts, "rhythm"), 0.05)


if __name__ == "__main__":
    unittest.main()
