"""Fetch the other models' texts from slop-forensics (MIT) into extra/: python3 fetch_extra.py

Takes the first answers of 80 words or more from the essays and varied_prompts datasets of four models
(no poems), and writes them with a header like the human texts. Nothing is committed: extra/ is ignored by git.
"""
import json, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://raw.githubusercontent.com/sam-paech/slop-forensics/main/results_by_domain"
SETS = [("essays", "essay", ["openai__gpt-4o-mini", "google__gemini-2.5-flash-lite", "x-ai__grok-4-fast"], 20, 150),
        ("varied_prompts", "varied", ["openai__gpt-4o-mini", "openai__gpt-4.1-nano", "google__gemini-2.5-flash-lite", "x-ai__grok-4-fast"], 25, 80)]


def first_lines(url, n=150):
    lines = []
    with urllib.request.urlopen(url, timeout=60) as r:
        for raw in r:
            lines.append(raw.decode("utf-8"))
            if len(lines) >= n:
                break
    return lines


def main():
    out = ROOT / "extra"
    out.mkdir(exist_ok=True)
    total = 0
    for domain, genre, models, per_model, min_words in SETS:
        for m in models:
            k = 0
            for line in first_lines(f"{BASE}/{domain}/datasets/generated_{m}.jsonl"):
                d = json.loads(line)
                text = (d.get("output") or "").strip()
                if len(text.split()) < min_words or "poem" in d.get("prompt", "").lower():
                    continue
                k += 1
                model = m.split("__")[1]
                (out / f"{genre}-en-{model}-{k}.txt").write_text(
                    f"source: github.com/sam-paech/slop-forensics {domain}\ndate: 2025\ngenre: {genre}\nlang: en\nmodel: {model}\n---\n{text}\n", encoding="utf-8")
                total += 1
                if k == per_model:
                    break
    print(total, "texts in", out)


if __name__ == "__main__":
    main()
