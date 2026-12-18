"""Repository rules that a public, brand-neutral anti-slop depends on. Run: python3 -m unittest discover tests"""
import os
import re
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def files(folder, exts):
    for d, _, names in os.walk(os.path.join(ROOT, folder)):
        for n in names:
            if n.endswith(exts):
                yield os.path.join(d, n)


class RepoTest(unittest.TestCase):
    def test_skills_name_no_brand_skill(self):
        # a brand skill points to anti-slop, never the other way round, so renaming one cannot leave a dead reference
        brand = re.compile(r"\balster-(?:look|deck|case-page|playbook)\b")
        for path in files("skills", (".md", ".py")):
            with open(path, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    self.assertIsNone(brand.search(line), f"{os.path.relpath(path, ROOT)}:{i}")

    def test_hooks_ship_switched_off(self):
        for name in ("anti_slop_gate.py", "anti_slop_lint.py"):
            with open(os.path.join(ROOT, "hooks", name), encoding="utf-8") as f:
                source = f.read()
            self.assertIn("if not switched_on(data):", source, name)


if __name__ == "__main__":
    unittest.main()
