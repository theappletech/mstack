# Mac lenses

Mark each lens pass, concern, fail, or not evidenced, and attach evidence: a screenshot number, a recording timestamp, exact steps, or a file and line. Never pass or fail a lens the evidence does not show.

## Weigh the lenses by app type

Name the app's type before applying the lenses. Every lens applies, but the type decides which ones a longtime Mac user judges hardest.

| Type | Examples | Judge hardest |
| ---- | -------- | ------------- |
| Document-based | TextEdit, Pages, a Markdown editor | File menu, title bar (name, proxy icon, edited dot), save, revert and versions, multiple windows |
| Library plus editor | Mail, Photos, NetNewsWire | Sidebar, list selection and multi-select, context menus, search, a second window |
| Utility | Calculator, a converter | Keyboard, Settings, restraint and defaults |
| Menu bar app | A status menu or popover | Popover behavior, a Settings window reachable from the menu, Quit in the menu, launch at login |
| Pro tool | Xcode, Logic, BBEdit | Menus and shortcuts, automation, customizable toolbars, inspectors, performance feel |

For a whole-app review, work from a command map: every feature with its menu path and shortcut. `FEATURES.md` holds it when the project has one. A feature with no menu item or no shortcut is a finding for the menu bar lens.

## Windows and documents

- Real windows, not a single full-screen canvas
- Multiple windows where they make sense (multiple accounts or documents usually mean multiple windows)
- Standard document behavior: new, open, save, duplicate, revert
- The title bar shows the document name, a proxy icon, and the edited dot when there are unsaved changes
- Traffic lights behave normally
- Window size, position, and state persist across launches
- Sensible minimum window size and clean resizing
- Native full screen works

## Menu bar and commands

- Complete, standard menus: App, File, Edit, View, Window, Help
- The App menu holds About, Settings, Services, Hide, and Quit
- Every command has a menu item, and standard commands use standard shortcuts
- Common commands keep stable names, menus, and shortcuts across versions
- Titles update with context, such as "Undo Typing"
- Enabled and disabled states are correct for the current context
- No placeholder, duplicate, or orphaned items
- Help menu has a working search field

## Settings

- Opens with Command-comma
- Lives in its own Settings window, not as a tab or document inside the main window
- Changes apply immediately, with no hidden Save button

## Keyboard

- Full keyboard navigation with visible focus
- Sensible Tab order
- Escape cancels or closes, and Return triggers the default button, in sheets, dialogs, and popovers
- Delete removes the selection
- Arrow keys move through lists and grids
- Space opens Quick Look where it fits
- Standard text-editing shortcuts work in every text field
- Undo and Redo work everywhere, including after destructive actions

## Text and system services

- Spell check, text replacement, and the Services menu work in editing fields
- Quick Look, drag and drop in and out, Share, and Open Recent where relevant
- Spotlight indexing where relevant
- Files open and save through standard Open and Save panels

## Automation

- Shortcuts actions (App Intents) for anything worth driving
- AppleScript or Apple events support where the app is a power tool
- A URL scheme where other apps or scripts would want to link in
- Missing automation is a concern, not a failure, unless the app is a power tool

## Chrome and layout

- Window chrome and toolbars are understated and obvious
- The window can be dragged and resized where people expect
- Toolbars are customizable where it makes sense, and search sits in the toolbar
- Sidebar items show badges for counts where counts matter
- Popovers close with Escape and size to their content, with no empty band under short content
- Stock or custom controls both pass when custom ones keep standard behavior: focus, keyboard, right-click, drag, and VoiceOver
- Flag decoration that adds noise, ambiguity about what is clickable, or clever chrome with no clearer meaning
- Ask whether each visual choice came from the product or from a default. Three looks are common in generated UI and rarely fit a Mac app: warm cream with a serif and a terracotta accent, near-black with one acid accent, and hairline rules with zero corner radius
- Icons beside every menu item are contested: judge whether they help clarity here, and do not force it either way
- Density and spacing match Mac apps, not touch layouts

### Pointer

- Interactive items show a hover state
- Every interactive item has a right-click menu where actions exist
- Command-click and Shift-click extend selections in lists and grids
- The cursor changes over resizable and draggable edges

## iOS-isms to flag

- Bottom tab bars
- Hamburger menus
- Bottom sheets for primary actions
- Touch-sized targets everywhere
- Pull to refresh
- Push and pop navigation as the main structure
- Full-screen modal flows for simple tasks
- An iPhone layout in a Mac window

## Appearance

- Light and dark both look intentional
- Accent color is respected
- System fonts and vibrancy where appropriate
- No hard-coded colors that break in either appearance
- Increase Contrast and Reduce Transparency both leave the app readable and intact

### App icon (optional)

When the review covers the icon, check the layered icon in default, dark, clear, and tinted appearances. No text in the icon, and no replica of the app's UI.

## Accessibility

- VoiceOver labels and reading order
- Mac VoiceOver moves by container, unlike iOS. Related controls are grouped with `.accessibilityElement(children: .contain)` or merged with `.combine`, without deep nesting, and `accessibilitySortPriority` fixes reading order where layout gets it wrong
- A control that appears only on hover is invisible to VoiceOver, Switch Control, and Voice Control unless it also has an `.accessibilityAction(named:)`
- Sufficient contrast, computed from color values in code or a sampled pixel, not judged by eye from a compressed screenshot
- Reduce Motion is respected, and Differentiate Without Color holds wherever color carries meaning
- Everything reachable by keyboard alone
- Check custom UI hardest, because that is where this most often fails

## Content and writing

- Labels say what happens: "Save Changes", not "Submit"
- An action keeps its name through the flow: "Publish" leads to "Published"
- Menu items, buttons, and window titles use title case consistently
- Errors say what went wrong and how to fix it, without apologizing
- Empty states invite the next action
- Names come from what people recognize, not from the code

## Performance feel

Judge only from a running app or measurements. Otherwise mark it not evidenced.

- Fast launch
- No beachballs
- Loading shows something at once and lets people keep working
- Smooth live resize and scrolling
- Reasonable memory
- No web view carrying core UI

## Restraint and defaults

- Sensible, opinionated defaults
- Complexity hidden until needed
- Alerts are rare and never appear at launch. An alert that can repeat offers a way to stop it
- Destructive actions offer Cancel, and Undo covers the rest
- Feedback weight matches the cost of the action: a quiet confirmation for small things, a sheet only for consequential ones
- No nags, dark patterns, or attention hooks
- Respect for the person's time: the app should feel like it benefits the person using it

## Platform hygiene

Judge from code and project files only.

- Correct bundle identifier and Info.plist keys
- Minimal entitlements, with sandbox enabled when distributing through the Mac App Store
- Hardened runtime
- Notarization ready

## Likely mechanisms for fixes

Name these when the stack is known. When it is not, give the behavior and mention both routes. They are starting points to check against the project's deployment target, not guarantees.

| Fix | SwiftUI | AppKit |
| --- | ------- | ------ |
| Settings window | `Settings` scene | A window controller |
| Menus and shortcuts | `.commands` with `CommandGroup` or `CommandMenu`, `.keyboardShortcut` | The main menu |
| Toolbar and sidebar | `.toolbar`, `NavigationSplitView` | `NSToolbar`, `NSSplitViewController` |
| Lists and tables | `Table`, `.contextMenu`, `.onDeleteCommand` | `NSTableView` |
| Keyboard focus | `.focusable()`, `@FocusState` | The responder chain |
| Window size and restoration | `.defaultSize`, `.windowResizability`, `@SceneStorage` | `NSWindow` minimum size and restoration |
| Drag and drop | `.draggable`, `.dropDestination` | The dragging protocols |
| Undo | `undoManager` from the environment | `NSUndoManager` |
| Accessibility | `.accessibilityLabel`, `.accessibilityElement(children:)`, `.accessibilityAction(named:)` | The NSAccessibility protocols |
| Contrast and transparency settings | `colorSchemeContrast`, `accessibilityReduceTransparency` environment values | `NSWorkspace` accessibility display options |
| Automation | App Intents | AppleScript scripting definitions, or a URL scheme |

## Sources

These criteria come from public writing by Brent Simmons (who took the phrase "Mac-assed Mac app" from Collin Donnell, and whose September 2026 post questions stock Mac UI), John Gruber (Daring Fireball), Watts Martin, Paulo Andrade's piece on building a Mac-assed app with SwiftUI in 2026, David Smith's "Apple-like" craft principles (restraint and defaults only), and Apple's documentation on Info.plist keys and App Sandbox entitlements. The 2026-12-02 additions draw on the macOS rules in ehmo/platform-design-skills (MIT), the content and craft lenses in dickwu/apple-design-skill (MIT), the Mac VoiceOver notes in rshankras/claude-code-apple-skills (MIT), which cite WWDC25 session 229, and the app-type idea from petekp/agent-skills (no license, so the idea only, written fresh). There is no official checklist. Extend this file as the person's taste becomes clearer.
