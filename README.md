# mstack

A plugin for developing native macOS apps that feel like Mac apps, and for proving changes work with evidence.

## Where each part runs

| Part | Claude Code on the Mac | Cowork or chat |
| ---- | ---------------------- | -------------- |
| `mstack` router | Yes | Yes, hands off Mac-runtime work |
| `mac-assed-review` | Full mode: builds evidence, then reviews | Evidence mode: reviews screenshots and logs already in `.mstack/evidence/` |
| `mac-app-verify` | Yes, needs Xcode and permissions | No. Hands off to Claude Code |
| `mac-hillclimb` | Yes, for long runs use a kept-awake terminal or a local routine | No. Hands off to Claude Code |
| `council-reviewer` agent | Parallel, one model per dispatch | Loads in Cowork, but model choice per subagent is not documented. Falls back to sequential passes in chat |

The split follows from how those surfaces work. Cowork's shell runs in a cloud sandbox or a Linux VM, never in macOS on your Mac, so `xcodebuild`, `screencapture`, `osascript`, and `xctrace` cannot run there. Computer use acts on the real desktop but cannot type into Terminal or Xcode.

## Reviewing pasted screenshots and recordings

Paste or attach screenshots or a screen recording and ask for a review. Recordings need `ffmpeg` to extract frames. `mac-assed-review` scores them in any surface, with no build and no Mac shell needed. One screenshot cannot show menus, keyboard behavior, resizing, or performance, so those lenses are marked "not evidenced" and the report lists which extra shots would settle them. When images exist only inline in a conversation, the subagent council may not be able to see them, so the review falls back to sequential passes in the main thread and says so.

## What is inside

- `mstack`: router that detects the surface and picks review, verification, hillclimb, or a handoff
- `mac-assed-review`: reviewer skill with the Mac lenses, screenshot and screen recording input, a council scoring step with a fallback ladder, and a report in a dry first-person review voice followed by a fix list, a prompt for your coding agent, and a scorecard. A `MAC_RULES.md` file learns from misses. It absorbs the former standalone `mac-assed-checker` skill
- `mac-app-verify`: verification loop with a preflight check, a `verify.sh` template, a `FEATURES.md` feature map, and evidence folders
- `mac-hillclimb`: multi-round loops for design (council scores per dimension, before and after cards) and performance (measure first, one change at a time), with stop conditions, a cost check up front, and resumable state
- `council-reviewer`: read-only subagent that scores screens from 1 to 10 on each dimension and reports the model it ran on

## Requirements for the runtime half

- macOS 14 or later
- Xcode, with the command line tools selected (`xcode-select -p` prints a path)
- Screen Recording and Accessibility permission granted to the host app. Permissions belong to the process that starts the shell: Terminal or iTerm for the CLI, Claude Desktop for the Code tab
- Claude Code, in a terminal or in the desktop app's Code tab

Run `scripts/preflight.sh` (in the `mac-app-verify` skill folder) to check all of this. It prints JSON and exits 0 only when ready. `screen_capture: capture_ok` means the capture command ran. It does not prove Screen Recording is granted, so check that the first real capture shows the app window.

## Install

Upload `mstack.zip` in Customize, then Plugins, then Add, then Upload plugin. Or add the plugin folder from a Git repository as a marketplace. The upload handler accepts `.zip`, so use the zip, not a renamed `.plugin` file. Skills install on your account and appear in Claude Code as synced plugin skills at the next session start.

## Long runs

Run hillclimbs in Claude Code under `caffeinate -i` with `tmux`, or as a local routine in the Code tab with "Keep computer awake" on. Closing the lid still sleeps the Mac. State is saved in `.mstack/hillclimb/state.json`, so a new session resumes where the last one stopped.

## Ideas it borrows

- Mac-assed Mac apps: a phrase Brent Simmons took from Collin Donnell and John Gruber popularized. Judge idiom, not framework
- Brent Simmons's September 2026 post on stock Mac UI: custom controls pass when they stay clear and keep standard behavior
- David Smith's "Apple-like" craft principles, for the restraint and defaults lens
- pstack by Lauren Tan: verification as infrastructure, evidence before "done", independent review, and turning recurring misses into rules
- The tstack flow described on MacStories: say what done looks like, quick checks first, run the real surface, fresh-eyes review, a stamped report, and a written rule for each miss
- The council-of-models design pass, shown on MacStories as before and after cards with overall and per-dimension scores
- Performance hillclimbs, which the MacStories write-up describes as expensive and worth it for an app that never drops frames

## Files the plugin creates in your project

- `scripts/verify.sh`, `scripts/mstack-preflight.sh`, and `VERIFY.md`
- `FEATURES.md`
- `MAC_RULES.md`
- `.mstack/evidence/`, `.mstack/build/`, and for hillclimbs `.mstack/hillclimb/state.json` and `.mstack/hillclimb/log.md`

## Known unknowns

These were not documented at the time of writing, so test them in your own account: per-subagent model choice and concurrency limits in Cowork, whether plugin hooks run on your Mac during a cloud Cowork session, and a maximum Cowork task runtime.
