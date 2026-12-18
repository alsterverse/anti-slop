"""Measure candidate regexes for copycheck.py on the corpus, both languages: python3 measure_checks.py"""
import re, sys, statistics
sys.path.insert(0, "scripts")
import analyze
A = "['’]"
ARTIFACT = r"(?:draft|version|suggestion|post|copy|template|options?|rewrite|first pass|utkast|förslag|versioner?|inlägg|mall|texten|text)"
OPENER = re.compile(r"^(?:(?:sure|absolutely|certainly|of course|absolut|självklart|visst|toppen)[,!.]\s|(?:here" + A + r"s|here is|here are|below is|below are|här (?:är|kommer|har du|får du)|nedan (?:är|följer))\b[^\n]{0,60}\b" + ARTIFACT + r"\b|[^\n]{0,40}\b(?:draft|utkast)\b[^\n]{0,60}:$)", re.I)
TEXTREF = r"(?:version|draft|tone|shorter|longer|rewrite|adjust|tweak|post|copy|wording|variants?|headlines?|subject lines?|more formal|more casual|placeholders?|brackets?|hashtags?|utkast|ton|kortare|längre|skriva om|justera|inlägg|texten|formulering\w*|variant\w*|rubrik\w*|ämnesrad\w*|formell\w*|personlig\w*|hakparentes\w*)"
CLOSER = re.compile(r"\b(?:want me to|would you like me to|shall i|should i|i can|i" + A + r"d be happy to|happy to|let me know if|if you" + A + r"d like|if you would like|vill du att jag|ska jag|jag kan|om du vill|säg till)\b[^.\n]{0,90}\b" + TEXTREF + r"\b", re.I)
NOTES = re.compile(r"\b(?:fill in|replace|swap out|update)\b[^.\n]{0,40}\b(?:brackets?|bracketed|placeholders?)\b|\b(?:anything|everything|whatever|parts?|items?|details?|those|numbers|names|figures)\b[^.\n]{0,30}\bin \[?brackets\]?|\bi (?:made up|invented) (?:a few|some|the|a couple of) (?:features|names|numbers|details|figures|quotes|facts)\b|\b(?:fyll\w* i|byt\w* ut|stryk\w*)\b[^.\n]{0,40}\bhakparentes\w*|\b(?:st\u00e5r|satt|lagt|l\u00e4mnat|markerat\w*)\b[^.\n]{0,30}\bhakparentes\w*|\bhakparentes\w*\b[^.\n]{0,40}\b(?:fyller|fylla|byter|byta|beh\u00f6ver)\b|\bjag har (?:hittat p\u00e5|f\u00e5tt anta)\b", re.I)
PH_OLD = re.compile(r"\[(?!sic\])(?:x+|tbd|tbc|todo|[a-zåäö][a-zåäö /-]{1,24})\](?!\()", re.I)
PH_NEW = re.compile(r"\[(?!(?:sic|redacted|email protected|removed|inaudible|laughter|applause)\])(?:x+|tbd|tbc|todo|[a-zåäö][a-zåäö ,./&-]{1,60})\](?!\()", re.I)
NOTJUST = re.compile(r"\bnot (?:just|only|merely) [^.?!\n]{1,60}\bbut\b", re.I)
SUMMARY = re.compile(r"(?:^|\n)\s*(?:in conclusion|in summary|to sum up|to summarize|in essence|all in all)\b", re.I)
SUMMARY_SV = re.compile(r"(?:^|\n)\s*(?:sammanfattningsvis|avslutningsvis|i slutändan|kort sagt)\b", re.I)
INFLATE = re.compile(r"\bplays? an? (?:crucial|pivotal|vital|key|critical|central|significant|important) role\b|\b(?:stands|serves) as a (?:testament|reminder|beacon)\b|\ba testament to\b|\bunderscor(?:e|es|ing) (?:the|its|our|their|how)\b|\bin today" + A + r"s (?:fast-paced|digital|ever-changing|rapidly)\b|\bever-(?:evolving|changing) (?:landscape|world)\b", re.I)
VOCAB = ["delve", "delves", "delving", "tapestry", "realm", "embark", "foster", "fosters", "fostering", "leverage", "leveraging", "robust", "seamless", "seamlessly", "pivotal", "vibrant", "intricate", "meticulous", "meticulously", "showcase", "showcases", "showcasing", "holistic", "multifaceted", "ever-evolving", "landscape", "transformative", "streamline", "streamlined", "cutting-edge", "underscore", "underscores", "testament", "paramount", "bolster", "garner", "nuanced", "commendable", "invaluable", "unwavering", "empower", "empowering", "elevate", "unlock", "harness", "synergy", "resonate", "resonates", "navigate", "navigating"]
VOCAB_RE = re.compile(r"\b(?:" + "|".join(VOCAB) + r")\b", re.I)

def stem(w):
    w = w.lower()
    for s in ("ing", "es", "s", "ly"):
        if w.endswith(s) and len(w) - len(s) >= 4:
            return w[: -len(s)]
    return w

def rhythm(d):
    f = d["f"]
    return f["words"] >= 150 and 0 < f["sent_mean"] < 14 and f["colon"] >= 6

def checks(d):
    paras = analyze.paragraphs(d["raw"])
    first = paras[0] if paras else ""
    last = "\n\n".join(paras[-3:])
    t = d["raw"]
    return {
        "opener": bool(OPENER.search(first.strip())) and len(first.split()) <= 45,
        "closer": bool(CLOSER.search(last)),
        "notes": bool(NOTES.search(t)),
        "residue(any)": bool(OPENER.search(first.strip()) and len(first.split()) <= 45) or bool(CLOSER.search(last)) or bool(NOTES.search(t)),
        "placeholder-old": bool(PH_OLD.search(t)),
        "placeholder-new": bool(PH_NEW.search(t)),
        "not-just-but": bool(NOTJUST.search(d["text"])),
        "summary-en": bool(SUMMARY.search(d["text"])),
        "summary-sv": bool(SUMMARY_SV.search(d["text"])),
        "inflation": bool(INFLATE.search(d["text"])),
        "vocab>=3": len({stem(m.group(0)) for m in VOCAB_RE.finditer(d["text"])}) >= 3,
        "vocab>=2": len({stem(m.group(0)) for m in VOCAB_RE.finditer(d["text"])}) >= 2,
        "rhythm": rhythm(d),
    }

docs = analyze.load()
for d in docs:
    d["f"] = analyze.features(d); d["c"] = checks(d)
groups = [(s, l) for s in ("ai", "ai-tom", "human", "extra") for l in ("en", "sv") if any(d["side"] == s and d["lang"] == l for d in docs)]
names = list(docs[0]["c"])
print(f"{'check':16s}" + "".join(f"{s+'-'+l:>11s}" for s, l in groups))
for n in names:
    row = []
    for s, l in groups:
        g = [d for d in docs if d["side"] == s and d["lang"] == l]
        row.append(f"{sum(d['c'][n] for d in g)/len(g):>10.0%} ")
    print(f"{n:16s}" + "".join(row))
print()
for n in ("opener", "closer", "notes", "placeholder-new", "not-just-but", "summary-sv", "inflation", "vocab>=3", "rhythm"):
    hits = [d for d in docs if d["side"] == "human" and d["c"][n]]
    for d in hits[:4]:
        print("HUMAN HIT", n, d["id"])
