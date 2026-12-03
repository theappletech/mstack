#!/usr/bin/env python3
"""mstack deprecation hook: a PostToolUse hook for Edit, Write, and MultiEdit.

After Claude edits a .swift file, it looks at the text that was just written
for deprecated SwiftUI names (references/mac-lint/deprecated-names.json) and
adds a short note for Claude naming each one and its replacement. It never
blocks the edit, and it stays silent when nothing is found or anything fails.

It skips comments, strings, #if branches that never compile on macOS, and any
replacement the project's deployment target cannot use.

Turn it off with MSTACK_DEPRECATION_HOOK=off in the environment, or with
"deprecation_hook": false in .mac-lint.json at the project root. Suppress one
line with // mac-lint: ignore dep-01 (or the entry's id).
"""

import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # keep the plugin folder clean when importing mac-lint
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "references", "mac-lint", "deprecated-names.json"))
MAX_ITEMS = 10
PROJECT_MARKERS = (".mac-lint.json", "project.yml", "Package.swift", ".git")


def load_lint():
    spec = importlib.util.spec_from_file_location("mac_lint", os.path.join(HERE, "mac-lint.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def written_text(tool_name, tool_input):
    if "content" in tool_input:
        return tool_input.get("content") or ""
    if "new_string" in tool_input:
        return tool_input.get("new_string") or ""
    edits = tool_input.get("edits")
    if isinstance(edits, list):
        return "\n".join(e.get("new_string", "") for e in edits if isinstance(e, dict))
    return ""


def project_root(path, fallback):
    cur = os.path.dirname(os.path.abspath(path))
    home = os.path.expanduser("~")
    while True:
        names = set(os.listdir(cur)) if os.path.isdir(cur) else set()
        if names & set(PROJECT_MARKERS) or any(n.endswith(".xcodeproj") for n in names):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur or cur == home:
            return fallback or os.path.dirname(os.path.abspath(path))
        cur = parent


def special_matches(lint, rid, code):
    """Positions in masked code for entries a plain pattern cannot express."""
    found = []
    if rid == "dep-06":
        for m in re.finditer(r"\.onChange\s*\(", code):
            stop, args, closures = lint.call_extent(code, m.end() - 1)
            args_text = code[args[0]:args[1]] if args else ""
            if "of:" not in args_text:
                continue
            if "perform:" in args_text:
                found.append(m.start())
                continue
            if closures:
                body = code[closures[0][1] + 1:closures[0][2]]
                if re.match(r"\s*(\w+|\(\s*\w+\s*\))\s+in\b", body):
                    found.append(m.start())
    elif rid == "dep-10":
        for m in re.finditer(r"\.animation\s*\(", code):
            stop, args, closures = lint.call_extent(code, m.end() - 1)
            args_text = code[args[0]:args[1]] if args else ""
            if "value:" in args_text or closures:
                continue
            found.append(m.start())
    elif rid == "dep-11":
        for m in re.finditer(r"\.alert\s*\(\s*isPresented\s*:", code):
            stop, args, closures = lint.call_extent(code, m.start() + len(".alert"))
            args_text = code[args[0]:args[1]] if args else ""
            if "error:" in args_text:
                continue
            body = "".join(code[c[1]:c[2]] for c in closures)
            if "content:" in args_text or re.search(r"\bAlert\s*\(", body):
                found.append(m.start())
    return found


def main():
    if os.environ.get("MSTACK_DEPRECATION_HOOK", "").strip().lower() in ("0", "off", "false", "no"):
        return 0
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    tool_input = event.get("tool_input") or {}
    path = tool_input.get("file_path") or ""
    if not path.endswith(".swift") or not os.path.isfile(path):
        return 0
    text = written_text(event.get("tool_name", ""), tool_input)
    if not text.strip():
        return 0

    root = project_root(path, event.get("cwd"))
    config = {}
    cfg_path = os.path.join(root, ".mac-lint.json")
    if os.path.isfile(cfg_path):
        with open(cfg_path, encoding="utf-8") as fh:
            config = json.load(fh)
    if config.get("deprecation_hook") is False:
        return 0
    disabled = set(config.get("disable", []))

    lint = load_lint()
    if config.get("target"):
        target, target_src = lint.parse_version(str(config["target"])), ".mac-lint.json"
    else:
        target, target_src = lint.detect_target(root)

    with open(DATA, encoding="utf-8") as fh:
        entries = json.load(fh)["entries"]

    code = lint.mask_non_mac(lint.mask_source(text))
    raw_lines = text.split("\n")
    starts = [0]
    for i, ch in enumerate(text):
        if ch == "\n":
            starts.append(i + 1)
    with open(path, encoding="utf-8", errors="replace") as fh:
        file_lines = fh.read().split("\n")

    def fragment_line(pos):
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= pos:
                lo = mid
            else:
                hi = mid - 1
        return lo

    items = []
    seen = set()
    for e in entries:
        rid = e["id"]
        if rid in disabled:
            continue
        floor = lint.parse_version(e["replacement_macos"])
        if target and floor and target < floor:
            continue
        if e["kind"] == "regex":
            positions = [m.start() for m in re.finditer(e["pattern"], code)]
        else:
            positions = special_matches(lint, rid, code)
        for pos in positions:
            idx = fragment_line(pos)
            raw = raw_lines[idx] if idx < len(raw_lines) else ""
            ig = re.search(r"mac-lint:\s*ignore\s+([\w\-, ]+)", raw)
            if ig and (rid in ig.group(1) or "all" in ig.group(1)):
                continue
            stripped = raw.strip()
            line_no = next((n + 1 for n, l in enumerate(file_lines) if stripped and l.strip() == stripped), None)
            key = (rid, line_no if line_no else idx)
            if key in seen:
                continue
            seen.add(key)
            items.append((line_no, e))

    if not items:
        return 0
    items.sort(key=lambda it: (it[0] or 0))
    name = os.path.basename(path)
    lines = []
    for line_no, e in items[:MAX_ITEMS]:
        where = "line {}".format(line_no) if line_no else "the new text"
        lines.append("- {} [{}]: {} is deprecated as of macOS {}. {} replaces it (macOS {}).".format(
            where, e["id"], e["name"], e["deprecated_macos"], e["replacement"], e["replacement_macos"]))
    if len(items) > MAX_ITEMS:
        lines.append("- and {} more.".format(len(items) - MAX_ITEMS))
    target_text = lint.fmt_version(target) if target else "unknown"
    message = (
        "mstack deprecation check for {} (macOS target {}): the code just written uses deprecated SwiftUI API.\n"
        "{}\n"
        "This note is advisory and the edit was applied. A line can opt out with // mac-lint: ignore <id>, "
        "and the check is off when .mac-lint.json sets \"deprecation_hook\": false."
    ).format(name, target_text, "\n".join(lines))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": message}}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
