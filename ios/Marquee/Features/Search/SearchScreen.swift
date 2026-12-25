import SwiftUI

/// Search, and — when you haven't typed anything — the discovery rails behind it:
/// trending, "because you watched X", the acclaimed shelves.
///
/// Every tile carries what you already know about the title: whether you follow it,
/// whether it's on a shelf, and whether it's already on one of your lists.
struct SearchScreen: View {
    var initialQuery: String = ""

    @Environment(Session.self) private var session
    @State private var query = ""
    @State private var results: [SearchResult] = []
    @State private var discover = RemoteData<DiscoverResponse>(cacheKey: "discover")
    @State private var searching = false
    @State private var searchTask: Task<Void, Never>?
    /// Books and manga, for someone with reading switched on.
    @State private var bookResults: [BookSearchResult] = []
    @State private var mangaResults: [MangaSearchResult] = []
    @State private var gameResults: [TrackedGame] = []
    /// Why a kind's search failed, so it isn't mistaken for "no matches".
    @State private var failures: [Scope: String] = [:]
    /// Why the last quick-add didn't go through.
    @State private var addFailure: String?
    @State private var scope: Scope = .all
    /// The order of the kinds under "All": best-ranked first, decided when results paint.
    @State private var order: [Scope] = [.screen, .books, .games, .manga]
    /// The previous query's results, still up while the new ones load.
    @State private var stale = false
    /// Answers per "kind:query", so backspacing is instant.
    @State private var memo: [String: Arrival] = [:]

    enum Scope: String, CaseIterable, Identifiable {
        case all = "All"
        case screen = "Shows & films"
        case books = "Books"
        case manga = "Manga"
        case games = "Games"
        var id: String { rawValue }
    }

    private var features: UserFeatures? { session.me?.features }

    /// The scopes worth offering — none at all unless reading is on.
    private var scopes: [Scope] {
        var out: [Scope] = [.all, .screen]
        if features?.tracksBooks == true { out.append(.books) }
        if features?.tracksManga == true { out.append(.manga) }
        if features?.tracksGames == true { out.append(.games) }
        return out.count > 2 ? out : []
    }

    @Environment(\.dynamicTypeSize) private var gridTypeSize

    private var columns: [GridItem] {

        MQ.adaptiveColumns(gridTypeSize, minimum: 108, maximum: 160, spacing: 13)

    }

    var body: some View {
        MarqueeScreen {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 22) {
                    if query.trimmingCharacters(in: .whitespaces).count >= 2 {
                        resultsGrid
                    } else {
                        discoverRails
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.vertical, 10)
            }
            .scrollEdgeEffectStyle(.soft, for: .top)
            .mqTopEdgeBlur()
            // Not mqBareNavigationBar: .searchable's navigationBarDrawer lives IN the
            // navigation bar, so hiding the bar hid the search field with it. An
            // untitled bar is there only to hold the field.
            .mqUntitledNavigationBar()
        }
        .searchable(text: $query, placement: .navigationBarDrawer(displayMode: .always),
                    prompt: Text(searchPrompt))
        .failureBanner($addFailure)
        .onChange(of: features) { _, _ in
            if !scopes.contains(scope) { scope = .all }
            scheduleSearch(query)
        }
        .onChange(of: query) { _, new in scheduleSearch(new) }
        .task {
            if !initialQuery.isEmpty { query = initialQuery }
            await loadDiscover()
            await session.refreshListMembership()
        }
    }

    private var searchPrompt: String {
        if features?.tracksGames == true { return "Search your catalogs" }
        return features?.tracksReading == true ? "Shows, films & books" : "Shows & films"
    }

    private var showsScreen: Bool { scope == .all || scope == .screen }
    private var showsBooks: Bool {
        features?.tracksBooks == true && (scope == .all || scope == .books)
    }
    private var showsManga: Bool {
        features?.tracksManga == true && (scope == .all || scope == .manga)
    }

    private var showsGames: Bool {
        features?.tracksGames == true && (scope == .all || scope == .games)
    }

    private var nothingFound: Bool {
        (!showsScreen || results.isEmpty)
            && (!showsBooks || bookResults.isEmpty)
            && (!showsManga || mangaResults.isEmpty)
            && (!showsGames || gameResults.isEmpty)
    }

    /// The kinds in view whose search didn't get an answer.
    private var failedKinds: [Scope] {
        Self.defaultOrder.filter { failures[$0] != nil && (scope == .all || scope == $0) }
    }

    @ViewBuilder
    private var resultsGrid: some View {
        if !scopes.isEmpty {
            if scopes.count > 4 {
                scopePicker.pickerStyle(.menu).padding(.horizontal, MQ.gutter)
            } else {
                scopePicker.pickerStyle(.segmented).padding(.horizontal, MQ.gutter)
            }
        }

        let failed = failedKinds
        if searching, nothingFound {
            LazyVGrid(columns: columns, spacing: 16) {
                ForEach(0..<9, id: \.self) { _ in
                    SkeletonBlock(height: 170, radius: MQ.radiusSmall)
                }
            }
            .padding(.horizontal, MQ.gutter)
        } else if nothingFound {
            if let first = failed.first, let why = failures[first] {
                LoadFailure(message: why) { scheduleSearch(query) }
            } else {
                EmptyLine("No matches for “\(query)”.")
            }
        } else {
            if !failed.isEmpty {
                VStack(alignment: .leading, spacing: 8) {
                    ForEach(failed) { kind in
                        Text("\(kind.rawValue): \(failures[kind] ?? "")")
                            .font(.mqSub)
                            .foregroundStyle(Color.mqInkSoft)
                    }
                    Button("Try again") { scheduleSearch(query) }
                }
                .padding(.horizontal, MQ.gutter)
            }
            // In "All", the kind the server ranked best leads (a book title opens on Books);
            // a single scope shows just its own section.
            ForEach(scope == .all ? order : Self.defaultOrder) { kind in
                section(kind)
            }
            .opacity(stale ? 0.5 : 1)
            .animation(.easeOut(duration: 0.15), value: stale)
        }
    }

    @ViewBuilder
    private func section(_ kind: Scope) -> some View {
        // With everything in one list, each kind gets a heading; a single
        // scope doesn't need one.
        let headed = scope == .all && !scopes.isEmpty
        switch kind {
        case .screen:
            if showsScreen, !results.isEmpty {
                VStack(alignment: .leading, spacing: 10) {
                    if headed {
                        SectionHeader("Shows & films", count: "\(results.count)")
                            .padding(.horizontal, MQ.gutter)
                    }
                    LazyVGrid(columns: columns, spacing: 16) {
                        ForEach(results, id: \.uniqueKey) { result in
                            QuickAddTile(result: result) { await add(result, state: $0) }
                        }
                    }
                    .padding(.horizontal, MQ.gutter)
                }
            }
        case .books:
            if showsBooks, !bookResults.isEmpty {
                VStack(alignment: .leading, spacing: 10) {
                    if headed {
                        SectionHeader("Books", count: "\(bookResults.count)")
                            .padding(.horizontal, MQ.gutter)
                    }
                    LazyVGrid(columns: columns, spacing: 16) {
                        ForEach(bookResults) { book in
                            AddableTile(cover: book.cover, title: book.displayTitle,
                                        subtitle: [book.author, book.year?.text]
                                            .compactMap { $0 }.filter { !$0.isEmpty }
                                            .joined(separator: " · "),
                                        score: book.communityRating,
                                        route: .bookPreview(book.hcID)) { state in
                                await addBook(book, state: state)
                            }
                        }
                    }
                    .padding(.horizontal, MQ.gutter)
                }
            }
        case .games:
            if showsGames, !gameResults.isEmpty {
                VStack(alignment: .leading, spacing: 10) {
                    if headed { SectionHeader("Games", count: "\(gameResults.count)") }
                    LazyVGrid(columns: columns, spacing: 16) {
                        ForEach(gameResults) { game in GameTile(game: game) }
                    }
                }
                .padding(.horizontal, MQ.gutter)
            }
        case .manga:
            if showsManga, !mangaResults.isEmpty {
                VStack(alignment: .leading, spacing: 10) {
                    if headed {
                        SectionHeader("Manga", count: "\(mangaResults.count)")
                            .padding(.horizontal, MQ.gutter)
                    }
                    LazyVGrid(columns: columns, spacing: 16) {
                        ForEach(mangaResults) { series in
                            AddableTile(cover: series.cover, title: series.displayTitle,
                                        subtitle: [series.origin, series.year?.text]
                                            .compactMap { $0 }.filter { !$0.isEmpty }
                                            .joined(separator: " · "),
                                        score: series.score,
                                        route: .manga(series.id)) { state in
                                await addManga(series, state: state)
                            }
                        }
                    }
                    .padding(.horizontal, MQ.gutter)
                }
            }
        case .all:
            EmptyView()
        }
    }

    private var scopePicker: some View {
        Picker("Search in", selection: $scope) {
            ForEach(scopes) { Text($0.rawValue).tag($0) }
        }
    }

    @ViewBuilder
    private var discoverRails: some View {
        if let sections = discover.value?.sections {
            if sections.isEmpty {
                EmptyLine("Nothing to suggest yet — follow a few shows first.")
            }
            ForEach(sections) { section in
                VStack(alignment: .leading, spacing: 12) {
                    PlainRailHeader(title: section.title)
                    HorizontalRail {
                        ForEach(section.items) { item in
                            QuickAddTile(result: item) { await add(item, state: $0) }
                                .frame(width: MQ.tileWidth)
                        }
                    }
                }
            }
        } else if let error = discover.error {
            LoadFailure(message: error) { await loadDiscover() }
        } else {
            VStack(alignment: .leading, spacing: 20) {
                ForEach(0..<3, id: \.self) { _ in
                    VStack(alignment: .leading, spacing: 10) {
                        SkeletonBlock(height: 16, radius: 5).frame(width: 170)
                        HorizontalRail {
                            ForEach(0..<5, id: \.self) { _ in
                                SkeletonBlock(height: 186, radius: MQ.radiusSmall)
                                    .frame(width: MQ.tileWidth)
                            }
                        }
                    }
                }
            }
            .padding(.horizontal, MQ.gutter)
        }
    }

    // MARK: - Actions

    /// One source's answer, or the end of the grace period after the first one landed.
    private enum Arrival: Sendable {
        case screen([SearchResult])
        case books([BookSearchResult])
        case manga([MangaSearchResult])
        case games([TrackedGame])
        case failed(Scope, String)
        case grace

        /// Worth remembering for this query: a real answer, not a failure or nothing.
        var memoable: Bool {
            switch self {
            case .screen(let r): !r.isEmpty
            case .books(let r): !r.isEmpty
            case .manga(let r): !r.isEmpty
            case .games(let r): !r.isEmpty
            case .failed, .grace: false
            }
        }
    }

    private static let defaultOrder: [Scope] = [.screen, .books, .games, .manga]

    /// Each source answers at its own pace (TMDB in a couple of hundred milliseconds,
    /// Hardcover and AniList slower), so the results show as soon as the first one lands
    /// plus a short grace for the rest to join in order; anything slower fills in its
    /// section after. Until then the previous query's results stay up, dimmed. A new
    /// keystroke cancels the task, and with it the old requests.
    private func scheduleSearch(_ text: String) {
        searchTask?.cancel()
        let trimmed = text.trimmingCharacters(in: .whitespaces)
        guard trimmed.count >= 2 else {
            results = []
            bookResults = []
            mangaResults = []
            gameResults = []
            failures = [:]
            searching = false
            stale = false
            return
        }
        var kinds: [Scope] = [.screen]
        if features?.tracksBooks == true { kinds.append(.books) }
        if features?.tracksManga == true { kinds.append(.manga) }
        if features?.tracksGames == true { kinds.append(.games) }
        var got: [Scope: Arrival] = [:]
        for kind in kinds {
            if let known = memo["\(kind.rawValue):\(trimmed)"] { got[kind] = known }
        }
        if got.count == kinds.count {          // all seen before: instant
            paint(got, kinds)
            searching = false
            return
        }
        searching = true
        if !nothingFound { stale = true }
        if memo.count > 120 { memo.removeAll() }
        searchTask = Task {
            // Type-ahead, but not a request per keystroke.
            try? await Task.sleep(for: .milliseconds(200))
            guard !Task.isCancelled, let client = session.client else { return }
            await withTaskGroup(of: (Scope?, Arrival).self) { group in
                for kind in kinds where got[kind] == nil {
                    group.addTask { (kind, await Self.fetch(kind, client, trimmed)) }
                }
                var painted = false
                var graceStarted = !got.isEmpty
                if graceStarted {
                    group.addTask {
                        try? await Task.sleep(for: .milliseconds(350))
                        return (nil, .grace)
                    }
                }
                for await (kind, arrival) in group {
                    if Task.isCancelled { group.cancelAll(); return }
                    guard let kind else {
                        if !painted { painted = true; paint(got, kinds) }
                        continue
                    }
                    got[kind] = arrival
                    if arrival.memoable { memo["\(kind.rawValue):\(trimmed)"] = arrival }
                    if painted {
                        apply(arrival)
                    } else if got.count == kinds.count {
                        painted = true
                        paint(got, kinds)
                        group.cancelAll()              // only the grace timer is left
                    } else if !graceStarted {
                        graceStarted = true
                        group.addTask {
                            try? await Task.sleep(for: .milliseconds(450))
                            return (nil, .grace)
                        }
                    }
                }
            }
            guard !Task.isCancelled else { return }
            searching = false
        }
    }

    /// Replace the results with what's in, ordering the kinds by their best rank.
    private func paint(_ got: [Scope: Arrival], _ kinds: [Scope]) {
        results = []
        bookResults = []
        mangaResults = []
        gameResults = []
        failures = [:]
        for arrival in got.values { apply(arrival) }
        let arrived = Self.defaultOrder.filter { kinds.contains($0) && got[$0] != nil }
        let ranked = arrived.enumerated().sorted { a, b in
            let ra = topRank(a.element), rb = topRank(b.element)
            return ra != rb ? ra > rb : a.offset < b.offset
        }.map(\.element)
        order = ranked + Self.defaultOrder.filter { !ranked.contains($0) }
        stale = false
    }

    private func apply(_ arrival: Arrival) {
        switch arrival {
        case .screen(let r): results = r
        case .books(let r): bookResults = r
        case .manga(let r): mangaResults = r
        case .games(let r): gameResults = r
        case .failed(let kind, let why): failures[kind] = why
        case .grace: break
        }
    }

    private func topRank(_ kind: Scope) -> Double {
        let ranks: [Double?] = switch kind {
        case .screen: results.prefix(3).map(\.rank)
        case .books: bookResults.prefix(3).map(\.rank)
        case .manga: mangaResults.prefix(3).map(\.rank)
        case .games: gameResults.prefix(3).map(\.rank)
        case .all: []
        }
        return ranks.compactMap { $0 }.max() ?? -1e9
    }

    private nonisolated static func fetch(_ kind: Scope, _ client: MarqueeClient,
                                          _ query: String) async -> Arrival {
        do {
            switch kind {
            case .screen:
                let response: SearchResponse = try await client.get("search", query: ["q": query])
                return .screen(response.results)
            case .books:
                let response: BookSearchResponse = try await client.get("books/search", query: ["q": query])
                if response.unavailable == true {
                    return .failed(kind, "Hardcover didn\u{2019}t answer. Try again in a moment.")
                }
                return .books(response.results)
            case .manga:
                let response: MangaSearchResponse = try await client.get("manga/search", query: ["q": query])
                return .manga(response.results)
            case .games:
                let response: GameSearchResponse = try await client.get("games/search", query: ["q": query])
                return .games(response.results)
            case .all: return .grace
            }
        } catch { return .failed(kind, error.localizedDescription) }
    }

    /// Straight onto the Want to read shelf — or Reading, from the tile's second button.
    private func addBook(_ result: BookSearchResult, state: ReadingState) async -> Bool {
        guard let client = session.client else { return false }
        addFailure = nil
        do {
            try await client.post("books/add",
                                  body: AddBookRequest(from: result, state: state),
                                  as: AddedResponse.self)
            return true
        } catch {
            addFailure = error.localizedDescription
            return false
        }
    }

    private func addManga(_ result: MangaSearchResult, state: ReadingState) async -> Bool {
        guard let client = session.client else { return false }
        addFailure = nil
        do {
            try await client.post("manga/add",
                                  body: AddMangaRequest(id: result.id, state: state),
                                  as: AddedResponse.self)
            return true
        } catch {
            addFailure = error.localizedDescription
            return false
        }
    }

    private func loadDiscover() async {
        guard let client = session.client else { return }
        await discover.load {
            try await client.get("discover", as: DiscoverResponse.self)
        }
    }

    /// Follow a show, or shelve a film, straight from the tile.
    private func add(_ result: SearchResult, state: String) async {
        guard let client = session.client else { return }
        addFailure = nil
        do {
            try await client.post("add",
                                  body: AddRequest(type: result.type, id: result.id,
                                                   state: result.isShow ? nil : state),
                                  as: Empty.self)
        } catch {
            addFailure = error.localizedDescription
            return
        }
        // Reflect it on the tile immediately.
        if let index = results.firstIndex(where: { $0.id == result.id && $0.type == result.type }) {
            if result.isShow { results[index].followed = true } else { results[index].state = state }
        }
        if var sections = discover.value?.sections {
            for sectionIndex in sections.indices {
                if let itemIndex = sections[sectionIndex].items.firstIndex(where: {
                    $0.id == result.id && $0.type == result.type
                }) {
                    if result.isShow { sections[sectionIndex].items[itemIndex].followed = true }
                    else { sections[sectionIndex].items[itemIndex].state = state }
                }
            }
            discover.replace(DiscoverResponse(sections: sections))
        }
    }
}

/// A poster tile with the one or two actions that make sense for its type.
struct QuickAddTile: View {
    let result: SearchResult
    let add: (String) async -> Void

    @Environment(Session.self) private var session
    @State private var busy = false

    var body: some View {
        NavigationLink(value: result.isShow ? Navigator.Route.show(result.id)
                                            : Navigator.Route.movie(result.id)) {
            VStack(alignment: .leading, spacing: 6) {
                PosterArt(url: result.poster)
                    .overlay(alignment: .topLeading) { TypeBadge(isShow: result.isShow).padding(6) }
                    .overlay(alignment: .bottomTrailing) {
                        ListBookmark(count: session.listCount(result.type, result.id)).padding(6)
                    }
                    .overlay(alignment: .topTrailing) { actions.padding(6) }

                Text(result.displayTitle)
                    .font(.mqTile)
                    .foregroundStyle(Color.mqInk)
                    .lineLimit(2, reservesSpace: true)
                    .multilineTextAlignment(.leading)
                Text([result.year?.text, result.stateLabel]
                        .compactMap { $0 }.filter { !$0.isEmpty }.joined(separator: " · "))
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
                    .lineLimit(1)
            }
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .contain)
        .accessibilityLabel("\(result.displayTitle), \(result.isShow ? "TV" : "film")")
    }

    @ViewBuilder
    private var actions: some View {
        if result.alreadyHave {
            Image(systemName: "checkmark")
                .font(.system(size: 12, weight: .bold))
                .foregroundStyle(Color.mqBrass)
                .frame(width: 30, height: 30)
                .background(.ultraThinMaterial, in: .circle)
                .accessibilityLabel(result.isShow ? "On your watchlist" : "On your shelf")
        } else {
            VStack(spacing: 6) {
                tileButton(symbol: "plus",
                           label: "Add to watchlist") {
                    await add("watchlist")
                }
                if !result.isShow {
                    tileButton(symbol: "checkmark", label: "Mark watched") {
                        await add("watched")
                    }
                }
            }
        }
    }

    private func tileButton(symbol: String, label: String,
                            action: @escaping () async -> Void) -> some View {
        Button {
            busy = true
            Task { await action(); busy = false }
        } label: {
            Image(systemName: symbol)
                .font(.system(size: 12, weight: .bold))
                .foregroundStyle(Color.mqInk)
                .frame(width: 30, height: 30)
                .background(.ultraThinMaterial, in: .circle)
        }
        .buttonStyle(.plain)
        .disabled(busy)
        .accessibilityLabel(label)
    }
}
