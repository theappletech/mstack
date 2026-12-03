import SwiftUI

struct ContentView: View {
    @State private var items = ["One", "Two"]
    var body: some View {
        NavigationStack {
            List {
                ForEach(items, id: \.self) { item in
                    Text(item)
                }
                .onDelete { items.remove(atOffsets: $0) }
            }
            .navigationBarTitle("Items")
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: add) {
                        Image(systemName: "plus")
                    }
                }
            }
        }
        .background(Color(red: 0.95, green: 0.95, blue: 0.97))
        .glassBackground()
    }
    func add() { items.append("New") }
}

struct CardView: View {
    var body: some View {
        VStack {
            Text("Card").font(.system(size: 14))
        }
        .onTapGesture { print("tapped") }
        .gesture(DragGesture())
        .offset(x: 10)
    }
}

struct InboxRow: View {
    var body: some View {
        List {
            Text("Row")
                .swipeActions { Button("Delete") {} }
        }
    }
}

struct KeyGrid: View {
    var body: some View {
        Color.clear.onKeyPress(.space) { .handled }
    }
}

struct PrefsView: View {
    @State private var on = true
    var body: some View {
        Form {
            Toggle("Enabled", isOn: $on)
        }
    }
}

struct OldShell: View {
    var body: some View {
        NavigationView { Text("Old") }
    }
}

final class StatusController {
    let item = NSStatusBar.system.statusItem(withLength: 20)
}
