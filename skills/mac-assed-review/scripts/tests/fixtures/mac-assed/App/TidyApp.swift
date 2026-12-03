import SwiftUI

@main
struct TidyApp: App {
    var body: some Scene {
        DocumentGroup(newDocument: TidyDocument()) { file in
            EditorView(document: file.$document)
        }
        .defaultSize(width: 900, height: 700)
        .commands {
            CommandGroup(after: .newItem) {
                Button("Duplicate") {}.keyboardShortcut("d")
            }
        }
        Settings {
            SettingsView()
        }
    }
}
