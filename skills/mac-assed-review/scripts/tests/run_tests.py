#!/usr/bin/env python3
"""Tests for mac-lint. Run: python3 tests/run_tests.py (from the scripts folder or anywhere)."""

import json
import os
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

print("")
print("{} failed".format(len(failures)) if failures else "all passed")
sys.exit(1 if failures else 0)
