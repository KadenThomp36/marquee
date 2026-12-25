import SwiftUI

/// A tab with a navigation stack of its own, which also takes the routes opened for
/// that tab from outside it.
struct RoutedTab<Root: View>: View {
    let tab: Navigator.Destination
    /// Kept as a closure: making a root screen reads its cache off disk, which
    /// shouldn't happen each time the tab bar redraws.
    @ViewBuilder let root: () -> Root

    @State private var path = NavigationPath()

    var body: some View {
        NavigationStack(path: $path) {
            root().marqueeDestinations()
        }
        .routed(into: $path, tab: tab)
    }
}
