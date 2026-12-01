import SwiftUI

struct GameDetailScreen: View {
    let gameID: Int
    @Environment(Session.self) private var session
    @State private var detail: GameDetails?
    @State private var errorMessage: String?
    @State private var busy = false
    @State private var showLog = false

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
                            if !detail.sessions.isEmpty {
                                SectionHeader("Recent sessions")
                                ForEach(detail.sessions) { event in
                                    HStack(alignment: .top) {
                                        VStack(alignment: .leading, spacing: 3) {
                                            Text(event.title).font(.mqTile)
                                            if let sub = event.subtitle, !sub.isEmpty {
                                                Text(sub).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
                                            }
                                        }
                                        Spacer(minLength: 6)
                                        VStack(alignment: .trailing, spacing: 3) {
                                            Text((event.meta?.hidden == true ? "Est. " : "") + gameTime(event.minutes))
                                                .font(.mqNumeric)
                                            Text(MQTime.medium(event.startedAt)).font(.mqCaption)
                                                .foregroundStyle(Color.mqInkSoft)
                                        }
                                    }
                                    .accessibilityElement(children: .combine)
                                    Divider()
                                }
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
