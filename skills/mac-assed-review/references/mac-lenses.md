# Mac lenses

Mark each lens pass, concern, fail, or not evidenced, and attach evidence: a screenshot number, a recording timestamp, exact steps, or a file and line. Never pass or fail a lens the evidence does not show.

## Windows and documents

- Real windows, not a single full-screen canvas
- Multiple windows where they make sense (multiple accounts or documents usually mean multiple windows)
- Standard document behavior: new, open, save, duplicate, revert
- Window state restoration across launches
- Sensible minimum window size and clean resizing
- Native full screen works

## Menu bar and commands

- Complete, standard menus: App, File, Edit, View, Window, Help
- Every command has a menu item, and standard commands use standard shortcuts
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
- Return and Escape do the expected thing in sheets and dialogs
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
- Stock or custom controls both pass when custom ones keep standard behavior: focus, keyboard, right-click, drag, and VoiceOver
- Flag decoration that adds noise, ambiguity about what is clickable, or clever chrome with no clearer meaning
- Icons beside every menu item are contested: judge whether they help clarity here, and do not force it either way
- Density and spacing match Mac apps, not touch layouts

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

## Accessibility

- VoiceOver labels and reading order
- Sufficient contrast
- Reduced motion respected
- Everything reachable by keyboard alone
- Check custom UI hardest, because that is where this most often fails

## Performance feel

Judge only from a running app or measurements. Otherwise mark it not evidenced.

- Fast launch
- No beachballs
- Smooth live resize and scrolling
- Reasonable memory
- No web view carrying core UI

## Restraint and defaults

- Sensible, opinionated defaults
- Complexity hidden until needed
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
| Accessibility | `.accessibilityLabel` and related modifiers | The NSAccessibility protocols |
| Automation | App Intents | AppleScript scripting definitions, or a URL scheme |

## Sources

These criteria come from public writing by Brent Simmons (who took the phrase "Mac-assed Mac app" from Collin Donnell, and whose September 2026 post questions stock Mac UI), John Gruber (Daring Fireball), Watts Martin, Paulo Andrade's piece on building a Mac-assed app with SwiftUI in 2026, David Smith's "Apple-like" craft principles (restraint and defaults only), and Apple's documentation on Info.plist keys and App Sandbox entitlements. There is no official checklist. Extend this file as the person's taste becomes clearer.
