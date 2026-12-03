# mstack: working notes for Claude

This repository is a Claude plugin, not an app. It holds skills, agents, scripts, and reference files for developing and reviewing native macOS apps. Read [ARCHITECTURE.md](ARCHITECTURE.md) before changing how parts connect, and keep it current.

## Commands

```bash
python3 skills/mac-assed-review/scripts/tests/run_tests.py
claude plugin validate .
claude plugin marketplace add ./ && claude plugin install mstack@theappletech
sh skills/mac-assed-review/scripts/mac-lint.sh <path to a Swift project>
git archive --format=zip -o ../mstack.zip HEAD
```

Run the tests after any change to `mac-lint.py`, `deprecation-hook.py`, `rules.json`, `invented-api.json`, `deprecated-names.json`, or the fixtures. Build the zip only from committed files.

## Rules

- **Writing style** in every skill, agent, and doc: no em dashes, no all-caps for emphasis, plain language, no corporate jargon. Check with `grep -rn "$(printf '\342\200\224')" .` before committing.
- **Portable half stays portable.** `mac-assed-review`, mac-lint, `extract-frames.sh`, and the agents must work on Linux. Only `mac-app-verify` and `mac-hillclimb` may call `xcodebuild`, `screencapture`, `osascript`, or `xctrace`, and they hand off when `preflight.sh` is not ready.
- **Script compatibility.** bash 3.2 and Python 3.9 with the standard library only, because those are what a Mac has. Check Python with `python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read(), feature_version=(3, 9))" <file>`.
- **Plugin layout.** No top-level `bin/`, because Cowork refuses the plugin. Scripts go in `skills/<name>/scripts/`. Hooks go in `hooks/hooks.json`, not agent frontmatter.
- **Skill and agent frontmatter.** Skills need `name` (matching the folder) and `description` (under 1024 characters, no angle brackets). Agents need `name`, `description`, `tools`, and `model`, and their output starts with a `Reviewer model:` line.
- **Haiku agents describe or check; they never judge or score.** Every dispatch has a threshold and an inline fallback in the skill that uses it.
- **Apple facts come from Apple.** Before writing an API's macOS version, a replacement for an invented API, or a design-guideline claim into a rule or lens, check it against Apple's documentation data (`https://developer.apple.com/tutorials/data/documentation/<framework>/<type>/<symbol>.json`, or the `doc-citer` agent). Do not rely on memory.
- **New mac-lint rules** need metadata in `rules.json`, detection behind `self.active(rule)`, a fixture case, and a test assertion. Run the rule on a real open-source Mac app to check for false positives before committing.
- **Keep docs in sync.** A change to a skill, agent, or script updates the README tables and ARCHITECTURE.md in the same commit.
- **Credit sources.** Ideas or text from another repository get a line in the README's "Ideas it borrows" and an entry in `THIRD_PARTY_NOTICES.md` with the copyright line from that repository's own LICENSE file. License text stays verbatim, all-caps included. petekp/agent-skills has no license, so take ideas only.

## Commits and pushing

- One logical change per commit, with a message that says what changed for the person using the plugin.
- Bump `version` in `.claude-plugin/plugin.json` when packaging a release, not on every commit.
- From Cowork, the Mac's shell can commit but cannot push to GitHub. Push from a clone in the cloud workspace, or leave the push to Ben in GitHub Desktop.
