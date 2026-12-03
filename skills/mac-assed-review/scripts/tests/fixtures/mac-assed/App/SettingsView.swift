import SwiftUI

struct SettingsView: View {
    var body: some View {
        TabView {
            GeneralSettings().tabItem { Label("General", systemImage: "gear") }
        }
        .formStyle(.grouped)
        .frame(minWidth: 420)
    }
}

struct GeneralSettings: View {
    @AppStorage("wrap") private var wrap = true
    var body: some View {
        Form {
            Toggle("Wrap lines", isOn: $wrap)
        }
    }
}

#if os(macOS)
struct MacOnly: View {
    var body: some View { Text("Mac").font(.body) }
}
#else
struct Other: View {
    var body: some View { Text("x").navigationBarTitle("Other") }
}
#endif
