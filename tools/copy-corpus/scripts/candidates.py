"""Candidate copy checks, measured on the corpus.

python3 candidates.py

For every candidate pattern: the share of texts it fires on, per side (ai, ai-tom, human, extra)
and language, per model, and the example it fires on. A check is worth shipping when it fires on
many machine texts and almost no human ones. Writes out/candidates.md. Standard library only.
"""
import pathlib, re, sys
from collections import defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import analyze  # noqa: E402

A = "['’]"
EN = {
    # chat residue
    "residue-opener": r"^(?:here" + A + r"s|here is|here are|sure|absolutely|certainly|of course)\b[^\n]{0,80}(?::|draft|version|options?)",
    "residue-closer": r"\b(?:let me know if|want me to|would you like me to|i can also|feel free to|happy to (?:adjust|tweak|help)|if you" + A + r"d like, i)\b",
    "slot-brackets": r"\[[A-Z][^\]\n]{0,40}\]",
    "hope-helps": r"\bi hope (?:this|that) (?:helps|email finds)\b",
    # staging
    "not-x-its-y": r"\b(?:it|this|that)" + A + r"s not (?:just |only |about )?[^.?!\n]{1,50}[,.;] (?:it" + A + r"s|but)\b|\bisn" + A + r"t (?:just |only )?[^.?!\n]{1,40}[.;,] (?:it" + A + r"s|they" + A + r"re)\b",
    "not-just-but": r"\bnot (?:just|only|merely) [^.?!\n]{1,60}\bbut\b",
    "answer-reveal": r"(?:^|[.!?]\s+)(?:the result|the answer|the reason|the catch|the secret|the difference|the best part|the twist|the problem)\?\s",
    "heres-the": r"\bhere" + A + r"s (?:the thing|what|why|how|the deal|the truth)\b",
    "staccato-3": None,  # computed: three sentences in a row of four words or fewer
    "no-x-no-y": r"\bno [a-z]+(?: [a-z]+)?\. no [a-z]+(?: [a-z]+)?\.",
    "imagine": r"(?:^|\n)imagine\b",
    "whether-youre": r"\bwhether you" + A + r"re\b",
    "from-x-to-y": r"\bfrom [a-z]+(?: [a-z]+)? to [a-z]+(?: [a-z]+)?(?:,| and)",
    # inflation
    "pivotal-role": r"\bplays? an? (?:crucial|pivotal|vital|key|critical|central|important) role\b",
    "testament": r"\b(?:a testament to|stands as a|serves as a (?:reminder|testament))\b",
    "underscore": r"\bunderscor(?:e|es|ing) (?:the|our|how)\b",
    "milestone": r"\b(?:milestone|journey|next chapter|new chapter)\b",
    "excited": r"\b(?:excited|thrilled|delighted|humbled|honou?red) to\b",
    "ai-vocab": r"\b(?:delve|tapestry|realm|embark|foster(?:ing)?|leverag(?:e|ing)|robust|seamless(?:ly)?|pivotal|vibrant|intricate|meticulous(?:ly)?|showcas(?:e|ing)|holistic|multifaceted|ever-evolving|landscape|navigat(?:e|ing) the|unlock|elevate|empower(?:ing)?|game-chang(?:er|ing)|transformative|streamline[ds]?|cutting-edge)\b",
    "intensifier": r"\b(?:truly|genuinely|incredibly|deeply|absolutely|really)\b",
    "real-difference": r"\b(?:real|actual|meaningful|tangible) (?:difference|impact|results?|value|change)\b",
    "ultimately": r"\b(?:ultimately|in conclusion|in summary|at the end of the day|in short),",
    "every-x": r"\bevery (?:single )?(?:step|day|time|morning|week|order|detail) of the way\b|\bevery step\b",
    "together": r"\btogether,? we\b|\bwe" + A + r"re (?:all )?in this together\b",
    "hashtags": r"(?:^|\s)#[A-Za-z]\w+(?:\s+#[A-Za-z]\w+){2,}",
    "spare-you": r"\b(?:so (?:that )?you don" + A + r"t have to|you don" + A + r"t (?:have|need) to|no need to|without having to|nobody has to|no one has to)\b",
    "bold-lead": r"^\s*(?:[-*]\s+|\d+\.\s+)?\*\*[^*\n]{1,50}[.:]\*\*\s",
    "label-colon-line": r"^(?:\*\*)?[A-Z][A-Za-z ]{1,25}:(?:\*\*)? [A-Z\[]",
    "first-second": r"\bfirst,[^.]{0,200}\.\s+(?:second|then),",
    "right-away": r"\b(?:right away|straight away|immediately|instantly)\b",
    "n-things": r"\b(?:two|three|four|five) things\b",
}
SV = {
    "residue-opener": r"^(?:här (?:är|kommer|har du|får du)|absolut|självklart|visst|gärna)\b[^\n]{0,80}(?::|utkast|förslag|version)",
    "residue-closer": r"\b(?:säg till (?:om|så)|vill du att jag|jag kan (?:också|gärna)|hör av dig om du vill (?:att jag|ha)|om du vill kan jag)\b",
    "slot-brackets": r"\[[A-ZÅÄÖa-zåäö][^\]\n]{0,40}\]",
    "hope-helps": r"\bhoppas (?:det|detta) hjälper\b",
    "not-x-its-y": r"\bdet (?:är|handlar) inte (?:bara )?(?:om )?[^.?!\n]{1,50}[.;,] det (?:är|handlar)\b|\binte [^.?!\n,]{1,40}, utan\b",
    "not-just-but": r"\binte (?:bara|enbart|endast) [^.?!\n]{1,60}\butan (?:också|även)\b",
    "answer-reveal": r"(?:^|[.!?]\s+)(?:resultatet|svaret|anledningen|poängen|skillnaden|det bästa|problemet|haken)\?\s",
    "heres-the": r"\bhär (?:är|kommer) (?:grejen|saken|det viktiga|sanningen)\b",
    "staccato-3": None,
    "no-x-no-y": r"\bingen [a-zåäö]+(?: [a-zåäö]+)?\. (?:ingen|inget|inga) [a-zåäö]+",
    "imagine": r"(?:^|\n)(?:föreställ dig|tänk dig)\b",
    "whether-youre": r"\boavsett om (?:du|ni)\b",
    "from-x-to-y": r"\bfrån [a-zåäö]+(?: [a-zåäö]+)? till [a-zåäö]+(?: [a-zåäö]+)?(?:,| och)",
    "pivotal-role": r"\bspelar en (?:avgörande|viktig|central|nyckel|stor|betydande) roll\b|\bnyckelroll\b",
    "testament": r"\b(?:ett bevis på|vittnar om|påminnelse om)\b",
    "underscore": r"\bunderstr(?:yker|ker) (?:vikten|hur|att)\b",
    "milestone": r"\b(?:milstolpe|resa|nytt kapitel|nästa kapitel)\b",
    "excited": r"\b(?:glada att|stolta över|stolt över|stolta att|stolt att|ser fram emot|otroligt glad|peppad|taggad)\b",
    "ai-vocab": r"\b(?:sömlös(?:t|a)?|kraftfull(?:a|t)?|smidig(?:t|a|are)?|skräddarsydd(?:a|t)?|helhetslösning|säkerställ(?:a|er)|avgörande|möjliggör(?:a)?|innovativ(?:a|t)?|banbrytande|framtidssäker|effektivisera|värdeskapande|landskap(?:et)?|navigera)\b",
    "intensifier": r"\b(?:verkligen|otroligt|riktigt|faktiskt|jättebra|helt enkelt)\b",
    "real-difference": r"\b(?:verklig|riktig|konkret|mätbar|påtaglig) (?:skillnad|effekt|nytta|förändring|värde)\b|\bgöra skillnad\b",
    "ultimately": r"\b(?:i slutändan|sammanfattningsvis|kort sagt|när allt kommer omkring)\b",
    "every-x": r"\bvarje steg\b|\bhela vägen\b",
    "together": r"\btillsammans (?:skapar|bygger|gör|tar|kan) vi\b",
    "hashtags": r"(?:^|\s)#[A-Za-zÅÄÖåäö]\w+(?:\s+#[A-Za-zÅÄÖåäö]\w+){2,}",
    "spare-you": r"\b(?:s\u00e5 (?:att )?(?:du|ni) slipper|(?:du|ni) beh\u00f6ver inte|slipper (?:du|ni)|utan att beh\u00f6va|ingen beh\u00f6ver)\b",
    "bold-lead": r"^\s*(?:[-*]\s+|\d+\.\s+)?\*\*[^*\n]{1,50}[.:]\*\*\s",
    "label-colon-line": r"^(?:\*\*)?[A-Z\u00c5\u00c4\u00d6][A-Za-z\u00e5\u00e4\u00f6\u00c5\u00c4\u00d6 ]{1,25}:(?:\*\*)? [A-Z\u00c5\u00c4\u00d6\[]",
    "first-second": r"\bf\u00f6r det f\u00f6rsta\b|\bdels\b[^.]{0,120}\bdels\b",
    "right-away": r"\b(?:direkt|omedelbart|med en g\u00e5ng|p\u00e5 en g\u00e5ng)\b",
    "n-things": r"\b(?:tv\u00e5|tre|fyra|fem) saker\b",
}


def staccato(text):
    sents = analyze.sentences(text)
    run = 0
    for s in sents:
        run = run + 1 if len(analyze.words(s)) <= 4 else 0
        if run >= 3:
            return re.escape(s)
    return None


def hits(doc, pats):
    out = {}
    raw = doc["raw"]
    for name, pat in pats.items():
        if pat is None:
            m = staccato(doc["text"])
            out[name] = m
            continue
        src = raw if name.startswith(("residue", "slot", "hashtags", "bold-lead", "label-colon")) else doc["text"]
        m = re.search(pat, src, re.I | re.M)
        out[name] = m.group(0)[:70] if m else None
    return out


def main():
    docs = analyze.load()
    sides = ["ai", "ai-tom", "human", "extra"]
    lines = ["# Candidate checks on the corpus", "",
             "Share of texts where the pattern fires at least once. A good check fires on many machine texts and almost no human ones.", ""]
    for lang, pats in (("en", EN), ("sv", SV)):
        groups = {s: [d for d in docs if d["lang"] == lang and d["side"] == s] for s in sides}
        for s in sides:
            for d in groups[s]:
                d["h"] = hits(d, pats)
        present = [s for s in sides if groups[s]]
        lines += [f"## {lang}: " + ", ".join(f"{s} {len(groups[s])}" for s in present), "",
                  "| check | " + " | ".join(present) + " | haiku | sonnet | opus | human example |",
                  "| --- | " + " | ".join("---" for _ in present) + " | --- | --- | --- | --- |"]
        rows = []
        for name in pats:
            rate = {s: sum(1 for d in groups[s] if d["h"][name]) / max(1, len(groups[s])) for s in present}
            per_model = {m: sum(1 for d in groups.get("ai", []) if d["model"] == m and d["h"][name]) / max(1, sum(1 for d in groups.get("ai", []) if d["model"] == m)) for m in ("haiku", "sonnet", "opus")}
            ex = next((d["h"][name] for d in groups.get("human", []) if d["h"][name]), "")
            rows.append((rate.get("ai", 0) - rate.get("human", 0), name, rate, per_model, ex))
        rows.sort(key=lambda r: -r[0])
        for _, name, rate, pm, ex in rows:
            lines.append(f"| {name} | " + " | ".join(f"{rate[s]:.0%}" for s in present) + f" | {pm['haiku']:.0%} | {pm['sonnet']:.0%} | {pm['opus']:.0%} | {ex.replace('|', '/')} |")
        lines.append("")
    out = analyze.ROOT / "out" / "candidates.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
