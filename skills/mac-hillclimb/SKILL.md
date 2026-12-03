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

- `.mstack/hillclimb/state.json` holds the kind, stop conditions, current round, best scores, and what to do next
- `.mstack/hillclimb/log.md` holds the round-by-round log
- `.mstack/evidence/` holds each round's pictures and `manifest.md`

At the start of every run, look for `state.json`. If it exists, show the person the current round and best scores, and resume unless they ask to start over. Update `state.json` after every round, before starting the next. Keep log entries short, one row per round, so reading the log stays cheap.

## Before starting

1. Load `MAC_RULES.md`, `FEATURES.md`, and `scripts/verify.sh`. If `scripts/verify.sh` is missing, run `mac-app-verify` first.
2. Agree the stop conditions with the person: a target, a plateau rule, and a budget. Defaults: target is a mean of 9 out of 10 on every screen (design) or the person's measured goal (performance); plateau is two rounds with less than 0.1 improvement; budget is a maximum number of rounds and a time limit.
3. State the cost in plain terms before running. A large hillclimb can take many hours or days of compute and many subagents. Get a yes before launching.
4. Create `.mstack/hillclimb/log.md` and write one row per round.

## Design hillclimb

1. **Baseline.** Capture every screen from the same host, same window size, same appearance, so before and after pictures are comparable. Record the baseline scores.
2. **Judge.** Dispatch at least three `council-reviewer` agents in parallel, on different models when possible. Each scores every screen from 1 to 10 on each dimension in `references/scoring-rubric.md`. Compute the mean for each dimension and each screen, and an overall mean.
3. **Pick targets.** Take the lowest-scoring screens and dimensions. Fix them in small batches.
4. **Rebuild and recapture.** Use `scripts/verify.sh` so the pictures come from the real app on the same host.
5. **Re-judge** with the same reviewers' rubric and the new pictures.
6. **Log the round.** Add a row to `.mstack/hillclimb/log.md`: round number, overall mean, each dimension's mean, and the lowest screen. Keep the last round's before and after scores per screen.
7. **Stop** when the target, plateau, or budget condition is met.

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
5. **Change one thing at a time**, rebuild, and re-measure under identical conditions.
6. **Keep a change only if the numbers improve** and nothing else regresses. Revert it otherwise.
7. **Log each round** in `.mstack/hillclimb/log.md` with the scenario, before and after numbers, and the change.
8. **Stop** when every scenario meets its budget, progress plateaus, or the round or time budget runs out.

Common Mac and SwiftUI causes to check: work on the main thread, view bodies that recompute too often, large lists without stable identity, layout passes during live resize, image decoding on the main thread, and observation that invalidates more than it should.

## Running at scale

For many screens or many scenarios, split work across subagents, one per screen or scenario, and merge results into one log. If several Macs are available, give each its own scenarios and build products, and make sure all pictures in a comparison come from the same host. Do not start parallel work that depends on the same simulator or app instance. If the session is not on a Mac, stop and say what is missing.

## Report

Finish with a stamped report: stop condition reached, rounds used, before and after scores or measurements, what the person should look at first, and anything left unverified.
