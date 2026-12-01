import SwiftUI

struct GamesShelfScreen: View {
    let query: String
    @Environment(Session.self) private var session
    @Environment(\.dynamicTypeSize) private var typeSize
    @State private var data = RemoteData<GameShelves>(cacheKey: "games")

    var body: some View {
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 14) {
                if let shelves = data.value {
                    let groups = GameShelfState.allCases.compactMap { state -> (GameShelfState, [TrackedGame])? in
                        let items = (shelves.games[state.rawValue] ?? []).filter {
                            query.isEmpty || $0.title.localizedCaseInsensitiveContains(query)
                        }
                        return items.isEmpty ? nil : (state, items)
                    }
                    if groups.isEmpty {
                        EmptyLine(query.isEmpty ? "Find a game in Search to start your shelf." : "No games match “\(query)”.")
                    }
                    ForEach(groups, id: \.0) { state, games in
                        SectionHeader(state.title, count: "\(games.count)")
                        LazyVGrid(columns: MQ.adaptiveColumns(typeSize, minimum: 104, maximum: 150, spacing: 12),
                                  alignment: .leading, spacing: 16) {
                            ForEach(games) { game in GameTile(game: game) }
                        }
                    }
                } else if let error = data.error {
                    EmptyLine(error)
                    Button("Try again") { Task { await load() } }
                } else {
                    ProgressView().frame(maxWidth: .infinity)
                }
                if data.isStale { StaleFooter(cachedAt: data.cachedAt) }
            }
            .padding(.horizontal, MQ.gutter)
            .padding(.vertical, 8)
        }
        .refreshable { await load() }
        .task { await load() }
    }

    private func load() async {
        guard let client = session.client else { return }
        await data.load(force: true) { try await client.get("games") }
    }
}

struct GameTile: View {
    let game: TrackedGame

    var body: some View {
        NavigationLink(value: Navigator.Route.game(game.id)) {
            VStack(alignment: .leading, spacing: 5) {
                RemoteImage(url: game.cover, placeholderSymbol: "gamecontroller")
                    .aspectRatio(264.0 / 374, contentMode: .fit)
                    .clipShape(.rect(cornerRadius: MQ.radiusSmall))
                Text(game.title).font(.mqTile).foregroundStyle(Color.mqInk).lineLimit(2)
                if let minutes = game.minutes, minutes > 0 {
                    Text(gameTime(minutes)).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                } else if let year = game.year?.text {
                    Text(year).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
    }
}
