#!/usr/bin/env python3
"""render: turn any deliverable into PNG images that can be looked at and reviewed.

  python3 render.py <file-or-url> [--out DIR] [--pages N] [--widths 390,1280,1440] [--size WxH] [--dpi 80] [--keynote]

  .pptx .ppt .key .odp .docx .doc .odt .xlsx .xls .ods .rtf
        -> PDF with LibreOffice (soffice), then one PNG per slide or page (pdftoppm).
           With --keynote on a Mac with Keynote (or Pages for documents): exported
           through that app instead. Without either: the first page only,
           through macOS Quick Look.
  .pdf  -> one PNG per page (pdftoppm), the first --pages pages.
  .html .htm http(s)://
        -> screenshots at each width (Playwright CLI through npx, if installed),
           full page; --size WxH takes one exact viewport instead (a social image
           built in HTML, an email). Without Playwright: Chrome, Chromium, Edge or
           Brave headless, first screen only, and only widths of 500 and up,
           because headless Chrome lays a page out at least about 500 px wide and
           a phone capture from it would be wrong. Last resort: Quick Look.
  .svg  -> PNG through rsvg-convert or Quick Look.
  .png .jpg .jpeg .webp .gif
        -> listed as they are.

Prints the image paths, one per line, and a final line naming anything that
could not be rendered and how to fix it. Never installs anything.
Standard library only.
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile

OFFICE = {".pptx", ".ppt", ".key", ".odp", ".docx", ".doc", ".odt", ".xlsx", ".xls", ".ods", ".rtf"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def run(cmd, timeout=180):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def soffice():
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    mac = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    return mac if os.path.exists(mac) else None


def pdf_to_png(pdf, out, pages, dpi):
    if not shutil.which("pdftoppm"):
        return [], "pdftoppm (poppler) is missing: brew install poppler"
    prefix = os.path.join(out, os.path.splitext(os.path.basename(pdf))[0])
    for stale in glob.glob(glob.escape(prefix) + "-*.png"):
        os.remove(stale)
    run(["pdftoppm", "-png", "-r", str(dpi), "-f", "1", "-l", str(pages), pdf, prefix])
    return sorted(glob.glob(glob.escape(prefix) + "-*.png")), None


def quicklook(path, out, size=1600):
    if not shutil.which("qlmanage"):
        return []
    run(["qlmanage", "-t", "-s", str(size), "-o", out, path], timeout=60)
    return sorted(glob.glob(os.path.join(out, os.path.basename(path) + "*.png")))


def apple_export(path, out):
    """Export through Keynote (decks) or Pages (documents) on a Mac. Opens the app."""
    ext = os.path.splitext(path)[1].lower()
    app = "Keynote" if ext in {".pptx", ".ppt", ".key", ".odp"} else "Pages" if ext in {".docx", ".doc", ".odt", ".rtf"} else None
    if not app or not os.path.exists(f"/Applications/{app}.app") or not shutil.which("osascript"):
        return None
    pdf = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + ".pdf")
    script = (f'tell application "{app}"\n set d to open POSIX file "{os.path.abspath(path)}"\n'
              f' export d to POSIX file "{pdf}" as PDF\n close d saving no\nend tell')
    run(["osascript", "-e", script], timeout=300)
    return pdf if os.path.exists(pdf) else None


def render_office(path, out, pages, dpi, keynote=False):
    if keynote:
        pdf = apple_export(path, out)
        if pdf:
            return pdf_to_png(pdf, out, pages, dpi)
    office = soffice()
    if office:
        run([office, "--headless", "--convert-to", "pdf", "--outdir", out, path], timeout=300)
        pdf = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + ".pdf")
        if os.path.exists(pdf):
            return pdf_to_png(pdf, out, pages, dpi)
    images = quicklook(path, out)
    note = "only the first page rendered; for every slide and page install LibreOffice (brew install --cask libreoffice) or pass --keynote on a Mac with Keynote or Pages"
    return images, note if images else "nothing rendered; install LibreOffice: brew install --cask libreoffice"


def chrome():
    for path in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
                 "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"):
        if os.path.exists(path):
            return path
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
        if shutil.which(name):
            return shutil.which(name)
    return None


def chrome_shots(browser, target, out, sizes):
    """First-screen captures with headless Chrome; widths under 500 are skipped, not faked."""
    images, skipped = [], []
    profile = tempfile.mkdtemp(prefix="anti-slop-chrome-")
    for w, h in sizes:
        if w < 500:
            skipped.append(w)
            continue
        dest = os.path.join(out, f"screen-{w}.png")
        run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", f"--user-data-dir={profile}",
             f"--window-size={w},{h}", "--virtual-time-budget=4000", f"--screenshot={dest}", target], timeout=120)
        if os.path.exists(dest):
            images.append(dest)
    shutil.rmtree(profile, ignore_errors=True)
    return images, skipped


def render_web(target, out, widths, size=None):
    images, note = [], None
    sizes = [size] if size else [(w, 844 if w < 600 else (800 if w <= 1280 else 900)) for w in widths]
    npx = shutil.which("npx")
    if npx:
        for w, h in sizes:
            dest = os.path.join(out, f"screen-{w}.png")
            args = [npx, "--no-install", "playwright", "screenshot"] + ([] if size else ["--full-page"]) + [f"--viewport-size={w},{h}", target, dest]
            res = run(args, timeout=120)
            if res.returncode == 0 and os.path.exists(dest):
                images.append(dest)
    if not images and chrome():
        images, skipped = chrome_shots(chrome(), target, out, sizes)
        if images:
            note = "Playwright is not installed: first-screen captures through headless Chrome"
            if skipped:
                note += (f"; width {', '.join(map(str, skipped))} not captured, since headless Chrome lays out at least about 500 px wide."
                         " Check the phone width in a browser with device emulation, or install Playwright (npm i -D playwright && npx playwright install chromium)")
            return images, note
    if not images:
        note = "no screenshots: Playwright is not installed (npm i -D playwright && npx playwright install chromium)"
        if os.path.exists(target):
            images = quicklook(target, out)
            if images:
                note += "; a single Quick Look render was made instead"
    return images, note


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render a deliverable to PNG images for review.")
    ap.add_argument("target", help="file path or URL")
    ap.add_argument("--out", help="output folder (default: a new temp folder)")
    ap.add_argument("--pages", type=int, default=40, help="max slides or pages (default 40)")
    ap.add_argument("--widths", default="390,1280,1440", help="screen widths for web pages")
    ap.add_argument("--dpi", type=int, default=80, help="resolution for slides and pages (default 80)")
    ap.add_argument("--size", help="one exact viewport for web or SVG, e.g. 1200x630")
    ap.add_argument("--keynote", action="store_true", help="export decks and documents through Keynote or Pages (opens the app)")
    args = ap.parse_args(argv)

    target = args.target
    is_url = target.startswith(("http://", "https://"))
    if not is_url and not os.path.exists(target):
        print(f"render: not found: {target}", file=sys.stderr)
        return 2
    out = args.out or tempfile.mkdtemp(prefix="anti-slop-render-")
    os.makedirs(out, exist_ok=True)
    ext = "" if is_url else os.path.splitext(target)[1].lower()

    note = None
    size = tuple(int(v) for v in args.size.lower().split("x")) if args.size else None
    if is_url or ext in {".html", ".htm"}:
        images, note = render_web(target if is_url else "file://" + os.path.abspath(target), out, [int(w) for w in args.widths.split(",")], size)
    elif ext == ".pdf":
        images, note = pdf_to_png(target, out, args.pages, args.dpi)
    elif ext in OFFICE:
        images, note = render_office(target, out, args.pages, args.dpi, args.keynote)
    elif ext == ".svg":
        images = []
        if shutil.which("rsvg-convert"):
            dest = os.path.join(out, os.path.basename(target) + ".png")
            run(["rsvg-convert"] + (["-w", str(size[0]), "-h", str(size[1])] if size else []) + ["-o", dest, target])
            images = [dest] if os.path.exists(dest) else []
        images = images or quicklook(target, out)
        note = None if images else "nothing rendered: install librsvg (brew install librsvg)"
    elif ext in IMAGES:
        images = [os.path.abspath(target)]
    else:
        images = quicklook(target, out)
        note = None if images else f"no renderer for {ext or 'this file'}"

    for image in images:
        print(image)
    if note:
        print(f"note: {note}")
    if not images:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
