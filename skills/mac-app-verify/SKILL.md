---
name: mac-app-verify
description: Builds and runs a verification loop for a macOS app, with a script that builds, launches, drives, and screenshots the real app so changes are proven with evidence. Requires a real macOS shell, so it runs in Claude Code on the Mac. Use when setting up verification, when asked to verify, test, or prove a Mac app change end to end, or before calling Mac UI work done, including after any macOS app change made without saying how to check it.
---

# Mac app verification loop

Verification is infrastructure. When a check keeps being done by hand, build a lever so Claude can run it, then treat "done" as "evidence produced." This skill sets up that lever for a macOS app and runs the loop.

## Where this runs

This skill needs a real macOS shell with Xcode, plus Screen Recording and Accessibility permission for the host app. That means Claude Code, either in a terminal on the Mac or in the Code tab of the desktop app. It cannot run in a cloud sandbox, a Linux VM, or a chat session. Computer use is not a substitute, because it cannot type into Terminal or Xcode.

### Step 0: check the machine

Before anything else, run the preflight script that ships with this skill: `scripts/preflight.sh` in this skill's folder (or `scripts/mstack-preflight.sh` in the project, if already installed). It prints JSON and exits 0 only when the shell is ready.

Read the result and branch:

- `surface` is `linux-sandbox`, or `darwin` is false: stop. Say plainly that verification cannot run here and why. Give this handoff: open the project folder in Claude Code on the Mac (terminal, or the Code tab in the desktop app) and run `/mstack:mac-app-verify`. Then offer the review-only path in `mac-assed-review`, which can score screenshots and logs from `.mstack/evidence/` if the person has already produced them. Do not retry, and do not try to work around it.
- `xcodebuild` is false or `xcode_path` is empty: tell the person to install Xcode and run `xcode-select --install`, then stop.
- `accessibility` is `denied`: tell the person to grant Accessibility to the host app (Terminal, iTerm, or Claude Desktop, whichever started this session) in System Settings under Privacy and Security, then stop.
- `screen_capture` is `capture_failed`: same, for Screen Recording.
- `screen_capture` is `capture_ok`: this only proves the command ran. A denied Screen Recording permission can still return a picture with app windows missing. Check the first real capture, and if an app window is absent, report a Screen Recording problem.
- `ready` is true: continue.

## The loop

1. **Define done.** Load `MAC_RULES.md` and `FEATURES.md` if they exist. Then state what a finished change looks like in one sentence, observable in the running app.
2. **Build the change.**
3. **Run quick checks first.** Build, type check, lint, `scripts/mac-lint.sh` from the `mac-assed-review` skill, and focused tests. These are cheap and come before anything else. A mac-lint hard fail is a failed check.
4. **Run the real surface.** Run `scripts/verify.sh`. It builds, launches, drives, and captures into `.mstack/evidence/<timestamp>/` with a `manifest.md`.
5. **Collect evidence.** Keep screenshots, logs, and exact steps that show the claim is true. A claim without evidence does not count. Check every new capture before anyone reviews it: for more than about six screenshots, dispatch the `capture-checker` agent on the evidence folder; for fewer, check them yourself against the same list (gray traffic lights, blank panes, wrong window or appearance, a blocking alert). Recapture rejected shots. A rejected shot never counts as evidence.
6. **Get a fresh-eyes review.** Hand the diff and the evidence folder to one `council-reviewer` agent, which did not build the change. One reviewer is enough for an ordinary change. Run a full council only for design passes and release candidates. Use the `mac-assed-review` skill for what to check and for the fallback when subagents are unavailable.
7. **If it fails, go back to the build.** Allow at most three rounds, then stop and report what is still failing.
8. **Stamp the report.** State what was verified, where, and what was not. Never call a UI result verified when it was not run. Lead with the result, then the evidence.
9. **Record the lesson.** If the miss could recur, add one line to `MAC_RULES.md` in the project root. Prune stale rules.

## Set up the lever (first run only)

If the project has no `scripts/verify.sh`, install it before changing anything else:

1. Copy `scripts/verify.template.sh` from this skill's folder to `scripts/verify.sh` in the project, and make it executable.
2. Copy `scripts/preflight.sh` from this skill's folder to `scripts/mstack-preflight.sh` in the project, and make it executable.
3. Edit the CONFIG block in `verify.sh`: scheme, workspace or project, and app name. Ask the person only for what cannot be found by reading the Xcode project.
4. Add `.mstack/build/` to `.gitignore`. Keep `.mstack/evidence/` out of git too unless the person wants it committed.
5. Write a short `VERIFY.md` that explains how to run it and which permissions it needs.
6. If the important flows need driving beyond launch, write `scripts/drive.applescript` using System Events. The script receives `MSTACK_EVIDENCE_DIR` and `MSTACK_APP_NAME` in its environment and can capture extra shots with `screencapture` into that folder.

Evidence folders are the contract between this skill and the reviewers. Anyone, including a session that cannot run a Mac shell, can score what is in `.mstack/evidence/`.

## Feature map

Keep `FEATURES.md` in the project root. For each user-facing feature, list how to reach it (menu path and shortcut), how to drive it in the script, and known traps. It is a cheap index into the live app. Update it whenever a feature is added or changed, and check it for drift during reviews.

## Report format

End every run with a stamped report:

- Build and commit that was tested, from `manifest.md`
- Each claim, with a link to its evidence
- What was not verified, and why
- Rounds used, if the loop repeated
