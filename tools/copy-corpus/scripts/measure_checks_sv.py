"""Measure copycheck_sv on the Swedish half of the corpus: python3 scripts/measure_checks_sv.py [--hits CHECK]

Runs the Swedish linter on every Swedish Claude text (committed) and every Swedish human text (local only), and
prints, per check and tier, the share of texts it fired on. Human hits are listed by id, so a FAIL that fires on a
person's text is found before it ships. With --hits CHECK it prints the matched lines for that check.
"""
import argparse
import collections
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINTER = ROOT.parent.parent / "skills" / "anti-slop-copy-sv" / "scripts" / "copycheck_sv.py"
spec = importlib.util.spec_from_file_location("copycheck_sv", LINTER)
cc = importlib.util.module_from_spec(spec)
sys.modules["copycheck_sv"] = cc  # dataclasses look the module up by name
spec.loader.exec_module(cc)


def texts():
    with open(ROOT / "config" / "ai-corpus.jsonl", encoding="utf-8") as fh:
        for row in map(json.loads, fh):
            lang = "sv" if row["id"].startswith("sv-") else "en"
            yield "claude", lang, row["id"], row["text"]
    for p in sorted((ROOT / "human" / "text").glob("*.txt")):
        head, body = p.read_text(encoding="utf-8").split("\n---\n", 1)
        lang = "sv" if "-sv-" in p.name else "en"
        yield "human", lang, p.stem, body


def lint(text):
    linter = cc.Linter()
    linter.lint_prose("t.md", text)
    return linter.findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hits", help="print the findings of this check")
    args = ap.parse_args()
    rows = [(side, lang, tid, lint(text)) for side, lang, tid, text in texts()]
    groups = [("claude", "sv"), ("human", "sv"), ("claude", "en"), ("human", "en")]
    sizes = {g: sum(1 for r in rows if r[:2] == g) for g in groups}
    keys = sorted({(f.tier, f.check) for r in rows for f in r[3]}, key=lambda k: (cc.TIER_ORDER[k[0]], k[1]))
    print(f"{'tier':7s} {'check':18s}" + "".join(f"{s + '-' + l + ' (' + str(sizes[(s, l)]) + ')':>18s}" for s, l in groups))
    for tier, check in keys:
        cells = []
        for g in groups:
            hit = sum(1 for r in rows if r[:2] == g and any(f.tier == tier and f.check == check for f in r[3]))
            cells.append(f"{hit / max(1, sizes[g]):>17.0%} ")
        print(f"{tier:7s} {check:18s}" + "".join(cells))
    print()
    human = collections.defaultdict(list)
    for side, lang, tid, found in rows:
        if side == "human" and lang == "sv":
            for f in found:
                human[f.check].append(tid)
    for check, ids in sorted(human.items()):
        print(f"human-sv {check}: {', '.join(sorted(set(ids)))}")
    if args.hits:
        print()
        for side, lang, tid, found in rows:
            for f in found:
                if f.check == args.hits and lang == "sv":
                    print(f"{side:6s} {tid:24s} {f.message[:150]}")


if __name__ == "__main__":
    sys.exit(main())
