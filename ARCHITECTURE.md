# mstack architecture

This document explains how mstack is put together: what each part does, how work flows between them, what files they share, and the rules to keep when changing it. The [README](README.md) covers what to ask for and how to install. Working notes for Claude sessions on this repository are in [CLAUDE.md](CLAUDE.md).

## Design principles

1. **Evidence before "done".** A claim about a Mac app counts only with evidence: a screenshot, a recording timestamp, a log, a measurement, or a file and line. A clean build is not verification. Anything not shown is marked "not evidenced" or "unverified", never passed.
2. **Two halves.** The portable half (review, scoring, mac-lint) needs only files and Python, so it runs anywhere, including Cowork's Linux sandbox. The runtime half (verify, hillclimb) needs a real macOS shell with Xcode and permissions, so it runs only in Claude Code on the Mac and hands off everywhere else.
3. **Fresh eyes.** The author of a change does not grade it. Review goes to `council-reviewer` agents that have not seen the build.
4. **Judgment and measurement side by side.** The council's 1 to 10 scores are judgment. mac-lint's 0 to 100 score and performance numbers are measurement. Each is reported beside the other, never averaged into it, and a hillclimb round must hold both.
5. **Small models for mechanical work.** Bulky, checkable jobs (reading frames, confirming lint warnings, checking captures, fetching docs) go to Haiku agents that describe or check. Judgment stays on the session model.
6. **Misses become rules.** Each recurring miss becomes one line in the project's `MAC_RULES.md`, by way of `.mstack/FIXLOG.md` during hillclimbs. Rules the person rejects are recorded too, so the council does not bring them back.

## Components

```mermaid
flowchart LR
  subgraph Portable["Portable half: anywhere"]
    R[mac-assed-review skill]
    L[mac-lint.sh]
    X[extract-frames.sh]
  end
  subgraph Runtime["Runtime half: Claude Code on the Mac"]
    V[mac-app-verify skill]
    H[mac-hillclimb skill]
    P[preflight.sh]
    T[verify.sh from template]
  end
  subgraph Agents
    C[council-reviewer: session model]
    LC[lint-confirmer: Haiku]
    RR[recording-reader: Haiku]
    CC[capture-checker: Haiku]
    DC[doc-citer: Haiku]
  end
  E[(.mstack/ evidence, lint reports, hillclimb state)]
  M[(MAC_RULES.md, FEATURES.md)]

  R --> L
  R --> X
  R --> C & LC & RR & CC & DC
  V --> P & T & L
  V --> CC & C
  H --> V & L & CC & C & LC
  T --> E
  L --> E
  H --> E
  R & V & H --> M
```

| Part | Kind | Lives in | Runs on |
| ---- | ---- | -------- | ------- |
| `mac-assed-review` | Skill | `skills/mac-assed-review/` | Anywhere |
| `mac-app-verify` | Skill | `skills/mac-app-verify/` | macOS shell |
| `mac-hillclimb` | Skill | `skills/mac-hillclimb/` | macOS shell |
| `mac-lint.sh`, `mac-lint.py` | Script | `skills/mac-assed-review/scripts/` | Python 3.9 or later, macOS or Linux |
| `extract-frames.sh` | Script | `skills/mac-assed-review/scripts/` | bash 3.2 or later with ffmpeg |
| `preflight.sh` | Script | `skills/mac-app-verify/scripts/` | Anywhere (reports the surface) |
| `deprecation-hook.py`, `hooks/hooks.json` | PostToolUse hook | `skills/mac-assed-review/scripts/`, `hooks/` | Python 3.9 or later, wherever plugin hooks run |
| `verify.template.sh` | Template | `skills/mac-app-verify/scripts/` | macOS shell, once copied into the project |
| Five agents | Subagents | `agents/` | Wherever the session can dispatch subagents |

There is no router skill. Claude chooses among the three skills by their descriptions, and each skill checks its own surface with `preflight.sh` and hands off when it cannot run.

## Surface detection

`preflight.sh` prints one JSON object and exits 0 only when the shell can verify. The skills branch on it:

| Result | Meaning | What the skills do |
| ------ | ------- | ------------------ |
| `ready: true` | macOS shell with Xcode and permissions | Full mode for review; verify and hillclimb run |
| `surface: linux-sandbox` or `darwin: false` | Cowork, chat, or any non-Mac shell | Evidence mode for review; verify and hillclimb hand off to Claude Code on the Mac |
| `darwin: true`, `ready: false` | A Mac missing Xcode or a permission | Name the one thing to fix, then continue |

`screen_capture: capture_ok` only proves the command ran. A missing Screen Recording grant still produces pictures with blank panes, which is why `capture-checker` checks real captures.

## Workflows

### Review

1. State what done looks like, name the app type, and set the scope.
2. Orient: stack, deployment target, sandboxing, `MAC_RULES.md`, and the command map in `FEATURES.md`.
3. When source is available, run mac-lint. More than about 10 warnings go to `lint-confirmer` agents in parallel.
4. Full mode only: quick checks, then `verify.sh` for fresh captures.
5. Check captures (`capture-checker` for more than about six). Recordings go through `extract-frames.sh`, and through `recording-reader` when longer than about 20 seconds.
6. Apply the lenses in `references/mac-lenses.md`, weighted by app type.
7. For a whole-app review, design pass, or release candidate, run the council (see below). Only a design pass in full mode goes on to fix and rescore, for at most three rounds.
8. Make findings actionable and cite Apple's documentation where a finding rests on it (`doc-citer` for more than about three claims).
9. Write the report: verdict with an evidence stamp, what works, what does not, what could not be seen, then the fix list, the coding-agent prompt, and the scorecard.
10. Add recurring misses to `MAC_RULES.md`.

### Verify

1. Load `MAC_RULES.md` and `FEATURES.md`, and state what done looks like.
2. Make the change.
3. Quick checks: build, type check, lint, mac-lint, focused tests. A mac-lint hard fail is a failed check.
4. Run `scripts/verify.sh`, which writes `.mstack/evidence/<timestamp>/` and its `manifest.md`.
5. Check the captures and recapture rejects.
6. One `council-reviewer` for an ordinary change; a full council for design passes and release candidates.
7. On failure, go back to step 2, at most three rounds.
8. Stamp the report and record any lesson in `MAC_RULES.md`.

### Hillclimb

Before starting: a clean, committed tree, agreed stop conditions (target, plateau, budget), a stated cost and a yes, and a mac-lint baseline saved to `.mstack/hillclimb/lint-baseline.json`.

Each item goes through the same cycle:

```mermaid
flowchart TD
  A[Pick the lowest item from state.json] --> B[Fix it in one commit]
  B --> C[Rebuild and recapture with verify.sh]
  C --> D[capture-checker]
  D --> E[Council rescores, mac-lint vs baseline]
  E --> F{Council mean held and no new confirmed lint findings?}
  F -- yes --> G[Keep, log the round, append FIXLOG]
  F -- no --> H[Revert the commit, attempts + 1]
  H --> I{Three attempts?}
  I -- yes --> J[Mark blocked in state.json]
  I -- no --> B
  G --> K{Target, plateau, or budget reached?}
  J --> K
  K -- no --> A
  K -- yes --> L[Milestone report]
```

New mac-lint findings go to `lint-confirmer` before a revert, so a false positive cannot undo a good change. Performance hillclimbs follow the same cycle with measurements (median and spread across repeated runs) in place of council scores.

### The council

`mac-assed-review` and `mac-hillclimb` share one council design. The default size is three, and the person can choose one to five. The first rung that works is used, and the report names it:

1. Parallel `council-reviewer` agents, each on a different model
2. Parallel agents on the session model, when per-dispatch model choice is unavailable
3. Sequential passes in the main thread with three personas, labeled "single-model council", when subagents are unavailable

Reviewers score each screen 1 to 10 on the dimensions in `skills/mac-hillclimb/references/scoring-rubric.md` (hierarchy, spacing, idiom, clarity, consistency, appearance). Scores are averaged per screen and dimension; a disagreement of more than 2 points is reported as a finding. Reviewers are not told which picture in a pair is before or after.

## Agents

| Agent | Model | Tools | Input | Output | Fallback |
| ----- | ----- | ----- | ----- | ------ | -------- |
| `council-reviewer` | `inherit` | Read, Glob, Grep | Screenshot paths, lenses, rubric, `MAC_RULES.md`, definition of done | Scores per screen and dimension, findings with fixes | Council ladder rung 3 |
| `lint-confirmer` | `haiku` | Read, Glob, Grep | Project root, lint JSON, files or rules to cover, `rules.json`, `MAC_RULES.md` | Verdict per finding, evidence line, suggested suppressions | Read the views inline |
| `recording-reader` | `haiku` | Bash, Read, Glob | Recording, output folder, path to `extract-frames.sh` | Timeline, moments worth a look, text read from screen, what is not visible | Read the contact sheets inline |
| `capture-checker` | `haiku` | Read, Glob, Grep | Evidence folder with `manifest.md`, or image paths with expectations | Verdict per image, notes, recapture fixes | Check captures inline |
| `doc-citer` | `haiku` | WebFetch, WebSearch, Read, Glob, Grep | Claims to check | Verdict per claim, `Page › Heading` citation, availability | Fetch the pages inline |

Every agent starts its output with `Reviewer model: <model>`, because a requested model is not always the one that runs. Dispatch thresholds exist because a subagent starts cold: below them, the main thread does the work itself.

## mac-lint internals

mac-lint matches source text; it does not parse Swift. It trades precision for running anywhere with no dependencies, and leans on `lint-confirmer` and suppressions to handle false positives.

**Pipeline**, in `mac-lint.py`:

1. **Find files.** Walks the project, skipping build folders, `.xcodeproj`, `.xcassets`, and `*Tests` folders unless `--include-tests` is given.
2. **Find the target.** Reads `MACOSX_DEPLOYMENT_TARGET` from `project.pbxproj` or `.xcconfig`, `deploymentTarget` or `macOS:` from xcodegen's `project.yml`, and only then `Package.swift`. The lowest app target wins. `--target` or `.mac-lint.json` overrides it.
3. **Mask the source.** Blanks comments, string contents (including multi-line and raw strings and interpolation), `#if` branches that never compile on macOS, `#Preview` blocks, and `PreviewProvider` types. Lengths and newlines are kept, so every offset still maps to its real line.
4. **Find declarations.** Types conforming to `View`, `App`, or `Scene`, with their brace-matched extents, and which project views each one references.
5. **Run checks.** Whole-file patterns (invented APIs, iOS navigation bar APIs, colors, fonts, tap gestures), per-view checks (icon-only buttons, hover, focus, context menus, forms), and app-level checks (commands, Settings, scene sizing, the window's root view). Calls and modifier chains are followed with bracket matching, and some checks look through child views (a row view's context menu counts for its list).
6. **Gate and suppress.** Rules whose fix needs a newer macOS than the target are skipped and listed. `// mac-lint: ignore <rule>` and `ignore-file` comments, `--disable`, and `.mac-lint.json` remove findings.
7. **Score.** Start at 100 and deduct per distinct rule and view, by category and severity weight, with a cap per category. App-level rules count once. Hard fails and candidates are not scored.
8. **Compare.** With `--baseline`, findings are matched by rule, file, and view (not line), so edits that shift lines do not create new findings.

**Severities.** `fail` (invented API, exit 1), `warning` and `advisory` (scored), `candidate` (a question to check by reading, not scored).

**Rule data.** `references/mac-lint/rules.json` holds each rule's title, fix, category, severity, and macOS floor, plus category weights, caps, and score bands. `invented-api.json` holds the invented-name patterns and their real replacements. Detection logic stays in Python.

**Known limits.** Large apps hit category caps, so compare one app over time rather than apps with each other. Modifiers applied through custom view modifiers in other files are invisible to the per-view checks; that is what `lint-confirmer` is for. Five floors are confirmed against Apple's documentation data (noted in `rules.json`); the rest should be rechecked with `doc-citer`.

## Deprecation hook

`hooks/hooks.json` runs `deprecation-hook.py` after every `Edit`, `Write`, or `MultiEdit`, with a 10 second timeout. The script:

1. Reads the hook event from stdin and stops quietly unless the file is `.swift` and exists. Bad input, an error, or an opt-out also ends it silently with exit 0, so it can never break an edit.
2. Takes only the text just written (`content`, `new_string`, or each edit's `new_string`), so it comments on new code, not on what was already in the file.
3. Finds the project root by walking up to `.mac-lint.json`, an `.xcodeproj`, `project.yml`, `Package.swift`, or `.git`, then reads the config and the deployment target with mac-lint's own functions.
4. Masks the new text the same way mac-lint does, then matches each entry in `deprecated-names.json`. Three entries (`onChange(of:perform:)`, `animation(_:)` without a value, and `alert(isPresented:content:)`) need code because a plain pattern would also catch the current overloads.
5. Skips entries whose replacement needs a newer macOS than the target, and lines with a `mac-lint: ignore` comment.
6. Prints `hookSpecificOutput.additionalContext` for `PostToolUse`: one factual line per finding, with the file's line number, at most ten.

## The `.mstack` contract

Everything a skill hands to another skill, an agent, or a later session goes through files in the project. A session that cannot run a Mac shell can still review what is there.

| Path | Written by | Read by |
| ---- | ---------- | ------- |
| `.mstack/evidence/<timestamp>/` with `manifest.md` | `verify.sh`, `drive.applescript` | Review, `capture-checker`, `council-reviewer` |
| `.mstack/evidence/<timestamp>/frames/` with `index.md` | `extract-frames.sh` | `recording-reader`, review |
| `.mstack/lint.json` | `mac-lint.sh --output` | Review, `lint-confirmer` |
| `.mstack/build/` | `xcodebuild` via `verify.sh` | `verify.sh` |
| `.mstack/hillclimb/state.json` | Hillclimb, after every round | Hillclimb on resume. Fields: `skills/mac-hillclimb/references/state.md` |
| `.mstack/hillclimb/log.md` | Hillclimb, one row per round | The person, the milestone report |
| `.mstack/hillclimb/lint-baseline.json` | Hillclimb, at the start | mac-lint `--baseline` |
| `.mstack/FIXLOG.md` | Hillclimb, one entry per fixed bug | Hillclimb, when promoting rules |
| `MAC_RULES.md` | Review, verify, hillclimb | Every skill and the council |
| `FEATURES.md` | Verify, review (command map) | Every skill |
| `.mac-lint.json` | The person | mac-lint, the deprecation hook |

## Constraints to keep

- Cowork's shell is Linux, never macOS. Anything that calls `xcodebuild`, `screencapture`, `osascript`, or `xctrace` stays in the runtime half and hands off when preflight says the machine is not ready.
- Review, scoring, pasted screenshots and recordings, evidence mode, and mac-lint must keep working in Cowork.
- No top-level `bin/` folder; Cowork refuses the whole plugin if one exists. Scripts live under `skills/<name>/scripts/`.
- Hooks, when added, go in `hooks/hooks.json`. Plugin agents ignore `hooks`, `mcpServers`, and `permissionMode` in their frontmatter.
- `council-reviewer` stays read-only and keeps the council ladder.
- Never call a UI result verified when it was not run.
- Distribute as a `.zip` or `.plugin` built from tracked files with `git archive`, or through the marketplace in `.claude-plugin/marketplace.json`. Keep the marketplace entry's `name` equal to the `name` in `plugin.json`, and keep the version only in `plugin.json`.
- Writing style across skills and docs: no em dashes, no all-caps emphasis, plain language. License text in `LICENSE` and `THIRD_PARTY_NOTICES.md` is the one exception and stays verbatim.
- Scripts stay compatible with the macOS defaults: bash 3.2 and Python 3.9.

## Extending mstack

**Add a mac-lint rule.** Add its metadata to `rules.json` (severity, category, floor, title, fix). Add the detection to `check_patterns`, `check_views`, or `check_app` in `mac-lint.py`, calling `self.active(rule)` first so gating and `--disable` work. Add a case to a fixture under `scripts/tests/fixtures/` and an assertion to `run_tests.py`, then run the tests and try the rule on a real app to check for false positives.

**Add an invented API.** Add an entry to `invented-api.json` with a pattern and the real replacement. Confirm the replacement exists with `doc-citer` first.

**Add a deprecated name.** Check the deprecated symbol's `deprecatedAt` and named replacement, and the replacement's `introducedAt`, in Apple's documentation data. Add an entry to `deprecated-names.json`. Use `kind: regex` when a pattern cannot match a current overload; otherwise use `kind: special` and add the logic to `special_matches` in `deprecation-hook.py`. Add a line to the hook test in `run_tests.py`.

**Add an agent.** Create `agents/<name>.md` with `name`, `description`, `tools`, and `model` in the frontmatter, two examples, inputs, steps, and an output format that starts with the model line. Prefer read-only tools. Then wire it into the skill that dispatches it with a threshold and an inline fallback, and add it to the README and this file.

**Add a lens.** Add bullets to the matching lens in `skills/mac-assed-review/references/mac-lenses.md`. Create a new lens only when nothing existing fits, and add it to the lens list in the skill's step 5 and to the app-type table if it matters more for some types.

## Open work

From the findings brief, still to do:

- **Snapshot mode and hang fixes** (item 1): capture the app's own window with `screencapture -l` instead of the full screen, run against a seeded store in `/tmp`, clear saved application state first, and wake the display. `verify.template.sh` still captures the full screen today. Needs the Mac to test.
- **Self-test and menu audit** (item 2): a `--selftest` launch flag, a menu audit that walks `NSApp.mainMenu` against the command map in `FEATURES.md`, and real key events in tests. Needs the Mac, and code in the app itself.
- **Local HIG cache** (item 7): a script that saves Human Interface Guidelines pages as Markdown under `.mstack/hig-cache/` for `doc-citer`.
- **Validation on the Mac**: run `claude plugin validate .` and a marketplace install (`claude plugin marketplace add theappletech/mstack`) once, since neither can run from Cowork.
