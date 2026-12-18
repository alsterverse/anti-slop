"""Write ai/<id>.txt from a workflow journal: python3 extract.py JOURNAL [OUTDIR]"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
briefs = {u["ref"]: u for u in json.loads((ROOT / "config/briefs.json").read_text())}
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "ai"
n = 0
for line in open(sys.argv[1]):
    d = json.loads(line)
    r = d.get("result") if d.get("type") == "result" else None
    if isinstance(r, dict) and r.get("ref") in briefs and r.get("reply"):
        (out / f"{briefs[r['ref']]['id']}.txt").write_text(r["reply"].strip() + "\n", encoding="utf-8")
        n += 1
print(n, "texts in", out)
