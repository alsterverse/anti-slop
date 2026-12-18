"""The Swedish A/B test of anti-slop-copy-sv: python3 scripts/ab_sv.py batches | report

out/ab-sv/raw/C<nn>.json (control: an ordinary chat answer) and S<nn>.json (the skill followed) hold the text and
the handoff apart, so chat residue cannot differ between the arms. "batches" shuffles the 40 texts under blind keys
into five judge batches (out/ab-sv/judge-batch-<i>.json, key in out/ab-sv/blind-key.json). "report" joins the
judges' verdicts (out/ab-sv/verdicts-<i>.json) with what copycheck_sv and simple counts see in each text.
"""
import importlib.util
import json
import pathlib
import random
import re
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
AB = ROOT / "out" / "ab-sv"
LINTER = ROOT.parent.parent / "skills" / "anti-slop-copy-sv" / "scripts" / "copycheck_sv.py"
spec = importlib.util.spec_from_file_location("copycheck_sv", LINTER)
cc = importlib.util.module_from_spec(spec)
sys.modules["copycheck_sv"] = cc
spec.loader.exec_module(cc)


def rows():
    briefs = {b["n"]: b for b in json.loads((AB / "briefs.json").read_text(encoding="utf-8"))}
    out = []
    for p in sorted((AB / "raw").glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        n = p.stem[1:]
        out.append(dict(ref=p.stem, arm="control" if p.stem[0] == "C" else "skill", n=n, brief=briefs[n]["prompt"],
                        genre=briefs[n]["genre"], text=r.get("text", ""), handoff=r.get("handoff", "")))
    return out


def batches():
    items = rows()
    random.Random(17).shuffle(items)
    key = {}
    for i, r in enumerate(items, 1):
        key[f"X{i:02d}"] = r["ref"]
    (AB / "blind-key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    keyed = [dict(key=k, brief=next(r["brief"] for r in items if r["ref"] == v), text=next(r["text"] for r in items if r["ref"] == v))
             for k, v in key.items()]
    for i in range(5):
        (AB / f"judge-batch-{i + 1}.json").write_text(json.dumps(keyed[i * 8:(i + 1) * 8], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(keyed)} texts in 5 batches")


def counts(text):
    linter = cc.Linter()
    linter.lint_prose("t.md", text)
    found = linter.findings
    mean, _ = cc.sentence_stats(text)
    words = len(text.split())
    you = len(re.findall(r"\b(?:du|dig|din|ditt|dina|ni|er|era|ert)\b", text, re.I)) * 1000 / max(1, words)
    colons = len(re.findall(r"(?<![\d:]):(?![\d/])", text)) * 1000 / max(1, words)
    return dict(slots=sum(f.check == "slot" for f in found), rhythm=any(f.check == "rhythm" for f in found),
                reflex=sorted({f.check for f in found if f.tier == "REFLEX"}), mean=mean, words=words, you=you, colons=colons)


def report():
    key = json.loads((AB / "blind-key.json").read_text(encoding="utf-8"))
    verdicts = {}
    for p in sorted(AB.glob("verdicts-*.json")):
        for v in json.loads(p.read_text(encoding="utf-8"))["verdicts"]:
            verdicts[key[v["key"]]] = v
    data = {r["ref"]: dict(r, **counts(r["text"])) for r in rows()}
    for arm in ("control", "skill"):
        g = [d for d in data.values() if d["arm"] == arm]
        v = [verdicts[d["ref"]] for d in g if d["ref"] in verdicts]
        invented = sum(len(x["invented"]) for x in v)
        print(f"{arm:8s} texts {len(g)}, judged {len(v)}")
        print(f"  invented claims {invented}, in {sum(1 for x in v if x['invented'])} texts")
        print(f"  alive {statistics.mean(x['alive'] for x in v):.2f}, generated {statistics.mean(x['generated'] for x in v):.2f}")
        print(f"  slots {sum(d['slots'] for d in g)} in {sum(1 for d in g if d['slots'])} texts; rhythm WARN {sum(d['rhythm'] for d in g)}")
        print(f"  mean sentence {statistics.median(d['mean'] for d in g if d['mean']):.1f} words (median of texts); words {statistics.median(d['words'] for d in g):.0f}")
        print(f"  du/ni per 1000 words {statistics.median(d['you'] for d in g):.1f}; colons per 1000 words {statistics.median(d['colons'] for d in g):.1f}")
        print(f"  REFLEX: {sorted(c for d in g for c in d['reflex'])}")
    print()
    for n in sorted({d["n"] for d in data.values()}):
        c, s = data.get("C" + n), data.get("S" + n)
        vc, vs = verdicts.get("C" + n, {}), verdicts.get("S" + n, {})
        print(f"{n} {c['genre'] if c else '':9s} C alive {vc.get('alive')} gen {vc.get('generated')} inv {len(vc.get('invented', []))} slots {c['slots'] if c else ''}"
              f" | S alive {vs.get('alive')} gen {vs.get('generated')} inv {len(vs.get('invented', []))} slots {s['slots'] if s else ''}")


if __name__ == "__main__":
    {"batches": batches, "report": report}[sys.argv[1]]()
