# mstack

A Claude plugin for developing native macOS apps that feel like Mac apps, and for proving each change works with evidence. It reviews screens, recordings, and code for Mac-assed quality, checks Swift source for missing Mac conventions, verifies changes in the running app, and runs long improvement loops.

For how the pieces fit together and how to extend them, see [ARCHITECTURE.md](ARCHITECTURE.md).

## What to ask for

| You ask for | What runs | Changes code? |
| ----------- | --------- | ------------- |
| A review of one screenshot or a short clip | `mac-assed-review` in evidence mode, no council | No |
| A review of a whole app from screenshots or a recording | `mac-assed-review` in evidence mode with a council of three | No |
| A review of code or a diff | `mac-lint`, then `mac-assed-review` | No |
| Proof that a change works | `mac-app-verify`: quick checks, mac-lint, the running app, captured evidence, one fresh-eyes reviewer | Only to fix what fails |
| A design pass or a release candidate check | `mac-app-verify`, then `mac-assed-review` with a council and up to three fix rounds | Yes |
| A hillclimb | `mac-hillclimb`, after it states the cost and you approve it | Yes |

Claude picks the skill from the request. Questions about feel, polish, or whether something is Mac-like go to `mac-assed-review`. Proving a change works, or any Mac app change made without saying how to check it, goes to `mac-app-verify`. `mac-hillclimb` runs only when you ask for a hillclimb, or for many rounds of raising a score or fixing performance. Ask for "no council" or "a council of one" to make a review cheaper.

## Where each part runs

| Part | Claude Code on the Mac | Cowork or chat |
| ---- | ---------------------- | -------------- |
| `mac-assed-review` | Full mode: builds evidence, then reviews | Evidence mode: reviews pasted screenshots and recordings, or evidence already in `.mstack/evidence/` |
| `mac-lint` (in `mac-assed-review`) | Yes | Yes. Needs only Python 3 and the source |
| `mac-app-verify` | Yes, needs Xcode and permissions | No. Hands off to Claude Code |
| `mac-hillclimb` | Yes. For long runs use a kept-awake terminal or a local routine | No. Hands off to Claude Code |
| Haiku agents (`lint-confirmer`, `recording-reader`, `capture-checker`, `doc-citer`) | Yes, on Haiku | Load in Cowork, but whether the model setting is honored there is not documented. The skills do the same work inline when subagents are unavailable |
| Deprecation hook | Yes, after every Swift edit | Untested. Whether plugin hooks run during a Cowork session is not documented |
| `council-reviewer` agent | Parallel, one model per dispatch | Loads in Cowork, but model choice per subagent is not documented. Falls back to sequential passes in chat |

The split follows from how those surfaces work. Cowork's shell runs in a cloud sandbox or a Linux VM, never in macOS on your Mac, so `xcodebuild`, `screencapture`, `osascript`, and `xctrace` cannot run there. Computer use acts on the real desktop but cannot type into Terminal or Xcode.

## What is inside

### Skills

- `mac-assed-review`: judges a Mac app from screenshots, recordings, diffs, code, or the running app. Fourteen lenses weighted by app type, a council scoring step with a fallback ladder, and a report in a dry first-person review voice followed by a fix list, a prompt for your coding agent, and a scorecard. A `MAC_RULES.md` file in your project learns from misses
- `mac-app-verify`: the verification loop. A preflight check, a `verify.sh` template that builds, launches, drives, and captures the app, a `FEATURES.md` feature map, and evidence folders
- `mac-hillclimb`: multi-round loops for design (council scores per dimension, before and after cards) and performance (measure first, one change at a time). Stop conditions, a cost check up front, one commit per change, three attempts per item before it is marked blocked, two metrics per round (council and mac-lint, neither may drop), a fix log that feeds `MAC_RULES.md`, and resumable state

### Agents

| Agent | Model | Job | Dispatched when |
| ----- | ----- | --- | --------------- |
| `council-reviewer` | Session model | Scores screens 1 to 10 per dimension, independently | Whole-app reviews, design passes, release candidates, hillclimbs |
| `lint-confirmer` | Haiku | Marks each mac-lint warning confirmed, false positive, intentional, or unsure, by reading the source | More than about 10 warnings, or new findings in a hillclimb |
| `recording-reader` | Haiku | Turns a recording into a timestamped timeline with frame paths | Recordings longer than about 20 seconds |
| `capture-checker` | Haiku | Rejects misleading screenshots before review, and notes three common snapshot bugs | More than about six screenshots |
| `doc-citer` | Haiku | Checks claims against Apple's documentation data and returns `Page › Heading` citations and API availability | More than about three claims that rest on Apple guidance |

All agents are read-only except `recording-reader`, which writes frames, and `doc-citer`, which fetches web pages. Each reports the model it actually ran on. The Haiku agents describe or check; they never judge or score.

### Hook

After Claude edits, writes, or multi-edits a `.swift` file, a `PostToolUse` hook checks only the text that was just written for deprecated SwiftUI names, such as `foregroundColor(_:)` or `NavigationView`, and adds a note for Claude with each replacement and the macOS version it needs. It skips comments, strings, `#if os(iOS)` code, and replacements your deployment target cannot use, and it never blocks an edit. The list lives in `references/mac-lint/deprecated-names.json`; every entry was checked against Apple's documentation data.

### Scripts

| Script | Where | What it does |
| ------ | ----- | ------------ |
| `mac-lint.sh` | `skills/mac-assed-review/scripts/` | Static pass over Swift source: missing Mac affordances, iOS-only APIs, hard-coded colors and fonts, invented SwiftUI names. Prints `file:line` findings and a 0 to 100 score; exits 1 only on invented APIs, or on new findings with `--baseline` and `--fail-on-new` |
| `extract-frames.sh` | `skills/mac-assed-review/scripts/` | Turns a recording into frames, 16-frame contact sheets, and an index of frame times |
| `preflight.sh` | `skills/mac-app-verify/scripts/` | Prints JSON saying whether this shell can run verification; exits 0 only when ready |
| `deprecation-hook.py` | `skills/mac-assed-review/scripts/`, run by `hooks/hooks.json` | After Claude edits a `.swift` file, notes deprecated SwiftUI names in the new code and their replacements. Never blocks the edit |
| `verify.template.sh` | `skills/mac-app-verify/scripts/` | Copied into your project as `scripts/verify.sh`; builds, launches, drives, and captures into `.mstack/evidence/` |

## Requirements

For review and mac-lint, anywhere: Python 3, and `ffmpeg` for recordings (`brew install ffmpeg` on the Mac).

For verification and hillclimbs, on the Mac:

- macOS 14 or later
- Xcode, with the command line tools selected (`xcode-select -p` prints a path)
- Screen Recording and Accessibility permission granted to the host app. Permissions belong to the process that starts the shell: Terminal or iTerm for the CLI, Claude Desktop for the Code tab
- Claude Code, in a terminal or in the desktop app's Code tab

Run `skills/mac-app-verify/scripts/preflight.sh` to check all of this. `screen_capture: capture_ok` means the capture command ran. It does not prove Screen Recording is granted, so check that the first real capture shows the app window.

## Install

From GitHub, in Claude Code. This repository is also a marketplace named `theappletech`, so new versions arrive as updates:

```bash
claude plugin marketplace add theappletech/mstack
claude plugin install mstack@theappletech
```

As a file, for Claude on the web or desktop: build the zip from the repository root, which packages only tracked files:

```bash
git archive --format=zip -o ../mstack.zip HEAD
```

Then upload `mstack.zip` in Customize, then Plugins, then Add, then Upload plugin. The upload handler accepts `.zip`. A `.plugin` file of the same contents, sent in a Claude chat, shows an install card instead. Skills install on your account and appear in Claude Code as synced plugin skills at the next session start.

## Testing the plugin

```bash
python3 skills/mac-assed-review/scripts/tests/run_tests.py
claude plugin validate .
```

The first runs mac-lint against two sample projects, one iOS-flavored and one Mac-assed, checks suppressions, baselines, and target gating, and feeds the deprecation hook sample edits. The second checks the plugin's structure.

## Configuring mac-lint in your project

Suppress a finding on one line, or the line after a comment:

```swift
.shadow(color: .black.opacity(0.08), radius: 4) // mac-lint: ignore mac-color-bw (intentional shadow)
```

Or add `.mac-lint.json` at the project root:

```json
{
  "target": "27.0",
  "disable": ["mac-offset"],
  "exclude": ["Generated/"],
  "deprecation_hook": true
}
```

Set `"deprecation_hook": false` to turn off the deprecation hook for the project, or set `MSTACK_DEPRECATION_HOOK=off` in the environment to turn it off everywhere. Disabled ids such as `dep-05` apply to the hook too.

Rule ids, fixes, and weights live in `skills/mac-assed-review/references/mac-lint/rules.json`.

## Long runs

Run hillclimbs in Claude Code under `caffeinate -i` with `tmux`, or as a local routine in the Code tab with "Keep computer awake" on. Closing the lid still sleeps the Mac. State is saved in `.mstack/hillclimb/state.json`, so a new session resumes where the last one stopped.

## Files the plugin creates in your project

- `scripts/verify.sh`, `scripts/mstack-preflight.sh`, and `VERIFY.md`
- `FEATURES.md` (the feature map and command map)
- `MAC_RULES.md`
- `.mac-lint.json` (optional) and `.mstack/lint.json` reports
- `.mstack/evidence/`, `.mstack/build/`, and for hillclimbs `.mstack/hillclimb/state.json`, `.mstack/hillclimb/log.md`, `.mstack/hillclimb/lint-baseline.json`, and `.mstack/FIXLOG.md`

## Ideas it borrows

- Mac-assed Mac apps: a phrase Brent Simmons took from Collin Donnell and John Gruber popularized. Judge idiom, not framework
- Brent Simmons's September 2026 post on stock Mac UI: custom controls pass when they stay clear and keep standard behavior
- David Smith's "Apple-like" craft principles, for the restraint and defaults lens
- yigitkonur/plugin-swiftui (MIT): the missing-affordance smell list, deployment-target floors, and invented-API list that mac-lint's rules are adapted from
- ehmo/platform-design-skills, dickwu/apple-design-skill, and rshankras/claude-code-apple-skills (all MIT): lens additions for macOS conventions, content and writing, and Mac VoiceOver
- daveebbelaar/bama (MIT): the snapshot checks that `capture-checker` applies, and the hillclimb's loop limits and fix log
- pstack by Lauren Tan: verification as infrastructure, evidence before "done", independent review, and turning recurring misses into rules
- The tstack flow described on MacStories: say what done looks like, quick checks first, run the real surface, fresh-eyes review, a stamped report, and a written rule for each miss
- The council-of-models design pass, shown on MacStories as before and after cards with overall and per-dimension scores
- Performance hillclimbs, which the MacStories write-up describes as expensive and worth it for an app that never drops frames

## License

mstack is licensed under the [MIT License](LICENSE). You can use, change, and share it, as long as you keep the copyright and license notice.

mstack adapts ideas from several MIT-licensed projects. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) lists each one, what was used, and its copyright line.

## Known unknowns

These were not documented at the time of writing, so test them in your own account: whether Cowork honors an agent's `model` setting, per-subagent concurrency limits in Cowork, whether plugin hooks run on your Mac during a cloud Cowork session, and a maximum Cowork task runtime.
