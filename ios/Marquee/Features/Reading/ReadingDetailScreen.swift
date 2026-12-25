import SwiftUI

/// A book or a manga, tracked or not.
///
/// The subtle part is progress: a title remembers whether its owner thinks in pages,
/// percent or chapters, but the server always stores pages for a book. Converting on
/// every write drifts the number, so a field the user didn't touch is passed straight
/// back through untouched.
struct ReadingDetailScreen: View {
    let kind: ReadingKind
    let itemID: Int
    /// Set when arriving from search — the item isn't on the shelf yet.
    var isHardcoverPreview = false

    @Environment(Session.self) private var session
    /// ReviewsSection and SpoilerCover read this from the environment, so it has to be
    /// injected below — without it SwiftUI traps the moment the reviews render, which
    /// is why opening any book crashed. Earned once you've finished it, like the web.
    @State private var gate = SpoilerGate()
    @Environment(\.dynamicTypeSize) private var typeSize
    @Environment(\.dismiss) private var dismiss

    @State private var detail: ReadingDetail?
    @State private var error: String?
    /// Why the last change didn't go through. `error` is only for a page that never loaded.
    @State private var failure: String?
    @State private var editingSession: ReadingSession?
    @State private var showingMatches = false
    @State private var busy = false
    /// This title's running session, if there is one.
    @State private var live: ActiveSession?
    @State private var progressTarget: ReadingProgressTarget?
    @State private var confirmingFinish = false
    @State private var confirmingRemove = false
    @State private var editingStoryEnd = false

    private var item: ReadingDetailItem? { detail?.item }
    private var state: ReadingStateRow? { detail?.state }
    /// The finish line: a book's story end (short of the printed pages when there's back
    /// matter), a manga's chapters.
    private var total: Int? { kind == .book ? item?.bookEnd : item?.chapters }
    /// The book's story ends before its last printed page.
    private var endKnown: Bool {
        guard kind == .book, let end = item?.storyEnd, let pages = item?.pages else { return false }
        return end < pages
    }
    private var mode: ProgressMode {
        ProgressMode(rawValue: state?.mode ?? "") ?? (kind == .manga ? .chapters : .pages)
    }

    var body: some View {
        MarqueeScreen {
            if let detail, let item {
                FoldSpread(spacing: 20, refresh: { await load() }) {
                    hero(item)
                    if detail.tracked { tracked(detail) } else { untracked() }
                } trailing: {
                    extras(detail, item)
                }
                // behind the page like a film's, so it reaches under the Duo's rail and
                // fades along the eased curve instead of stopping in a line
                .background(alignment: .top) {
                    BackdropWash(url: item.cover, height: 300, opacity: 0.22, blur: 20, fadeFrom: 0.3)
                        .ignoresSafeArea(edges: .top)
                }
            } else if let error {
                LoadFailure(message: error) { await load() }
            } else {
                SkeletonBlock(height: 260).padding(MQ.gutter)
            }
        }
        .navigationTitle(item?.displayTitle ?? (kind == .book ? "Book" : "Manga"))
        .navigationBarTitleDisplayMode(.inline)
        .environment(gate)
        .failureBanner($failure)
        .onChange(of: state?.state) { _, value in gate.earned = value == ReadingState.finished.rawValue }
        .task { await load() }
        .sheet(item: $editingSession) { entry in
            SessionEditorSheet(entry: entry, kind: kind, mode: mode, total: total,
                               chapters: item?.chapters, pages: item?.pages) {
                await load()
            }
        }
        .sheet(isPresented: $showingMatches) {
            // From a Hardcover preview `itemID` is the Hardcover id, not ours.
            RematchSheet(bookID: item?.id ?? itemID) { await load() }
        }
        .sheet(item: $progressTarget) { target in
            ReadingProgressSheet(target: target) { _ in await load() }
        }
        .sheet(isPresented: $editingStoryEnd) {
            if let id = item?.id, let pages = item?.pages {
                StoryEndSheet(bookID: id, pages: pages, storyEnd: item?.storyEnd,
                              storyEndBy: item?.storyEndBy) { _ in await load() }
            }
        }
        .confirmationDialog("Mark \(item?.displayTitle ?? "this") finished?",
                            isPresented: $confirmingFinish, titleVisibility: .visible) {
            Button("Mark finished") { Task { await setState(.finished) } }
            Button("Update progress instead") { openProgress() }
            Button("Cancel", role: .cancel) {}
        } message: {
            Text("This moves your progress to the end and dates the finish today.")
        }
        .confirmationDialog("Remove \(item?.displayTitle ?? "this") from your shelf?",
                            isPresented: $confirmingRemove, titleVisibility: .visible) {
            Button("Remove", role: .destructive) { Task { await removeFromShelf() } }
            Button("Cancel", role: .cancel) {}
        } message: {
            Text("Your progress, dates and rating go with it\(live != nil ? ", and the running session is dropped" : "").")
        }
    }

    /// The progress sheet, for this title — ending the live session if one's running.
    private func openProgress() {
        guard let item, let id = item.id else { return }
        var target = ReadingProgressTarget(kind: kind, itemID: id, title: item.displayTitle,
                                           progress: state?.progress ?? 0, pages: item.pages,
                                           chapters: item.chapters, rawMode: state?.mode,
                                           live: live, storyEnd: item.storyEnd)
        if kind == .book, let toc = item.toc, !toc.isEmpty {
            target.chapterTitles = Dictionary(uniqueKeysWithValues:
                toc.enumerated().map { ($0.offset + 1, $0.element) })
        } else if let list = item.chlist, !list.isEmpty {
            target.chapterTitles = Dictionary(list.map { ($0.number, $0.displayTitle) },
                                              uniquingKeysWith: { first, _ in first })
        }
        progressTarget = target
    }

    // MARK: - Hero

    @ViewBuilder
    private func hero(_ item: ReadingDetailItem) -> some View {
        ZStack(alignment: .top) {
            HStack(alignment: .top, spacing: 16) {
                CoverArt(url: item.cover, radius: 12).frame(width: MQ.heroPoster(typeSize) - 2)

                VStack(alignment: .leading, spacing: 7) {
                    if kind == .book, let author = item.author, !author.isEmpty {
                        AuthorLinks(author: author)
                    } else if let origin = item.origin {
                        Text([origin, item.status].compactMap { $0 }.joined(separator: " · "))
                            .font(.mqSub)
                            .foregroundStyle(Color.mqBrass)
                    }
                    if kind == .book, let series = item.series, !series.isEmpty {
                        SeriesChip(series: series, position: SeriesPosition.label(item.seriesPos))
                    }
                    ChipRow {
                        // the book's length, not where its story ends
                        if let length = kind == .book ? (item.pages ?? total) : total {
                            MetaChip(text: "\(length) \(kind.unit)")
                        }
                        if let volumes = item.volumes { MetaChip(text: "\(volumes) vols") }
                        if let rating = item.communityRating ?? item.score {
                            MetaChip(text: String(format: "%.1f", rating),
                                     symbol: "star.fill", tinted: true)
                        }
                        ForEach(item.genreList.prefix(3), id: \.self) { MetaChip(text: $0) }
                    }
                    if let year = item.year?.value {
                        Text(String(year))
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkMuted)
                    }
                    // the Request button lives in the hero, like a film's or a show's
                    if kind == .book, let id = item.id, !isHardcoverPreview {
                        BookRequestControl(bookID: id, title: item.displayTitle, cover: item.cover)
                            .padding(.top, 4)
                    }
                }
            }
            .padding(.horizontal, MQ.gutter)
            .padding(.top, 12)
        }
    }

    // MARK: - Tracked

    @ViewBuilder
    private func tracked(_ detail: ReadingDetail) -> some View {
        VStack(alignment: .leading, spacing: 18) {
            stateControls

            if state?.readingState != .want { progressControls }

            sessionButton(detail)

            // Folio uploads after the fact, so "live" from the reader means "just synced".
            if live == nil, let recent = detail.recentFolio { FolioSyncedLine(recent: recent) }

            if kind == .book, let id = item?.id, let reading = detail.reading,
               reading.minutes > 0 || !detail.sessions.isEmpty {
                NavigationLink(value: Navigator.Route.bookStats(id)) {
                    statsDoor(reading)
                }
                .buttonStyle(.plain)
            }

            HStack {
                Text("My rating").mqEyebrowStyle()
                Spacer()
                StarRating(rating: Binding(
                    get: { state?.rating },
                    set: { value in
                        // A number 1–10, or an explicit null to clear — never a
                        // missing key, which the server reads as "leave it".
                        Task {
                            await save(value.map { ReadingStateRequest(rating: $0) }
                                       ?? ReadingStateRequest.clearRating)
                        }
                    })) { _ in }
            }

            dates
        }
        .padding(.horizontal, MQ.gutter)
    }

    /// Want / Reading / Finished as the segmented control it always was, with Paused
    /// and Didn't finish one level down — five segments don't fit a phone.
    @ViewBuilder
    private var stateControls: some View {
        let current = state?.readingState
        HStack(spacing: 8) {
            Picker("Shelf", selection: Binding(
                get: { current ?? .want },
                set: { newValue in requestState(newValue) })) {
                ForEach(ReadingState.primary, id: \.self) { Text($0.label).tag($0) }
                // A fourth segment only while the title sits on one of the quieter
                // shelves, so the control always shows where it is.
                if let current, ReadingState.secondary.contains(current) {
                    Text(current.label).tag(current)
                }
            }
            .pickerStyle(.segmented)

            Menu {
                ForEach(ReadingState.secondary, id: \.self) { option in
                    Button {
                        requestState(option)
                    } label: {
                        if option == current {
                            Label(option.label, systemImage: "checkmark")
                        } else {
                            Text(option.label)
                        }
                    }
                }
            } label: {
                Image(systemName: "ellipsis")
                    .font(.system(size: 15, weight: .semibold))
                    .foregroundStyle(Color.mqInkSoft)
                    .frame(width: 40, height: 32)
                    .mqPanel(radius: 9)
            }
            .accessibilityLabel("More shelves: Paused, Didn\u{2019}t finish")
        }

        if let current, ReadingState.secondary.contains(current) {
            HStack(spacing: 8) {
                Label(current.label, systemImage: current == .paused ? "pause.circle" : "xmark.circle")
                    .font(.mqSub)
                    .foregroundStyle(Color.mqInkSoft)
                Spacer()
                if current == .paused {
                    Button("Pick it back up") { requestState(.reading) }
                        .buttonStyle(.mqChip(on: true))
                }
            }
        }
    }

    /// Finishing from the shelf control is one tap on a book that may have hundreds
    /// of pages left — so unless you're already at the end, it asks.
    private func requestState(_ newValue: ReadingState) {
        guard newValue != state?.readingState else { return }
        if newValue == .finished, let total, (state?.progress ?? 0) < total {
            confirmingFinish = true
            return
        }
        Task { await setState(newValue) }
    }

    @ViewBuilder
    private var progressControls: some View {
        VStack(alignment: .leading, spacing: 10) {
            Button { openProgress() } label: {
                ProgressBar(fraction: fraction, height: 8)
                    .padding(.vertical, 6)
                    .contentShape(.rect)
            }
            .buttonStyle(.plain)
            .accessibilityLabel("Update progress")

            if availableModes.count > 1 {
                Picker("Progress mode", selection: Binding(
                    get: { mode },
                    set: { value in Task { await save(ReadingStateRequest(mode: value)) } })) {
                    ForEach(availableModes, id: \.self) { Text(label(for: $0)).tag($0) }
                }
                .pickerStyle(.segmented)
            }

            HStack(spacing: 10) {
                Text("Progress").mqEyebrowStyle()
                Spacer()
                Button { Task { await step(-1) } } label: {
                    Image(systemName: "minus").frame(width: 34, height: 34)
                }
                .buttonStyle(.mqChip)

                // Tap the number for the full sheet: a track, jumps, exact entry.
                Button { openProgress() } label: {
                    Text(displayedProgress)
                        .font(MarqueeFont.body(17, .bold, relativeTo: .title3))
                        .foregroundStyle(Color.mqInk)
                        .monospacedDigit()
                        .frame(minWidth: 62)
                        .underline(color: Color.mqBrassDim)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Progress \(displayedProgress). Opens the progress sheet.")

                Button { Task { await step(1) } } label: {
                    Image(systemName: "plus").frame(width: 34, height: 34)
                }
                .buttonStyle(.mqChip)
            }
            Text(progressHint)
                .font(.mqCaption)
                .foregroundStyle(Color.mqInkMuted)
            if kind == .book, let pages = item?.pages, pages > 0 {
                StoryEndRow(pages: pages, storyEnd: item?.storyEnd, storyEndBy: item?.storyEndBy) {
                    editingStoryEnd = true
                }
            }
        }
    }

    private var availableModes: [ProgressMode] {
        if kind == .book {
            var modes: [ProgressMode] = [.pages]
            if item?.pages != nil { modes.append(.pct) }
            if item?.chapters != nil, item?.pages != nil { modes.append(.chapters) }
            return modes
        }
        return total != nil ? [.chapters, .pct] : [.chapters]
    }

    private func label(for mode: ProgressMode) -> String {
        switch mode {
        case .pages: "Pages"
        case .pct: "%"
        case .chapters: "Chapters"
        }
    }

    private var fraction: Double {
        guard let total, total > 0 else { return 0 }
        return min(1, Double(state?.progress ?? 0) / Double(total))
    }

    private var displayedProgress: String {
        let progress = state?.progress ?? 0
        switch mode {
        case .pct:
            guard let total, total > 0 else { return "\(progress)" }
            return "\(Int((Double(progress) / Double(total) * 100).rounded()))%"
        case .chapters where kind == .book:
            guard let pages = item?.pages, pages > 0, let chapters = item?.chapters
            else { return "\(progress)" }
            return "ch \(min(chapters, Int((Double(progress) / Double(pages) * Double(chapters)).rounded())))"
        default:
            return "\(progress)"
        }
    }

    private var progressHint: String {
        guard let total else { return kind.unit }
        switch mode {
        case .pct: return "\(state?.progress ?? 0)/\(total) \(kind.unit)"
        case .chapters where kind == .book:
            return "of \(item?.chapters ?? 0) chapters · \(Int(fraction * 100))%"
        default:
            if endKnown { return "\(Int(fraction * 100))% · story ends on p. \(total)" }
            return "of \(total) \(kind.unit) · \(Int(fraction * 100))%"
        }
    }

    /// Start a session — or, with one running, see it ticking and end it into the
    /// progress sheet, which shows the session's own numbers above Save.
    @ViewBuilder
    private func sessionButton(_ detail: ReadingDetail) -> some View {
        if let live {
            HStack(spacing: 10) {
                Circle().fill(Color.mqBrassFill).frame(width: 8, height: 8)
                    .accessibilityHidden(true)
                VStack(alignment: .leading, spacing: 1) {
                    Text("Reading now").mqEyebrowStyle()
                    if let started = MQTime.date(from: live.startedAt) {
                        Text(started, style: .timer)
                            .font(MarqueeFont.body(17, .bold, relativeTo: .headline))
                            .foregroundStyle(Color.mqInk)
                            .monospacedDigit()
                    }
                }
                Spacer(minLength: 6)
                Button("End session") { openProgress() }
                    .buttonStyle(.mqChip(on: true))
            }
            .padding(11)
            .background(Color.mqBrassSoft, in: .rect(cornerRadius: MQ.radiusSmall))
            .accessibilityElement(children: .combine)
            .accessibilityAction(named: "End session") { openProgress() }
        } else {
            Button {
                Task { await startSession() }
            } label: {
                Label("Start a reading session", systemImage: "play.fill")
                    .font(.mqSub)
            }
            .buttonStyle(.mqChip)
            .disabled(busy)
        }
    }

    /// The door to the stats page: how much reading so far, and how much came from Folio.
    private func statsDoor(_ reading: ReadingSummary) -> some View {
        HStack(spacing: 12) {
            Image(systemName: "chart.bar.xaxis")
                .font(.system(size: 16, weight: .semibold))
                .foregroundStyle(Color.mqBrass)
                .frame(width: 22)
            VStack(alignment: .leading, spacing: 2) {
                Text("Reading stats")
                    .font(MarqueeFont.body(14, .bold, relativeTo: .subheadline))
                    .foregroundStyle(Color.mqInk)
                Text(statsLine(reading))
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
                    .monospacedDigit()
            }
            Spacer(minLength: 6)
            Image(systemName: "chevron.right")
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(Color.mqInkMuted)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 12)
        .contentShape(.rect)
        .mqPanel()
        .accessibilityElement(children: .combine)
        .accessibilityHint("Opens pace, a calendar and every sitting")
    }

    private func statsLine(_ reading: ReadingSummary) -> String {
        var line = reading.minutes > 0
            ? "\(BookStatsFormat.duration(reading.minutes)) over \(reading.sessions) sitting\(reading.sessions == 1 ? "" : "s")"
            : "Pace, calendar and every sitting"
        if let folio = reading.folio, folio > 0 { line += " · \(folio) from Folio" }
        return line
    }

    /// A finish date only exists once it's finished — the server clears it for every
    /// other state, and showing one on a book you're mid-way through (a DatePicker
    /// can't be empty, so it used to show today) read as "finished today".
    private var dates: some View {
        HStack(alignment: .top, spacing: 14) {
            dateField("Started", value: state?.startedAt) { stamp in
                await save(ReadingStateRequest(startedAt: stamp))
            }
            if state?.readingState == .finished {
                dateField("Finished", value: state?.finishedAt) { stamp in
                    await save(ReadingStateRequest(finishedAt: stamp))
                }
            }
        }
    }

    @ViewBuilder
    private func dateField(_ label: String, value: String?,
                           save: @escaping (String) async -> Void) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label).mqEyebrowStyle()
            if let date = MQTime.date(from: value) {
                DatePicker(label, selection: Binding(
                    get: { date },
                    set: { picked in Task { await save(MQTime.today(picked)) } }),
                           in: ...Date(), displayedComponents: .date)
                    .datePickerStyle(.compact)
                    .labelsHidden()
                    .tint(Color.mqBrass)
            } else {
                // no date yet: say so, rather than a picker pretending it's today.
                // Tapping records today, which the picker then lets you adjust.
                Button {
                    Task { await save(MQTime.today(Date())) }
                } label: {
                    Label("Add date", systemImage: "calendar.badge.plus")
                        .font(.mqSub)
                }
                .buttonStyle(.mqChip)
                .accessibilityLabel("Add \(label.lowercased()) date")
            }
        }
    }

    // MARK: - Untracked

    private func untracked() -> some View {
        VStack(spacing: 10) {
            Button("Start reading") { Task { await add(.reading) } }
                .buttonStyle(.mqPrimary)
            HStack(spacing: 10) {
                Button("Want to read") { Task { await add(.want) } }
                    .buttonStyle(.mqChip)
                Button("I've read this") { Task { await add(.finished) } }
                    .buttonStyle(.mqChip)
            }
        }
        .padding(.horizontal, MQ.gutter)
    }

    // MARK: - Extras

    @ViewBuilder
    private func extras(_ detail: ReadingDetail, _ item: ReadingDetailItem) -> some View {
        if kind == .manga, detail.tracked, let chapters = item.chapters, chapters > 0 {
            ChapterList(chapters: chapters,
                        titles: Dictionary(uniqueKeysWithValues:
                            (item.chlist ?? []).map { ($0.number, $0.displayTitle) }),
                        current: state?.progress ?? 0) { chapter in
                await save(ReadingStateRequest(progress: chapter))
            }
        }

        if let desc = item.desc, !desc.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                Text("About").mqEyebrowStyle()
                ExpandableText(text: desc, lineLimit: 5)
            }
            .padding(.horizontal, MQ.gutter)
        }

        if !detail.sessions.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                Text("Reading log").mqEyebrowStyle()
                VStack(spacing: 0) {
                    ForEach(detail.sessions) { entry in
                        Button { editingSession = entry } label: {
                            HStack(spacing: 10) {
                                Text(MQTime.medium(entry.date))
                                    .font(MarqueeFont.body(13, .semibold, relativeTo: .caption))
                                    .foregroundStyle(Color.mqInk)
                                Spacer(minLength: 6)
                                Text(logLine(entry))
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqInkSoft)
                                if entry.isTimed, let label = entry.sourceLabel,
                                   let source = entry.source, source != "marquee" {
                                    Text(label)
                                        .font(MarqueeFont.body(10.5, .bold, relativeTo: .caption2))
                                        .foregroundStyle(SittingSource.color(source))
                                        .padding(.horizontal, 7).padding(.vertical, 2)
                                        .background(SittingSource.color(source).opacity(0.15), in: .capsule)
                                }
                            }
                            .padding(.horizontal, 12)
                            .padding(.vertical, 11)
                        }
                        .buttonStyle(.plain)
                        if entry.id != detail.sessions.last?.id {
                            Divider().overlay(Color.mqHairline)
                        }
                    }
                }
                .mqPanel()
            }
            .padding(.horizontal, MQ.gutter)
        }

        if !detail.household.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                Text("Around the house").mqEyebrowStyle()
                FlowLayout(spacing: 10, lineSpacing: 8) {
                    ForEach(detail.household) { member in
                        HStack(spacing: 6) {
                            AvatarView(person: member.person, size: 20,
                                       baseURL: session.server?.baseURL)
                            Text(member.person.name)
                                .font(MarqueeFont.body(12.5, .semibold, relativeTo: .caption))
                                .foregroundStyle(Color.mqInk)
                            Text(member.stateLabel)
                                .font(.mqCaption)
                                .foregroundStyle(Color.mqInkMuted)
                            if let rating = member.rating {
                                Text("★\(rating)")
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqBrass)
                            }
                        }
                        .padding(.horizontal, 10).padding(.vertical, 6)
                        .background(Color.mqPanel, in: .capsule)
                        .accessibilityElement(children: .combine)
                    }
                }
            }
            .padding(.horizontal, MQ.gutter)
        }

        ChipRow {
            if kind == .book, detail.tracked {
                ChipButton(title: "Wrong book?", symbol: "arrow.triangle.2.circlepath") {
                    showingMatches = true
                }
            }
            if kind == .book, let slug = item.slug ?? item.hcID.map(String.init),
               let url = URL(string: "https://hardcover.app/books/\(slug)") {
                Link(destination: url) {
                    Label("Hardcover", systemImage: "arrow.up.right.square")
                        .labelStyle(.titleAndIcon)
                }
                .buttonStyle(.mqChip)
            }
            if kind == .manga, let id = item.id,
               let url = URL(string: "https://anilist.co/manga/\(id)") {
                Link(destination: url) {
                    Label("AniList", systemImage: "arrow.up.right.square")
                        .labelStyle(.titleAndIcon)
                }
                .buttonStyle(.mqChip)
            }
            if detail.tracked {
                ChipButton(title: "Remove", symbol: "trash", isDestructive: true) {
                    confirmingRemove = true
                }
            }
        }
        .padding(.horizontal, MQ.gutter)

        if detail.tracked, let id = item.id {
            ReviewsSection(itemType: kind.rawValue, itemID: id, subject: "this")
        }
    }

    private func logLine(_ entry: ReadingSession) -> String {
        var parts: [String] = []
        if entry.isTimed { parts.append("\(entry.minutes) min") }
        // A book without a page count: Folio's fractions are the only positions there are.
        if total == nil, let end = entry.endFraction {
            parts.append("\(Int(((entry.startFraction ?? 0) * 100).rounded()))% → \(Int((end * 100).rounded()))%")
            return parts.joined(separator: " · ")
        }
        parts.append(entry.from == entry.to
                     ? "at \(entry.to)"
                     : "\(entry.from) → \(entry.to)")
        return parts.joined(separator: " · ")
    }

    // MARK: - Actions

    private func load() async {
        guard let client = session.client else { return }
        let path = isHardcoverPreview ? "book/hc/\(itemID)" : "\(kind.path)/\(itemID)"
        do {
            detail = try await client.get(path, as: ReadingDetail.self)
            error = nil
        } catch let failure as APIError {
            if detail == nil { error = failure.errorDescription }
        } catch {
            if detail == nil { self.error = error.localizedDescription }
        }
        await loadLive()
    }

    /// Sessions outlive the app — whatever's running server-side is the truth.
    private func loadLive() async {
        guard let client = session.client, detail?.tracked == true, let id = item?.id else {
            live = nil
            return
        }
        guard let response = try? await client.get("reading/active", as: ActiveSessionsResponse.self)
        else { return }
        live = response.sessions.first { $0.kind == kind.rawValue && $0.itemID == id }
    }

    private func save(_ request: ReadingStateRequest) async {
        guard let client = session.client, let id = item?.id else { return }
        failure = nil
        do {
            try await client.post("\(kind.path)/\(id)/state", body: request, as: Empty.self)
        } catch {
            failure = error.localizedDescription
        }
        await load()
    }

    private func setState(_ newValue: ReadingState) async {
        var request = ReadingStateRequest(state: newValue)
        if newValue == .finished, let total { request.progress = total }
        await save(request)
    }

    private func step(_ delta: Int) async {
        let current = state?.progress ?? 0
        let step: Int
        switch mode {
        case .pct:
            step = max(1, (total ?? 100) / 100)
        case .chapters where kind == .book:
            guard let pages = item?.pages, let chapters = item?.chapters, chapters > 0 else {
                await save(ReadingStateRequest(progress: max(0, current + delta)))
                return
            }
            let nextChapter = max(0, Int((Double(current) / Double(pages) * Double(chapters)).rounded()) + delta)
            let asPages = min(pages, Int((Double(min(chapters, nextChapter)) / Double(chapters) * Double(pages)).rounded()))
            await save(ReadingStateRequest(progress: max(0, asPages)))
            return
        default:
            step = 1
        }
        let next = max(0, min(total ?? .max, current + delta * step))
        await save(ReadingStateRequest(progress: next))
    }

    private func startSession() async {
        guard let client = session.client, let id = item?.id else { return }
        busy = true
        defer { busy = false }
        failure = nil
        do {
            try await client.post("\(kind.path)/\(id)/session/start", as: SessionStartResponse.self)
        } catch {
            failure = error.localizedDescription
        }
        await load()
    }

    private func add(_ state: ReadingState) async {
        guard let client = session.client, let item else { return }
        failure = nil
        do {
            if kind == .book, let hcID = item.hcID {
                let request = AddBookRequest(
                    from: BookSearchResult(hcID: hcID, title: item.title, author: item.author,
                                           year: item.year, pages: item.pages, cover: item.cover,
                                           series: item.series, seriesPos: item.seriesPos,
                                           communityRating: item.communityRating, ratingsCount: nil,
                                           genres: item.genres, desc: item.desc, slug: item.slug),
                    state: state)
                try await client.post("books/add", body: request, as: AddedResponse.self)
            } else if kind == .manga, let id = item.id {
                try await client.post("manga/add",
                                      body: AddMangaRequest(id: id, state: state),
                                      as: AddedResponse.self)
            }
        } catch {
            failure = error.localizedDescription
        }
        await load()
    }

    private func removeFromShelf() async {
        guard let client = session.client, let id = item?.id else { return }
        failure = nil
        do {
            // The server drops a running session along with the title.
            try await client.post("\(kind.path)/\(id)/state",
                                  body: ReadingStateRequest.remove, as: Empty.self)
        } catch {
            failure = error.localizedDescription
            return
        }
        live = nil
        dismiss()
    }
}

/// A book's authors as links — each name opens everything by that author. A
/// comma-separated byline is several people, so each gets its own link.
private struct AuthorLinks: View {
    let author: String

    private var names: [String] {
        author.split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
    }

    var body: some View {
        FlowLayout(spacing: 0, lineSpacing: 3) {
            ForEach(Array(names.enumerated()), id: \.offset) { index, name in
                NavigationLink(value: Navigator.Route.bookBrowse(by: "author", name: name)) {
                    Text(name + (index < names.count - 1 ? ",\u{00A0}" : ""))
                        .font(.mqSub)
                        .foregroundStyle(Color.mqBrass)
                        .underline(color: Color.mqBrassDim)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(name)
                .accessibilityHint("Shows everything by \(name)")
            }
        }
    }
}

/// The book's series as a door: the series mark, the name, and where this book
/// falls in it.
private struct SeriesChip: View {
    let series: String
    let position: String?

    var body: some View {
        NavigationLink(value: Navigator.Route.bookBrowse(by: "series", name: series)) {
            HStack(spacing: 6) {
                SeriesGlyph()
                    .stroke(Color.mqBrass, style: StrokeStyle(lineWidth: 1.4, lineJoin: .round))
                    .frame(width: 14, height: 14)
                Text(series)
                    .font(MarqueeFont.body(12, .semibold, relativeTo: .caption))
                    .foregroundStyle(Color.mqInk)
                    .lineLimit(1)
                if let position {
                    Text(position)
                        .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
                        .foregroundStyle(Color.mqBrass)
                        .monospacedDigit()
                }
                Image(systemName: "chevron.right")
                    .font(.system(size: 9, weight: .bold))
                    .foregroundStyle(Color.mqInkMuted)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 5)
            .background(Color.mqPanel, in: .capsule)
            .overlay(Capsule().strokeBorder(Color.mqHairlineBold, lineWidth: 1))
            .contentShape(.capsule)
        }
        .buttonStyle(.plain)
        .accessibilityLabel("Series: \(series)\(position.map { ", book \($0.dropFirst())" } ?? "")")
        .accessibilityHint("Shows the whole series")
    }
}

/// Tap a chapter to say you've read up to there. Tapping the one you're on undoes it.
private struct ChapterList: View {
    let chapters: Int
    let titles: [Int: String]
    let current: Int
    let markTo: (Int) async -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("Chapters · \(chapters)").mqEyebrowStyle()
                Spacer()
                Text("tap to mark read up to there")
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
            }
            .padding(.horizontal, MQ.gutter)

            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: 0) {
                        ForEach(1...max(1, chapters), id: \.self) { number in
                            let read = number <= current
                            Button {
                                Task { await markTo(number == current ? number - 1 : number) }
                            } label: {
                                HStack(spacing: 10) {
                                    Text("\(number)")
                                        .font(.mqNumeric)
                                        .foregroundStyle(read ? Color.mqBrass : Color.mqInkMuted)
                                        .monospacedDigit()
                                        .frame(width: 34, alignment: .trailing)
                                    Text(titles[number] ?? "Chapter \(number)")
                                        .font(.mqSub)
                                        .foregroundStyle(read ? Color.mqInkMuted : Color.mqInk)
                                        .lineLimit(1)
                                    Spacer(minLength: 6)
                                    if read {
                                        Image(systemName: "checkmark")
                                            .font(.system(size: 12, weight: .bold))
                                            .foregroundStyle(Color.mqBrass)
                                    }
                                }
                                .padding(.horizontal, 12)
                                .padding(.vertical, 9)
                            }
                            .buttonStyle(.plain)
                            .id(number)
                            .accessibilityLabel("Chapter \(number)\(read ? ", read" : "")")
                        }
                    }
                }
                .frame(maxHeight: 280)
                .mqPanel()
                .padding(.horizontal, MQ.gutter)
                .onAppear { proxy.scrollTo(max(1, current), anchor: .center) }
            }
        }
    }
}

/// Correct a bad automatic match — the picker behind "Wrong book?".
private struct RematchSheet: View {
    let bookID: Int
    let onDone: () async -> Void

    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss
    @State private var matches: BookMatchesResponse?
    @State private var loadError: String?
    /// Why the picked match didn't take.
    @State private var failure: String?

    var body: some View {
        NavigationStack {
            MarqueeScreen {
                ScrollView {
                    VStack(spacing: 10) {
                        Text("Your progress, dates and reviews stay put.")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkMuted)
                            .frame(maxWidth: .infinity, alignment: .leading)

                        ForEach(matches?.results ?? []) { candidate in
                            Button { Task { await pick(candidate) } } label: {
                                HStack(spacing: 11) {
                                    CoverArt(url: candidate.cover, radius: 6).frame(width: 44)
                                    VStack(alignment: .leading, spacing: 2) {
                                        Text(candidate.displayTitle)
                                            .font(MarqueeFont.body(14, .semibold, relativeTo: .subheadline))
                                            .foregroundStyle(Color.mqInk)
                                            .multilineTextAlignment(.leading)
                                        Text([candidate.author, candidate.year?.text,
                                              candidate.pages.map { "\($0)p" }]
                                                .compactMap { $0 }.filter { !$0.isEmpty }
                                                .joined(separator: " · "))
                                            .font(.mqCaption)
                                            .foregroundStyle(Color.mqInkMuted)
                                    }
                                    Spacer(minLength: 4)
                                    if candidate.hcID == matches?.current {
                                        Image(systemName: "checkmark")
                                            .foregroundStyle(Color.mqBrass)
                                    }
                                }
                                .padding(11)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .mqPanel()
                            }
                            .buttonStyle(.plain)
                        }

                        if let loadError {
                            LoadFailure(message: loadError) { await load() }
                        } else if matches == nil {
                            ProgressView().tint(Color.mqBrass).padding(.top, 30)
                        } else if matches?.results.isEmpty == true {
                            EmptyLine("No other editions found.")
                        }
                    }
                    .padding(MQ.gutter)
                }
            }
            .navigationTitle("Which book is it?")
            .navigationBarTitleDisplayMode(.inline)
            .failureBanner($failure)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
            }
        }
        .presentationBackground(Color.mqGround)
        .task { await load() }
    }

    private func load() async {
        guard let client = session.client else { return }
        loadError = nil
        do {
            matches = try await client.get("book/\(bookID)/matches", as: BookMatchesResponse.self)
        } catch {
            if !Task.isCancelled { loadError = error.localizedDescription }
        }
    }

    private func pick(_ candidate: BookSearchResult) async {
        guard let client = session.client else { return }
        failure = nil
        do {
            try await client.post("book/\(bookID)/rematch",
                                  body: RematchRequest(hcID: candidate.hcID), as: Empty.self)
        } catch {
            failure = error.localizedDescription
            return
        }
        await onDone()
        dismiss()
    }
}

/// Edit or delete one row of the reading log — here and on the stats page.
struct SessionEditorSheet: View {
    let entry: ReadingSession
    let kind: ReadingKind
    let mode: ProgressMode
    let total: Int?
    let chapters: Int?
    let pages: Int?
    let onDone: () async -> Void

    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss
    @State private var date = Date()
    @State private var minutes = 0
    @State private var from = 0
    @State private var to = 0
    @State private var failure: String?

    var body: some View {
        NavigationStack {
            Form {
                if let failure {
                    Section {
                        Label(failure, systemImage: "exclamationmark.triangle")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqVelvet)
                    }
                }
                DatePicker("Date", selection: $date, in: ...Date(), displayedComponents: .date)
                Stepper("Minutes: \(minutes)", value: $minutes, in: 0...600, step: 5)
                HStack {
                    Text("From")
                    Spacer()
                    TextField("0", value: $from, format: .number)
                        .keyboardType(.numberPad)
                        .multilineTextAlignment(.trailing)
                        .frame(width: 80)
                }
                HStack {
                    Text("To")
                    Spacer()
                    TextField("0", value: $to, format: .number)
                        .keyboardType(.numberPad)
                        .multilineTextAlignment(.trailing)
                        .frame(width: 80)
                }
                Section {
                    Button("Delete this entry", role: .destructive) {
                        Task { await save(delete: true) }
                    }
                }
            }
            .scrollContentBackground(.hidden)
            .background(Color.mqGround)
            .navigationTitle("Edit log entry")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") { Task { await save(delete: false) } }.fontWeight(.bold)
                }
            }
        }
        .presentationBackground(Color.mqGround)
        .onAppear {
            date = MQTime.date(from: entry.date) ?? Date()
            minutes = entry.minutes
            from = entry.from
            to = entry.to
        }
    }

    private func save(delete: Bool) async {
        guard let client = session.client else { return }
        let request = delete
            ? EditSessionRequest(delete: true)
            : EditSessionRequest(date: MQTime.today(date), minutes: minutes,
                                 // Only send a field the user actually changed, so
                                 // display rounding can't shift a stored value.
                                 from: from == entry.from ? entry.from : from,
                                 to: to == entry.to ? entry.to : to)
        failure = nil
        do {
            try await client.post("reading/session/\(entry.id)", body: request, as: Empty.self)
        } catch {
            failure = error.localizedDescription
            return
        }
        await onDone()
        dismiss()
    }
}
