"""Validate one human baseline text: python3 check_human.py human/text/<id>.txt
Header lines (key: value) until a line '---', then the body. The body must be copied verbatim
from the raw file: every paragraph must occur in it (whitespace and line-break hyphens aside)."""
import pathlib, re, sys

REQ = ["source", "date", "genre", "lang", "raw", "kind"]
GENRES = {"landing", "linkedin", "proposal", "quarterly", "case", "email", "memo", "story", "essay", "jobad"}


def norm(s):
    s = s.replace("­", "")
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s)
    return re.sub(r"\s+", " ", s).strip()


def main():
    p = pathlib.Path(sys.argv[1]).resolve()
    errs = []
    if not p.exists():
        sys.exit(f"FAIL: {p} missing")
    t = p.read_text(encoding="utf-8")
    if "\n---\n" not in t:
        sys.exit("FAIL: no '---' line between header and body")
    head, body = t.split("\n---\n", 1)
    meta = dict(l.split(":", 1) for l in head.splitlines() if ":" in l)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    for k in REQ:
        if not meta.get(k):
            errs.append(f"header '{k}' missing")
    y = re.search(r"(19|20)\d\d", meta.get("date", ""))
    if not y:
        errs.append("date has no year")
    elif int(y.group(0)) >= 2022:
        errs.append(f"date {y.group(0)} is not before 2022")
    if meta.get("genre") not in GENRES:
        errs.append(f"genre must be one of {sorted(GENRES)}")
    if meta.get("lang") not in ("sv", "en"):
        errs.append("lang must be sv or en")
    n = len(body.split())
    if n < 80 or n > 3000:
        errs.append(f"body has {n} words; keep 80 to 3000")
    raw = p.parent.parent / "raw" / meta.get("raw", "-")
    if not raw.exists():
        errs.append(f"raw file {raw} missing")
    else:
        rawn = norm(raw.read_text(encoding="utf-8"))
        for para in [x for x in re.split(r"\n\s*\n", body) if x.strip()]:
            if norm(para) not in rawn:
                errs.append(f"paragraph not found verbatim in the raw file: \"{norm(para)[:80]}\"")
    if errs:
        sys.exit("FAIL\n" + "\n".join(errs))
    print(f"OK {n} words")


if __name__ == "__main__":
    main()
