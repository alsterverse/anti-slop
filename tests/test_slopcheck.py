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

    def write(self, d, name, text):
        path = os.path.join(d, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def found(self, path, check):
        _, data = run(path)
        return sum(1 for f in data["findings"] if f["check"] == check)

    def test_zoom_disabled(self):
        with tempfile.TemporaryDirectory() as d:
            html = self.write(d, "index.html", '<!doctype html><html lang="sv"><head>\n'
                              '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">\n</head></html>\n')
            nxt = self.write(d, "layout.tsx", 'import type { Viewport } from "next"\n'
                             'export const viewport: Viewport = { width: "device-width", initialScale: 1, maximumScale: 1 }\n')
            ok = self.write(d, "ok.html", '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">\n')
            self.assertEqual(self.found(html, "zoom-disabled"), 1)
            self.assertEqual(self.found(nxt, "zoom-disabled"), 1)
            self.assertEqual(self.found(ok, "zoom-disabled"), 0)

    def test_break_all(self):
        with tempfile.TemporaryDirectory() as d:
            css = self.write(d, "site.css", ".article p { word-break: break-all; }\n.commit-hash code { word-break: break-all; }\n"
                             ".url { overflow-wrap: anywhere; }\n")
            tw = self.write(d, "Card.tsx", 'export const Card = () => <p className="text-sm break-all">{text}</p>\n')
            # break-all on URLs, IDs, code and links is how real tools wrap them; those are left alone
            ok = self.write(d, "Row.tsx", 'export const Row = ({ item }) => (\n  <td>\n'
                            '    <span className="break-all font-mono text-xs">{item.url}</span>\n'
                            '    <p className="mt-2 break-all rounded-xl font-mono">{state.token}</p>\n  </td>\n)\n')
            links = self.write(d, "chat.css", ".bubble a { word-break: break-all; }\n#info { word-break: break-all; }\n")
            self.assertEqual(self.found(css, "break-all"), 1)
            self.assertEqual(self.found(tw, "break-all"), 1)
            self.assertEqual(self.found(ok, "break-all"), 0)
            self.assertEqual(self.found(links, "break-all"), 0)

    def test_map_attribution(self):
        with tempfile.TemporaryDirectory() as d:
            off = self.write(d, "map.ts", 'import maplibregl from "maplibre-gl"\n'
                             'const map = new maplibregl.Map({ container: "map", style: STYLE_URL, center: [18.07, 59.33], zoom: 11, attributionControl: false })\n')
            back = self.write(d, "map2.ts", 'import maplibregl from "maplibre-gl"\n'
                              'const map = new maplibregl.Map({ container: "map", style: STYLE_URL, attributionControl: false })\n'
                              'map.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-right")\n')
            leaflet = self.write(d, "plan.js", 'import L from "leaflet"\nconst map = L.map("map", { attributionControl: false }).setView([57.7, 11.97], 13)\n')
            css = self.write(d, "map.css", ".maplibregl-ctrl-attrib { display: none; }\n")
            other = self.write(d, "chart.ts", 'const options = { legend: { attribution: false } }\n')
            self.assertEqual(self.found(off, "map-attribution"), 1)
            self.assertEqual(self.found(back, "map-attribution"), 0)
            self.assertEqual(self.found(leaflet, "map-attribution"), 1)
            self.assertEqual(self.found(css, "map-attribution"), 1)
            self.assertEqual(self.found(other, "map-attribution"), 0)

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
