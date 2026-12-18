"""Counts each candidate pair in Språkbanken's Korp, per register, and sorts the pairs.

The swarm's agents propose pairs: an English word as Swedes write it and the Swedish renderings a careful writer
would pick. This script does the counting, so no model decides how common a word is.

    python3 scripts/korp.py merge      # out/raw/*.json -> out/pairs.json (deduplicated)
    python3 scripts/korp.py count      # Korp hits per register for every term, cached in out/korp_cache.json
    python3 scripts/korp.py score      # shares and classes -> out/scored.json and out/scored.md
    python3 scripts/korp.py batches    # example lines for both sides of every pair worth verifying -> out/qa/
    python3 scripts/korp.py kwic KEY   # three random example lines for a term, from vardag and arbetsliv

Standard library only. Polite: three requests at a time, retries with backoff.
"""
import concurrent.futures
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
API = "https://ws.spraakbanken.gu.se/ws/korp/v8"
CACHE = OUT / "korp_cache.json"
MIN_HITS = 20  # fewer hits than this in a register, and its share says nothing

# Eight corpora keep a query near five seconds. Twitter (11 s a query) and the older and smaller corpora are left out
GROUPS = {
    "vardag": ["FLASHBACK-DATOR", "FLASHBACK-EKONOMI", "FAMILJELIV-ALLMANNA-FAMILJELIV"],
    "arbetsliv": ["ARBETSFORMEDLINGEN-2024"],
    "nyheter": ["KUBORD2-DN-2024", "KUBORD2-SVD-2024", "KUBORD2-AFB-2024"],
    "myndighet": ["SOU"],
}
SV_PER_PAIR = 2  # the two most likely Swedish renderings are counted; the rest are listed but not counted
# Non-capturing: Korp's regex engine drops matches once a batched pattern holds too many capturing groups
SUFFIX = "(?:s|n|t|a|e|r|en|et|er|ar|or|na|ns|de|te|ade|at|ens|ets|ern|erna|arna|orna|ing|ingen|ingar)?(?:-.*)?"


def post(endpoint, params, tries=5):
    data = urllib.parse.urlencode(params).encode()
    for k in range(tries):
        try:
            req = urllib.request.Request(f"{API}/{endpoint}", data=data, headers={"User-Agent": "anti-slop-loanwords/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            if k == tries - 1:
                raise
            time.sleep(2 ** k)


def available_corpora():
    path = OUT / "corpora.json"
    if not path.exists():
        with urllib.request.urlopen(f"{API}/info", timeout=60) as r:
            path.write_text(json.dumps(json.loads(r.read())["corpora"]))
    have = set(json.loads(path.read_text()))
    return {g: [c for c in cs if c in have] for g, cs in GROUPS.items()}


def cqp(term):
    """A CQP query for a word or phrase in running text: case-insensitive, the last word may take Swedish endings."""
    words = [w for w in re.split(r"\s+", term.strip()) if w]
    parts = []
    for i, w in enumerate(words):
        rx = re.escape(w).replace('"', '\\"')
        if i == len(words) - 1:
            rx += SUFFIX
        parts.append(f'[word = "{rx}" %c]')
    return " ".join(parts)


def norm(term):
    t = term.strip().lower().replace("\u2019", "'")
    return re.sub(r"\s+", " ", t)


def merge():
    pairs = {}
    for f in sorted((OUT / "raw").glob("u*.json")):
        try:
            data = json.loads(f.read_text())
        except Exception:  # noqa: BLE001
            print("ogiltig:", f.name)
            continue
        for c in data.get("candidates", []):
            key = norm(c["en"])
            if not key:
                continue
            p = pairs.setdefault(key, {"en": key, "sv": [], "units": [], "directions": [], "kinds": [], "registers": [],
                                       "sv_ambiguous": False, "en_ambiguous": False, "evidence": []})
            for s in c.get("sv", []):
                if norm(s) and norm(s) not in p["sv"] and norm(s) != key:
                    p["sv"].append(norm(s))
            p["units"].append(data.get("unit", f.stem))
            p["directions"].append(c["direction"])
            p["kinds"].append(c["kind"])
            p["registers"].append(c.get("register", ""))
            p["sv_ambiguous"] |= bool(c.get("sv_ambiguous"))
            p["en_ambiguous"] |= bool(c.get("en_ambiguous"))
            if c.get("source_url"):
                p["evidence"].append({"url": c["source_url"], "quote": c.get("source_quote"), "unit": data.get("unit")})
    (OUT / "pairs.json").write_text(json.dumps(list(pairs.values()), ensure_ascii=False, indent=1))
    print(len(pairs), "par från", len(list((OUT / "raw").glob("u*.json"))), "enheter")


def term_rx(term):
    """The Python twin of cqp(): a full match for a word form Korp returns, case-insensitive."""
    words = [w for w in re.split(r"\s+", term.strip()) if w]
    return re.compile(" ".join(re.escape(w) + (SUFFIX if i == len(words) - 1 else "") for i, w in enumerate(words)), re.I)


def count(single_batch=60, multi_batch=25):
    """Counts terms in batches: one Korp count query per batch, grouped by word form, then sorted back to the terms.
    A term in a batch that ran gets real counts (0 included); a term in a batch that failed gets an error, never 0."""
    groups = available_corpora()
    group_of = {c: g for g, cs in groups.items() for c in cs}
    allc = sorted(group_of)
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    pairs = json.loads((OUT / "pairs.json").read_text())
    terms = sorted({p["en"] for p in pairs} | {s for p in pairs if not p["sv_ambiguous"] for s in p["sv"][:SV_PER_PAIR]})
    todo = [t for t in terms if t not in cache or "error" in cache[t]]
    single = [t for t in todo if " " not in t.strip()]
    multi = [t for t in todo if " " in t.strip()]
    batches = [single[i:i + single_batch] for i in range(0, len(single), single_batch)] + \
              [multi[i:i + multi_batch] for i in range(0, len(multi), multi_batch)]
    print(len(terms), "termer,", len(todo), "att räkna i", len(batches), "satser", flush=True)
    for k, batch in enumerate(batches, 1):
        if all(" " not in t.strip() for t in batch):
            q = '[word = "' + "|".join(re.escape(t).replace('"', '\\"') + SUFFIX for t in batch) + '" %c]'
        else:
            q = " | ".join("(" + cqp(t) + ")" for t in batch)
        t0 = time.time()
        try:
            d = post("count", {"corpus": ",".join(allc), "cqp": q, "group_by": "word", "ignore_case": "word", "end": 1000000})
            if "ERROR" in d:
                raise RuntimeError(str(d["ERROR"])[:200])
        except Exception as e:  # noqa: BLE001
            for t in batch:
                cache[t] = {"error": str(e)[:200]}
            print(f"sats {k}: fel {e}", flush=True)
            continue
        res = {t: {g: 0 for g in groups} for t in batch}
        rx = {t: term_rx(t) for t in batch}
        for corpus, val in d.get("corpora", {}).items():
            rows = (val[0] if isinstance(val, list) else val).get("rows", [])
            for r in rows:
                form = " ".join(r["value"]["word"]).lower()
                for t in batch:
                    if rx[t].fullmatch(form):
                        res[t][group_of[corpus]] += r["absolute"]
        cache.update(res)
        CACHE.write_text(json.dumps(cache, ensure_ascii=False))
        print(f"sats {k} av {len(batches)}: {len(batch)} termer, {time.time() - t0:.0f} s", flush=True)
    print("klart:", len(cache), "termer i cachen")


def share(e, s):
    return round(e / (e + s), 3) if (e + s) >= MIN_HITS else None


def score():
    cache = json.loads(CACHE.read_text())
    pairs = json.loads((OUT / "pairs.json").read_text())
    rows = []
    for p in pairs:
        en = cache.get(p["en"], {})
        counted = [s for s in p["sv"][:SV_PER_PAIR] if s in cache and "error" not in cache[s]]
        sv = {g: sum(cache[s].get(g, 0) for s in counted) for g in GROUPS}
        shares = {g: (None if "error" in en else share(en.get(g, 0), sv[g])) for g in GROUPS}
        live = [shares[g] for g in ("vardag", "arbetsliv", "nyheter") if shares[g] is not None]
        if "error" in en:
            cls = "fel i frågan"
        elif p["sv_ambiguous"]:
            cls = "ej mätbar (svenskan mångtydig)"
        elif not counted:
            cls = "för få belägg"
        elif not live:
            cls = "för få belägg"
        elif min(live) >= 0.75:
            cls = "engelskan"
        elif max(live) <= 0.3:
            cls = "svenskan"
        else:
            cls = "blandat"
        shift = (shares["myndighet"] is not None and live and min(live) >= 0.6 and shares["myndighet"] <= 0.3)
        rows.append({**{k: p[k] for k in ("en", "sv", "units", "kinds", "sv_ambiguous", "en_ambiguous")},
                     "proposed": max(set(p["directions"]), key=p["directions"].count),
                     "en_hits": {g: en.get(g) for g in GROUPS}, "sv_hits": sv, "share_en": shares,
                     "sv_counted": counted, "class": cls, "register_shift": bool(shift), "evidence": p["evidence"][:2]})
    order = {"engelskan": 0, "blandat": 1, "svenskan": 2, "ej mätbar (svenskan mångtydig)": 3, "för få belägg": 4, "fel i frågan": 5}
    rows.sort(key=lambda r: (order[r["class"]], -(r["share_en"]["vardag"] or 0)))
    (OUT / "scored.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    from collections import Counter
    print(Counter(r["class"] for r in rows), "registerskifte:", sum(r["register_shift"] for r in rows))
    lines = ["| en | sv | klass | vardag | arbetsliv | nyheter | myndighet |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        f = lambda g: "" if r["share_en"][g] is None else f'{r["share_en"][g]:.2f} ({r["en_hits"][g]}/{r["sv_hits"][g]})'
        lines.append(f'| {r["en"]} | {", ".join(r["sv"])} | {r["class"]} | {f("vardag")} | {f("arbetsliv")} | {f("nyheter")} | {f("myndighet")} |')
    (OUT / "scored.md").write_text("\n".join(lines) + "\n")


def kwic(key, n=3):
    groups = available_corpora()
    cs = groups["vardag"] + groups["arbetsliv"]
    d = post("query", {"corpus": ",".join(cs), "cqp": cqp(key), "start": 0, "end": n - 1, "context": "1 sentence",
                       "show": "word", "sort": "random", "random_seed": 7})
    lines = []
    for k in d.get("kwic", []):
        words = [t["word"] for t in k["tokens"]]
        s, e = k["match"]["start"], k["match"]["end"]
        lines.append(" ".join(words[:s] + ["<<" + " ".join(words[s:e]) + ">>"] + words[e:])[:300])
    return lines


def batches(size=24):
    """The pairs worth verifying, in batches for the verifiers. Short or ambiguous English terms get three random
    example lines from Korp, so the verifier can see whether the hits are the intended sense."""
    rows = [r for r in json.loads((OUT / "scored.json").read_text()) if r["class"] in ("engelskan", "blandat")]
    qa = OUT / "qa"
    qa.mkdir(exist_ok=True)

    def one(r):
        item = {k: r[k] for k in ("en", "sv", "sv_counted", "share_en", "en_hits", "sv_hits", "register_shift", "class")}
        if r["en_ambiguous"] or len(r["en"]) <= 4:
            try:
                item["en_examples"] = kwic(r["en"])
            except Exception as e:  # noqa: BLE001
                item["en_examples"] = [f"ej hämtade: {e}"]
        return item

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        items = list(ex.map(one, rows))
    for k in range(0, len(items), size):
        (qa / f"batch_{k // size + 1}.json").write_text(json.dumps(items[k:k + size], ensure_ascii=False, indent=1))
    print(len(items), "par i", (len(items) + size - 1) // size, "satser")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "merge":
        merge()
    elif cmd == "count":
        count()
    elif cmd == "score":
        score()
    elif cmd == "batches":
        batches()
    elif cmd == "kwic":
        print("\n".join(kwic(" ".join(sys.argv[2:]))))
    else:
        print(__doc__)
