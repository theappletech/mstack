# Scoring rubric for design hillclimbs

Each reviewer scores every screen from 1 to 10 on each dimension below. Use the whole range. A 9 means a longtime Mac user would find nothing to object to. A 5 means it works but looks or behaves like it was built by someone who does not use a Mac.

## Dimensions

- **Hierarchy:** the eye lands on the right thing first, and titles, values, and actions read in the right order. Duplicate or competing labels lower this score.
- **Spacing:** consistent margins, alignment, and rhythm. Misaligned labels and cramped or uneven gaps lower this score.
- **Idiom:** controls, menus, shortcuts, and window behavior match Mac conventions (see `mac-assed-review/references/mac-lenses.md`).
- **Clarity:** wording, state, and feedback are unambiguous. A change is announced once, in one place, and Undo sits next to what it undoes.
- **Consistency:** the same thing looks and behaves the same everywhere in the app.
- **Appearance:** light and dark both look intentional, accent color and system fonts are respected.

Projects can add or drop dimensions. Record the list in `MAC_RULES.md` so every round uses the same one.

## Aggregation

- Take the mean across reviewers for each screen and dimension.
- The overall score for a screen is the mean of its dimensions. The overall score for the app is the mean of its screens.
- Report both the overall score and the dimension scores before and after each round, for example: overall 6.9 to 7.9, hierarchy 6.7 to 7.8, spacing 7.1 to 7.8.
- Reviewers score from pictures only. They are not told which picture is before or after when judging a pair.
- Flag any dimension where reviewers disagree by more than 2 points. Disagreement is a finding, not noise.
- Record the mac-lint score beside the council's overall score each round. It is a separate, deterministic check, not a seventh dimension, and it is never averaged in.

## Round log row

| Round | Overall | Hierarchy | Spacing | Idiom | Clarity | Consistency | Appearance | mac-lint | Lowest screen |
| ----- | ------- | --------- | ------- | ----- | ------- | ----------- | ---------- | -------- | ------------- |
