import SwiftUI

/// Search shows and films and tap one to pick it. The sheet around it owns the title,
/// the buttons and what picking does.
struct TitleSearch: View {
    /// Shown until there's enough typed to search for.
    let prompt: String
    let symbol: String
    /// The `uniqueKey`s of titles already picked, which carry a checkmark instead.
    var picked: Set<String> = []
    let onPick: (SearchResult) async -> Void

    @Environment(Session.self) private var session
    @State private var query = ""
    @State private var results: [SearchResult] = []
    @State private var searchTask: Task<Void, Never>?
    @State private var searchError: String?
    @State private var searching = false

    var body: some View {
        MarqueeScreen {
            ScrollView {
                LazyVStack(spacing: 8) {
                    ForEach(results, id: \.uniqueKey) { result in
                        Button { Task { await onPick(result) } } label: { row(result) }
                            .buttonStyle(.plain)
                            .disabled(picked.contains(result.uniqueKey))
                    }
                    if let searchError {
                        LoadFailure(message: searchError) { schedule(query) }
                    } else if results.isEmpty {
                        Text(query.count < 2 ? prompt : searching ? "Searching\u{2026}" : "No matches.")
                            .font(.mqSub)
                            .foregroundStyle(Color.mqInkMuted)
                            .padding(.top, 30)
                    }
                }
                .padding(MQ.gutter)
            }
        }
        .searchable(text: $query, prompt: "Shows and movies")
        .onChange(of: query) { _, new in schedule(new) }
    }

    private func row(_ result: SearchResult) -> some View {
        HStack(spacing: 11) {
            PosterArt(url: result.poster, radius: 6).frame(width: 40)
            VStack(alignment: .leading, spacing: 2) {
                Text(result.displayTitle)
                    .font(MarqueeFont.body(14, .semibold, relativeTo: .subheadline))
                    .foregroundStyle(Color.mqInk)
                    .multilineTextAlignment(.leading)
                Text([result.isShow ? "TV" : "Movie", result.year?.text]
                        .compactMap { $0 }.filter { !$0.isEmpty }.joined(separator: ", "))
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
            }
            Spacer(minLength: 4)
            Image(systemName: picked.contains(result.uniqueKey) ? "checkmark" : symbol)
                .foregroundStyle(Color.mqBrass)
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .mqPanel()
    }

    private func schedule(_ text: String) {
        searchTask?.cancel()
        let trimmed = text.trimmingCharacters(in: .whitespaces)
        guard trimmed.count >= 2 else { results = []; searchError = nil; searching = false; return }
        searching = true
        searchTask = Task {
            try? await Task.sleep(for: .milliseconds(300))
            guard !Task.isCancelled, let client = session.client else { return }
            do {
                let response: SearchResponse = try await client.get("search", query: ["q": trimmed])
                guard !Task.isCancelled else { return }
                results = response.results
                searchError = nil
                searching = false
            } catch {
                guard !Task.isCancelled else { return }
                results = []
                searchError = error.localizedDescription
                searching = false
            }
        }
    }
}
