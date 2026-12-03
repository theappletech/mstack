import SwiftUI

struct EditorView: View {
    @Binding var document: TidyDocument
    @State private var files: [String] = []
    @FocusState private var focused: Bool

    var body: some View {
        NavigationSplitView {
            List(files, id: \.self) { name in
                Text(name)
            }
            .contextMenu(forSelectionType: String.self) { _ in
                Button("Rename") {}
            }
            .navigationSplitViewColumnWidth(min: 180, ideal: 220)
        } detail: {
            TextEditor(text: $document.text)
                .focused($focused)
                .onKeyPress(.tab) { .ignored }
        }
        .toolbar {
            Button("Share", systemImage: "square.and.arrow.up") {}
            Button { } label: { Image(systemName: "sidebar.left") }
                .help("Toggle Sidebar")
        }
        .navigationTitle("Tidy")
        .background(.background.secondary)
        .shadow(color: Color.black.opacity(0.08), radius: 4) // mac-lint: ignore mac-color-bw
        .overlay(alignment: .top) { banner }
    }

    var banner: some View {
        Text("Saved \(document.text.isEmpty ? "nothing" : "\"draft\"") .glassBackground() ")
    }
}

#if os(iOS)
struct PhoneOnly: View {
    var body: some View {
        NavigationStack { Text("x").navigationBarTitle("Phone") }
    }
}
#endif

#Preview {
    NavigationStack { EditorView(document: .constant(TidyDocument())) }
        .navigationBarTitle("Preview")
}

/* An old note: .glassBackground() was removed. NavigationView too. */
let help = #"Raw ".glassBackground()" string"#
let doc = """
    Use NavigationView and Color(red: 1, green: 0, blue: 0) in docs only.
    """
