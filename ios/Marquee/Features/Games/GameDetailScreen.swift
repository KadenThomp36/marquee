import SwiftUI

/// A game: a backdrop hero with the cover, a stat strip, shelf and log controls, the
/// house, then — for League — the summary card, champions and sittings. On the Duo
/// opened out, the game is the left page and its play history the right.
struct GameDetailScreen: View {
    let gameID: Int
    @Environment(Session.self) private var session
    @Environment(\.dynamicTypeSize) private var typeSize
    @Environment(\.colorScheme) private var colorScheme
    @State private var detail: GameDetails?
    @State private var errorMessage: String?
    @State private var busy = false
    @State private var showLog = false
    @State private var loadingOlder = false
    @State private var rating: Int?

    var body: some View {
        MarqueeScreen {
            if session.me?.features?.tracksGames != true {
                EmptyLine("Enable Video games in Settings to track this title.")
            } else if let detail {
                FoldSpread(spacing: 22, refresh: { await load() }) {
                    hero(detail)
                    if let league = detail.riot?.lol { leagueSummary(league) }
                    if let tft = detail.riot?.tft {
                        DetailSection(title: "Teamfight Tactics") {
                            TFTSummaryCard(tft: tft).padding(.horizontal, MQ.gutter)
                        }
                    }
                    household(detail)
                    if detail.leagueSessions == nil { about(detail) }
                } trailing: {
                    if let history = detail.leagueSessions { sittings(history) }
                    recentSessions(detail)
                    if detail.leagueSessions != nil { about(detail) }
                    if let errorMessage { errorLine(errorMessage) }
                }
                .background(alignment: .top) {
                    backdrop(detail).ignoresSafeArea(edges: .top)
                }
            } else if let errorMessage {
                LoadFailure(message: errorMessage) { await load() }
            } else {
                skeleton
            }
        }
        .mqUntitledNavigationBar()
        .task(id: session.me?.features?.tracksGames) { await load() }
        .onChange(of: detail?.state?.rating, initial: true) { _, new in rating = new }
        .sheet(isPresented: $showLog) {
            GameLogSheet(gameID: gameID) { await load() }
        }
    }

    // MARK: - Hero

    @ViewBuilder
    private func backdrop(_ detail: GameDetails) -> some View {
        // The game's artwork when IGDB has some; otherwise the cover, blurred into a wash.
        if let wide = detail.item.wideArt {
            BackdropWash(url: wide, height: 400,
                         opacity: colorScheme == .light ? 0.2 : 0.42, blur: 2, fadeFrom: 0.3)
        } else if let cover = detail.item.cover {
            BackdropWash(url: cover, height: 380,
                         opacity: colorScheme == .light ? 0.2 : 0.34, blur: 24, fadeFrom: 0.25)
        }
    }

    private func hero(_ detail: GameDetails) -> some View {
        let item = detail.item
        return VStack(alignment: .leading, spacing: 16) {
            HStack(alignment: .top, spacing: 16) {
                RemoteImage(url: item.cover, placeholderSymbol: "gamecontroller")
                    .aspectRatio(264.0 / 374, contentMode: .fit)
                    .frame(width: MQ.heroPoster(typeSize))
                    .clipShape(.rect(cornerRadius: 12))
                    .overlay(RoundedRectangle(cornerRadius: 12).strokeBorder(Color.mqHairline.opacity(0.7), lineWidth: 0.5))
                    .shadow(color: .black.opacity(0.35), radius: 14, y: 8)
                    .accessibilityHidden(true)

                VStack(alignment: .leading, spacing: 7) {
                    Text(item.title)
                        .font(MarqueeFont.body(23, .bold, relativeTo: .title))
                        .foregroundStyle(Color.mqInk)
                        .fixedSize(horizontal: false, vertical: true)
                        .accessibilityAddTraits(.isHeader)
                    if let line = byline(item), !line.isEmpty {
                        Text(line)
                            .font(.mqSub)
                            .foregroundStyle(Color.mqBrass)
                            .lineLimit(2)
                    }
                    ChipRow {
                        if let state = detail.state, let shelf = GameShelfState(rawValue: state.state) {
                            MetaChip(text: shelf.title, symbol: shelf.symbol, tinted: true)
                        }
                        if let platform = detail.state?.platform, !platform.isEmpty {
                            MetaChip(text: platform)
                        }
                        ForEach(item.genreList.prefix(2), id: \.self) { MetaChip(text: $0) }
                    }
                    if detail.state != nil {
                        StarRating(rating: $rating) { value in Task { await rate(value) } }
                            .padding(.top, 2)
                    }
                }
            }

            StatStrip(cells: stats(detail))
            actions(detail).disabled(busy)
        }
        .padding(.horizontal, MQ.gutter)
        .padding(.top, 12)
    }

    private func byline(_ item: TrackedGame) -> String? {
        [item.year?.value.map(String.init), item.developer].compactMap { $0 }
            .filter { !$0.isEmpty }.joined(separator: " · ")
    }

    private func stats(_ detail: GameDetails) -> [StatStrip.Cell] {
        let minutes = detail.state?.minutes ?? detail.totals?.minutes ?? 0
        var cells = [StatStrip.Cell(value: gameHours(minutes), label: "Played")]
        if let sessions = detail.totals?.sessions, sessions > 0 {
            cells.append(.init(value: sessions.formatted(), label: sessions == 1 ? "Session" : "Sessions"))
        }
        if let first = detail.totals?.first ?? detail.state?.startedAt, MQTime.date(from: first) != nil {
            cells.append(.init(value: firstPlayed(first), label: "Since"))
        }
        let ttb = detail.item.ttb
        let finished = detail.state?.completed == true || detail.state?.state == GameShelfState.finished.rawValue
        let main = ttb?.main.map { (hours: $0, label: "Main story") }
        let extra = ttb?.extra.map { (hours: $0, label: "With extras") }
        let complete = ttb?.complete.map { (hours: $0, label: "To 100%") }
        let goal = finished ? (complete ?? extra ?? main) : (main ?? extra)
        if let goal, goal.hours > 0, minutes > 0 {
            let fraction = min(1, Double(minutes) / 60 / goal.hours)
            cells.append(.init(value: "\(Int((fraction * 100).rounded()))%",
                               label: goal.label,
                               fraction: fraction,
                               accessibility: "\(Int((fraction * 100).rounded())) percent of about \(Int(goal.hours)) hours"))
        } else if let last = detail.state?.lastPlayedAt, let date = MQTime.date(from: last) {
            cells.append(.init(value: relativeDay(date), label: "Last played"))
        }
        return cells
    }

    private func firstPlayed(_ stamp: String) -> String {
        guard let date = MQTime.date(from: stamp) else { return "" }
        return Calendar.current.isDate(date, equalTo: .now, toGranularity: .year)
            ? date.formatted(.dateTime.day().month(.abbreviated))
            : date.formatted(.dateTime.month(.abbreviated).year())
    }

    private func relativeDay(_ date: Date) -> String {
        switch MQTime.daysAgo(date) {
        case 0: "Today"
        case 1: "Yesterday"
        case let days where days < 7: "\(days)d ago"
        default: date.formatted(.dateTime.day().month(.abbreviated))
        }
    }

    @ViewBuilder
    private func actions(_ game: GameDetails) -> some View {
        HStack(spacing: 8) {
            Menu {
                ForEach(GameShelfState.allCases) { state in
                    Button {
                        Task { await setState(state) }
                    } label: {
                        if game.state?.state == state.rawValue { Label(state.title, systemImage: "checkmark") }
                        else { Label(state.title, systemImage: state.symbol) }
                    }
                }
            } label: {
                HStack(spacing: 6) {
                    if let state = game.state.flatMap({ GameShelfState(rawValue: $0.state) }) {
                        Image(systemName: state.symbol).font(.system(size: 12, weight: .semibold))
                        Text(state.title)
                    } else {
                        Image(systemName: "plus").font(.system(size: 12, weight: .bold))
                        Text("Add to shelf")
                    }
                    Image(systemName: "chevron.down").font(.system(size: 10, weight: .bold))
                }
                .lineLimit(1)
            }
            .menuStyle(.button)
            .buttonStyle(.borderedProminent)
            .tint(Color.mqBrassFill)
            .foregroundStyle(Color.mqBrassOnFill)
            .accessibilityLabel(game.state.flatMap { GameShelfState(rawValue: $0.state)?.title }.map { "Shelf: \($0)" } ?? "Add to shelf")
            .accessibilityHint("Opens a menu of shelves")

            if game.state != nil {
                Button { showLog = true } label: {
                    Label("Log session", systemImage: "plus.circle")
                        .lineLimit(1)
                }
                .buttonStyle(.bordered)
                .tint(Color.mqBrass)
            }
        }
        .font(.mqSub)
    }

    // MARK: - League

    @ViewBuilder
    private func leagueSummary(_ league: RiotSummary.League) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            LeagueHeaderCard(league: league)
                .padding(.horizontal, MQ.gutter)
            if let hidden = league.hidden, hidden > 0 {
                MayhemNote().padding(.horizontal, MQ.gutter)
            }
        }
        if let champions = league.champions, !champions.isEmpty {
            DetailSection(title: "Top champions") {
                ChampionRail(champions: champions)
            }
        }
    }

    private func sittings(_ history: LeagueHistory) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            SectionHeader("Sessions", count: history.count.formatted())
            HStack(alignment: .firstTextBaseline, spacing: 5) {
                Text((history.estimated ? "≈ " : "") + leagueTime(history.minutes))
                    .font(.mqNumeric)
                    .foregroundStyle(Color.mqBrass)
                Text("in all · a \(history.breakMinutes)-minute break starts a new session")
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
            }
            LazyVStack(spacing: 10) {
                ForEach(history.groups) { group in SittingCard(sitting: group) }
            }
            if let cursor = history.next {
                Button {
                    Task { await loadOlder(before: cursor) }
                } label: {
                    HStack(spacing: 6) {
                        if loadingOlder { ProgressView().controlSize(.small) }
                        Text("Older sessions")
                    }
                    .frame(maxWidth: .infinity)
                }
                .buttonStyle(.mqChip)
                .disabled(loadingOlder)
            }
        }
        .padding(.horizontal, MQ.gutter)
    }

    // MARK: - Everything else

    @ViewBuilder
    private func recentSessions(_ detail: GameDetails) -> some View {
        let events = detail.sessions.filter { detail.leagueSessions == nil || $0.meta?.product != "lol" }
        if !events.isEmpty {
            VStack(alignment: .leading, spacing: 10) {
                SectionHeader("Recent sessions")
                LazyVStack(spacing: 0) {
                    ForEach(events) { event in
                        GameEventRow(event: event)
                        if event.id != events.last?.id { Divider().overlay(Color.mqHairline) }
                    }
                }
                .mqPanel()
            }
            .padding(.horizontal, MQ.gutter)
        }
    }

    @ViewBuilder
    private func household(_ detail: GameDetails) -> some View {
        if let house = detail.household, !house.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                Text("Around the house").mqEyebrowStyle()
                FlowLayout(spacing: 8, lineSpacing: 8) {
                    ForEach(house) { member in
                        HStack(spacing: 6) {
                            AvatarView(person: member.person, size: 20, baseURL: session.server?.baseURL)
                            Text(member.person.name)
                                .font(MarqueeFont.body(12.5, .semibold, relativeTo: .caption))
                                .foregroundStyle(Color.mqInk)
                            if !member.stateLabel.isEmpty {
                                Text(member.stateLabel).font(.mqCaption).foregroundStyle(Color.mqInkMuted)
                            }
                            if let minutes = member.minutes, minutes > 0 {
                                Text(gameHours(minutes)).font(.mqCaption).foregroundStyle(Color.mqBrass).monospacedDigit()
                            }
                            if let rating = member.rating {
                                Text("★\(rating)").font(.mqCaption).foregroundStyle(Color.mqBrass)
                            }
                        }
                        .padding(.horizontal, 10).padding(.vertical, 6)
                        .background(Color.mqPanel, in: .capsule)
                        .overlay(Capsule().strokeBorder(Color.mqHairline, lineWidth: 1))
                        .accessibilityElement(children: .combine)
                    }
                }
            }
            .padding(.horizontal, MQ.gutter)
        }
    }

    @ViewBuilder
    private func about(_ detail: GameDetails) -> some View {
        let item = detail.item
        if let screens = item.screens, !screens.isEmpty {
            DetailSection(title: "Screenshots", count: "\(screens.count)") {
                HorizontalRail(spacing: 10) {
                    ForEach(Array(screens.enumerated()), id: \.offset) { _, url in
                        RemoteImage(url: url, placeholderSymbol: "photo")
                            .frame(width: 232, height: 131)
                            .clipShape(.rect(cornerRadius: MQ.radiusSmall))
                            .overlay(RoundedRectangle(cornerRadius: MQ.radiusSmall)
                                .strokeBorder(Color.mqHairline, lineWidth: 0.5))
                            .accessibilityHidden(true)
                    }
                }
            }
        }
        let facts = aboutFacts(item)
        if (item.summary?.isEmpty == false) || !facts.isEmpty {
            DetailSection(title: "About") {
                VStack(alignment: .leading, spacing: 10) {
                    if let summary = item.summary, !summary.isEmpty { ExpandableText(text: summary) }
                    ForEach(facts, id: \.0) { label, value in
                        HStack(alignment: .firstTextBaseline, spacing: 10) {
                            Text(label).mqEyebrowStyle().frame(width: 84, alignment: .leading)
                            Text(value).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                                .fixedSize(horizontal: false, vertical: true)
                        }
                        .accessibilityElement(children: .combine)
                    }
                }
                .padding(.horizontal, MQ.gutter)
            }
        }
    }

    private func aboutFacts(_ item: TrackedGame) -> [(String, String)] {
        var out: [(String, String)] = []
        if !item.genreList.isEmpty { out.append(("Genres", item.genreList.joined(separator: ", "))) }
        if let publisher = item.publisher, !publisher.isEmpty, publisher != item.developer {
            out.append(("Publisher", publisher))
        }
        if let franchise = item.franchise, !franchise.isEmpty { out.append(("Series", franchise)) }
        if let modes = item.modes, !modes.isEmpty { out.append(("Modes", modes.joined(separator: ", "))) }
        if let platforms = item.platforms, !platforms.isEmpty {
            out.append(("Platforms", platforms.prefix(6).joined(separator: ", ")))
        }
        if let ttb = item.ttb, let main = ttb.main {
            var line = "\(hours(main)) story"
            if let extra = ttb.extra { line += " · \(hours(extra)) with extras" }
            if let complete = ttb.complete { line += " · \(hours(complete)) to 100%" }
            out.append(("To beat", line))
        }
        return out
    }

    private func hours(_ value: Double) -> String {
        value < 10 ? String(format: "%.1f h", value).replacingOccurrences(of: ".0 h", with: " h") : "\(Int(value.rounded())) h"
    }

    private func errorLine(_ message: String) -> some View {
        HStack {
            Text(message).font(.mqSub).foregroundStyle(Color.mqChartRed)
            Spacer()
            Button("Retry") { Task { await load() } }.buttonStyle(.mqChip)
        }
        .padding(.horizontal, MQ.gutter)
    }

    private var skeleton: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack(alignment: .top, spacing: 16) {
                SkeletonBlock(height: 167, radius: 12).frame(width: MQ.heroPoster(typeSize))
                VStack(alignment: .leading, spacing: 10) {
                    SkeletonBlock(height: 24, radius: 6)
                    SkeletonBlock(height: 14, radius: 6).frame(width: 140)
                    SkeletonBlock(height: 14, radius: 6).frame(width: 190)
                }
            }
            SkeletonBlock(height: 58)
            SkeletonBlock(height: 180, radius: MQ.radius)
        }
        .padding(MQ.gutter)
    }

    // MARK: - Network

    private func load() async {
        guard session.me?.features?.tracksGames == true, let client = session.client else { return }
        do {
            detail = try await client.get("game/\(gameID)")
            errorMessage = nil
        } catch { if !Task.isCancelled { errorMessage = error.localizedDescription } }
    }

    private func loadOlder(before cursor: String) async {
        guard !loadingOlder, let client = session.client else { return }
        loadingOlder = true
        defer { loadingOlder = false }
        do {
            let page: LeagueHistory = try await client.get("game/\(gameID)/league-sessions", query: ["before": cursor])
            guard detail?.leagueSessions?.next == cursor else { return }
            detail?.leagueSessions?.groups.append(contentsOf: page.groups)
            detail?.leagueSessions?.next = page.next
            errorMessage = nil
        } catch { errorMessage = error.localizedDescription }
    }

    private func setState(_ state: GameShelfState) async {
        guard !busy, let client = session.client else { return }
        busy = true
        defer { busy = false }
        do {
            try await client.post("game/\(gameID)/state", body: ["state": state.rawValue], as: Empty.self)
            await load()
        } catch { errorMessage = error.localizedDescription }
    }

    private func rate(_ value: Int?) async {
        guard let client = session.client else { return }
        do {
            try await client.post("game/\(gameID)/state", body: GameRatingRequest(rating: value), as: Empty.self)
            detail?.state?.rating = value
        } catch {
            rating = detail?.state?.rating
            errorMessage = error.localizedDescription
        }
    }
}

/// Four numbers under the hero, divided by hairlines: hours, sessions, since, progress.
struct StatStrip: View {
    struct Cell: Identifiable {
        let value: String
        let label: String
        var fraction: Double?
        var accessibility: String?
        var id: String { label }
    }
    let cells: [Cell]

    @Environment(\.dynamicTypeSize) private var typeSize

    var body: some View {
        let columns = typeSize.isAccessibilitySize ? 2 : max(1, cells.count)
        Grid(horizontalSpacing: 0, verticalSpacing: 12) {
            ForEach(Array(stride(from: 0, to: cells.count, by: columns)), id: \.self) { start in
                GridRow {
                    ForEach(Array(cells[start..<min(start + columns, cells.count)].enumerated()), id: \.element.id) { offset, cell in
                        HStack(spacing: 0) {
                            if offset > 0 {
                                Rectangle().fill(Color.mqHairline).frame(width: 1).padding(.vertical, 2)
                            }
                            cellView(cell).frame(maxWidth: .infinity)
                        }
                    }
                }
            }
        }
        .padding(.vertical, 12)
        .padding(.horizontal, 4)
        .background(Color.mqPanel.opacity(0.82), in: .rect(cornerRadius: MQ.radiusSmall + 2))
        .overlay(RoundedRectangle(cornerRadius: MQ.radiusSmall + 2).strokeBorder(Color.mqHairline, lineWidth: 1))
    }

    private func cellView(_ cell: Cell) -> some View {
        VStack(spacing: 4) {
            Text(cell.value)
                .font(MarqueeFont.body(17, .bold, relativeTo: .headline))
                .foregroundStyle(cell.fraction != nil ? Color.mqBrass : Color.mqInk)
                .monospacedDigit()
                .lineLimit(1)
                .minimumScaleFactor(0.7)
            if let fraction = cell.fraction {
                ProgressBar(fraction: fraction, height: 3).frame(width: 46)
            }
            Text(cell.label)
                .font(MarqueeFont.body(9.5, .bold, relativeTo: .caption2))
                .tracking(1.2)
                .textCase(.uppercase)
                .foregroundStyle(Color.mqInkMuted)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
        }
        .padding(.horizontal, 6)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(cell.label): \(cell.accessibility ?? cell.value)")
    }
}

/// A logged or synced session that isn't a League match.
private struct GameEventRow: View {
    let event: GamePlaySession

    private var day: String {
        guard let date = MQTime.date(from: event.startedAt) else { return "" }
        return Calendar.current.isDate(date, equalTo: .now, toGranularity: .year)
            ? date.formatted(.dateTime.weekday(.abbreviated).day().month(.abbreviated))
            : date.formatted(.dateTime.day().month(.abbreviated).year())
    }

    var body: some View {
        HStack(alignment: .center, spacing: 12) {
            VStack(alignment: .leading, spacing: 3) {
                Text(day)
                    .font(.mqTile)
                    .foregroundStyle(Color.mqInk)
                if let sub = event.subtitle, !sub.isEmpty {
                    Text(sub).font(.mqCaption).foregroundStyle(Color.mqInkSoft).lineLimit(2)
                }
            }
            Spacer(minLength: 6)
            // Synced play says where it came from; a session you logged needs no badge.
            if event.source != "manual" {
                Text(event.sourceLabel)
                    .font(MarqueeFont.body(10, .bold, relativeTo: .caption2))
                    .foregroundStyle(Color.mqInkSoft)
                    .padding(.horizontal, 7).padding(.vertical, 2.5)
                    .background(Color.mqPanelRaised, in: .capsule)
            }
            Text(leagueTime(event.minutes))
                .font(.mqNumeric)
                .foregroundStyle(Color.mqBrass)
                .monospacedDigit()
                .frame(minWidth: 52, alignment: .trailing)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 10)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel([day, event.subtitle ?? "", event.source == "manual" ? "logged" : "from \(event.sourceLabel)",
                             gameTime(event.minutes)].filter { !$0.isEmpty }.joined(separator: ", "))
    }
}

private struct GameLogSheet: View {
    let gameID: Int
    let didSave: () async -> Void
    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss
    @State private var date = Date()
    @State private var minutes = "30"
    @State private var note = ""
    @State private var saving = false
    @State private var errorMessage: String?

    var body: some View {
        NavigationStack {
            Form {
                DatePicker("Day", selection: $date, in: ...Date.now, displayedComponents: .date)
                LabeledContent("Minutes") {
                    TextField("1–1440", text: $minutes).keyboardType(.numberPad)
                        .multilineTextAlignment(.trailing)
                }
                TextField("Session note (optional)", text: $note, axis: .vertical)
                if let errorMessage { Text(errorMessage).foregroundStyle(Color.mqChartRed) }
            }
            .disabled(saving)
            .navigationTitle("Log session")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }.disabled(saving)
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") { Task { await save() } }
                        .disabled(saving || !(1...1440).contains(Int(minutes) ?? 0) || note.count > 200)
                }
            }
        }
        .interactiveDismissDisabled(saving)
    }

    private func save() async {
        guard !saving, let client = session.client, let minutes = Int(minutes),
              (1...1440).contains(minutes) else { return }
        saving = true
        defer { saving = false }
        do {
            try await client.post("game/\(gameID)/session",
                                  body: GameSessionRequest(minutes: minutes, date: MQTime.today(date), note: note),
                                  as: Empty.self)
            await didSave()
            dismiss()
        } catch { errorMessage = error.localizedDescription }
    }
}
