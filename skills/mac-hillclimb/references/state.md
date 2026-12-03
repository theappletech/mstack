# Hillclimb state

`.mstack/hillclimb/state.json` is the single source of truth for a hillclimb. Write it after every round, before starting the next, so a fresh session can resume from it alone.

## Example

```json
{
  "kind": "design",
  "started": "2026-12-02T17:10:00-08:00",
  "stop": {
    "target": 9.0,
    "plateau": {"rounds": 2, "min_gain": 0.1},
    "max_rounds": 8,
    "time_limit_hours": 6
  },
  "round": 3,
  "baseline": {
    "commit": "4804345",
    "council_overall": 6.9,
    "lint_score": 72,
    "lint_report": ".mstack/hillclimb/lint-baseline.json"
  },
  "best": {"round": 3, "council_overall": 7.9, "lint_score": 81},
  "items": [
    {
      "id": "settings-window",
      "screen": "Settings",
      "dimension": "idiom",
      "status": "done",
      "attempts": 1,
      "commit": "a1b2c3d",
      "evidence": ".mstack/evidence/20261202-1712/settings-light.png"
    },
    {
      "id": "sidebar-context-menu",
      "screen": "Main window",
      "dimension": "idiom",
      "status": "blocked",
      "attempts": 3,
      "note": "OutlineGroup rows ignore .contextMenu on this target; needs an AppKit outline view"
    },
    {"id": "toolbar-help", "screen": "Main window", "dimension": "clarity", "status": "open", "attempts": 0}
  ],
  "next": "Fix toolbar-help, then recapture the main window in light and dark"
}
```

## Fields

- `kind`: `design` or `performance`.
- `stop`: the conditions agreed with the person before the run. For performance, `target` is an object of scenario budgets, such as `{"scroll-10k-rows": "0 dropped frames", "cold-launch": "< 1.5 s"}`.
- `round`: the last completed round.
- `baseline`: the starting commit, the council's overall mean, and the mac-lint score and report path. For performance, add the baseline measurements per scenario (median and spread).
- `best`: the best round so far by the council's overall mean (design) or by budgets met (performance).
- `items`: one entry per target. `status` is `open`, `done`, or `blocked`. `attempts` counts fix rounds spent on the item. An item reaches `blocked` after three failed attempts, with a `note` on what blocks it. A resumed run skips blocked items. `done` items record the commit and the evidence that shows the fix.
- `next`: one line on what to do first when resuming.

Keep the file small. The round-by-round detail belongs in `.mstack/hillclimb/log.md`, and the per-bug lessons in `.mstack/FIXLOG.md`.
