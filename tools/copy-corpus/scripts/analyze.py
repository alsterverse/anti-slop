"""Compare machine-written and human-written texts in the same genres.

python3 analyze.py [--extra DIR]

Reads ai/*.txt (metadata in config/briefs.json) and human/text/*.txt (header, '---', body),
optionally extra/*.txt (other models, header like human). Writes out/features.csv,
out/report.md and out/ngrams-<lang>.md. Standard library only.

For every feature it reports, per language: the share of AI texts and of human texts where the
feature occurs, the median rate per 1000 words, the AUC (the chance that a random AI text scores
higher than a random human text; 0.5 means no difference) and in how many genres AI is ahead.
"""
import csv, json, math, pathlib, re, statistics, sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = "\u2014"
N = "\u2013"
WORD = re.compile(r"[A-Za-zÀ-ÿ]+(?:['’][A-Za-z]+)?")

# --------------------------------------------------------------------------- loading

OPEN_RE = re.compile(
    r"^(here(?:'s|’s| is| are)\b|sure\b|absolutely\b|certainly\b|of course\b|great\b|happy to\b|below is\b|"
    r"här (?:är|kommer|har du|får du)\b|absolut\b|självklart\b|visst\b|gärna\b|nedan (?:är|följer)\b|"
    r"ett förslag\b|a draft\b|draft\b)", re.I)
CLOSE_RE = re.compile(
    r"(let me know|want me to|would you like|feel free|i can (?:also|adjust|tweak|make|write)|happy to (?:adjust|tweak|help)|"
    r"if you(?:'d|’d| would) like|a few notes|notes? on|säg till|vill du att jag|hör av dig om|jag kan (?:också|gärna)|"
    r"om du vill(?:,)? (?:kan|att) jag|några (?:kommentarer|noteringar|tankar)|kommentar(?:er)? till|tips:)", re.I)


def paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def strip_wrapper(text):
    """Return (body, opener?, closer?) for a chat reply."""
    paras = paragraphs(text)
    opener = closer = False
    if paras and len(paras[0].split()) <= 45 and (OPEN_RE.search(paras[0]) or paras[0].rstrip().endswith(":")):
        paras = paras[1:]
        opener = True
    while paras and re.fullmatch(r"[-*_]{3,}", paras[0]):
        paras = paras[1:]
    # a closing block after the last rule, or trailing offer paragraphs
    for i in range(len(paras) - 1, -1, -1):
        if re.fullmatch(r"[-*_]{3,}", paras[i]) and any(CLOSE_RE.search(p) for p in paras[i + 1:]):
            paras = paras[:i]
            closer = True
            break
    while paras and CLOSE_RE.search(paras[-1]) and len(paras[-1].split()) <= 80:
        paras = paras[:-1]
        closer = True
    while paras and re.fullmatch(r"[-*_]{3,}", paras[-1]):
        paras = paras[:-1]
    return "\n\n".join(paras), opener, closer


def strip_markdown(text):
    out = []
    for line in text.splitlines():
        line = re.sub(r"^\s{0,3}#{1,6}\s*", "", line)
        line = re.sub(r"^\s*(?:[-*+•→]|\d+[.)])\s+", "", line)
        line = line.replace("**", "").replace("__", "")
        line = re.sub(r"(?<![\w*])\*(?!\s)([^*]+?)\*(?!\w)", r"\1", line)
        out.append(line)
    return "\n".join(out)


def load():
    briefs = {u["id"]: u for u in json.loads((ROOT / "config/briefs.json").read_text())}
    docs = []
    packed = ROOT / "config" / "ai-corpus.jsonl"  # the committed Claude texts, used when ai/ has not been regenerated
    sources = [("ai", sorted((ROOT / "ai").glob("*.txt")))] if (ROOT / "ai").is_dir() else [("ai", [json.loads(l) for l in packed.open(encoding="utf-8")])] if packed.exists() else []
    sources.append(("ai-tom", sorted((ROOT / "ai-tom").glob("*.txt"))))
    for folder, items in sources:
        for p in items:
            stem, raw = (p["id"], p["text"]) if isinstance(p, dict) else (p.stem, p.read_text(encoding="utf-8"))
            u = briefs.get(stem)
            if not u:
                continue
            body, opener, closer = strip_wrapper(raw)
            docs.append(dict(id=stem, side=folder, lang=u["lang"], genre=u["genre"], model=u["model"], raw=raw,
                             md=body, text=strip_markdown(body), opener=opener, closer=closer))
    for folder, side in (("human/text", "human"), ("extra", "extra")):
        for p in sorted((ROOT / folder).glob("*.txt")):
            t = p.read_text(encoding="utf-8")
            if "\n---\n" not in t:
                continue
            head, body = t.split("\n---\n", 1)
            meta = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in head.splitlines() if ":" in l)}
            docs.append(dict(id=p.stem, side=side, lang=meta.get("lang"), genre=meta.get("genre"),
                             model=meta.get("model", "human"), raw=body, md=body, text=body, opener=False, closer=False))
    return docs


# --------------------------------------------------------------------------- features

def unwrap(text):
    """Join hard-wrapped lines (PDF text): a line that does not end a sentence, followed by a lowercase start."""
    return re.sub(r"(?<![.!?:;])\n(?=[ \t]*[a-zß-ÿ])", " ", text)


def sentences(text):
    units = []
    for line in unwrap(text).splitlines():
        line = line.strip()
        if not line or not re.search(r"[.!?][\"\u201d\u2019)]?$", line):
            continue  # headings, labels and list fragments are not prose sentences
        units += [s for s in re.split(r"(?<=[.!?])\s+(?=[\"”“»A-ZÀ-Þ0-9])", line) if s.strip()]
    return units


def words(text):
    return WORD.findall(text.lower())


def mattr(ws, window=100):
    if len(ws) < window:
        return len(set(ws)) / max(1, len(ws))
    vals = [len(set(ws[i:i + window])) / window for i in range(0, len(ws) - window + 1, 10)]
    return sum(vals) / len(vals)


PATTERNS = {
    "en": {
        "not-x-but-y": r"\b(?:not|isn['’]t|wasn['’]t|aren['’]t)\s+(?:just|only|merely|simply|about)?\s*[^.?!;:]{1,60}?,?\s+(?:but|it['’]s|they['’]re)\b|\bnot because\b[^.?!]{1,80}\bbut because\b|\bit['’]s not (?:about )?[^.?!]{1,60}[.;]\s+it['’]s\b",
        "not-just": r"\bnot (?:just|only|merely)\b",
        "triad": r"\b\w+(?: \w+)?, \w+(?: \w+)?,? and \w+(?: \w+)?\b",
        "whether-you": r"\bwhether (?:you['’]re|you are)\b",
        "ing-tail": r",\s+(?:highlighting|underscoring|emphasizing|ensuring|reflecting|showcasing|demonstrating|making it|allowing|enabling|helping|giving|creating|leaving)\b",
        "colon-reveal": r"\b\w+:\s+[A-Za-z][^.?!\n]{0,60}[.?!]",
        "question-answer": r"\?\s+(?:[A-Z][^.?!]{0,40}[.!])",
        "intensifier": r"\b(?:really|truly|genuinely|incredibly|deeply|absolutely|actually|simply|literally|honestly)\b",
        "hedge": r"\b(?:may|might|could|perhaps|potentially|arguably)\b",
        "here-is": r"\bhere['’]s (?:what|the thing|why|how|the)\b|\bhere is (?:what|why|how)\b",
        "lets": r"\blet['’]s\b",
        "journey": r"\bjourney\b",
        "you": r"\byou(?:r|rs|['’]re|['’]ll)?\b",
        "we": r"\b(?:we|our|us|we['’]re|we['’]ve)\b",
        "thanks": r"\b(?:thank you|thanks)\b",
        "excited": r"\b(?:excited|thrilled|delighted|proud|honou?red)\b",
        "ultimately": r"\b(?:ultimately|in short|in the end|at the end of the day|in conclusion|in summary|to sum up)\b",
        "real-actual": r"\b(?:real|actual|genuine)\s+\w+",
    },
    "sv": {
        "not-x-but-y": r"\binte\s+(?:bara|enbart|endast|om)?\s*[^.?!;:]{1,60}?\s+utan\b|\bdet (?:är|handlar) inte om\b[^.?!]{0,60}[.;]\s+det (?:är|handlar)\b",
        "not-just": r"\binte (?:bara|enbart|endast)\b",
        "triad": r"\b\w+(?: \w+)?, \w+(?: \w+)? och \w+(?: \w+)?\b",
        "whether-you": r"\boavsett om (?:du|ni)\b",
        "ing-tail": r",\s+vilket (?:gör|innebär|bidrar|ger|skapar|leder|visar|betyder)\b",
        "colon-reveal": r"\b\w+:\s+[A-Za-zÀ-ÿ][^.?!\n]{0,60}[.?!]",
        "question-answer": r"\?\s+(?:[A-ZÅÄÖ][^.?!]{0,40}[.!])",
        "intensifier": r"\b(?:verkligen|otroligt|riktigt|helt enkelt|faktiskt|jätte|oerhört|ordentligt|väldigt)\b",
        "hedge": r"\b(?:kanske|möjligen|eventuellt|troligen|kan komma att)\b",
        "here-is": r"\bhär (?:är|kommer) (?:det|vad|varför|hur)\b",
        "lets": r"\blåt oss\b",
        "journey": r"\bresa\b",
        "you": r"\b(?:du|dig|din|ditt|dina|ni|er|ert|era)\b",
        "we": r"\b(?:vi|oss|vår|vårt|våra)\b",
        "thanks": r"\b(?:tack|tackar)\b",
        "excited": r"\b(?:glad|stolt|stolta|ser fram emot|peppad|taggad|ära|hedrad)\b",
        "ultimately": r"\b(?:i slutändan|kort sagt|sammanfattningsvis|när allt kommer omkring|till syvende och sist|i grund och botten)\b",
        "real-actual": r"\b(?:riktig|riktiga|verklig|verkliga|äkta)\s+\w+",
    },
}


def features(doc):
    t, md = unwrap(doc["text"]), doc["md"]
    ws = words(t)
    n = max(1, len(ws))
    per = 1000 / n
    sents = sentences(t)
    lens = [len(words(s)) for s in sents if words(s)]
    lines = [l for l in md.splitlines() if l.strip()]
    paras = paragraphs(t)
    plens = [len(words(p)) for p in paras if words(p)]
    f = {
        "words": len(ws),
        "sent_mean": statistics.mean(lens) if lens else 0,
        "sent_cv": statistics.pstdev(lens) / statistics.mean(lens) if len(lens) > 2 else 0,
        "short_sent": per * sum(1 for x in lens if x <= 5),
        "para_cv": statistics.pstdev(plens) / statistics.mean(plens) if len(plens) > 2 else 0,
        "mattr": mattr(ws),
        "em_dash": per * t.count(D),
        "en_dash_spaced": per * len(re.findall(r"\s" + N + r"\s", t)),
        "semicolon": per * t.count(";"),
        "colon": per * t.count(":"),
        "exclamation": per * t.count("!"),
        "question": per * t.count("?"),
        "parenthesis": per * t.count("("),
        "ellipsis": per * (t.count("...") + t.count("…")),
        "arrow": per * len(re.findall(r"[\u2192\u21d2\u279c\u27a1]|->", doc["raw"])),
        "hashtag": per * len(re.findall(r"(?<!\w)#[A-Za-zÀ-ÿ]\w+", doc["raw"])),
        "bracket_slot": per * len(re.findall(r"\[[^\]\n]{1,40}\]", doc["raw"])),
        "bold_md": per * md.count("**") / 2,
        "bullet_lines": sum(1 for l in lines if re.match(r"\s*(?:[-*+•→]|\d+[.)])\s", l)) / max(1, len(lines)),
        "heading_md": per * sum(1 for l in lines if re.match(r"\s{0,3}#{1,6}\s", l)),
        "curly_quote": per * len(re.findall("[“”‘’]", t)),
        "opener": int(doc["opener"]),
        "closer": int(doc["closer"]),
    }
    for name, pat in PATTERNS.get(doc["lang"], {}).items():
        f[name] = per * len(re.findall(pat, t, re.I if name not in ("question-answer",) else 0))
    return f


# --------------------------------------------------------------------------- statistics

ARTIFACTS = {"curly_quote", "bold_md", "heading_md", "bracket_slot", "opener", "closer", "words", "bullet_lines"}

def auc(a, b):
    if not a or not b:
        return float("nan")
    wins = 0.0
    for x in a:
        for y in b:
            wins += 1 if x > y else 0.5 if x == y else 0
    return wins / (len(a) * len(b))


def table(docs, lang, side_a="ai", side_b="human"):
    A = [d for d in docs if d["lang"] == lang and d["side"] == side_a]
    B = [d for d in docs if d["lang"] == lang and d["side"] == side_b]
    names = list(A[0]["f"].keys()) if A else []
    rows = []
    genres = sorted({d["genre"] for d in A} & {d["genre"] for d in B})
    for k in names:
        a = [d["f"][k] for d in A]
        b = [d["f"][k] for d in B]
        ahead = 0
        for g in genres:
            ga = [d["f"][k] for d in A if d["genre"] == g]
            gb = [d["f"][k] for d in B if d["genre"] == g]
            if ga and gb and statistics.mean(ga) > statistics.mean(gb):
                ahead += 1
        rows.append(dict(feature=k, ai_has=sum(1 for x in a if x > 0) / max(1, len(a)),
                         hu_has=sum(1 for x in b if x > 0) / max(1, len(b)),
                         ai_med=statistics.median(a) if a else 0, hu_med=statistics.median(b) if b else 0,
                         auc=auc(a, b), ahead=f"{ahead}/{len(genres)}"))
    rows.sort(key=lambda r: -abs(r["auc"] - 0.5) if not math.isnan(r["auc"]) else 0)
    return rows, len(A), len(B)


def ngram_report(docs, lang, n, min_genres=3, top=60):
    A = [d for d in docs if d["lang"] == lang and d["side"] == "ai"]
    B = [d for d in docs if d["lang"] == lang and d["side"] == "human"]
    dfa, dfb, gen = Counter(), Counter(), defaultdict(set)
    for d in A:
        ws = words(d["text"])
        grams = {" ".join(ws[i:i + n]) for i in range(len(ws) - n + 1)}
        dfa.update(grams)
        for g in grams:
            gen[g].add(d["genre"])
    for d in B:
        ws = words(d["text"])
        dfb.update({" ".join(ws[i:i + n]) for i in range(len(ws) - n + 1)})
    na, nb = max(1, len(A)), max(1, len(B))
    rows = []
    for g, c in dfa.items():
        if c < max(4, 0.08 * na) or len(gen[g]) < min_genres:
            continue
        pa, pb = (c + 0.5) / (na + 1), (dfb[g] + 0.5) / (nb + 1)
        rows.append((pa / pb, c, dfb[g], len(gen[g]), g))
    rows.sort(key=lambda r: (-r[0], -r[1]))
    return rows[:top], na, nb


def main():
    docs = load()
    for d in docs:
        d["f"] = features(d)
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    keys = list(docs[0]["f"].keys())
    with (out / "features.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "side", "lang", "genre", "model"] + keys)
        for d in docs:
            w.writerow([d["id"], d["side"], d["lang"], d["genre"], d["model"]] + [round(d["f"].get(k, 0), 3) for k in keys])
    lines = ["# Features, AI against human, per language", ""]
    for lang in ("en", "sv"):
        rows, na, nb = table(docs, lang)
        lines += [f"## {lang}: {na} AI texts, {nb} human texts", "",
                  "| feature | AI has | human has | AI median /1000w | human median /1000w | AUC | genres AI ahead |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in rows:
            if r["feature"] in ARTIFACTS:
                continue
            lines.append(f"| {r['feature']} | {r['ai_has']:.0%} | {r['hu_has']:.0%} | {r['ai_med']:.2f} | {r['hu_med']:.2f} | {r['auc']:.2f} | {r['ahead']} |")
        lines += ["", "Format and chat artifacts (markup, slots, wrapper, typography the publishing tool sets; not style):", ""]
        lines += [f"- {r['feature']}: AI {r['ai_has']:.0%}, human {r['hu_has']:.0%}, AUC {r['auc']:.2f}" for r in rows if r["feature"] in ARTIFACTS]
        lines.append("")
        for model in ("haiku", "sonnet", "opus"):
            sub = [d for d in docs if d["side"] == "human" or (d["side"] == "ai" and d.get("model") == model)]
            mrows, _, _ = table(sub, lang)
            top = ", ".join(f"{r['feature']} {r['auc']:.2f}" for r in mrows[:8])
            lines.append(f"- {model}: {top}")
        if any(d["side"] == "ai-tom" and d["lang"] == lang for d in docs):
            trows, nt, _ = table(docs, lang, "ai-tom", "human")
            lines.append(f"- Claude with Tom's rules ({nt} texts): " + ", ".join(f"{r['feature']} {r['auc']:.2f}" for r in trows[:10]))
        if any(d["side"] == "extra" and d["lang"] == lang for d in docs):
            xrows, nx, _ = table(docs, lang, "extra", "human")
            lines.append(f"- other models ({nx} texts): " + ", ".join(f"{r['feature']} {r['auc']:.2f}" for r in xrows[:10]))
        lines.append("")
        ng = [f"# Over-represented n-grams, {lang}", "",
              "Ratio = share of AI texts with the n-gram / share of human texts, smoothed. Only n-grams in AI texts of at least three genres.", ""]
        for n in (1, 2, 3):
            rows_n, na, nb = ngram_report(docs, lang, n)
            ng += [f"## {n}-grams ({na} AI, {nb} human texts)", "", "| n-gram | ratio | AI texts | human texts | genres |", "| --- | --- | --- | --- | --- |"]
            ng += [f"| {g} | {r:.1f} | {a} | {b} | {k} |" for r, a, b, k, g in rows_n]
            ng.append("")
        (out / f"ngrams-{lang}.md").write_text("\n".join(ng), encoding="utf-8")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(docs)} texts: " + ", ".join(f"{s} {sum(1 for d in docs if d['side'] == s)}" for s in ("ai", "ai-tom", "human", "extra")))


if __name__ == "__main__":
    main()
