import SwiftUI

struct GameDetailScreen: View {
    let gameID: Int
    @Environment(Session.self) private var session
    @State private var detail: GameDetails?
    @State private var errorMessage: String?
    @State private var busy = false
    @State private var showLog = false
    @State private var loadingOlder = false

    var body: some View {
        MarqueeScreen {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 16) {
                    if session.me?.features?.tracksGames != true {
                        EmptyLine("Enable Video games in Settings to track this title.")
                    } else {
                        if let detail {
                            HStack(alignment: .top, spacing: 14) {
                                RemoteImage(url: detail.item.cover, placeholderSymbol: "gamecontroller")
                                    .frame(width: 80, height: 112)
                                    .clipShape(.rect(cornerRadius: MQ.radiusSmall))
                                VStack(alignment: .leading, spacing: 6) {
                                    Text(detail.item.title).font(.mqTitle)
                                    if let year = detail.item.year?.text { Text(year).font(.mqSub) }
                                    if let state = detail.state {
                                        Text("\(gameTime(state.minutes)) played")
                                            .font(.mqNumeric).foregroundStyle(Color.mqBrass)
                                    }
                                }
                            }
                            ViewThatFits(in: .horizontal) {
                                HStack { actions(detail) }
                                VStack(alignment: .leading) { actions(detail) }
                            }
                            .disabled(busy)
                            if let history = detail.leagueSessions {
                                SectionHeader("League sessions", count: "\(history.count)")
                                Text("\(history.estimated ? "Est. " : "")\(gameTime(history.minutes)) across sessions. A \(history.breakMinutes)-minute break starts a new session.")
                                    .font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                                ForEach(history.groups) { group in LeagueSessionView(group: group) }
                                if let cursor = history.next {
                                    Button("Older sessions") { Task { await loadOlder(before: cursor) } }
                                        .buttonStyle(.mqChip).disabled(loadingOlder)
                                }
                            }
                            let events = detail.sessions.filter { detail.leagueSessions == nil || $0.meta?.product != "lol" }
                            if !events.isEmpty {
                                SectionHeader("Recent sessions")
                                ForEach(events) { event in GameEventRow(event: event) }
                            }
                            if let summary = detail.item.summary, !summary.isEmpty {
                                SectionHeader("About")
                                Text(summary).font(.mqBody)
                            }
                        } else if errorMessage == nil {
                            ProgressView().frame(maxWidth: .infinity)
                        }
                        if let errorMessage {
                            Text(errorMessage).font(.mqSub).foregroundStyle(Color.mqChartRed)
                            Button("Refresh game") { Task { await load() } }
                        }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(MQ.gutter)
            }
            .refreshable { await load() }
        }
        .navigationTitle("Game")
        .navigationBarTitleDisplayMode(.inline)
        .task(id: session.me?.features?.tracksGames) { await load() }
        .sheet(isPresented: $showLog) {
            GameLogSheet(gameID: gameID) { await load() }
        }
    }

    @ViewBuilder
    private func actions(_ game: GameDetails) -> some View {
        Menu {
            ForEach(GameShelfState.allCases) { state in
                Button {
                    Task { await setState(state) }
                } label: {
                    if game.state?.state == state.rawValue { Label(state.title, systemImage: "checkmark") }
                    else { Text(state.title) }
                }
            }
        } label: {
            Label(game.state.flatMap { GameShelfState(rawValue: $0.state)?.title } ?? "Add to shelf",
                  systemImage: "square.stack")
        }
        .buttonStyle(.mqChip)
        if game.state != nil {
            Button { showLog = true } label: { Label("Log session", systemImage: "plus") }
                .buttonStyle(.mqPrimary)
        }
    }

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
}

private struct LeagueSessionView: View {
    let group: LeagueSitting

    private var timeRange: String {
        guard let start = MQTime.date(from: group.startedAt), let end = MQTime.date(from: group.endedAt) else { return "" }
        let sameDay = Calendar.current.isDate(start, inSameDayAs: end)
        return start.formatted(date: .omitted, time: .shortened) + " – "
            + end.formatted(date: sameDay ? .omitted : .abbreviated, time: .shortened)
    }

    var body: some View {
        DisclosureGroup {
            VStack(alignment: .leading, spacing: 8) {
                Text("\(group.estimated ? "Est. " : "")\(gameTime(group.activeMinutes)) in matches · \(gameTime(group.minutes - group.activeMinutes)) between games")
                    .font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                ForEach(group.matches) { event in GameEventRow(event: event, withinSitting: true) }
            }
            .padding(.top, 6)
        } label: {
            HStack {
                VStack(alignment: .leading) {
                    Text(MQTime.medium(group.startedAt)).font(.mqTile)
                    Text(timeRange).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                }
                Spacer()
                VStack(alignment: .trailing) {
                    Text((group.estimated ? "Est. " : "") + gameTime(group.minutes))
                        .font(.mqNumeric).foregroundStyle(Color.mqBrass)
                    Text("\(group.matches.count) \(group.matches.count == 1 ? "match" : "matches")")
                        .font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                }
            }
        }
        .padding(10)
        .background(Color.mqPanelRaised, in: .rect(cornerRadius: MQ.radiusSmall))
    }
}

private struct GameEventRow: View {
    let event: GamePlaySession
    var withinSitting = false
    var body: some View {
        HStack(alignment: .top) {
            VStack(alignment: .leading, spacing: 3) {
                Text(event.title).font(.mqTile)
                if let sub = event.subtitle, !sub.isEmpty {
                    Text(sub).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                }
            }
            Spacer(minLength: 6)
            VStack(alignment: .trailing, spacing: 3) {
                Text((event.meta?.hidden == true ? "Est. " : "") + gameTime(event.minutes)).font(.mqNumeric)
                if withinSitting, let start = MQTime.date(from: event.startedAt) {
                    Text(start, style: .time).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                } else {
                    Text(MQTime.medium(event.startedAt)).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                }
            }
        }
        .accessibilityElement(children: .combine)
        Divider()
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
