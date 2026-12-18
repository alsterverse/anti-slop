"""Fetch a URL and save its visible text verbatim: python3 fetch_text.py URL OUT.raw.txt
HTML is reduced to visible text with one block per line; PDF goes through pdftotext.
No retries with other user agents: a refusal is reported, not worked around."""
import html.parser, pathlib, re, subprocess, sys, tempfile, urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) text-corpus-research/1.0"
SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "template", "button", "select"}
BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article", "blockquote", "dd", "dt", "td", "th", "pre", "hr", "main", "figcaption", "ul", "ol", "table"}


class Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def main():
    url, out = sys.argv[1], pathlib.Path(sys.argv[2])
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            body, ctype = r.read(), r.headers.get("Content-Type", "")
    except Exception as e:
        sys.exit(f"unreadable: {url} ({e})")
    if "pdf" in ctype or body[:5] == b"%PDF-":
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(body); f.flush()
            text = subprocess.run(["pdftotext", "-enc", "UTF-8", f.name, "-"], capture_output=True, text=True).stdout
    else:
        enc = re.search(r"charset=([\w-]+)", ctype)
        raw = body.decode(enc.group(1) if enc else "utf-8", errors="replace")
        p = Text(); p.feed(raw)
        text = "".join(p.parts)
    lines = [re.sub(r"[ \t ]+", " ", l).strip() for l in text.splitlines()]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"url: {url}\n\n{text}\n", encoding="utf-8")
    print(f"OK {len(text.split())} words -> {out}")


if __name__ == "__main__":
    main()
