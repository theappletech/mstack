#!/usr/bin/env python3
"""Tests for mac-lint. Run: python3 tests/run_tests.py (from the scripts folder or anywhere)."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LINT = os.path.join(HERE, "..", "mac-lint.py")
FIX = os.path.join(HERE, "fixtures")
failures = []


def run(*args):
    proc = subprocess.run([sys.executable, "-I", LINT, "--json"] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    return proc.returncode, json.loads(proc.stdout) if proc.stdout.strip() else None


def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else ": " + str(detail)))
    if not cond:
        failures.append(name)


def rules_of(report, severities=("fail", "warning", "advisory")):
    return {f["rule"] for f in report["findings"] if f["severity"] in severities}


# 1. An iOS-flavored app trips the expected rules.
code, r = run(os.path.join(FIX, "ios-flavored"))
check("ios-flavored exits 1 on an invented API", code == 1, code)
check("ios-flavored reads the xcodegen target", r["target"] == "14.0", r["target"])
expected = {"inv-01", "nat-01", "nat-02", "nat-03", "nat-04", "nat-06", "nat-09", "nat-10", "nat-11",
            "nat-12", "nat-13", "nat-14", "nat-14b", "nat-15", "mac-color", "mac-font", "mac-tap-a11y",
            "mac-offset"}
got = rules_of(r)
check("ios-flavored finds every expected rule", expected <= got, sorted(expected - got))
check("nat-05 is skipped below macOS 15", "nat-05" in r["gated_rules"] and "nat-05" not in got)
check("ios-flavored scores below 50", r["score"] < 50, r["score"])

# 2. A Mac-assed app comes out clean, including comments, strings, #if os(iOS), previews,
#    a parent view's formStyle, and a suppressed line.
code, r = run(os.path.join(FIX, "mac-assed"))
check("mac-assed exits 0", code == 0, code)
check("mac-assed has no findings", r["findings"] == [], [(f["rule"], f["file"], f["line"]) for f in r["findings"]])
check("mac-assed scores 100", r["score"] == 100, r["score"])
check("mac-assed skips the test folder", r["files_scanned"] == 3, r["files_scanned"])

# 3. Test folders are opt-in.
code, r = run(os.path.join(FIX, "mac-assed"), "--include-tests")
check("--include-tests scans AppTests", code == 1 and "inv-01" in rules_of(r), code)

# 4. Suppression comments matter: removing one brings the finding back.
tmp = tempfile.mkdtemp()
try:
    proj = os.path.join(tmp, "mac-assed")
    shutil.copytree(os.path.join(FIX, "mac-assed"), proj)
    path = os.path.join(proj, "App", "EditorView.swift")
    text = open(path).read().replace(" // mac-lint: ignore mac-color-bw", "")
    open(path, "w").write(text)
    code, r = run(proj)
    check("removing a suppression restores mac-color-bw", "mac-color-bw" in rules_of(r), rules_of(r))

    # 5. Baseline: same code, nothing new; one new problem, exit 1.
    base = os.path.join(tmp, "base.json")
    run(proj, "--output", base)
    code, r = run(proj, "--baseline", base, "--fail-on-new")
    check("unchanged code has no new findings", code == 0 and r["new_findings"] == 0, (code, r.get("new_findings")))
    text = text.replace('.navigationTitle("Tidy")', '.navigationTitle("Tidy")\n        .navigationBarTitle("Tidy")')
    open(path, "w").write("\n\n" + text)
    code, r = run(proj, "--baseline", base, "--fail-on-new")
    new = [f["rule"] for f in r["findings"] if f.get("new")]
    check("a new finding fails the run, shifted lines do not", code == 1 and new == ["nat-12"], (code, new))
finally:
    shutil.rmtree(tmp)

# 6. --target overrides detection and gates rules.
code, r = run(os.path.join(FIX, "ios-flavored"), "--target", "12.0")
check("--target 12.0 gates macOS 13 rules", {"nat-06", "nat-10", "nat-11"} <= set(r["gated_rules"]),
      r["gated_rules"])

# 7. A single file works.
code, r = run(os.path.join(FIX, "ios-flavored", "Sources", "FlavoredApp.swift"))
check("single file is scanned", r["files_scanned"] == 1 and "nat-14" in rules_of(r), rules_of(r))

# 8. Deprecation hook: flags deprecated names in new code, stays quiet otherwise.
HOOK = os.path.join(HERE, "..", "deprecation-hook.py")


def hook(event, env=None):
    e = dict(os.environ)
    e.update(env or {})
    proc = subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(event), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True, env=e)
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else "")


tmp = tempfile.mkdtemp()
try:
    open(os.path.join(tmp, "project.yml"), "w").write('targets:\n  A:\n    deploymentTarget: "27.0"\n')
    swift = os.path.join(tmp, "View.swift")
    new = """struct V: View {
    @Environment(\\.presentationMode) var mode
    @State var x = 0
    var body: some View {
        Text("foregroundColor(") // .foregroundColor(.red) in a comment
            .foregroundColor(.red)
            .accentColor(.blue)
            .tint(Color.accentColor)
            .onChange(of: x) { newValue in print(newValue) }
            .onChange(of: x) { print(x) }
            .onChange(of: x) { old, new in print(old, new) }
            .animation(.default)
            .animation(.default, value: x)
            .alert(isPresented: $show) { Alert(title: Text("Hi")) }
            .alert(isPresented: $show, error: err) { _ in Button("OK") {} }
            .cornerRadius(8) // mac-lint: ignore dep-05
            .gesture(MagnificationGesture())
    }
}
#if os(iOS)
let old = NavigationView { Text("x") }
#endif
"""
    open(swift, "w").write(new)
    edit = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "cwd": tmp,
            "tool_input": {"file_path": swift, "old_string": "x", "new_string": new}}
    code, ctx = hook(edit)
    ids = set(re.findall(r"\[(dep-\d+)\]", ctx))
    check("hook exits 0", code == 0, code)
    check("hook flags the deprecated names", {"dep-01", "dep-02", "dep-06", "dep-07", "dep-09", "dep-10", "dep-11"} <= ids, sorted(ids))
    check("hook skips comments, strings, #if os(iOS), suppressions, and current overloads",
          not ({"dep-03", "dep-05"} & ids) and ctx.count("[dep-06]") == 1 and ctx.count("[dep-10]") == 1
          and ctx.count("[dep-11]") == 1 and ctx.count("[dep-01]") == 1, ctx)
    check("hook reports file line numbers", "line 6 [dep-01]" in ctx, ctx)

    open(os.path.join(tmp, "project.yml"), "w").write('targets:\n  A:\n    deploymentTarget: "11.0"\n')
    code, ctx = hook(edit)
    ids = set(re.findall(r"\[(dep-\d+)\]", ctx))
    check("hook skips replacements the target cannot use", "dep-01" not in ids and "dep-07" not in ids and "dep-10" in ids, sorted(ids))

    code, ctx = hook(edit, {"MSTACK_DEPRECATION_HOOK": "off"})
    check("environment opt-out silences the hook", code == 0 and ctx == "", ctx)
    open(os.path.join(tmp, ".mac-lint.json"), "w").write('{"deprecation_hook": false}')
    code, ctx = hook(edit)
    check(".mac-lint.json opt-out silences the hook", code == 0 and ctx == "", ctx)
    os.remove(os.path.join(tmp, ".mac-lint.json"))

    md = os.path.join(tmp, "notes.md")
    open(md, "w").write("foregroundColor(")
    code, ctx = hook({"tool_name": "Write", "tool_input": {"file_path": md, "content": ".foregroundColor(.red)"}})
    check("hook ignores non-Swift files", code == 0 and ctx == "", ctx)
    proc = subprocess.run([sys.executable, "-I", HOOK], input="not json", stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)
    check("hook ignores bad input quietly", proc.returncode == 0 and proc.stdout == "", proc.stdout)
    open(os.path.join(tmp, "project.yml"), "w").write('targets:\n  A:\n    deploymentTarget: "27.0"\n')
    code, ctx = hook({"tool_name": "MultiEdit", "tool_input": {"file_path": swift, "edits": [
        {"old_string": "a", "new_string": "Text(\"a\").foregroundColor(.red)"}]}})
    check("hook reads MultiEdit edits", "[dep-01]" in ctx, ctx)
finally:
    shutil.rmtree(tmp)

print("")
print("{} failed".format(len(failures)) if failures else "all passed")
sys.exit(1 if failures else 0)
