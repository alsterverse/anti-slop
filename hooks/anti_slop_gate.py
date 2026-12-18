#!/usr/bin/env python3
"""anti-slop gate: a PreToolUse hook for Write, Edit and MultiEdit.

Before the first write to a visual file in a session (UI code, SVG, or a script
that builds and saves a deck, document, workbook or PDF), it checks the session
transcript for signs that the anti-slop-design skill is loaded. If it is not,
the write is denied with an instruction to load the skill first. Once the skill
is loaded, every later write passes.

Never gated: the skill's own repository, tests and fixtures, and any file that
contains the marker slop-ignore-file. Off until switched on, so installing
the plugin changes nothing: ANTI_SLOP_HOOKS=on, or a file named .anti-slop-on in
the project root. Off again for a project: a file named .anti-slop-off in its
root, or ANTI_SLOP_GATE=off. Fails open: any error lets the write through.
Standard library only.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(REPO, "skills", "anti-slop-design", "scripts"))
try:
    from slopcheck import is_generator_source
except Exception:  # without the linter, never treat a script as a generator
    def is_generator_source(text):
        return False

UI_EXTENSIONS = {".html", ".htm", ".css", ".scss", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".svg"}
SCRIPT_EXTENSIONS = {".js", ".ts", ".mjs", ".cjs", ".py", ".jsx", ".tsx"}
EXCLUDED_PARTS = ("/node_modules/", "/.git/", "/dist/", "/build/", "/.next/", "/out/", "/coverage/",
                  "/tests/", "/test/", "/__tests__/", "/fixtures/", "/__fixtures__/")

# Any of these in the transcript means the design skill was loaded in this session. Exact names, so that
# loading anti-slop-copy (the copy skill in the same plugin) does not open the gate for visual work.
MARKERS = (
    b'"skill":"anti-slop-design"',
    b'"skill": "anti-slop-design"',
    b'"skill":"anti-slop:anti-slop-design"',
    b'"skill": "anti-slop:anti-slop-design"',
    b"<command-name>/anti-slop-design<",
    b"<command-name>/anti-slop:anti-slop-design<",
    b"Generated UI fails in the same predictable ways",
)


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
    if os.environ.get("ANTI_SLOP_GATE", "").lower() in {"off", "0", "false", "no"}:
        return True
    root = data.get("cwd") or os.getcwd()
    return os.path.exists(os.path.join(root, ".anti-slop-off"))


def excluded(path: str) -> bool:
    norm = os.path.abspath(path).replace("\\", "/")
    if norm.startswith(REPO.replace("\\", "/") + "/"):
        return True
    if any(part in norm for part in EXCLUDED_PARTS):
        return True
    return bool(re.search(r"\.(?:test|spec)\.[jt]sx?$|^test_.*\.py$|_test\.py$", os.path.basename(norm)))


def proposed_text(path: str, tool_input: dict) -> str:
    parts = [tool_input.get("content") or "", tool_input.get("new_string") or ""]
    parts += [e.get("new_string") or "" for e in tool_input.get("edits") or []]
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            parts.append(f.read(200_000))
    except OSError:
        pass
    return "\n".join(parts)


def is_target(path: str, tool_input: dict) -> bool:
    if excluded(path):
        return False
    ext = os.path.splitext(path)[1].lower()
    if ext not in UI_EXTENSIONS and ext not in SCRIPT_EXTENSIONS:
        return False
    text = proposed_text(path, tool_input)
    if "slop-ignore-file" in text:
        return False
    return ext in UI_EXTENSIONS or is_generator_source(text)


def skill_loaded(transcript_path: str) -> bool:
    try:
        with open(transcript_path, "rb") as f:
            data = f.read()
    except OSError:
        return True  # cannot tell; do not block
    return any(marker in data for marker in MARKERS)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if opted_out(data):
        return 0
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("path") or ""
    if not path or not is_target(path, tool_input):
        return 0
    transcript = data.get("transcript_path")
    if not transcript or skill_loaded(transcript):
        return 0

    reason = (
        f"{os.path.basename(path)} builds something visual (UI, graphics, a deck, a document, a workbook or a PDF), "
        "and the anti-slop-design skill is not loaded in this session. "
        'Load it first with the Skill tool (skill: "anti-slop-design"), pick the medium and mode as the skill says, '
        "then make this write again. It is needed once per session. "
        "To exempt a file: the marker slop-ignore-file in a comment. For a project: a file .anti-slop-off in its root."
    )
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
