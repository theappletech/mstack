---
name: mac-hillclimb
description: Runs a multi-round hillclimb on a macOS app, looping models until a design score or a performance measurement reaches a target. Use when asked to hillclimb, polish every screen, raise the design score, make the app faster, stop dropped frames, or run a long improvement loop on a Mac app.
---

# Mac hillclimb

A hillclimb puts models in a loop and refuses to stop until stated conditions are met. It differs from the verification loop in `mac-app-verify`, which proves one change with at most three fix attempts. A hillclimb runs many rounds and stops on a target, a plateau, or a budget. Run one only when the person asks for it or approves the budget, because hillclimbs are expensive.

## Pick the kind

- **Design hillclimb:** raises how every screen looks and behaves. Judged by a council scoring screenshots.
- **Performance hillclimb:** removes dropped frames, hangs, slow launches, and memory growth. Judged by measurements, not opinions.

Run both on one app only in sequence: performance changes can alter what the screens look like.

## Where this runs

Hillclimbs need a real macOS shell and can run for hours, so run them in Claude Code on the Mac, not in chat or a cloud sandbox. Run `scripts/preflight.sh` from the `mac-app-verify` skill first. If `ready` is not true, stop and give this handoff: open the project folder in Claude Code on the Mac and run `/mstack:mac-hillclimb`. Then offer evidence-mode scoring from `.mstack/evidence/` instead.

For long runs, suggest one of these to the person, and let them choose:

- A terminal session kept awake and detached: `caffeinate -i` with `tmux`
- A local scheduled routine in the desktop app's Code tab, with "Keep computer awake" on and the lid open

Closing the laptop lid sleeps the Mac even when the keep-awake option is on. Say so.

## Be crash tolerant

Assume a session can end at any point. All state lives on disk, so a fresh session can resume:

- `.mstack/hillclimb/state.json` holds the kind, stop conditions, current round, baseline and best scores, each item's status and attempts, and what to do next. See `references/state.md` for the fields
- `.mstack/hillclimb/log.md` holds the round-by-round log
- `.mstack/evidence/` holds each round's pictures and `manifest.md`

At the start of every run, look for `state.json`. If it exists, show the person the current round, best scores, and blocked items, and resume unless they ask to start over. Skip items marked blocked. Update `state.json` after every round, before starting the next. Keep log entries short, one row per round, so reading the log stays cheap.

## Before starting

1. Load `MAC_RULES.md`, `FEATURES.md`, `.mstack/FIXLOG.md` if it exists, and `scripts/verify.sh`. If `scripts/verify.sh` is missing, run `mac-app-verify` first.
2. Check `git status`. Start only from a clean, committed tree, so each change can be reverted on its own. If there are uncommitted changes, stop and ask the person to commit or stash them.
3. Agree the stop conditions with the person: a target, a plateau rule, and a budget. Defaults: target is a mean of 9 out of 10 on every screen (design) or the person's measured goal (performance); plateau is two rounds with less than 0.1 improvement; budget is a maximum number of rounds and a time limit.
4. State the cost in plain terms before running. A large hillclimb can take many hours or days of compute and many subagents. Get a yes before launching.
5. Save a mac-lint baseline: run `scripts/mac-lint.sh <project> --json --output .mstack/hillclimb/lint-baseline.json` from the `mac-assed-review` skill, and record its score in `state.json`.
6. Create `.mstack/hillclimb/log.md` and write one row per round.

## Rules for every round

- **One change per commit.** Each item lands as its own commit, with a message that says what the person can now do, such as "Settings opens in its own window with Command-comma". Any change can then be reverted alone.
- **Three attempts per item.** If an item still fails after three fix rounds, mark it `blocked` in `state.json` with a note on what blocks it, revert any partial change, and move to the next item.
- **Two metrics.** Track the council's 1 to 10 scores and the mac-lint score. After each change, run `mac-lint.sh <project> --baseline .mstack/hillclimb/lint-baseline.json --fail-on-new`. A change counts as a win only if neither metric drops: the council's overall mean does not fall, and mac-lint finds nothing new. Before reverting for new mac-lint findings, check them with the `lint-confirmer` agent (or by reading them), and revert only for confirmed ones. Otherwise revert it. A round cannot win by persuading reviewers alone.
- **Fix log.** For each bug fixed, append an entry to `.mstack/FIXLOG.md` with the symptom, the cause, the fix, and a last line `Rule: <what to always or never do>`. When the same rule shows up a second time, promote it into `MAC_RULES.md`, which stays short.

## Design hillclimb

1. **Baseline.** Capture every screen from the same host, same window size, same appearance, so before and after pictures are comparable. Record the baseline scores.
2. **Judge.** Dispatch at least three `council-reviewer` agents in parallel, on different models when possible. Each scores every screen from 1 to 10 on each dimension in `references/scoring-rubric.md`. Compute the mean for each dimension and each screen, and an overall mean.
3. **Pick targets.** Take the lowest-scoring screens and dimensions, and add each as an item in `state.json`. Work one item at a time.
4. **Fix and commit** the item, following the rules for every round.
5. **Rebuild and recapture.** Use `scripts/verify.sh` so the pictures come from the real app on the same host. Check the new captures with the `capture-checker` agent before the council sees them, and recapture any it rejects.
6. **Re-judge** with the same rubric and the new pictures, and run mac-lint against the baseline. Keep or revert the change by the two-metric rule.
7. **Log the round.** Add a row to `.mstack/hillclimb/log.md`: round number, overall mean, each dimension's mean, the mac-lint score, and the lowest screen. Keep the last round's before and after scores per screen.
8. **Stop** when the target, plateau, or budget condition is met.

### Comparison order

When judging a snapshot against a reference, a written story, or the previous round, judge in this order: behavior, words and flow, layout, hierarchy, spacing and alignment, then color and details. A screen that behaves wrong is not rescued by good spacing. Match Apple's own controls in structure and behavior, not pixel for pixel. Give this order to the council reviewers with the rubric.

### Showing the person the results

Produce a PDF or screenshot set with one card per changed screen:

- A plain headline for the change, such as "A changed row says Changed once, with Undo beside it"
- Before and after pictures side by side, labeled with the host and appearance
- One or two sentences on what was wrong and what changed
- The overall score and dimension scores, before and after
- The round that produced the change, and the judges used

The person reviews the cards and can reject any decision or ask for a specific change. Record rejected decisions as rules in `MAC_RULES.md` so the council does not reintroduce them. Council scores are advice. The person decides.

## Performance hillclimb

Measure before optimizing. Never optimize on a guess.

1. **Define the budget.** Examples: no dropped frames while scrolling a 10,000-row list, live resize holds the display refresh rate, cold launch under a target time, no main-thread hang above a threshold, memory stays flat over a long session.
2. **Build the scenarios** into `scripts/verify.sh` or a sibling script so each one is repeatable. Use realistic data sizes.
3. **Baseline.** Record numbers with Instruments (`xctrace`), `os_signpost` intervals, MetricKit data, or XCTest performance metrics. Run each scenario several times and keep the median and spread.
4. **Profile.** Find the top cost in the slowest scenario. State the hypothesis and the evidence.
5. **Change one thing at a time**, commit it on its own, rebuild, and re-measure under identical conditions.
6. **Keep a change only if the numbers improve**, nothing else regresses, and mac-lint finds nothing new. Revert it otherwise. A scenario that misses its budget after three attempts is marked blocked, as with design items.
7. **Log each round** in `.mstack/hillclimb/log.md` with the scenario, before and after numbers, and the change.
8. **Stop** when every scenario meets its budget, progress plateaus, or the round or time budget runs out.

Common Mac and SwiftUI causes to check: work on the main thread, view bodies that recompute too often, large lists without stable identity, layout passes during live resize, image decoding on the main thread, and observation that invalidates more than it should.

## Running at scale

For many screens or many scenarios, split work across subagents, one per screen or scenario, and merge results into one log. If several Macs are available, give each its own scenarios and build products, and make sure all pictures in a comparison come from the same host. Do not start parallel work that depends on the same simulator or app instance. If the session is not on a Mac, stop and say what is missing.

## Report

Finish with a milestone report:

- The stop condition reached and the rounds used
- Before and after council scores (overall and per dimension) or measurements, and the mac-lint score before and after
- Items done, each with its commit and the snapshot or measurement that shows it
- Items blocked, each with the reason
- What the person should try by hand, because the loop cannot check it: shortcuts, drag and drop, VoiceOver, and anything else that needs a real person at the keyboard
- Anything left unverified
- Any rules promoted from `.mstack/FIXLOG.md` into `MAC_RULES.md`
