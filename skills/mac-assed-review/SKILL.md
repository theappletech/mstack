---
name: mac-assed-review
description: Reviews a macOS app from screenshots, screen recordings, diffs, code, or the running app for Mac-assed Mac app quality, meaning idiomatic Mac behavior and not just native code, and gives prioritized, actionable fixes. Use for any Mac app review, audit, critique, or polish pass, or when asked if something feels like a Mac app, including for Makar, AppKit, SwiftUI, or Catalyst work.
---

# Mac-assed review

Review a Mac app the way a longtime Mac user with good taste would, with fresh eyes, prove every claim with evidence, and end with fixes someone can act on today. Report what was actually seen, and never pass something that was not shown.

## What the standard means

"Mac-assed Mac app" is a phrase Brent Simmons took from his friend Collin Donnell, and John Gruber popularized it. It describes Mac apps that are unapologetically Mac apps: platform-specific, and not trying to wow anyone with custom, un-Mac-like UI that is often not accessible. It is a better test than "native", because an app can use native frameworks and still feel wrong.

Simmons's later view matters here. His September 2026 post on stock Mac UI argues that stock UI no longer justifies itself on its own: users handle custom UI fine, stock UI can cost more effort, and Apple's current design direction is questionable. So do not fail an app for custom controls. Fail it for custom controls that are clever instead of clear, that break standard behavior, or that lock out keyboard and VoiceOver users. The test is whether the app is understated, obvious, and at home on the Mac, not whether every control is stock.

David Smith's craft principles add a second layer, taste: keep improving after you are ahead, hide complexity behind sensible defaults, build for the widest range of people, and never use manipulative tactics that serve the developer at the user's expense. They are about craft in general, so they inform the restraint and defaults lens only.

## Principles

1. Prefer evidence to claims. A clean build is not verification. Run the app and look at the real surface. If the app cannot be run, say so and mark every UI finding as unverified.
2. Use fresh eyes. The reviewer should not be the author of the change. When Claude wrote the change, dispatch the `council-reviewer` agent, which has not seen the build process.
3. Judge idiom, not framework. Check how the app behaves. Electron, Catalyst, and iOS-style SwiftUI often fail on behavior, and AppKit apps can fail too.
4. Turn each recurring miss into a written rule.
5. Use numbers, not adjectives. Compute contrast from color values in code or a sampled pixel, never by eye from a compressed screenshot. If a value cannot be measured, say what is needed to measure it.

## Two modes

Pick the mode from what this session can do.

- **Full mode:** the session has a real macOS shell (Claude Code on the Mac). Run quick checks and capture fresh evidence with `mac-app-verify`, then review it.
- **Evidence mode:** the session cannot run a Mac shell (chat, a cloud sandbox, or a Linux VM). Review what already exists: the screenshots and logs in `.mstack/evidence/` in a connected folder, plus the code and any files the person shares. Skip steps 3 and 4 below, say at the top of the report that the review is from supplied evidence, and mark anything the evidence does not show as unverified. If no evidence exists, say so and give the handoff: run `/mstack:mac-app-verify` in Claude Code on the Mac to produce it.

### Pasted or attached screenshots

Screenshots the person pastes or attaches are first-class evidence, in either mode. Do not require an evidence folder or a manifest.

- Treat each image as one screen. If several arrive together, number them in the order given and say which is which in the report. Ask one short question only if the answer would change the score, such as whether a shot is light or dark. Otherwise record appearance, window size, and build as unknown and keep going.
- A single image cannot show menus, keyboard behavior, resizing, or performance. Mark those lenses "not evidenced" instead of passing them, and list the extra shots that would settle them: the menu bar with each menu open, the Settings window, dark mode, a narrow window, and a window mid-resize.
- Subagents can only read images that exist as files. If the image has a file path (an attachment saved to disk, or a file in the project), pass that path to the `council-reviewer` agents. If the image exists only inline in the conversation, the agents may not see it. Use rung 3 of the council ladder (sequential passes in the main thread) and say why in the report.
- Start the report with: "Evidence: N pasted screenshots, no build or commit information." Nothing from a pasted shot counts as a verified build.

### Screen recordings

A recording shows what a screenshot cannot: menus opening, keyboard use, resizing, transitions, Undo, and how the app responds. Treat it as first-class evidence, like a pasted screenshot. It does not count as a verified build unless a manifest says which build it came from.

1. Check for a way to read video. If a shell is available, check for `ffmpeg`. If it is missing, say so, and offer to install it (`brew install ffmpeg` on the Mac) or ask for key frames instead. If no video tool exists at all, say that the recording cannot be read and ask for screenshots of the key moments.
2. Extract frames to files with `scripts/extract-frames.sh <recording> <folder>` from this skill's folder, so `council-reviewer` agents can read them too. When the project is connected, use `.mstack/evidence/<timestamp>/frames/`. The script picks a frame rate from the clip length (2 per second up to 30 seconds, 1 up to five minutes), and writes contact sheets of 16 labeled frames plus `index.md`, which gives every frame's time. For a denser look at one moment, run it again into a new folder with `--start`, `--end`, and a higher `--fps`.
3. Build a short timeline of what happens, with timestamps from `index.md`, before judging anything. For a recording longer than about 20 seconds, dispatch the `recording-reader` agent with the recording, an output folder, and the script's path. It reads the contact sheets on a small model and returns the timeline, the moments worth a look, and the frame files for each. Open only those frames yourself. For a short clip, or when subagents are unavailable, read the contact sheets inline.
4. Cite timestamps in findings, such as "0:14, the Settings window opens as a tab inside the main window".
5. Ignore audio. Do not judge smoothness or dropped frames from sampled frames. An animation can look abrupt from a few frames, but frame rate needs measurement, so mark performance not evidenced and point to `mac-hillclimb` for real numbers.

If the person asks how to record, suggest Command-Shift-5 with the cursor shown, and a pass that does these things in order: open every menu, open Settings with Command-comma, use the app by keyboard only, resize the window narrow and wide, switch to dark mode, and trigger Undo.

To tell which mode applies, run `scripts/preflight.sh` from the `mac-app-verify` skill when a shell is available. A `ready` result means full mode. Anything else means evidence mode.

## Process

### 1. State what done looks like

Write one sentence describing a correct result, for example: "A Markdown editor a BBEdit user would call at home on the Mac." Confirm scope: whole app, one screen, or one diff.

Name the app's type (document-based, library plus editor, utility, menu bar app, or pro tool) and weigh the lenses by it, as the top of `references/mac-lenses.md` describes. For a whole-app review, work from a command map: every feature with its menu path and shortcut. Read it from `FEATURES.md` if the project has one. Otherwise derive it from the menu bar evidence or the `.commands` code, and offer to save it to `FEATURES.md`.

### 2. Orient

Identify the stack (AppKit, SwiftUI, Catalyst, Electron, web view), the deployment target, and whether the app is sandboxed. Read the Info.plist and entitlements. Look for `MAC_RULES.md` in the project root and load it before reviewing.

When source code is available, in either mode, run the static pass before any build or screenshot: `scripts/mac-lint.sh <project folder>` from this skill's folder. It needs only Python 3, so it runs in Cowork and chat sandboxes as well as on the Mac. It prints `file:line` findings and a 0 to 100 nativeness score, reads the deployment target from the project and skips rules the target cannot use, and exits 1 only on hard fails (SwiftUI names that do not exist). Add `--json --output .mstack/lint.json` to keep a report for later comparison.

The script matches source text, not Swift semantics, so read the view behind each warning before reporting it. Candidates are questions to check by reading, not findings. When a warning is wrong for this app, or the person rejects it, add `// mac-lint: ignore <rule>` with a short reason on that line, or list the rule under `disable` in `.mac-lint.json` at the project root (keys: `disable`, `target`, `exclude`). Rule ids, fixes, and weights live in `references/mac-lint/`.

When mac-lint reports more than about 10 warnings, dispatch `lint-confirmer` agents to check them against the source, one per group of files, in parallel. Pass each one the project root, the JSON report, the files or rules to cover, the path to `references/mac-lint/rules.json`, and `MAC_RULES.md`. Report confirmed findings, and read the unsure ones yourself. For false positives, offer the suppression lines the agent suggests, and add them only when the person agrees. With 10 or fewer warnings, or when subagents are unavailable, read the views inline.

### 3. Run quick checks first

Full mode only. Build, type check, lint, and run the focused tests. A mac-lint hard fail counts as a failed check. If these fail, stop and report. Do not review UI on a broken build. If the project has `scripts/verify.sh`, use it. Otherwise use the `mac-app-verify` skill to set one up.

### 4. Run the real thing

Full mode only. Run `scripts/verify.sh` so the screenshots land in `.mstack/evidence/<timestamp>/`. Capture each screen under review in light and dark appearance, at a narrow and a wide window size. Exercise the keyboard, not only the mouse. Use accessibility inspection when available.

In evidence mode, use any pasted or attached screenshots and recordings first. If there are none, read the newest folder in `.mstack/evidence/` and its `manifest.md`. Check the commit and date against the change under review. If the evidence is stale, say so.

In either mode, do not review a capture that misleads. Gray traffic lights mean an inactive window, blank panes usually mean a missing Screen Recording grant, and either one is a capture problem, not a UI finding. For an evidence folder with more than about six screenshots, dispatch the `capture-checker` agent first and review only the shots it passes, carrying its notes into the review.

### 5. Apply the Mac lenses

Read `references/mac-lenses.md` for the full checklist. Mark each lens pass, concern, fail, or not evidenced, with the evidence for each mark. The lenses are: windows and documents, menu bar and commands, Settings, keyboard, text and system services, automation, chrome and layout, iOS-isms, appearance, accessibility, content and writing, performance feel, restraint and defaults, and platform hygiene.

### 6. Run a council for high-stakes reviews

For a design pass, a whole-app review, or a release candidate, run a council. For a single screen or a quick look, skip it unless the person asks:

1. Choose the council size. The default is three. The person can set any size from one to five, and each reviewer costs roughly one more review of tokens. Then run the first rung of this ladder that works:
   - **Rung 1, parallel and multi-model:** dispatch the reviewers as `council-reviewer` agents in parallel, each with a different model chosen per dispatch (in Claude Code, pass the model on each call). Pick models the session offers, and prefer different sizes or families over three copies of one.
   - **Rung 2, parallel, one model:** if per-dispatch model choice is unavailable or cannot be confirmed, dispatch the same agents on the session model.
   - **Rung 3, sequential and single-model:** if subagents are unavailable (chat ignores plugin agents) or fail to dispatch, run isolated scoring passes yourself, one at a time. Give each pass a different persona (longtime Mac power user, accessibility reviewer, visual designer), and score from the pictures only, without looking at earlier passes' scores.
   Each council-reviewer reports the model it actually ran on. Record those in the report, and do not assume a requested model was honored. Label a rung 3 result "single-model council" in the report, because its scores are less independent.
2. Give each the screenshots, the lenses file, `MAC_RULES.md`, and the rubric in `../mac-hillclimb/references/scoring-rubric.md`. Ask for a 1 to 10 score per screen on each dimension, with reasons.
3. Average the scores across reviewers for each screen and dimension, and report the overall score alongside the dimension scores.
4. By default, stop here: report the scores, fix list, and prompt, and change no code. Only when the person asked for a design pass, in full mode, fix the lowest-scoring screens, rebuild, recapture from the same host, and review again until every screen averages at least 9.
5. In that case, stop after three rounds. Hand the remaining items to the person with the evidence.

When a design pass changed screens, produce before and after cards, as a PDF when practical, with a plain headline, the paired pictures, a short note on what changed, and the scores before and after. The person can reject any decision. Record rejections in `MAC_RULES.md`. Council scores are advice. The person decides.

For a long improvement loop (many rounds, or performance work), use the `mac-hillclimb` skill instead. Its budget and stop rules replace the three-round cap.

### 7. Make every finding actionable

Every finding must be something a developer can start on without a follow-up question. For each one, give:

- **Where:** the screenshot number or timestamp, and the exact control, menu, or window (or file and line).
- **What is wrong:** the observed behavior, stated plainly.
- **Why a Mac user cares:** one sentence tied to a real expectation, such as Command-comma opening Settings.
- **The fix:** the exact behavior it should have, as a concrete change and not a goal. "Move preferences into a separate Settings window opened with Command-comma" is a fix. "Improve the settings experience" is not.
- **Effort:** small (an hour or less), medium (a day or less), or large (more than a day). Guess honestly from what is visible.
- **How to verify:** one check to run in the app, or the `verify.sh` step that proves it on the runtime surface.

Sort by severity (blocks release, should fix, polish), then by effort within each, so cheap, high-impact fixes rise to the top. Name the three to do first. If the stack is known, name the likely mechanism from the table at the end of `references/mac-lenses.md`. If it is not, give the behavior and mention both the SwiftUI and AppKit routes. Do not invent a fix for something you could not see. If the cause is unclear, say what to look at first.

When a finding rests on Apple's guidance or on an API's availability, cite Apple's documentation, written as `Page › Heading`. Read the page before citing it, and label anything without a citation as judgment. For more than about three such claims, dispatch the `doc-citer` agent with the list. It fetches Apple's documentation data and returns supported, contradicted, or not found for each claim, with the citation and the macOS version an API needs. For one or two, fetch the pages yourself the same way.

### 8. Report

Write the review as a short post in the voice of Daring Fireball: a dry, opinionated, first-person writer who has used Macs for decades and cares about the details. This is a style to write in, not a person to impersonate. Never claim or imply the text was written by John Gruber or anyone else, and never put words in his mouth.

Voice rules:

- Open with the verdict, in one or two plain sentences, before any detail.
- Write in first person: "I opened Settings and it was a tab. That is not how this works on the Mac."
- Be specific. Name the exact control, menu, window, or file and line. A concrete detail beats an adjective.
- Understate. Dry wit, short sentences, the occasional aside in parentheses. No exclamation points, hype, or marketing words.
- Be fair. Credit what works, plainly. A strong screen gets a short review that says why it is strong.
- Prefer prose: short paragraphs, one finding each, most serious first. Use a blockquote for a precise detail such as a menu title or a line of code. No bullet lists in the review itself.
- Plain punctuation: no em dashes, no all-caps emphasis, no profanity unless asked, no corporate jargon.
- Stay honest. If the evidence does not show something, say so in the same voice ("I can't tell from a screenshot whether it supports Undo, so I'll leave that alone"). Never pass or fail a lens that was not seen.

Structure:

1. A verdict paragraph with the evidence stamp: the mode (full or evidence), what was looked at, and the build and commit if known. For example: "Evidence mode: a 90-second screen recording and two screenshots, no build or commit information."
2. What works, briefly.
3. What does not, in order of severity, each with the where, the problem, and the fix in the same paragraph.
4. What could not be seen or verified, and the extra shots, clips, or checks that would settle it.
5. A closing line naming the one change that would help most.

Then a horizontal rule, and three plain sections with no voice:

6. **Fix list:** a table with columns for priority (blocks release, should fix, polish), fix, where, effort, and how to verify. Mark the three to do first.
7. **Prompt for your coding agent:** one block the person can paste into Claude Code. Write it as instructions in priority order, with the expected behavior for each fix and the check that confirms it. Name the stack (SwiftUI or AppKit, whichever the project uses). Tell the agent to make the code changes only, scoped to each fix, to list the files it changed for each fix, and to flag any fix it was unsure about. On the runtime surface, tell it to finish by running `/mstack:mac-app-verify`. Otherwise tell it not to launch, run, or test the app, because the person verifies separately.
8. **Scorecard:** one line per screen with its 1 to 10 score, the council's dimension means if a council ran (with the reviewer models and the ladder rung used), and the lenses marked not evidenced. Do not score a screen with no picture or code. If mac-lint ran, add one line with its score, band, and hard fail count. It sits beside the 1 to 10 judgment, never in place of it.

Keep the prose to a screen or two for one screen, and longer only for a whole-app review. Cut anything that does not change what the person does next.

### 9. Learn

Update `MAC_RULES.md` in the project root. Add one line for each finding that could recur, written as a rule, such as "Settings open in their own window with Command-comma." When no project folder is connected, offer the lines instead of writing them. Prune rules that are stale or never trigger. Keep the file short enough to read in a minute.

## Boundaries

- Propose edits. Do not rewrite code during review unless asked.
- Do not mark a lens as passed without evidence.
- `lint-confirmer`, `recording-reader`, `capture-checker`, and `doc-citer` run on a small model and describe or check; they never judge or score. Record the model each one reports, since a requested model is not always the one that ran.
- Do not call an app un-Mac-like because of its framework alone, or fail a custom control only for being custom. Fail it for breaking standard behavior or clarity.
- No official Mac-assed checklist exists. Treat the lenses as a starting set and extend them from the person's own taste and misses.
