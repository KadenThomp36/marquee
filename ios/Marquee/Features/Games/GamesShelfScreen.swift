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
                    // The most recently played game on the Playing shelf leads, big.
                    let nowPlaying = query.isEmpty ? shelves.games[GameShelfState.playing.rawValue]?.first : nil
                    if groups.isEmpty {
                        EmptyLine(query.isEmpty ? "Find a game in Search to start your shelf." : "No games match “\(query)”.")
                    }
                    if let nowPlaying {
                        NowPlayingCard(game: nowPlaying)
                            .padding(.bottom, 6)
                    }
                    ForEach(groups, id: \.0) { state, games in
                        let shown = games.filter { $0.id != nowPlaying?.id }
                        if !shown.isEmpty {
                            SectionHeader(state.title, count: "\(games.count)")
                                .padding(.top, 4)
                            LazyVGrid(columns: MQ.adaptiveColumns(typeSize, minimum: 100, maximum: 150, spacing: 12),
                                      alignment: .leading, spacing: 18) {
                                ForEach(shown) { game in GameTile(game: game) }
                            }
                        }
                    }
                } else if let error = data.error {
                    EmptyLine(error)
                    Button("Try again") { Task { await load() } }
                } else {
                    SkeletonBlock(height: 190, radius: MQ.radius)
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

/// The game you're in the middle of: its artwork full width, the cover, hours, and
/// when you last played — and for League, how the last match went.
struct NowPlayingCard: View {
    let game: TrackedGame

    @Environment(\.dynamicTypeSize) private var typeSize

    var body: some View {
        NavigationLink(value: Navigator.Route.game(game.id)) {
            HStack(alignment: .bottom, spacing: 14) {
                RemoteImage(url: game.cover, placeholderSymbol: "gamecontroller")
                    .aspectRatio(264.0 / 374, contentMode: .fit)
                    .frame(width: typeSize.isAccessibilitySize ? 64 : 78)
                    .clipShape(.rect(cornerRadius: 9))
                    .overlay(RoundedRectangle(cornerRadius: 9).strokeBorder(.white.opacity(0.18), lineWidth: 0.5))
                    .shadow(color: .black.opacity(0.5), radius: 10, y: 6)
                VStack(alignment: .leading, spacing: 5) {
                    Label("Now playing", systemImage: "gamecontroller.fill")
                        .font(MarqueeFont.body(10, .heavy, relativeTo: .caption2))
                        .tracking(1.4)
                        .textCase(.uppercase)
                        .foregroundStyle(Color.mqBrassOnArt)
                    Text(game.title)
                        .font(MarqueeFont.body(20, .bold, relativeTo: .title3))
                        .foregroundStyle(Color.mqInkOnArt)
                        .lineLimit(2)
                    Text(facts)
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkSoftOnArt)
                        .mqSecondaryLine()
                    if let last = lastLine {
                        last
                            .font(MarqueeFont.body(12, .semibold, relativeTo: .caption))
                            .lineLimit(1)
                    }
                    if let fraction = game.mainStoryFraction {
                        ProgressBar(fraction: fraction, percentLabel: true, height: 4, onArtwork: true)
                            .frame(maxWidth: 200)
                            .padding(.top, 2)
                    }
                }
                Spacer(minLength: 0)
            }
            .padding(14)
            .frame(maxWidth: .infinity, minHeight: 168, alignment: .bottomLeading)
            .background {
                ZStack {
                    LeagueTone.artGround
                    if let splash = leagueSplash {
                        RemoteImage(url: splash)
                    } else if let wide = game.wideArt {
                        RemoteImage(url: wide)
                    } else {
                        RemoteImage(url: game.cover).blur(radius: 22, opaque: true)
                    }
                    LinearGradient(stops: Scrim.stops(from: 0.05, to: 0.88, start: 0.1, end: 1),
                                   startPoint: .top, endPoint: .bottom)
                    LinearGradient(stops: Scrim.stops(from: 0.5, to: 0, start: 0, end: 0.7),
                                   startPoint: .leading, endPoint: .trailing)
                }
                .accessibilityHidden(true)
            }
            .clipShape(.rect(cornerRadius: MQ.radius))
            .overlay(RoundedRectangle(cornerRadius: MQ.radius).strokeBorder(Color.mqBrassDim.opacity(0.5), lineWidth: 1))
            .environment(\.colorScheme, .dark)
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
        .accessibilityHint("Opens the game")
    }

    /// League leads with the champion you last played, not the box art.
    private var leagueSplash: String? {
        guard let meta = game.last?.meta, meta.product == "lol" else { return nil }
        return LeagueArt.centered(meta.champion)
    }

    private var lastPlayed: String? {
        guard let last = game.lastPlayedAt ?? game.last?.startedAt, let date = MQTime.date(from: last) else { return nil }
        return Self.relative(date).capitalizedFirst
    }

    private var facts: String {
        var parts: [String] = []
        if let minutes = game.minutes, minutes > 0 { parts.append("\(gameHours(minutes)) played") }
        if let recent = game.recentMinutes, recent > 0 { parts.append("\(gameHours(recent)) in two weeks") }
        // League puts the day on its last-match line instead
        if lastLine == nil, let lastPlayed { parts.append(lastPlayed) }
        return parts.joined(separator: " · ")
    }

    static func relative(_ date: Date, short: Bool = false) -> String {
        switch MQTime.daysAgo(date) {
        case 0: "today"
        case 1: "yesterday"
        case let days where days < 7: short ? "\(days)d ago" : "\(days) days ago"
        default: date.formatted(.dateTime.day().month(.abbreviated))
        }
    }

    /// "Victory · Darius 7/2/9" for a League card, coloured by the result.
    private var lastLine: Text? {
        guard let meta = game.last?.meta, meta.product == "lol", let champion = meta.champion else { return nil }
        let name = LeagueArt.displayName(champion)
        let lead = Text("\(lastPlayed ?? "Last") · ").foregroundStyle(Color.mqInkSoftOnArt)
        if meta.hidden == true {
            return lead
                + Text("Mayhem").foregroundStyle(Color.mqBrassOnArt)
                + Text(" · \(name)").foregroundStyle(Color.mqInkOnArt)
        }
        let win = meta.win == true
        var line = lead
            + Text(meta.remake == true ? "Remake" : win ? "Victory" : "Defeat")
                .foregroundStyle(meta.remake == true ? Color.mqInkSoftOnArt : win ? LeagueTone.winOnArt : LeagueTone.lossOnArt)
            + Text(" · \(name)").foregroundStyle(Color.mqInkOnArt)
        if let k = meta.k, let d = meta.d, let a = meta.a, meta.remake != true {
            line = line + Text(" \(k)/\(d)/\(a)").foregroundStyle(Color.mqInkSoftOnArt)
        }
        return line
    }
}

struct GameTile: View {
    let game: TrackedGame

    var body: some View {
        NavigationLink(value: Navigator.Route.game(game.id)) {
            VStack(alignment: .leading, spacing: 6) {
                RemoteImage(url: game.cover, placeholderSymbol: "gamecontroller")
                    .aspectRatio(264.0 / 374, contentMode: .fit)
                    .overlay(alignment: .bottom) {
                        if let fraction = game.mainStoryFraction {
                            // how far through the main story, along the cover's foot
                            GeometryReader { proxy in
                                ZStack(alignment: .leading) {
                                    Rectangle().fill(.black.opacity(0.55))
                                    Rectangle().fill(Color.mqBrassFill)
                                        .frame(width: proxy.size.width * fraction)
                                }
                            }
                            .frame(height: 3)
                        }
                    }
                    .overlay(alignment: .topTrailing) {
                        if let minutes = game.minutes, minutes > 0 {
                            Text(gameHours(minutes))
                                .font(MarqueeFont.body(10.5, .bold, relativeTo: .caption2))
                                .foregroundStyle(Color.mqInkOnArt)
                                .monospacedDigit()
                                .padding(.horizontal, 6)
                                .padding(.vertical, 2.5)
                                .background(.black.opacity(0.62), in: .capsule)
                                .padding(6)
                        }
                    }
                    .clipShape(.rect(cornerRadius: MQ.radiusSmall))
                    .overlay(RoundedRectangle(cornerRadius: MQ.radiusSmall)
                        .strokeBorder(Color.mqHairline.opacity(0.7), lineWidth: 0.5))
                Text(game.title)
                    .font(.mqTile)
                    .foregroundStyle(Color.mqInk)
                    .lineLimit(2)
                if let line = secondary {
                    Text(line)
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkMuted)
                        .mqSecondaryLine()
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
    }

    private var secondary: String? {
        if let release = game.releaseDate, release > MQTime.today(),
           let date = MQTime.date(from: release) {
            return "Out " + date.formatted(.dateTime.day().month(.abbreviated).year())
        }
        if let last = game.lastPlayedAt, let date = MQTime.date(from: last), (game.minutes ?? 0) > 0 {
            return NowPlayingCard.relative(date).capitalizedFirst
        }
        return game.year?.text.isEmpty == false ? game.year?.text : nil
    }
}
