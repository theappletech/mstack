# Third-party notices

mstack adapts ideas and checklist items from the open-source projects below. Each is under the MIT License, reproduced once at the end of this file; the copyright line for each project is listed with it. mstack's own code, skills, and agents are written fresh and do not copy these projects' source code.

The app-type idea in `mac-lenses.md` comes from petekp/agent-skills, which has no license file, so only the idea was used and nothing was copied.

## yigitkonur/plugin-swiftui

- Source: https://github.com/yigitkonur/plugin-swiftui
- Copyright (c) 2026 yigitkonur
- Used for: mac-lint's missing-affordance smell list (nat-01 to nat-15), the deployment-target floors it started from, the invented-API list in `invented-api.json`, the category weights and score bands, and the idea of a non-blocking deprecation hook. mstack's detection code and wording are its own.

## daveebbelaar/bama

- Source: https://github.com/daveebbelaar/bama
- Copyright (c) 2026 Dave Ebbelaar
- Used for: The snapshot checks in `capture-checker` (inactive windows, blank panes, saved application state, a sleeping display, and the three snapshot bugs), and the hillclimb's three attempts per item, one commit per change, fix log, and comparison order.

## ehmo/platform-design-skills

- Source: https://github.com/ehmo/platform-design-skills
- Copyright (c) 2026
- Used for: macOS checklist items added to `mac-lenses.md`: App menu contents, title bar details, keyboard behavior, toolbar customization, pointer behavior, popovers, and alert suppression.

## dickwu/apple-design-skill

- Source: https://github.com/dickwu/apple-design-skill
- Copyright (c) 2026 Peilin Wu
- Used for: The content and writing lens, the interaction checks, the numbers-not-adjectives rule, the template check, the optional app icon check, and the approach of reading Apple's documentation data as JSON.

## rshankras/claude-code-apple-skills

- Source: https://github.com/rshankras/claude-code-apple-skills
- Copyright (c) 2025 Ravishankar
- Used for: The Mac VoiceOver notes in `mac-lenses.md`: container navigation, grouping, sort priority, and accessibility actions for hover-only controls.

## MIT License

Applies to each project above, with that project's copyright line.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
