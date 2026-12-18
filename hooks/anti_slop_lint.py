#!/usr/bin/env python3
"""anti-slop lint: a PostToolUse hook for Write, Edit, MultiEdit and Bash.

Write, Edit, MultiEdit: after a UI file, an SVG or a generator script (one that
builds and saves a deck, document, workbook or PDF) is written, it runs the
design linter (anti-slop-design's slopcheck.py) on it, and the copy linters
(anti-slop-copy's copycheck.py for English, anti-slop-copy-sv's copycheck_sv.py
for Swedish; each checks only text in its own language) on UI files, and sends floor violations (FAIL)
back to Claude so they are fixed at once. For Edit and MultiEdit only the lines just written are
judged. Project-wide checks are left to the full lint in the skill's Check step.

Bash: only when the command ran a generator script or a converter (soffice,
pandoc, weasyprint, a print-to-PDF), it lints the .pptx, .docx, .xlsx or .pdf
files that the command named or that appeared in the project in the last two
minutes, with both linters. Each file
version is reported once per session.

Never linted: the skill's own repository, tests and fixtures, and files that
contain the marker slop-ignore-file. Off until switched on, so installing the
plugin changes nothing: ANTI_SLOP_HOOKS=on, or a file named .anti-slop-on in the
project root. Off again for a project: a file named .anti-slop-off in its root,
or ANTI_SLOP_LINT=off. Fails open: any error is silent. Standard library only.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
SLOPCHECK = os.path.join(REPO, "skills", "anti-slop-design", "scripts", "slopcheck.py")
COPYCHECKS = (os.path.join(REPO, "skills", "anti-slop-copy", "scripts", "copycheck.py"),
              os.path.join(REPO, "skills", "anti-slop-copy-sv", "scripts", "copycheck_sv.py"))
COPY_EXTENSIONS = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".svg", ".pptx", ".docx", ".xlsx", ".pdf"}
sys.path.insert(0, os.path.dirname(SLOPCHECK))
try:
    from slopcheck import is_generator_source
except Exception:
    def is_generator_source(text):
        return False

UI_EXTENSIONS = {".html", ".htm", ".css", ".scss", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".svg"}
SCRIPT_EXTENSIONS = {".js", ".ts", ".mjs", ".cjs", ".py", ".jsx", ".tsx"}
DELIVERABLES = {".pptx", ".docx", ".xlsx", ".pdf"}
EXCLUDED_PARTS = ("/node_modules/", "/.git/", "/dist/", "/build/", "/.next/", "/out/", "/coverage/",
                  "/tests/", "/test/", "/__tests__/", "/fixtures/", "/__fixtures__/")
RECENT_SECONDS = 120
MAX_REPORTED = 10
CONVERTER_RE = re.compile(r"\b(?:soffice|libreoffice)\b.*--convert-to|\bpandoc\b.*\s-o\s|\bwkhtmltopdf\b|\bweasyprint\b|"
                          r"--print-to-pdf|\bplaywright\s+pdf\b|\b(?:pdflatex|xelatex|lualatex|typst)\b")
SCRIPT_TOKEN_RE = re.compile(r"""(?:^|[\s"'=])([^\s"'=;&|]+\.(?:js|mjs|cjs|ts|py))(?=$|[\s"';&|])""")
DELIVERABLE_TOKEN_RE = re.compile(r"""(?:"([^"]+\.(?:pptx|docx|xlsx|pdf))"|'([^']+\.(?:pptx|docx|xlsx|pdf))'|([^\s"';&|]+\.(?:pptx|docx|xlsx|pdf)))(?=$|[\s"';&|])""", re.I)


ON = {"on", "1", "true", "yes"}


def switched_on(data: dict) -> bool:
    """The hooks are off until switched on: ANTI_SLOP_HOOKS=on (in settings.json env, for a user or a project),
    or an empty file .anti-slop-on in the project root."""
    if os.environ.get("ANTI_SLOP_HOOKS", "").lower() in ON:
        return True
    roots = {data.get("cwd") or os.getcwd(), os.environ.get("CLAUDE_PROJECT_DIR") or ""}
    return any(r and os.path.exists(os.path.join(r, ".anti-slop-on")) for r in roots)


def opted_out(data: dict) -> bool:
    if not switched_on(data):
        return True
    if os.environ.get("ANTI_SLOP_LINT", "").lower() in {"off", "0", "false", "no"}:
        return True
    root = data.get("cwd") or os.getcwd()
    return os.path.exists(os.path.join(root, ".anti-slop-off"))


def excluded(path: str, deliverable: bool = False) -> bool:
    norm = os.path.abspath(path).replace("\\", "/")
    if norm.startswith(REPO.replace("\\", "/") + "/"):
        return True
    parts = ("/node_modules/", "/.git/", "/tests/", "/test/", "/__tests__/", "/fixtures/", "/__fixtures__/") if deliverable else EXCLUDED_PARTS
    if any(part in norm for part in parts):
        return True
    return bool(re.search(r"\.(?:test|spec)\.[jt]sx?$|^test_.*\.py$|_test\.py$", os.path.basename(norm)))


def read(path: str, limit: int = 200_000) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def is_target(path: str) -> bool:
    if excluded(path):
        return False
    ext = os.path.splitext(path)[1].lower()
    if ext not in UI_EXTENSIONS and ext not in SCRIPT_EXTENSIONS:
        return False
    text = read(path)
    if "slop-ignore-file" in text:
        return False
    return ext in UI_EXTENSIONS or is_generator_source(text)


def slopcheck(path: str):
    """Findings from the design linter, and from the copy linters where they read the file type."""
    out = subprocess.run([sys.executable, "-I", SLOPCHECK, path, "--json", "--no-project"], capture_output=True, text=True, timeout=60)
    result = json.loads(out.stdout)
    if os.path.splitext(path)[1].lower() in COPY_EXTENSIONS:
        for script in COPYCHECKS:
            if not os.path.exists(script):
                continue
            try:
                out = subprocess.run([sys.executable, "-I", script, path, "--json"], capture_output=True, text=True, timeout=60)
                result["findings"] = result.get("findings", []) + json.loads(out.stdout).get("findings", [])
            except Exception:
                pass
    return result


def runs_generator(command: str, cwd: str) -> bool:
    if CONVERTER_RE.search(command):
        return True
    for m in SCRIPT_TOKEN_RE.finditer(command):
        script = os.path.normpath(os.path.join(cwd, os.path.expanduser(m.group(1))))
        if os.path.isfile(script) and not excluded(script):
            text = read(script)
            if "slop-ignore-file" not in text and is_generator_source(text):
                return True
    return False


def produced_files(command: str, cwd: str):
    now = time.time()
    found = set()
    for m in DELIVERABLE_TOKEN_RE.finditer(command):
        found.add(os.path.normpath(os.path.join(cwd, os.path.expanduser(next(g for g in m.groups() if g)))))
    scanned = 0
    for root, dirs, files in os.walk(cwd):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in {"node_modules", "venv", ".venv"}]
        if root.count(os.sep) - cwd.count(os.sep) >= 2:
            dirs[:] = []
        for name in files:
            scanned += 1
            if os.path.splitext(name)[1].lower() in DELIVERABLES and not name.startswith("~$"):
                found.add(os.path.join(root, name))
        if scanned > 2000:
            break
    recent = []
    for p in found:
        try:
            if os.path.isfile(p) and now - os.path.getmtime(p) < RECENT_SECONDS and not excluded(p, deliverable=True):
                recent.append(p)
        except OSError:
            pass
    return sorted(recent)


def lint_bash(data: dict) -> int:
    cwd = data.get("cwd") or os.getcwd()
    command = (data.get("tool_input") or {}).get("command") or ""
    if not runs_generator(command, cwd):
        return 0
    files = produced_files(command, cwd)
    if not files:
        return 0
    session = re.sub(r"[^\w-]", "", str(data.get("session_id") or "nosession"))[:80]
    cache_path = os.path.join(tempfile.gettempdir(), f"anti-slop-lint-{session}.json")
    try:
        with open(cache_path) as f:
            cache = json.load(f)
    except Exception:
        cache = {}
    lines, total = [], 0
    for path in files:
        mtime = os.path.getmtime(path)
        if cache.get(path) == mtime:
            continue
        try:
            result = slopcheck(path)
        except Exception:
            continue
        cache[path] = mtime
        fails = [f for f in result.get("findings", []) if f.get("tier") == "FAIL"]
        total += len(fails)
        for f in fails[:MAX_REPORTED]:
            lines.append(f"- {os.path.basename(path)}: {f['check']}: {f['message']}. Fix: {f['fix']}")
    try:
        tmp = cache_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(cache, f)
        os.replace(tmp, cache_path)
    except OSError:
        pass
    if not lines:
        return 0
    reason = (
        f"anti-slop: {total} floor violations in what was just generated. Fix them in the source (the script, the template or the data) "
        "and generate again. If the file is not your deliverable but something outside the task, report it instead of changing it.\n"
        + "\n".join(lines)
    )
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0


def touched_ranges(tool_name: str, tool_input: dict, content: str):
    """Line ranges written by this call, or None for the whole file."""
    if tool_name == "Write":
        return None
    edits = tool_input.get("edits") if tool_name == "MultiEdit" else [tool_input]
    ranges = []
    for edit in edits or []:
        new = edit.get("new_string") or ""
        if not new.strip():
            continue
        index = content.find(new)
        if index < 0:
            return None  # cannot place the edit; judge the whole file
        start = content.count("\n", 0, index) + 1
        ranges.append((start, start + new.count("\n")))
    return ranges


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if opted_out(data) or not os.path.exists(SLOPCHECK):
        return 0
    tool_name = data.get("tool_name") or ""
    if tool_name == "Bash":
        return lint_bash(data)
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("path") or ""
    if not path or not os.path.isfile(path) or not is_target(path):
        return 0
    try:
        result = slopcheck(path)
    except Exception:
        return 0

    fails = [f for f in result.get("findings", []) if f.get("tier") == "FAIL" and f.get("line")]
    ranges = touched_ranges(tool_name, tool_input, read(path, 5_000_000))
    if ranges is not None:
        fails = [f for f in fails if any(a <= f["line"] <= b for a, b in ranges)]
    if not fails:
        return 0

    lines = [f"- line {f['line']}, {f['check']}: {f['message']}. Fix: {f['fix']}" for f in fails[:MAX_REPORTED]]
    if len(fails) > MAX_REPORTED:
        lines.append(f"- and {len(fails) - MAX_REPORTED} more")
    reason = (
        f"anti-slop: {len(fails)} floor violations in {os.path.basename(path)}, just written. "
        "The floor cannot be waived, so fix them now before going on:\n" + "\n".join(lines)
    )
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
