"""Writes the final list of translated loans to tools/copy-corpus/config/loanwords-sv.json.

The pairs are the ones the counting, the verifiers and the skeptic left standing (LOGG.md has the reasons for each
one dropped). For every pair the Korp counts per register come from out/korp_cache.json, and the probe hits from
out/probe_tally.json, so the file says why each pair is there. copycheck_sv.py carries the same list as patterns.

    python3 scripts/final.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG = ROOT.parent / "config" / "loanwords-sv.json"

# (Swedish rendering as counted, what people in working life write, where the Swedish form is right)
PAIRS = [
    ("öppen källkod", "open source", "offentlig sektor"),
    ("tidsfrist", "deadline", "myndighetstext, avtal och juridik"),
    ("dagordning", "agenda", "styrelsemöten, stämmor och protokoll"),
    ("säkerhetskopia", "backup", "gränssnitt som följer Windows och macOS"),
    ("smarttelefon", "mobil", ""),
    ("utpressningsprogram", "ransomware", ""),
    ("företagsgranskning", "due diligence", ""),
    ("gräsrotsfinansiering", "crowdfunding", ""),
    ("lagbyggande", "teambuilding", ""),
    ("innehållsskapare", "content creator", ""),
    ("utkontraktering", "outsourcing", "finansiell reglering"),
    ("medveten närvaro", "mindfulness", "vård"),
    ("överanpassning", "overfitting", ""),
    ("gränssnittsutvecklare", "frontend-utvecklare", ""),
    ("svarta fredagen", "Black Friday", ""),
]


def main():
    cache = json.loads((ROOT / "out" / "korp_cache.json").read_text())
    tally = json.loads((ROOT / "out" / "probe_tally.json").read_text())
    claude = {}
    for name in ("probe", "corpus_claude"):
        for row in tally[name]:
            for sv, n in row["sv_n"].items():
                claude[sv] = claude.get(sv, 0) + n
    human = {}
    for row in tally["corpus_human"]:
        for sv, n in row["sv_n"].items():
            human[sv] = human.get(sv, 0) + n
    out = []
    for sv, en, right_in in PAIRS:
        en_key = "smartphone" if en == "mobil" else en.lower()
        out.append({"sv": sv, "write": en, "swedish_right_in": right_in or None,
                    "korp_sv": cache.get(sv), "korp_en": cache.get(en_key),
                    "claude_wrote_sv": claude.get(sv, 0), "people_wrote_sv": human.get(sv, 0)})
    doc = {"method": "Counts per register in Språkbanken's Korp (vardag: Flashback DATOR and EKONOMI, Familjeliv; arbetsliv: "
                     "Arbetsförmedlingen's job ads 2024; nyheter: DN, SvD and Aftonbladet 2024; myndighet: SOU). "
                     "claude_wrote_sv counts 48 probe texts and 54 Swedish corpus texts by Claude; people_wrote_sv the 45 "
                     "Swedish texts by people. See tools/copy-corpus/loanwords/LOGG.md.",
           "pairs": out}
    CONFIG.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    print(len(out), "par till", CONFIG)


if __name__ == "__main__":
    main()
