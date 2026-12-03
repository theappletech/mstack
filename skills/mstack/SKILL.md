---
name: mstack
description: Router for macOS app work. Detects whether this session can run a Mac shell, then picks between verifying a change, reviewing Mac-assed quality, hillclimbing, or a review-only pass on existing screenshots. Use when the person says "mstack", "/mstack", "mac mode", "work on my Mac app", "make this more Mac-like", or gives a macOS change without saying how to check it.
---

# mstack

Pick the right workflow for macOS app work and run it. Do not ask the person to choose unless the request is truly ambiguous.

## Step 0: detect the surface

mstack has two halves. The portable half (review, scoring, routing) works anywhere. The Mac-runtime half (verify, hillclimb) needs a real macOS shell with Xcode, which means Claude Code on the Mac.

If a shell is available, run `scripts/preflight.sh` from the `mac-app-verify` skill and read the JSON. If there is no shell tool, treat the surface as chat.

- `ready` is true: **runtime surface.** All workflows are available.
- `surface` is `linux-sandbox`, or `darwin` is false, or there is no shell: **portable surface.** Only review from supplied evidence is available. Do not start verify or hillclimb here. Computer use is not a workaround, because it cannot type into Terminal or Xcode.
- `darwin` is true but `ready` is false: the Mac is missing Xcode or a permission. Name the single thing to fix (see `mac-app-verify`), then continue once it is fixed.

## Decide

1. **Portable surface, and the person wants verification, a hillclimb, or a build check:** say in one sentence that this needs Claude Code on the Mac, and give the handoff: open the project folder in Claude Code (terminal, or the Code tab in the desktop app) and run `/mstack:mac-app-verify` or `/mstack:mac-hillclimb`. Then offer evidence-mode review of any screenshots in `.mstack/evidence/` or that the person shares.
2. **No verify script in the project** (`scripts/verify.sh` missing), on the runtime surface: run `mac-app-verify` first to set up the lever, then continue.
3. **A change was just made and needs proof** (a bug fix, a feature, a refactor): run `mac-app-verify`.
4. **The person asks about feel, polish, idiom, or "Mac-like"**, or shares a screenshot, screen recording, or diff to critique: run `mac-assed-review`. It picks full or evidence mode itself.
5. **A design pass, release candidate, or whole-app review:** on the runtime surface, run `mac-app-verify` for a clean build and screenshots, then `mac-assed-review` with a council.
6. **The person asks to hillclimb, keep improving until a score is reached, or make the app faster or smoother** (dropped frames, jank, slow launch): run `mac-hillclimb` on the runtime surface. Confirm the stop conditions and the cost first, because these loops are expensive.
7. **Unclear:** default to `mac-app-verify` for a code change and `mac-assed-review` for a question about quality.

## Sequence for a typical change

1. Load `MAC_RULES.md` and `FEATURES.md` if they exist.
2. Say in one sentence what done looks like.
3. Make the change.
4. Run the verify loop.
5. Run a single fresh-eyes review for ordinary changes. Run a full council only for design passes and release candidates.
6. Deliver the stamped report and any new rules added to `MAC_RULES.md`.

## Notes

- Keep replies short. Lead with the result, then the evidence.
- Never claim a UI result is verified when it was not run. In the portable surface, label UI findings as unverified unless the evidence folder shows them.
