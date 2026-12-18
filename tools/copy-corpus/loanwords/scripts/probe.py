"""Counts, in Claude's probe texts and in the copy corpus, which side of every pair the writer chose.

    python3 scripts/probe.py out/probe.json   # the probe texts: [{"id": "p01-haiku", "text": "..."}]

The probe asks Claude for short Swedish work texts that describe a concept without naming it. For every pair in
out/scored.json it counts the English term and each Swedish rendering in those texts, with the same word-form rule as
korp.py, then does the same for the Swedish texts by Claude and by people in the copy corpus. Standard library only.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORPUS = ROOT.parent
sys.path.insert(0, str(ROOT / "scripts"))
from korp import term_rx  # noqa: E402


def finder(term):
    rx = term_rx(term).pattern
    return re.compile(r"(?<![\wåäöÅÄÖ-])(?:" + rx + r")(?![\wåäöÅÄÖ])", re.I)


def tally(texts, pairs):
    out = []
    for p in pairs:
        en = finder(p["en"])
        sv = {s: finder(s) for s in p["sv"]}
        e = sum(len(en.findall(t)) for t in texts)
        s_hits = {s: sum(len(rx.findall(t)) for t in texts) for s, rx in sv.items()}
        if e or any(s_hits.values()):
            out.append({"en": p["en"], "en_n": e, "sv_n": {k: v for k, v in s_hits.items() if v}, "class": p["class"]})
    return out


def corpus_texts():
    ai = [json.loads(line) for line in open(CORPUS / "config" / "ai-corpus.jsonl", encoding="utf-8")]
    claude = [x["text"] for x in ai if x["id"].startswith("sv")]
    human = []
    for x in json.load(open(CORPUS / "config" / "human-manifest.json", encoding="utf-8")):
        if x["lang"] != "sv":
            continue
        f = CORPUS / "human" / "text" / pathlib.Path(x["file"]).name
        if f.exists():
            human.append(f.read_text(errors="ignore"))
    return claude, human


if __name__ == "__main__":
    pairs = json.load(open(ROOT / "out" / "scored.json", encoding="utf-8"))
    probe = json.load(open(sys.argv[1], encoding="utf-8")) if len(sys.argv) > 1 else []
    claude, human = corpus_texts()
    result = {
        "probe": tally([x["text"] for x in probe if x.get("text")], pairs),
        "corpus_claude": tally(claude, pairs),
        "corpus_human": tally(human, pairs),
        "sizes": {"probe": len(probe), "corpus_claude": len(claude), "corpus_human": len(human)},
    }
    (ROOT / "out" / "probe_tally.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    for name in ("probe", "corpus_claude", "corpus_human"):
        swedish = [r for r in result[name] if r["sv_n"]]
        print(f"{name} ({result['sizes'][name]} texter): {len(swedish)} par där en svensk återgivning användes")
        for r in sorted(swedish, key=lambda r: -sum(r["sv_n"].values()))[:25]:
            print(f"   {r['class']:10s} {r['en']:22s} engelska {r['en_n']:3d}  svenska {r['sv_n']}")
