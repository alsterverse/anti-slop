"""Smoke tests for slopcheck, the design linter. Run: python3 -m unittest discover tests

The copy checks it used to run (hype, greeting, unverified-claim, exclamation and the rest) are copycheck's now,
tested in test_copy.py and test_copy_prose.py."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "anti-slop-design", "scripts", "slopcheck.py")


def run(*paths, extra=()):
    out = subprocess.run([sys.executable, "-I", SCRIPT, *paths, "--json", *extra], capture_output=True, text=True)
    return out.returncode, json.loads(out.stdout)


class SlopcheckTest(unittest.TestCase):
    def test_slop_fixtures_are_caught(self):
        code, data = run(os.path.join(HERE, "fixtures", "slop"))
        self.assertEqual(code, 1)
        found = {f["check"] for f in data["findings"]}
        expected = {
            "ai-gradient", "gradient-text", "transition-all", "tracked-caps", "blur-blob",
            "colored-shadow", "hover-lift", "looping-motion", "heavy-weight", "off-grid",
            "italic-word", "arrow-link", "placeholder-media", "eyebrow",
            "glow", "layout-animation", "overflow-hidden", "focus-visible", "reduced-motion",
        }
        self.assertTrue(expected <= found, f"missing: {sorted(expected - found)}")

    def test_emoji_is_caught(self):
        # written at runtime so the repo itself holds no emoji
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.tsx")
            with open(p, "w", encoding="utf-8") as f:
                f.write('<button className="focus-visible:ring">Launch ' + chr(0x1F680) + '</button>\n'
                        'const items = [{ icon: "' + chr(0x2728) + '", label: "New" }]\n')
            _, data = run(p)
            self.assertEqual(sum(1 for f in data["findings"] if f["check"] == "emoji"), 2)

    def test_clean_fixture_passes(self):
        code, data = run(os.path.join(HERE, "fixtures", "clean"))
        blocking = [f for f in data["findings"] if f["tier"] in ("FAIL", "REFLEX")]
        self.assertEqual(blocking, [], blocking)
        self.assertEqual(code, 0)

    def test_waivers(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.tsx")
            with open(p, "w") as f:
                f.write('// slop-ignore: hover-lift the product photo grid zooms by design\n'
                        '<div className="hover:scale-105 focus-visible:ring" />\n'
                        '<div className="transition-all" /> {/* slop-ignore: transition-all because reasons here */}\n')
            _, data = run(p)
            checks = [f["check"] for f in data["findings"]]
            self.assertNotIn("hover-lift", checks)
            self.assertIn("transition-all", checks, "floor checks must not be waivable")

    def test_short_waiver_reason_is_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.tsx")
            with open(p, "w") as f:
                f.write('// slop-ignore: hover-lift ok\n<div className="hover:scale-105 focus-visible:ring" />\n')
            _, data = run(p)
            self.assertIn("waiver-without-reason", [f["check"] for f in data["findings"]])

    def lint_text(self, name, text):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, name)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
            return run(p)[1]

    def test_line_waiver_cannot_silence_floor_and_needs_reason(self):
        data = self.lint_text("a.tsx", '<b className="bg-clip-text focus-visible:ring" /> {/* slop-ignore-line: gradient-text logo uses it on purpose */}\n'
                                       '<b className="hover:scale-105" /> {/* slop-ignore-line: hover-lift */}\n')
        checks = [f["check"] for f in data["findings"]]
        self.assertIn("gradient-text", checks)
        self.assertIn("waiver-without-reason", checks)

    def test_css_floor_checks(self):
        data = self.lint_text("a.css", ".label { font-variant: small-caps; }\n"
                                       ".icon { filter: drop-shadow(0 0 8px #8b5cf6); }\n"
                                       ".title { color: #123456; font-family: 'Inter', sans-serif; }\n"
                                       ":root { --ink: #123456; }\n")
        found = {(f["tier"], f["check"]) for f in data["findings"]}
        for item in [("FAIL", "tracked-caps"), ("FAIL", "glow"), ("FAIL", "literal-color"), ("FAIL", "literal-font")]:
            self.assertIn(item, found)
        self.assertEqual(sum(1 for f in data["findings"] if f["check"] == "literal-color"), 1, "token declarations are not literals")

    def test_reduced_motion_from_tailwind_animation(self):
        data = self.lint_text("a.tsx", '<div className="animate-fade-in focus-visible:ring" />\n')
        self.assertIn("reduced-motion", [f["check"] for f in data["findings"]])
        data = self.lint_text("b.tsx", '<div className="animate-fade-in motion-reduce:animate-none focus-visible:ring" />\n')
        self.assertNotIn("reduced-motion", [f["check"] for f in data["findings"]])

    def test_mock_data_in_the_interface(self):
        data = self.lint_text("a.tsx", '<p className="focus-visible:ring">John Doe, Acme</p>\n')
        self.assertIn("placeholder", [f["check"] for f in data["findings"]])
        # a bracketed slot in interface code is code, and slots in copy are copycheck's
        data = self.lint_text("b.tsx", '<p className="focus-visible:ring">Onboarding takes [weeks]</p>\nconst x = items[index]\n')
        self.assertNotIn("placeholder", [f["check"] for f in data["findings"]])


if __name__ == "__main__":
    unittest.main()
