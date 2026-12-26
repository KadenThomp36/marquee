import SwiftUI

/// The favourite toggle on a detail page. Favourites are ordered and shown on your
/// profile, so this is a considered pick rather than a like button.
struct FavoriteChip: View {
    let itemType: String
    let itemID: Int

    @Environment(Session.self) private var session
    @State private var isOn = false
    @State private var loaded = false

    var body: some View {
        ChipButton(title: isOn ? "Favorited" : "Favorite",
                   symbol: isOn ? "star.fill" : "star",
                   isOn: isOn) {
            Task { await toggle() }
        }
        .task { await load() }
        .accessibilityAddTraits(isOn ? .isSelected : [])
    }

    private func load() async {
        guard !loaded, let client = session.client else { return }
        if let response: FavoritesResponse = try? await client.get("favorites") {
            loaded = true
            isOn = response.favorites.contains { $0.type == itemType && $0.id == itemID }
        }
    }

    private func toggle() async {
        let next = !isOn
        isOn = next
        let sent = await session.deliver(.favorite(itemType: itemType, itemID: itemID, remove: !next))
        if sent.refusal != nil { isOn = !next }
    }
}

/// "List" — and once a title is on one, the chip says which.
struct AddToListChip: View {
    let itemType: String
    let itemID: Int

    @Environment(Session.self) private var session
    @State private var showingSheet = false

    private var count: Int { session.listCount(itemType, itemID) }

    var body: some View {
        ChipButton(title: label,
                   symbol: count > 0 ? "bookmark.fill" : "text.badge.plus",
                   isOn: count > 0) {
            showingSheet = true
        }
        .sheet(isPresented: $showingSheet) {
            AddToListSheet(itemType: itemType, itemID: itemID)
        }
    }

    private var label: String {
        switch count {
        case 0: "Add to list"
        case 1: "In a list"
        default: "In \(count) lists"
        }
    }
}

/// Pick which lists a title belongs to, and make a new one without leaving.
struct AddToListSheet: View {
    let itemType: String
    let itemID: Int

    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss
    /// Nil until the server has answered.
    @State private var rows: [ItemListRow]?
    @State private var loadError: String?
    @State private var newListName = ""
    @State private var busy: Set<Int> = []
    @State private var creating = false
    @State private var failure: String?

    var body: some View {
        NavigationStack {
            MarqueeScreen {
                ScrollView {
                    VStack(spacing: 10) {
                        if let loadError {
                            LoadFailure(message: loadError) { await load() }
                        } else if rows == nil {
                            ForEach(0..<3, id: \.self) { _ in SkeletonBlock(height: 48) }
                        }
                        ForEach(rows ?? []) { row in
                            Button { Task { await toggle(row) } } label: {
                                HStack(spacing: 12) {
                                    Image(systemName: row.collab ? "person.2.fill"
                                          : (row.has ? "bookmark.fill" : "bookmark"))
                                        .font(.system(size: 15))
                                        .foregroundStyle(row.has ? Color.mqBrass : Color.mqInkMuted)
                                        .frame(width: 22)
                                    VStack(alignment: .leading, spacing: 1) {
                                        Text(row.name)
                                            .font(MarqueeFont.body(14.5, .semibold, relativeTo: .subheadline))
                                            .foregroundStyle(Color.mqInk)
                                        if let owner = row.owner {
                                            Text("Shared by \(owner)")
                                                .font(.mqCaption)
                                                .foregroundStyle(Color.mqInkMuted)
                                        }
                                    }
                                    Spacer(minLength: 6)
                                    if busy.contains(row.id) {
                                        ProgressView().controlSize(.small)
                                    } else if row.has {
                                        Image(systemName: "checkmark")
                                            .foregroundStyle(Color.mqBrass)
                                    }
                                }
                                .padding(13)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .background(row.has ? Color.mqBrassSoft : Color.mqPanel,
                                            in: .rect(cornerRadius: MQ.radiusSmall))
                            }
                            .buttonStyle(.plain)
                            .disabled(busy.contains(row.id))
                            .accessibilityAddTraits(row.has ? .isSelected : [])
                        }

                        HStack(spacing: 8) {
                            TextField("New list name…", text: $newListName)
                                .font(.mqBody)
                                .padding(.horizontal, 13)
                                .padding(.vertical, 12)
                                .background(Color.mqPanel, in: .rect(cornerRadius: MQ.radiusSmall))
                                .submitLabel(.done)
                                .onSubmit { Task { await createList() } }
                            Button {
                                Task { await createList() }
                            } label: {
                                Image(systemName: "plus")
                                    .frame(width: 18, height: 24)
                            }
                            .buttonStyle(.mqChip)
                            .disabled(creating || newListName.trimmingCharacters(in: .whitespaces).isEmpty)
                        }
                        .padding(.top, 6)

                        if let failure {
                            Label(failure, systemImage: "exclamationmark.triangle")
                                .font(.mqCaption)
                                .foregroundStyle(Color.mqVelvet)
                        }
                    }
                    .padding(MQ.gutter)
                }
            }
            .navigationTitle("Add to…")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }.fontWeight(.bold)
                }
            }
        }
        .presentationDetents([.medium, .large])
        .presentationBackground(Color.mqGround)
        .task { await load() }
    }

    private func load() async {
        guard let client = session.client else { return }
        do {
            let response: ItemListsResponse = try await client.get("item/\(itemType)/\(itemID)/lists")
            rows = response.lists
            loadError = nil
        } catch {
            if rows == nil, !Task.isCancelled { loadError = error.localizedDescription }
        }
    }

    private func toggle(_ row: ItemListRow) async {
        guard !busy.contains(row.id) else { return }
        busy.insert(row.id)
        defer { busy.remove(row.id) }
        failure = nil
        set(row.id, has: !row.has)
        let sent = await session.deliver(
            .listToggle(listID: row.id, itemType: itemType, itemID: itemID, remove: row.has))
        if let refusal = sent.refusal {
            set(row.id, has: row.has)
            failure = refusal
        }
        await session.refreshListMembership()
    }

    private func set(_ id: Int, has: Bool) {
        guard let index = rows?.firstIndex(where: { $0.id == id }) else { return }
        rows?[index].has = has
    }

    private func createList() async {
        let name = newListName.trimmingCharacters(in: .whitespaces)
        guard !creating, !name.isEmpty, let client = session.client else { return }
        creating = true
        defer { creating = false }
        failure = nil
        let created: CreatedList
        do {
            created = try await client.post(
                "lists", body: CreateListRequest(name: name, visibility: .private))
        } catch {
            failure = error.localizedDescription
            return
        }
        newListName = ""
        failure = await session.deliver(
            .listToggle(listID: created.id, itemType: itemType, itemID: itemID, remove: false)).refusal
        await load()
        await session.refreshListMembership()
    }
}

/// Admin-only: add placeholder episodes TMDB doesn't have — a fan edit, a gap in the
/// catalogue. If TMDB later publishes the same numbers, its data takes over and the
/// watch marks stay put.
struct CustomEpisodesSheet: View {
    let showID: Int
    let onAdded: () async -> Void

    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss

    @State private var season: Int
    @State private var count = ""
    @State private var titles = ""
    @State private var airDate = Date()
    @State private var busy = false
    @State private var message: String?

    init(showID: Int, defaultSeason: Int, onAdded: @escaping () async -> Void) {
        self.showID = showID
        self.onAdded = onAdded
        _season = State(initialValue: defaultSeason)
    }

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    Stepper("Season \(season)", value: $season, in: 0...99)
                    TextField("How many episodes", text: $count)
                        .keyboardType(.numberPad)
                    DatePicker("Air date", selection: $airDate, displayedComponents: .date)
                } footer: {
                    Text("Numbering carries on from the last episode in the season.")
                }

                Section("Or paste titles, one per line") {
                    TextEditor(text: $titles)
                        .frame(minHeight: 100)
                        .font(.mqBody)
                }

                if let message {
                    Section { Text(message).foregroundStyle(Color.mqBrass) }
                }
            }
            .scrollContentBackground(.hidden)
            .background(Color.mqGround)
            .navigationTitle("Add missing episodes")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Add episodes") { Task { await add() } }
                        .fontWeight(.bold)
                        .disabled(busy || (Int(count) ?? 0) <= 0 && titles.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
            }
        }
        .presentationBackground(Color.mqGround)
    }

    private func add() async {
        guard !busy, let client = session.client else { return }
        busy = true
        defer { busy = false }
        let request = CustomEpisodesRequest(season: season,
                                            count: Int(count) ?? 0,
                                            titles: titles,
                                            airDate: MQTime.today(airDate))
        do {
            let response: CustomEpisodesResponse =
                try await client.post("show/\(showID)/episodes/custom", body: request)
            message = "Added \(response.added) episode\(response.added == 1 ? "" : "s") to season \(response.season)."
            await onAdded()
            dismiss()
        } catch {
            message = error.localizedDescription
        }
    }
}
