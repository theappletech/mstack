#!/usr/bin/env python3
"""mac-lint: a static pass over SwiftUI and AppKit source for Mac-nativeness.

It looks for missing Mac affordances (no Settings scene, icon buttons without
tooltips, rows without context menus), iOS-only APIs, hard-coded colors and
font sizes, and SwiftUI names that do not exist. It prints file:line findings
and a 0 to 100 score, and exits non-zero only on hard fails (invented APIs),
or on new findings when --fail-on-new is used with a baseline.

The checks are heuristics on source text, not a Swift parser. Treat warnings
as strong leads: read the view before reporting one, and suppress false
positives with a comment:

    // mac-lint: ignore nat-02            (this line, or the next line)
    // mac-lint: ignore-file mac-color    (the whole file)

Runs on Python 3.9 or later, on macOS and Linux. No third-party packages.
"""

import argparse
import bisect
import json
import os
import re
import sys

VERSION = "0.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.normpath(os.path.join(HERE, "..", "references", "mac-lint"))

SKIP_DIRS = {
    ".git", ".build", ".swiftpm", "DerivedData", "Pods", "Carthage", "build",
    ".mstack", "node_modules", "SourcePackages", "checkouts",
}

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
LABELED_CLOSURE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*:\s*\{")
APP_LEVEL = {"nat-13", "nat-14", "nat-14b"}  # app-wide decisions count once in the score
NON_MAC_OS = {"iOS", "watchOS", "tvOS", "visionOS", "xrOS"}
SUPPRESS = re.compile(r"mac-lint:\s*ignore(-file)?\s+([A-Za-z0-9_\-, ]+)")


# ---------------------------------------------------------------------------
# Source preparation: blank comments, strings, non-Mac #if branches, previews.
# Everything keeps its length and newlines, so offsets map to real lines.
# ---------------------------------------------------------------------------

def _blank(out, a, b):
    for k in range(a, b):
        if out[k] != "\n":
            out[k] = " "


def _skip_interpolation(src, j):
    """src[j] is '(' after a backslash inside a string. Return index after ')'."""
    depth = 0
    n = len(src)
    while j < n:
        ch = src[j]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return j + 1
        elif ch == '"':
            k = j + 1
            while k < n and src[k] != '"' and src[k] != "\n":
                k += 2 if src[k] == "\\" else 1
            j = k
        j += 1
    return n


def mask_source(src):
    out = list(src)
    n = len(src)
    i = 0
    raw_start = re.compile(r'(#+)("""|")')
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            _blank(out, i, j)
            i = j
            continue
        if src.startswith("/*", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if src.startswith("/*", j):
                    depth, j = depth + 1, j + 2
                elif src.startswith("*/", j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            _blank(out, i, j)
            i = j
            continue
        if c == "#":
            m = raw_start.match(src, i)
            if m:
                close = m.group(2) + m.group(1)
                j = src.find(close, m.end())
                j = n if j < 0 else j + len(close)
                _blank(out, m.end(), max(m.end(), j - len(close)))
                i = j
                continue
        if c == '"':
            if src.startswith('"""', i):
                j = i + 3
                while j < n and not src.startswith('"""', j):
                    if src[j] == "\\" and j + 1 < n and src[j + 1] == "(":
                        j = _skip_interpolation(src, j + 1)
                        continue
                    j += 2 if src[j] == "\\" else 1
                end = min(n, j + 3)
                _blank(out, i + 3, min(j, n))
                i = end
                continue
            j = i + 1
            while j < n and src[j] != '"' and src[j] != "\n":
                if src[j] == "\\" and j + 1 < n and src[j + 1] == "(":
                    j = _skip_interpolation(src, j + 1)
                    continue
                j += 2 if src[j] == "\\" else 1
            _blank(out, i + 1, min(j, n))
            i = j + 1
            continue
        i += 1
    return "".join(out)


def _mac_branch(cond):
    """True: this branch compiles on macOS. False: it never does. None: unknown."""
    c = re.sub(r"\s+", "", cond)
    if "!os(macOS)" in c:
        return False
    if "os(macOS)" in c:
        return True
    oses = re.findall(r"os\((\w+)\)", c)
    if oses and "!" not in c and all(o in NON_MAC_OS for o in oses):
        return False
    return None


def mask_non_mac(code):
    """Blank #if branches that never compile on macOS, and the directives."""
    lines = code.split("\n")
    stack = []  # each frame: [include_now, some_branch_definitely_mac]
    for idx, line in enumerate(lines):
        s = line.strip()
        directive = re.match(r"#(if|elseif|else|endif)\b(.*)", s)
        if directive:
            kind, cond = directive.group(1), directive.group(2)
            if kind == "if":
                v = _mac_branch(cond)
                stack.append([v is not False, v is True])
            elif kind == "elseif" and stack:
                v = _mac_branch(cond)
                frame = stack[-1]
                frame[0] = (not frame[1]) and v is not False
                frame[1] = frame[1] or v is True
            elif kind == "else" and stack:
                frame = stack[-1]
                frame[0] = not frame[1]
            elif kind == "endif" and stack:
                stack.pop()
            lines[idx] = " " * len(line)
            continue
        if any(not f[0] for f in stack):
            lines[idx] = " " * len(line)
    return "\n".join(lines)


def match_bracket(code, i):
    """code[i] is an opening bracket. Return the index just after its match."""
    pairs = {"(": ")", "{": "}", "[": "]"}
    o = code[i]
    c = pairs[o]
    depth = 0
    n = len(code)
    j = i
    while j < n:
        ch = code[j]
        if ch == o:
            depth += 1
        elif ch == c:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return n


def skip_ws(code, i):
    n = len(code)
    while i < n and code[i] in " \t\r\n":
        i += 1
    return i


def blank_previews(code):
    out = list(code)
    for m in re.finditer(r"#Preview\b", code):
        j = skip_ws(code, m.end())
        if j < len(code) and code[j] == "(":
            j = skip_ws(code, match_bracket(code, j))
        if j < len(code) and code[j] == "{":
            _blank(out, m.start(), match_bracket(code, j))
    code = "".join(out)
    for m in re.finditer(r"\bstruct\s+\w+\s*:\s*[^{]*\bPreviewProvider\b[^{]*\{", code):
        _blank(out, m.start(), match_bracket(code, m.end() - 1))
    return "".join(out)


# ---------------------------------------------------------------------------
# Expressions: calls, trailing closures, and modifier chains.
# ---------------------------------------------------------------------------

def call_extent(code, i):
    """i is just after a callee name. Consume (args) and trailing closures.
    Returns (end, args_span or None, closures) where closures is a list of
    (label or None, start, end) spans including the braces."""
    n = len(code)
    args = None
    closures = []
    j = skip_ws(code, i)
    if j < n and code[j] == "(":
        end = match_bracket(code, j)
        args = (j, end)
        i = end
        j = skip_ws(code, i)
    if j < n and code[j] == "{":
        end = match_bracket(code, j)
        closures.append((None, j, end))
        i = end
        while True:
            j = skip_ws(code, i)
            m = LABELED_CLOSURE.match(code, j)
            if not m:
                break
            brace = m.end() - 1
            end = match_bracket(code, brace)
            closures.append((m.group(1), brace, end))
            i = end
    return i, args, closures


def modifier_chain(code, i):
    """Collect .modifier calls that follow position i. Returns (end, names)."""
    n = len(code)
    names = []
    while True:
        j = skip_ws(code, i)
        if j < n and code[j] == ".":
            m = IDENT.match(code, j + 1)
            if not m:
                break
            names.append(m.group(0))
            i, _, _ = call_extent(code, m.end())
        else:
            break
    return i, names


# ---------------------------------------------------------------------------
# Project files, targets, declarations.
# ---------------------------------------------------------------------------

def parse_version(text):
    parts = re.findall(r"\d+", text)
    if not parts:
        return None
    nums = [int(p) for p in parts[:3]]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def fmt_version(v):
    if v is None:
        return "unknown"
    return ".".join(str(x) for x in (v if v[2] else v[:2]))


def detect_target(root):
    """Return (version tuple or None, source description)."""
    app_found = []
    pkg_found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            try:
                if name == "project.pbxproj" or name.endswith(".xcconfig"):
                    text = open(path, encoding="utf-8", errors="replace").read()
                    for m in re.finditer(r"MACOSX_DEPLOYMENT_TARGET\s*=\s*\"?([0-9.]+)", text):
                        app_found.append((parse_version(m.group(1)), rel))
                elif name in ("project.yml", "project.yaml"):
                    text = open(path, encoding="utf-8", errors="replace").read()
                    for m in re.finditer(r"\bmacOS\s*:\s*[\"']?([0-9][0-9.]*)", text):
                        app_found.append((parse_version(m.group(1)), rel))
                    for m in re.finditer(r"\bdeploymentTarget\s*:\s*[\"']?([0-9][0-9.]*)", text):
                        app_found.append((parse_version(m.group(1)), rel))
                    for m in re.finditer(r"MACOSX_DEPLOYMENT_TARGET\s*:\s*\"?([0-9.]+)", text):
                        app_found.append((parse_version(m.group(1)), rel))
                elif name == "Package.swift":
                    text = open(path, encoding="utf-8", errors="replace").read()
                    for m in re.finditer(r"\.macOS\s*\(\s*\.v([0-9_]+)\s*\)", text):
                        pkg_found.append((parse_version(m.group(1).replace("_", ".")), rel))
                    for m in re.finditer(r"\.macOS\s*\(\s*\"([0-9.]+)\"\s*\)", text):
                        pkg_found.append((parse_version(m.group(1)), rel))
            except OSError:
                continue
    found = [f for f in (app_found or pkg_found) if f[0]]
    if not found:
        return None, "not found"
    best = min(found, key=lambda f: f[0])
    return best[0], best[1]


def swift_files(root, include_tests, excludes):
    if os.path.isfile(root):
        return [root] if root.endswith(".swift") else []
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        keep = []
        for d in dirnames:
            if d in SKIP_DIRS or d.endswith(".xcodeproj") or d.endswith(".xcassets"):
                continue
            if not include_tests and (d.endswith("Tests") or d == "Tests"):
                continue
            keep.append(d)
        dirnames[:] = sorted(keep)
        for name in sorted(filenames):
            if not name.endswith(".swift") or name == "Package.swift":
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            if any(re.search(x, rel) for x in excludes):
                continue
            files.append(path)
    return files


DECL = re.compile(
    r"\b(struct|class|extension|enum)\s+([A-Za-z_]\w*)\s*(<[^{]*?>)?\s*:\s*([^{]*?)\{")


class Source:
    def __init__(self, path, rel, raw):
        self.path = path
        self.rel = rel
        self.raw = raw
        code = mask_source(raw)
        code = mask_non_mac(code)
        self.code = blank_previews(code)
        self.line_starts = [0] + [m.end() for m in re.finditer(r"\n", raw)]
        self.decls = []  # (kind, name, start, end, conformance)
        for m in DECL.finditer(self.code):
            conf = m.group(4)
            if re.search(r"\bApp\b", conf):
                kind = "app"
            elif re.search(r"\bScene\b", conf):
                kind = "scene"
            elif re.search(r"\bView\b", conf):
                kind = "view"
            else:
                continue
            end = match_bracket(self.code, m.end() - 1)
            self.decls.append((kind, m.group(2), m.start(), end))
        self.ignores_line, self.ignores_file = self._suppressions()

    def line_of(self, pos):
        return bisect.bisect_right(self.line_starts, pos)

    def decl_at(self, pos):
        best = None
        for d in self.decls:
            if d[2] <= pos < d[3] and (best is None or d[3] - d[2] < best[3] - best[2]):
                best = d
        return best

    def _suppressions(self):
        by_line = {}
        whole = set()
        lines = self.raw.split("\n")
        for idx, line in enumerate(lines, start=1):
            m = SUPPRESS.search(line)
            if not m:
                continue
            ids = {x.strip() for x in re.split(r"[,\s]+", m.group(2)) if x.strip()}
            if m.group(1):
                whole |= ids
                continue
            by_line.setdefault(idx, set()).update(ids)
            if line.strip().startswith("//"):
                by_line.setdefault(idx + 1, set()).update(ids)
        return by_line, whole

    def suppressed(self, rule, line):
        for ids in (self.ignores_file, self.ignores_line.get(line, set())):
            if rule in ids or "all" in ids:
                return True
        return False


# ---------------------------------------------------------------------------
# Checks.
# ---------------------------------------------------------------------------

class Linter:
    def __init__(self, rules, invented, target, disabled):
        self.meta = rules["rules"]
        self.rules = rules
        self.invented = [(e["id"], re.compile(e["pattern"]), e["use"]) for e in invented["entries"]]
        self.target = target
        self.disabled = set(disabled)
        self.gated = set()
        self.findings = []
        self._seen = set()

    def active(self, rule):
        if rule in self.disabled:
            return False
        floor = self.meta.get(rule, {}).get("floor")
        if self.target and floor and self.target < parse_version(floor):
            self.gated.add(rule)
            return False
        return True

    def add(self, src, rule, pos, detail="", severity=None, fix=None, title=None):
        line = src.line_of(pos)
        if src.suppressed(rule, line):
            return
        key = (rule, src.rel, line)
        if key in self._seen:
            return
        self._seen.add(key)
        meta = self.meta.get(rule, {})
        decl = src.decl_at(pos)
        self.findings.append({
            "rule": rule,
            "severity": severity or meta.get("severity", "warning"),
            "category": meta.get("category", "invented"),
            "file": src.rel,
            "line": line,
            "view": decl[1] if decl else None,
            "message": (title or meta.get("title", "")) + (": " + detail if detail else ""),
            "fix": fix or meta.get("fix", ""),
        })

    # -- whole-file pattern checks ------------------------------------------

    def check_patterns(self, src):
        code = src.code
        for rid, rx, use in self.invented:
            if rid in self.disabled:
                continue
            for m in rx.finditer(code):
                self.add(src, rid, m.start(), m.group(0).strip().rstrip("( "), severity="fail",
                         fix="Use " + use, title="Invented SwiftUI API")

        if self.active("nat-12"):
            rx = re.compile(r"\.(navigationBarTitle|navigationBarTitleDisplayMode|navigationBarItems|"
                            r"navigationBarHidden|topBarLeading|"
                            r"topBarTrailing|navigationBarLeading|navigationBarTrailing|bottomBar)\b")
            for m in rx.finditer(code):
                self.add(src, "nat-12", m.start(), "." + m.group(1))

        if self.active("nat-11"):
            for m in re.finditer(r"\bNavigationView\b", code):
                self.add(src, "nat-11", m.start(), "NavigationView is deprecated and iOS-shaped")

        if self.active("nat-14b"):
            for m in re.finditer(r"\bNSStatusItem\b|NSStatusBar\.system\b", code):
                self.add(src, "nat-14b", m.start())

        if self.active("mac-color"):
            rx = re.compile(r"\b(Color|NSColor|UIColor)\s*\(\s*(red|hue|white|hex|rgb|rgba|calibratedRed|"
                            r"srgbRed|deviceRed|calibratedWhite|deviceWhite|genericGamma22White|"
                            r"\.sRGB|\.sRGBLinear|\.displayP3)\b|#colorLiteral\s*\(")
            for m in rx.finditer(code):
                self.add(src, "mac-color", m.start(), m.group(0).rstrip("( "))
        if self.active("mac-color-bw"):
            for m in re.finditer(r"\b(Color|NSColor)\.(black|white)\b", code):
                self.add(src, "mac-color-bw", m.start(), m.group(0))

        if self.active("mac-font"):
            rx = re.compile(r"\.system\s*\(\s*size\s*:\s*[0-9]|"
                            r"\bNSFont\.(systemFont|boldSystemFont|monospacedSystemFont|"
                            r"monospacedDigitSystemFont)\s*\(\s*ofSize\s*:\s*[0-9]|"
                            r"\.custom\s*\([^()]*\bsize\s*:\s*[0-9][^()]*\)")
            for m in rx.finditer(code):
                if "relativeTo" in m.group(0):
                    continue
                self.add(src, "mac-font", m.start())

        if self.active("mac-tap-a11y"):
            lines = code.split("\n")
            for m in re.finditer(r"\.onTapGesture\b", code):
                ln = src.line_of(m.start())
                window = "\n".join(lines[max(0, ln - 9):ln + 8])
                if ".isButton" not in window and ".accessibilityAction" not in window:
                    self.add(src, "mac-tap-a11y", m.start())

        if self.active("mac-offset"):
            for m in re.finditer(r"\.(offset|position)\s*\(", code):
                self.add(src, "mac-offset", m.start(), "." + m.group(1))

    # -- per-view checks -----------------------------------------------------

    def check_views(self, src, project):
        code = src.code
        for kind, name, start, end in src.decls:
            if kind != "view":
                continue
            body = code[start:end]

            def has(pattern):
                return re.search(pattern, body) is not None

            def first(pattern):
                m = re.search(pattern, body)
                return start + m.start() if m else start

            # nat-02: icon-only buttons with no .help
            if self.active("nat-02"):
                for m in re.finditer(r"\bButton\b(?=\s*[({])", body):
                    pos = start + m.start()
                    stop, args, closures = call_extent(code, start + m.end())
                    stop, chain = modifier_chain(code, stop)
                    label = None
                    args_text = code[args[0]:args[1]] if args else ""
                    lm = re.search(r"\blabel\s*:\s*\{", args_text)
                    if lm:
                        b = args[0] + lm.end() - 1
                        label = code[b:match_bracket(code, b)]
                    elif closures:
                        named = [c for c in closures if c[0] == "label"]
                        if named:
                            label = code[named[0][1]:named[0][2]]
                        elif "action:" in args_text:
                            label = code[closures[0][1]:closures[0][2]]
                    chain_text = code[pos:stop]
                    icon_only = ".iconOnly" in chain_text or (
                        label is not None and "Image" in label
                        and "Text" not in label and "Label" not in label)
                    if icon_only and "help" not in chain and ".help(" not in (label or ""):
                        self.add(src, "nat-02", pos)

            # nat-01: tap handling with no hover feedback
            if self.active("nat-01") and has(r"\.onTapGesture\b") and not has(
                    r"\.(onHover|onContinuousHover|hoverEffect)\b"):
                self.add(src, "nat-01", first(r"\.onTapGesture\b"))

            # nat-03: key handling without focus
            if self.active("nat-03") and has(r"\.(onKeyPress|onMoveCommand|onExitCommand|onCommand)\b") \
                    and not has(r"\.focusable\b|@FocusState\b|\.focused\s*\("):
                self.add(src, "nat-03", first(r"\.(onKeyPress|onMoveCommand|onExitCommand|onCommand)\b"))

            # nat-04 / nat-15: rows with actions and no context menu
            menu = r"\.contextMenu\b|\bNSMenu\b"
            for m in re.finditer(r"\b(List|Table|OutlineGroup)\b(?=\s*[({])", body):
                lstart = start + m.start()
                stop, _, _ = call_extent(code, start + m.end())
                stop, _ = modifier_chain(code, stop)
                region = code[lstart:stop]
                rows = {n for n in project["views"] if re.search(r"\b" + re.escape(n) + r"\b", region)}
                rows |= {d for n in rows for d in descendants(project, n)}
                if has(menu) or tree_has(project, rows, menu):
                    continue
                actions = r"\.onDelete\b|\.onMove\b|\.onTapGesture\b|\bButton\b(?=\s*[({])"
                if re.search(r"\.swipeActions\b", region) or tree_has(project, rows, r"\.swipeActions\b"):
                    if self.active("nat-15"):
                        self.add(src, "nat-15", lstart)
                elif re.search(actions, region) or tree_has(project, rows, actions):
                    if self.active("nat-04"):
                        self.add(src, "nat-04", lstart)

            # nat-05: drag without pointer style
            if self.active("nat-05") and has(r"\.(draggable|onDrag)\b|\bDragGesture\b") and not has(
                    r"\.pointerStyle\b|\bNSCursor\b"):
                self.add(src, "nat-05", first(r"\.(draggable|onDrag)\b|\bDragGesture\b"))

            # nat-06: Form with no formStyle here or in a view that contains this one
            if self.active("nat-06"):
                for m in re.finditer(r"\bForm\s*\{", body):
                    pos = start + m.start()
                    stop, _, _ = call_extent(code, start + m.start() + 4)
                    _, chain = modifier_chain(code, stop)
                    if "formStyle" in chain or has(r"\.formStyle\s*\("):
                        continue
                    if name in project["formstyle_parents"]:
                        continue
                    self.add(src, "nat-06", pos)

            # nat-07 candidate: dense controls at default size
            if self.active("nat-07"):
                controls = len(re.findall(r"\b(Toggle|Picker|Slider|Stepper|TextField|ColorPicker)\b", body))
                if controls >= 5 and not has(r"\.controlSize\b"):
                    self.add(src, "nat-07", first(r"\b(Toggle|Picker|Slider|Stepper|TextField|ColorPicker)\b"))

            # nat-08 candidate: list rows with several text fields
            if self.active("nat-08"):
                for m in re.finditer(r"\bList\b(?=\s*[({])", body):
                    stop, _, _ = call_extent(code, start + m.end())
                    region = code[start + m.start():stop]
                    if "HStack" in region and len(re.findall(r"\bText\s*\(", region)) >= 3:
                        self.add(src, "nat-08", start + m.start())

    # -- app and scene checks -----------------------------------------------

    def check_app(self, sources, project):
        app_parts = []
        for src in sources:
            for kind, name, start, end in src.decls:
                if kind in ("app", "scene"):
                    app_parts.append((src, kind, name, start, end))
        apps = [p for p in app_parts if p[1] == "app"]
        if not apps:
            return
        scene_text = "\n".join(p[0].code[p[3]:p[4]] for p in app_parts)
        scene_raw = "\n".join(p[0].raw[p[3]:p[4]] for p in app_parts)
        has_settings = bool(
            re.search(r"\bSettings\s*\{", scene_text)
            or re.search(r"CommandGroup\s*\(\s*replacing\s*:\s*\.appSettings", scene_text)
            or re.search(r"\b(Window|WindowGroup)\s*\([^)]*(settings|preferences)", scene_raw, re.I))
        for src, kind, name, start, end in apps:
            if self.active("nat-13") and ".commands" not in scene_text:
                self.add(src, "nat-13", start)
            if self.active("nat-14") and not has_settings:
                self.add(src, "nat-14", start)

        for src, kind, name, start, end in app_parts:
            code = src.code
            for m in re.finditer(r"\b(WindowGroup|DocumentGroup|Window|UtilityWindow)\b(?=\s*[({<])",
                                 code[start:end]):
                pos = start + m.start()
                stop, args, closures = call_extent(code, start + m.end())
                _, chain = modifier_chain(code, stop)
                if self.active("nat-10") and not ({"defaultSize", "windowResizability"} & set(chain)):
                    self.add(src, "nat-10", pos, m.group(1))
                if not closures:
                    continue
                cstart, cend = closures[-1][1] + 1, closures[-1][2]
                content = code[cstart:cend]
                lead = re.match(r"\s*(?:[\w\s,]+\bin\b)?\s*", content)
                j = cstart + lead.end()
                im = IDENT.match(code, j)
                if not im:
                    continue
                root = im.group(0)
                min_size = (r"\.frame\s*\([^)]*\b(minWidth|minHeight|idealWidth|idealHeight)\b|"
                            r"navigationSplitViewColumnWidth")
                if root in project["views"]:
                    rsrc, rstart, rend = project["views"][root]
                    rbody = rsrc.code[rstart:rend]
                    if self.active("nat-09") and not re.search(min_size, rbody + content):
                        self.add(rsrc, "nat-09", rstart, root)
                    bm = re.search(r"\bvar\s+body\s*:\s*some\s+View\s*\{", rbody)
                    if bm:
                        k = skip_ws(rsrc.code, rstart + bm.end())
                        rim = IDENT.match(rsrc.code, k)
                        if self.active("nat-11") and rim and rim.group(0) in ("NavigationStack", "NavigationView"):
                            self.add(rsrc, "nat-11", k, rim.group(0) + " is the window's root")
                else:
                    if self.active("nat-09") and not re.search(min_size, content):
                        self.add(src, "nat-09", j, root)
                    if self.active("nat-11") and root in ("NavigationStack", "NavigationView"):
                        self.add(src, "nat-11", j, root + " is the window's root")


# ---------------------------------------------------------------------------
# Scoring, baseline, output.
# ---------------------------------------------------------------------------

def descendants(project, name):
    seen = set()
    todo = [name]
    while todo:
        cur = todo.pop()
        for child in project["children"].get(cur, ()):
            if child not in seen:
                seen.add(child)
                todo.append(child)
    return seen


def tree_has(project, names, pattern):
    for n in names:
        if n in project["views"]:
            vsrc, vstart, vend = project["views"][n]
            if re.search(pattern, vsrc.code[vstart:vend]):
                return True
    return False


def score(findings, rules):
    cats = rules["categories"]
    counted = set()
    per_cat = {}
    for f in findings:
        if f["severity"] not in ("warning", "advisory"):
            continue
        if f["rule"] in APP_LEVEL:
            key = (f["rule"],)
        else:
            key = (f["rule"], f["file"], f["view"] or f["file"])
        if key in counted:
            continue
        counted.add(key)
        weight = cats.get(f["category"], {}).get(f["severity"], 1)
        per_cat[f["category"]] = per_cat.get(f["category"], 0) + weight
    deductions = {k: min(v, cats.get(k, {}).get("cap", 20)) for k, v in per_cat.items()}
    total = max(0, 100 - sum(deductions.values()))
    band = next(b["label"] for b in rules["bands"] if total >= b["min"])
    return total, band, deductions


def finding_key(f):
    return "|".join([f["rule"], f["file"], f["view"] or ""])


def compare_baseline(findings, baseline):
    remaining = {}
    for f in baseline.get("findings", []):
        k = finding_key(f)
        remaining[k] = remaining.get(k, 0) + 1
    new = []
    for f in findings:
        k = finding_key(f)
        if remaining.get(k, 0) > 0:
            remaining[k] -= 1
        else:
            new.append(f)
    return new


def load_config(root):
    path = os.path.join(root if os.path.isdir(root) else os.path.dirname(root), ".mac-lint.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), path
    return {}, None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mac-lint", description="Static Mac-nativeness pass for Swift source.")
    ap.add_argument("path", nargs="?", default=".", help="project folder or a single .swift file")
    ap.add_argument("--target", help="macOS deployment target, such as 14.0 (default: read from the project)")
    ap.add_argument("--disable", default="", help="comma-separated rule ids to skip")
    ap.add_argument("--exclude", action="append", default=[], help="regex of relative paths to skip")
    ap.add_argument("--include-tests", action="store_true", help="also scan *Tests folders")
    ap.add_argument("--no-candidates", action="store_true", help="hide candidate findings")
    ap.add_argument("--json", action="store_true", help="print a JSON report")
    ap.add_argument("--output", help="also write the JSON report to this file")
    ap.add_argument("--baseline", help="JSON report from an earlier run; marks findings that are new")
    ap.add_argument("--fail-on-new", action="store_true", help="exit 1 if any warning or advisory is new")
    ap.add_argument("--version", action="version", version="mac-lint " + VERSION)
    args = ap.parse_args(argv)

    root = os.path.abspath(args.path)
    if not os.path.exists(root):
        print("mac-lint: no such path: " + args.path, file=sys.stderr)
        return 2
    if args.fail_on_new and not args.baseline:
        print("mac-lint: --fail-on-new needs --baseline", file=sys.stderr)
        return 2

    with open(os.path.join(REF_DIR, "rules.json"), encoding="utf-8") as fh:
        rules = json.load(fh)
    with open(os.path.join(REF_DIR, "invented-api.json"), encoding="utf-8") as fh:
        invented = json.load(fh)
    config, config_path = load_config(root)

    project_root = root if os.path.isdir(root) else os.path.dirname(root)
    target_arg = args.target or config.get("target")
    if target_arg:
        target, target_src = parse_version(str(target_arg)), "--target" if args.target else ".mac-lint.json"
    else:
        target, target_src = detect_target(project_root)

    disabled = [x.strip() for x in args.disable.split(",") if x.strip()] + list(config.get("disable", []))
    excludes = args.exclude + list(config.get("exclude", []))
    paths = swift_files(root, args.include_tests, excludes)

    sources = []
    for p in paths:
        try:
            raw = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        sources.append(Source(p, os.path.relpath(p, project_root), raw))

    project = {"views": {}, "formstyle_parents": set(), "children": {}}
    for src in sources:
        for kind, name, start, end in src.decls:
            if kind == "view":
                project["views"].setdefault(name, (src, start, end))
    names = set(project["views"])
    for src in sources:
        for kind, name, start, end in src.decls:
            text = src.code[start:end]
            refs = {o for o in names if o != name and re.search(r"\b" + re.escape(o) + r"\b", text)}
            project["children"].setdefault(name, set()).update(refs)
    for src in sources:
        for kind, name, start, end in src.decls:
            if ".formStyle(" in src.code[start:end]:
                project["formstyle_parents"] |= descendants(project, name)

    lint = Linter(rules, invented, target, disabled)
    for src in sources:
        lint.check_patterns(src)
        lint.check_views(src, project)
    lint.check_app(sources, project)

    order = {"fail": 0, "warning": 1, "advisory": 2, "candidate": 3}
    findings = sorted(lint.findings, key=lambda f: (order[f["severity"]], f["file"], f["line"], f["rule"]))
    if args.no_candidates:
        findings = [f for f in findings if f["severity"] != "candidate"]
    total, band, deductions = score(findings, rules)
    fails = [f for f in findings if f["severity"] == "fail"]

    new = None
    if args.baseline:
        with open(args.baseline, encoding="utf-8") as fh:
            new = compare_baseline([f for f in findings if f["severity"] != "candidate"], json.load(fh))
        new_ids = {id(f) for f in new}
        for f in findings:
            if f["severity"] != "candidate":
                f["new"] = id(f) in new_ids

    report = {
        "tool": "mac-lint",
        "version": VERSION,
        "root": project_root,
        "target": fmt_version(target),
        "target_source": target_src,
        "config": config_path,
        "files_scanned": len(sources),
        "score": total,
        "band": band,
        "deductions": deductions,
        "hard_fails": len(fails),
        "gated_rules": sorted(lint.gated),
        "findings": findings,
    }
    if new is not None:
        report["new_findings"] = len(new)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_text(report, rules)

    if fails:
        return 1
    if args.fail_on_new and new:
        return 1
    return 0


def print_text(r, rules):
    labels = {k: v["label"] for k, v in rules["categories"].items()}
    print("mac-lint {}: macOS target {} ({}), {} Swift files".format(
        r["version"], r["target"], r["target_source"], r["files_scanned"]))
    if r["target"] == "unknown":
        print("  Target not found, so no rules were gated. Pass --target to set it.")
    scored = [f for f in r["findings"] if f["severity"] != "candidate"]
    cands = [f for f in r["findings"] if f["severity"] == "candidate"]
    if scored:
        print("")
    for f in scored:
        tag = " (new)" if f.get("new") else ""
        print("{}:{}: {} [{}]{} {}".format(f["file"], f["line"], f["severity"], f["rule"], tag, f["message"]))
        print("    fix: " + f["fix"])
    if cands:
        print("\nCandidates (read the view to confirm; not scored):")
        for f in cands:
            print("{}:{}: candidate [{}] {}".format(f["file"], f["line"], f["rule"], f["message"]))
    print("")
    parts = ", ".join("{} -{}".format(labels.get(k, k), v) for k, v in sorted(r["deductions"].items()))
    print("Score: {}/100 ({}){}".format(r["score"], r["band"], "; " + parts if parts else ""))
    print("Hard fails: {}".format(r["hard_fails"]))
    if "new_findings" in r:
        print("New since baseline: {}".format(r["new_findings"]))
    if r["gated_rules"]:
        print("Skipped for this target: " + ", ".join(r["gated_rules"]))


if __name__ == "__main__":
    sys.exit(main())
