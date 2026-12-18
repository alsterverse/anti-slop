"""Tests for the anti-slop hooks. Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GATE = os.path.join(ROOT, "hooks", "anti_slop_gate.py")
LINT = os.path.join(ROOT, "hooks", "anti_slop_lint.py")
SLOP_LINE = '      <div className="transition-all p-4">x</div>'
CLEAN_LINE = '      <p className="text-[var(--color-ink)]">Fine</p>'


def hook(script, payload, on=True):
    env = {k: v for k, v in os.environ.items() if k != "ANTI_SLOP_HOOKS"}
    if on:
        env["ANTI_SLOP_HOOKS"] = "on"
    out = subprocess.run([sys.executable, script], input=json.dumps(payload), capture_output=True, text=True, env=env)
    return out.returncode, (json.loads(out.stdout) if out.stdout.strip() else None)


class HookTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        d = self.dir.name
        self.page = os.path.join(d, "Page.tsx")
        with open(self.page, "w") as f:
            f.write("export const P = () => (\n  <main>\n" + SLOP_LINE + "\n" + CLEAN_LINE + "\n  </main>\n);\n")
        self.no_skill = os.path.join(d, "a.jsonl")
        self.with_skill = os.path.join(d, "b.jsonl")
        with open(self.no_skill, "w") as f:
            f.write('{"type":"user","message":"bygg"}\n')
        with open(self.with_skill, "w") as f:
            f.write('{"message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"anti-slop:anti-slop-design"}}]}}\n')

    def tearDown(self):
        self.dir.cleanup()

    def gate(self, path, transcript):
        return hook(GATE, {"tool_name": "Write", "tool_input": {"file_path": path}, "transcript_path": transcript, "cwd": self.dir.name})

    def test_gate_denies_ui_write_without_skill(self):
        code, out = self.gate(self.page, self.no_skill)
        self.assertEqual(code, 0)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        reason = out["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn('skill: "anti-slop-design"', reason)
        self.assertIn("is not loaded in this session", reason)

    def transcript(self, name, line):
        path = os.path.join(self.dir.name, name)
        with open(path, "w") as f:
            f.write(line + "\n")
        return path

    def test_gate_is_opened_only_by_the_design_skill(self):
        skill = '{"message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"%s"}}]}}'
        for name in ("anti-slop-design", "anti-slop:anti-slop-design"):
            self.assertIsNone(self.gate(self.page, self.transcript(name + ".jsonl", skill % name))[1], name)
        # the copy skill, and the names from before the split, do not open it
        for name in ("anti-slop-copy", "anti-slop:anti-slop-copy", "anti-slop-copy-sv", "anti-slop:anti-slop-copy-sv", "anti-slop-writing", "anti-slop:anti-slop-writing", "anti-slop", "anti-slop:anti-slop"):
            _, out = self.gate(self.page, self.transcript(name + ".jsonl", skill % name))
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny", name)
        command = self.transcript("command.jsonl", '{"type":"user","message":"<command-name>/anti-slop-design</command-name>"}')
        self.assertIsNone(self.gate(self.page, command)[1])
        marker = self.transcript("marker.jsonl", '{"type":"user","message":"Generated UI fails in the same predictable ways."}')
        self.assertIsNone(self.gate(self.page, marker)[1])

    def test_gate_passes_with_skill_non_ui_and_opt_out(self):
        self.assertIsNone(self.gate(self.page, self.with_skill)[1])
        self.assertIsNone(self.gate(os.path.join(self.dir.name, "api.ts"), self.no_skill)[1])
        open(os.path.join(self.dir.name, ".anti-slop-off"), "w").close()
        self.assertIsNone(self.gate(self.page, self.no_skill)[1])

    def test_hooks_are_off_until_switched_on(self):
        write = {"tool_name": "Write", "tool_input": {"file_path": self.page}, "transcript_path": self.no_skill, "cwd": self.dir.name}
        self.assertEqual(hook(GATE, write, on=False), (0, None))
        self.assertEqual(hook(LINT, write, on=False), (0, None))
        open(os.path.join(self.dir.name, ".anti-slop-on"), "w").close()
        self.assertEqual(hook(GATE, write, on=False)[1]["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(hook(LINT, write, on=False)[1]["decision"], "block")
        open(os.path.join(self.dir.name, ".anti-slop-off"), "w").close()
        self.assertEqual(hook(GATE, write, on=False), (0, None))

    def test_hook_commands_start_no_python_when_off(self):
        # the commands in hooks.json, run the way Claude Code runs them: through bash, with the plugin root set
        with open(os.path.join(ROOT, "hooks", "hooks.json")) as f:
            commands = [e["hooks"][0]["command"] for event in json.load(f)["hooks"].values() for e in event]
        write = json.dumps({"tool_name": "Write", "tool_input": {"file_path": self.page}, "transcript_path": self.no_skill, "cwd": self.dir.name})
        base = {k: v for k, v in os.environ.items() if k != "ANTI_SLOP_HOOKS"}
        base.update(CLAUDE_PLUGIN_ROOT=ROOT, CLAUDE_PROJECT_DIR=self.dir.name)
        for command in commands:
            run = lambda env: subprocess.run(["/bin/bash", "-c", command], input=write, capture_output=True, text=True, env=env)
            off = run(base)
            self.assertEqual((off.returncode, off.stdout, off.stderr), (0, "", ""), command)
            no_python = run({**base, "ANTI_SLOP_HOOKS": "on", "PATH": self.dir.name})
            self.assertEqual((no_python.returncode, no_python.stdout), (0, ""), command)
            on = run({**base, "ANTI_SLOP_HOOKS": "on"})
            self.assertEqual(on.returncode, 0, on.stderr)
            self.assertIn('"deny"' if "gate" in command else '"block"', on.stdout, command)

    def test_lint_reports_floor_on_write(self):
        _, out = hook(LINT, {"tool_name": "Write", "tool_input": {"file_path": self.page}, "cwd": self.dir.name})
        self.assertEqual(out["decision"], "block")
        self.assertIn("transition-all", out["reason"])
        self.assertIn("floor violations in Page.tsx", out["reason"])
        self.assertIn("- line 3, transition-all", out["reason"])

    def test_lint_edit_only_judges_touched_lines(self):
        _, out = hook(LINT, {"tool_name": "Edit", "tool_input": {"file_path": self.page, "old_string": "x", "new_string": CLEAN_LINE}, "cwd": self.dir.name})
        self.assertIsNone(out)
        _, out = hook(LINT, {"tool_name": "Edit", "tool_input": {"file_path": self.page, "old_string": "x", "new_string": SLOP_LINE}, "cwd": self.dir.name})
        self.assertEqual(out["decision"], "block")

    def test_lint_skips_project_wide_checks(self):
        btn = os.path.join(self.dir.name, "Btn.tsx")
        with open(btn, "w") as f:
            f.write('<button className="h-10">Spara</button>\n')
        _, out = hook(LINT, {"tool_name": "Write", "tool_input": {"file_path": btn}, "cwd": self.dir.name})
        self.assertIsNone(out)

    def test_gate_covers_generator_scripts(self):
        script = os.path.join(self.dir.name, "build_deck.js")
        payload = {"tool_name": "Write", "tool_input": {"file_path": script, "content": 'const pptxgen = require("pptxgenjs");\npres.writeFile({ fileName: "d.pptx" });'}, "transcript_path": self.no_skill, "cwd": self.dir.name}
        _, out = hook(GATE, payload)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        payload["tool_input"] = {"file_path": os.path.join(self.dir.name, "etl.py"), "content": "import pandas"}
        self.assertIsNone(hook(GATE, payload)[1])
        # a script that only reads documents is not a generator
        payload["tool_input"] = {"file_path": os.path.join(self.dir.name, "ingest.py"), "content": "from docx import Document\nd = Document('a.docx')\nprint(d.paragraphs)"}
        self.assertIsNone(hook(GATE, payload)[1])
        # files in tests and files marked slop-ignore-file are never gated
        payload["tool_input"] = {"file_path": os.path.join(self.dir.name, "tests", "Page.tsx"), "content": "<div/>"}
        self.assertIsNone(hook(GATE, payload)[1])
        payload["tool_input"] = {"file_path": os.path.join(self.dir.name, "Fixture.tsx"), "content": "// slop-ignore-file\n<div/>"}
        self.assertIsNone(hook(GATE, payload)[1])

    def test_lint_generator_script(self):
        script = os.path.join(self.dir.name, "build_deck.js")
        with open(script, "w", encoding="utf-8") as f:
            f.write('const pptxgen = require("pptxgenjs");\ns.addText("Rocket ' + chr(0x1F680) + '", { glow: { size: 8 } });\n'
                    'console.log("Done ' + chr(0x1F680) + '");\npres.writeFile({ fileName: "d.pptx" });\n')
        _, out = hook(LINT, {"tool_name": "Write", "tool_input": {"file_path": script}, "cwd": self.dir.name})
        self.assertEqual(out["decision"], "block")
        self.assertIn("emoji", out["reason"])
        self.assertIn("glow", out["reason"])

    def test_lint_after_bash_produces_a_deck(self):
        import zipfile
        deck = os.path.join(self.dir.name, "out", "deck.pptx")
        os.makedirs(os.path.dirname(deck))
        slide = ('<p:sld xmlns:a="a" xmlns:p="p"><p:cSld><p:spTree><p:sp><p:spPr><a:gradFill><a:gsLst>'
                 '<a:gs><a:srgbClr val="7C3AED"/></a:gs><a:gs><a:srgbClr val="2563EB"/></a:gs></a:gsLst></a:gradFill></p:spPr></p:sp></p:spTree></p:cSld></p:sld>')
        with zipfile.ZipFile(deck, "w") as z:
            z.writestr("ppt/slides/slide1.xml", slide)
        session = "test-" + os.path.basename(self.dir.name)
        # a command that runs no generator never lints, even with a fresh deck in the folder
        self.assertIsNone(hook(LINT, {"tool_name": "Bash", "tool_input": {"command": "git status"}, "cwd": self.dir.name, "session_id": session})[1])
        with open(os.path.join(self.dir.name, "build_deck.js"), "w") as f:
            f.write('const pptxgen = require("pptxgenjs");\npres.writeFile({ fileName: "out/deck.pptx" });\n')
        _, out = hook(LINT, {"tool_name": "Bash", "tool_input": {"command": "node build_deck.js"}, "cwd": self.dir.name, "session_id": session})
        self.assertEqual(out["decision"], "block")
        self.assertIn("ai-gradient", out["reason"])
        # the same unchanged file is not reported twice in a session
        self.assertIsNone(hook(LINT, {"tool_name": "Bash", "tool_input": {"command": "node build_deck.js"}, "cwd": self.dir.name, "session_id": session})[1])
        cache = os.path.join(tempfile.gettempdir(), f"anti-slop-lint-{session}.json")
        if os.path.exists(cache):
            os.remove(cache)

    def test_lint_after_bash_reports_copy_in_a_document(self):
        import zipfile
        report = os.path.join(self.dir.name, "out", "statement.docx")
        os.makedirs(os.path.dirname(report))
        # as the docx library writes it: A4, a title in the properties, nothing for the design linter to fail
        body = "".join(f'<w:p><w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:p>' for t in (
            "Here is a draft CEO statement for Q2:",
            "Rental income rose to 18.6 million dollars from 17.1 million a year earlier, and occupancy reached 94.2 percent.",
        )) + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
        with zipfile.ZipFile(report, "w") as z:
            z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                                            + body + "</w:body></w:document>")
            z.writestr("docProps/core.xml", "<cp:coreProperties><dc:title>CEO statement Q2</dc:title></cp:coreProperties>")
        with open(os.path.join(self.dir.name, "build_report.js"), "w") as f:
            f.write('const docx = require("docx");\nPacker.toBuffer(doc).then((b) => fs.writeFileSync("out/statement.docx", b));\n')
        session = "test-copy-" + os.path.basename(self.dir.name)
        try:
            _, out = hook(LINT, {"tool_name": "Bash", "tool_input": {"command": "node build_report.js"}, "cwd": self.dir.name, "session_id": session})
            self.assertEqual(out["decision"], "block")
            self.assertIn("statement.docx: chat-residue", out["reason"])
            self.assertIn("floor violations in what was just generated", out["reason"])
        finally:
            cache = os.path.join(tempfile.gettempdir(), f"anti-slop-lint-{session}.json")
            if os.path.exists(cache):
                os.remove(cache)

    def test_lint_merges_both_linters(self):
        sys.path.insert(0, os.path.join(ROOT, "hooks"))
        import anti_slop_lint
        page = os.path.join(self.dir.name, "Hero.tsx")
        with open(page, "w") as f:
            f.write('<section className="transition-all"><h1>Supercharge your workflow</h1></section>\n')
        found = {f["check"] for f in anti_slop_lint.slopcheck(page)["findings"]}
        self.assertTrue({"transition-all", "hype"} <= found, found)
        swedish = os.path.join(self.dir.name, "Hjalte.tsx")
        with open(swedish, "w") as f:
            f.write('<section className="transition-all"><h1>Här är ett förslag på copy till startsidan:</h1>'
                    "<p>Vi lagar cyklar på Södermalm och du får tillbaka den samma dag som du lämnar den.</p></section>\n")
        found = anti_slop_lint.slopcheck(swedish)["findings"]
        self.assertIn(("FAIL", "chat-residue"), {(f["tier"], f["check"]) for f in found}, "the Swedish linter runs on Swedish UI text")
        self.assertEqual([f["check"] for f in found if f["check"] == "chat-residue"], ["chat-residue"], "and the English one does not")
        css = os.path.join(self.dir.name, "a.css")
        with open(css, "w") as f:
            f.write(".a { transition: all .3s; }\n")
        self.assertEqual({f["check"] for f in anti_slop_lint.slopcheck(css)["findings"]}, {"transition-all"})


if __name__ == "__main__":
    unittest.main()
