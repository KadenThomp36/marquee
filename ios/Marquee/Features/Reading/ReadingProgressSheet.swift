import SwiftUI

/// What the sheet did, so the screen behind it can update in place.
enum ReadingProgressOutcome {
    case progress(Int)
    /// Another unit, saved as it was picked. The sheet stays open.
    case unit(ProgressMode)
    case finished(Int)
    case sessionEnded(Int)
    case discarded
}

/// "Where did you get to?" — one sheet for every way progress gets logged: from the
/// detail page, a shelf card, Home's Continue reading rail, or the end of a session.
///
/// A big readout in the unit you track the title in, the switch for that unit, a track
/// to drag, chips for the common jumps, and the number itself to tap for an exact position. Finishing is a
/// separate, deliberate button that only appears once you're at the end — one tap
/// never finishes a book. Ending a session shows that session's own numbers above
/// Save, and discarding one asks first.
struct ReadingProgressSheet: View {
    /// The title, in the unit picked here if one was.
    @State private var target: ReadingProgressTarget
    private let onSaved: (ReadingProgressOutcome) async -> Void

    @Environment(Session.self) private var appSession
    @Environment(\.dismiss) private var dismiss
    /// Where the track is, in the unit shown.
    @State private var position: Int
    /// The same place as the server stores it, when that's known exactly. Another unit is a
    /// new way to show it, so switching mustn't round it.
    @State private var exact: Int
    /// The last unit still being saved. The next one waits, or they could land out of order.
    @State private var savingUnit: Task<Void, Never>?
    @State private var typing = false
    /// What's been typed so far. Starts empty: digits added to the number already there turn
    /// "433" into 410433, which the end of the book then cuts to finished.
    @State private var typed: Int?
    @FocusState private var fieldFocused: Bool
    @State private var busy = false
    @State private var failure: String?
    @State private var confirmingDiscard = false
    @State private var summary: String?
    @State private var savedTick = 0

    init(target: ReadingProgressTarget,
         onSaved: @escaping (ReadingProgressOutcome) async -> Void) {
        _target = State(initialValue: target)
        _position = State(initialValue: target.display(target.progress))
        _exact = State(initialValue: target.progress)
        self.onSaved = onSaved
    }

    private var upper: Int? { target.displayTotal }
    private var isLive: Bool { target.live != nil }
    private var reachedEnd: Bool {
        guard let upper, target.canonicalTotal != nil else { return false }
        return position >= upper
    }
    /// "Finished it, right here": a book you moved to a page past halfway but short of
    /// the end. Finishing there says the rest is back matter (saved as its story end).
    private var canFinishHere: Bool {
        guard target.kind == .book, !reachedEnd, let upper, upper > 0, target.canonicalTotal != nil
        else { return false }
        return storedPosition != target.progress && position * 2 >= upper
    }
    /// Close to the last page of a book that doesn't know where its story ends: the
    /// story may well be over already.
    private var nearEnd: Bool {
        guard target.kind == .book, !target.endKnown, !reachedEnd, let upper, upper > 0 else { return false }
        return Double(position) >= Double(upper) * 0.85
    }

    var body: some View {
        NavigationStack {
            MarqueeScreen {
                ScrollView {
                    VStack(alignment: .leading, spacing: 13) {
                        if let summary {
                            summaryView(summary)
                        } else {
                            if isLive { sessionStrip }
                            readout
                            if target.availableModes.count > 1 { unitPicker }
                            track
                            chips
                            if let failure {
                                Label(failure, systemImage: "exclamationmark.triangle")
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqVelvet)
                            }
                            actions
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(MQ.gutter)
                }
            }
            .navigationTitle(isLive ? "End session" : "Progress")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                // Number pads have no return key; this is the way out of typing.
                ToolbarItem(placement: .keyboard) {
                    Button("Done") {
                        typing = false
                        fieldFocused = false
                    }
                }
            }
        }
        .presentationDetents([.medium, .large])
        .presentationDragIndicator(.visible)
        .presentationBackground(Color.mqGround)
        .sensoryFeedback(.selection, trigger: tickKey)
        .sensoryFeedback(.success, trigger: savedTick)
        .confirmationDialog("Discard this session?", isPresented: $confirmingDiscard,
                            titleVisibility: .visible) {
            Button("Discard session", role: .destructive) { Task { await discard() } }
            Button("Keep it running", role: .cancel) {}
        } message: {
            Text("Nothing from it will be logged, and your progress stays where it was.")
        }
        .onChange(of: position) { _, new in
            let clamped = clamp(new)
            if clamped != new { position = clamped }
        }
    }

    // MARK: - Pieces

    private var readout: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(target.title)
                .font(MarqueeFont.body(15, .bold, relativeTo: .headline))
                .foregroundStyle(Color.mqInkSoft)
                .lineLimit(2)

            HStack(alignment: .firstTextBaseline, spacing: 8) {
                if typing {
                    TextField("\(position)", value: $typed, format: .number.grouping(.never))
                        .keyboardType(.numberPad)
                        .focused($fieldFocused)
                        .font(MarqueeFont.body(44, .bold, relativeTo: .largeTitle))
                        .foregroundStyle(Color.mqInk)
                        .frame(maxWidth: 170)
                        .onSubmit { typing = false }
                        .onChange(of: typed) { _, new in
                            if let new { position = clamp(new) }
                        }
                        .accessibilityLabel("Position")
                } else {
                    Button {
                        typed = nil
                        typing = true
                        fieldFocused = true
                    } label: {
                        Text(verbatim: target.mode == .pct ? "\(position)%" : "\(position)")
                            .font(MarqueeFont.body(44, .bold, relativeTo: .largeTitle))
                            .foregroundStyle(Color.mqInk)
                            .monospacedDigit()
                            .contentTransition(.numericText(value: Double(position)))
                            .animation(.snappy(duration: 0.2), value: position)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("Position, \(target.positionLabel(position))")
                    .accessibilityHint("Type an exact position")
                }
                Text(caption)
                    .font(.mqSub)
                    .foregroundStyle(Color.mqInkMuted)
                    .lineLimit(2)
            }

            if let chapterTitle {
                Text(chapterTitle)
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqBrass)
                    .lineLimit(1)
            }
        }
    }

    private var unitPicker: some View {
        Picker("Count in", selection: Binding(get: { target.mode }, set: { choose($0) })) {
            ForEach(target.availableModes, id: \.self) { mode in
                switch mode {
                case .pages: Text("Pages").tag(mode)
                case .pct: Text("%").accessibilityLabel("Percent").tag(mode)
                case .chapters: Text("Chapters").tag(mode)
                }
            }
        }
        .pickerStyle(.segmented)
    }

    private var caption: String {
        switch target.mode {
        case .pct:
            let unit = target.kind == .book ? "page" : "chapter"
            return target.canonicalTotal.map { "\(unit) \(storedPosition) of \($0)" } ?? ""
        case .chapters:
            guard let upper else { return target.unitName(position) }
            if target.kind == .book { return "of \(upper) chapters, page \(storedPosition)" }
            return "of \(upper) chapters"
        case .pages:
            if target.endKnown, let upper { return "of \(upper) pages of story" }
            return upper.map { "of \($0) pages" } ?? "pages"
        }
    }

    private var chapterTitle: String? {
        guard target.mode == .chapters, position > 0 else { return nil }
        guard let title = target.chapterTitles[position], !title.isEmpty else { return nil }
        return title
    }

    @ViewBuilder
    private var track: some View {
        if let upper, upper > 0 {
            VStack(alignment: .leading, spacing: 6) {
                Slider(value: Binding(get: { Double(position) },
                                      set: { position = Int($0.rounded()) }),
                       in: 0...Double(upper), step: 1)
                    .tint(Color.mqBrass)
                    .accessibilityLabel("Progress")
                    .accessibilityValue("\(target.positionLabel(position)) of \(upper)")
                HStack {
                    Text("0")
                    Spacer()
                    if let mark = sessionStartDisplay, isLive {
                        Text("Started at \(target.positionLabel(mark))")
                        Spacer()
                    }
                    Text(verbatim: target.mode == .pct ? "100%" : "\(upper)")
                }
                .font(.mqCaption)
                .foregroundStyle(Color.mqInkMuted)
                .monospacedDigit()
            }
        }
    }

    private var increments: [Int] {
        switch target.mode {
        case .pages: [1, 10, 25, 50]
        case .chapters: [1, 3, 5]
        case .pct: [1, 5, 10]
        }
    }

    private var chips: some View {
        ChipRow {
            Button { nudge(-1) } label: {
                Image(systemName: "minus").frame(minWidth: 18)
            }
            .buttonStyle(.mqChip)
            .accessibilityLabel("Back one \(target.unitName(1))")

            ForEach(increments, id: \.self) { step in
                Button { nudge(step) } label: {
                    Text("+\(step)").monospacedDigit()
                }
                .buttonStyle(.mqChip)
                .accessibilityLabel("Forward \(step) \(target.unitName(step))")
            }
        }
    }

    @ViewBuilder
    private var sessionStrip: some View {
        if let live = target.live, let started = MQTime.date(from: live.startedAt) {
            HStack(alignment: .top, spacing: 18) {
                stat("Reading for") {
                    Text(started, style: .timer)
                }
                stat("This session") {
                    Text(gainedText)
                }
                if let pace = paceText(since: started) {
                    stat("Pace") { Text(pace) }
                }
            }
            .padding(12)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(Color.mqBrassSoft, in: .rect(cornerRadius: MQ.radiusSmall))
        }
    }

    private func stat<Value: View>(_ label: String, @ViewBuilder value: () -> Value) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(label).mqLabelStyle()
            value()
                .font(MarqueeFont.body(17, .bold, relativeTo: .headline))
                .foregroundStyle(Color.mqInk)
                .monospacedDigit()
        }
        .accessibilityElement(children: .combine)
    }

    @ViewBuilder
    private var actions: some View {
        VStack(spacing: 10) {
            Button {
                Task { await save() }
            } label: {
                Text(isLive ? "Save session" : "Save")
            }
            .buttonStyle(.mqPrimary)
            .disabled(busy)

            if reachedEnd {
                Button {
                    Task { await finish() }
                } label: {
                    Label("Finished it", systemImage: "checkmark.seal")
                        .labelStyle(.titleAndIcon)
                }
                .buttonStyle(.mqChip(on: true))
                .disabled(busy)
                .frame(maxWidth: .infinity)
            } else if canFinishHere {
                VStack(spacing: 4) {
                    Button {
                        Task { await finish(here: true) }
                    } label: {
                        Label("Finished, the story ended here", systemImage: "checkmark.seal")
                            .labelStyle(.titleAndIcon)
                    }
                    .buttonStyle(.mqChip(on: nearEnd))
                    .disabled(busy)
                    .accessibilityHint("Marks the book finished on this page; the pages after it count as back matter")
                    if nearEnd {
                        Text("The rest is often acknowledgments, notes and an index.")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkMuted)
                    }
                }
                .frame(maxWidth: .infinity)
            }

            if isLive {
                Button("Discard session") { confirmingDiscard = true }
                    .buttonStyle(.mqQuiet)
                    .disabled(busy)
                    .frame(maxWidth: .infinity)
            }
        }
    }

    private func summaryView(_ text: String) -> some View {
        VStack(spacing: 12) {
            Image(systemName: "checkmark.circle.fill")
                .font(.system(size: 46))
                .foregroundStyle(Color.mqBrass)
                .symbolEffect(.bounce, value: savedTick)
            Text(text)
                .font(MarqueeFont.body(17, .bold, relativeTo: .headline))
                .foregroundStyle(Color.mqInk)
                .multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 40)
        .accessibilityElement(children: .combine)
    }

    // MARK: - Session numbers

    private var sessionStartDisplay: Int? {
        guard let live = target.live else { return nil }
        return target.display(live.startPos ?? target.progress)
    }

    private var gained: Int {
        max(0, position - (sessionStartDisplay ?? position))
    }

    private var gainedText: String {
        target.mode == .pct ? "+\(gained)%" : "+\(gained) \(target.unitName(gained))"
    }

    private func paceText(since started: Date) -> String? {
        let minutes = Date().timeIntervalSince(started) / 60
        guard minutes >= 3, gained > 0 else { return nil }
        let perHour = Double(gained) / minutes * 60
        let unit: String
        switch target.mode {
        case .pct: unit = "%/hr"
        case .chapters: unit = "ch/hr"
        case .pages: unit = "p/hr"
        }
        return "~\(Int(perHour.rounded())) \(unit)"
    }

    /// Haptic ticks that scale with the unit: one per chapter, but one per few pages
    /// rather than a buzz for every page of a 600-page book.
    private var tickKey: Int {
        switch target.mode {
        case .chapters: return position
        case .pct: return position / 5
        case .pages: return position / max(1, (upper ?? 400) / 40)
        }
    }

    // MARK: - Actions

    private func clamp(_ value: Int) -> Int {
        max(0, min(upper ?? Int.max, value))
    }

    private func nudge(_ delta: Int) {
        position = clamp(position + delta)
    }

    /// Untouched means untouched: hand the stored value back so display rounding
    /// can't move it.
    private var storedPosition: Int {
        position == target.display(exact) ? exact : target.stored(position)
    }

    /// Counts this title in another unit from now on, here and everywhere else. Saved at
    /// once: it's how the title is shown, not part of the progress Save sends.
    private func choose(_ mode: ProgressMode) {
        guard mode != target.mode, let client = appSession.client else { return }
        typing = false
        fieldFocused = false
        failure = nil
        exact = storedPosition
        target.rawMode = mode.rawValue
        position = target.display(exact)
        let path = "\(target.kind.path)/\(target.itemID)/state"
        let previous = savingUnit
        savingUnit = Task {
            await previous?.value
            do {
                try await client.post(path, body: ReadingStateRequest(mode: mode), as: Empty.self)
                await onSaved(.unit(mode))
            } catch {
                failure = "Couldn't save the unit, so it goes back when you close this."
            }
        }
    }

    private func save() async {
        guard !busy, let client = appSession.client else { return }
        busy = true
        defer { busy = false }
        failure = nil
        let pos = storedPosition
        let path = "\(target.kind.path)/\(target.itemID)"

        if isLive {
            do {
                try await client.post("\(path)/session/end",
                                      body: EndSessionRequest(pos: pos), as: Empty.self)
            } catch {
                // Never "nice session" for one that didn't save.
                failure = "Couldn't save the session, so it's still running. Try again in a moment."
                return
            }
            savedTick += 1
            withAnimation(.snappy) { summary = sessionSummary }
            await onSaved(.sessionEnded(pos))
            try? await Task.sleep(for: .seconds(1.6))
            dismiss()
            return
        }

        guard pos != target.progress else {
            dismiss()
            return
        }
        if let refusal = await appSession.deliver(
            .readingProgress(kind: target.kind.path, itemID: target.itemID, progress: pos)).refusal {
            failure = refusal
            return
        }
        savedTick += 1
        dismiss()
        await onSaved(.progress(pos))
    }

    /// Finish at the end — or, `here`, at the page you moved to, which also tells the
    /// server the story ends there (the pages after it are back matter).
    private func finish(here: Bool = false) async {
        guard let client = appSession.client, let end = target.canonicalTotal else { return }
        let total = here ? storedPosition : end
        busy = true
        defer { busy = false }
        failure = nil
        let path = "\(target.kind.path)/\(target.itemID)"

        if isLive {
            do {
                try await client.post("\(path)/session/end",
                                      body: EndSessionRequest(pos: total), as: Empty.self)
            } catch {
                failure = "Couldn't save the session, so it's still running. Try again in a moment."
                return
            }
        }
        do {
            var request = ReadingStateRequest(state: .finished, progress: total)
            if here { request.endPage = total }
            try await client.post("\(path)/state", body: request, as: Empty.self)
        } catch {
            if here {
                OfflineStore.shared.enqueue(PendingWrite(.storyEnd(bookID: target.itemID, page: total)))
            }
            OfflineStore.shared.enqueue(PendingWrite(
                .readingProgress(kind: target.kind.path, itemID: target.itemID, progress: total)))
            OfflineStore.shared.enqueue(PendingWrite(
                .readingState(kind: target.kind.path, itemID: target.itemID, state: "finished")))
        }
        savedTick += 1
        withAnimation(.snappy) { summary = "Finished \(target.title)." }
        await onSaved(.finished(total))
        try? await Task.sleep(for: .seconds(1.4))
        dismiss()
    }

    private func discard() async {
        guard let client = appSession.client else { return }
        busy = true
        defer { busy = false }
        failure = nil
        do {
            try await client.post("\(target.kind.path)/\(target.itemID)/session/end",
                                  body: EndSessionRequest(discard: true), as: Empty.self)
        } catch {
            failure = "Couldn't discard the session. Try again in a moment."
            return
        }
        dismiss()
        await onSaved(.discarded)
    }

    private var sessionSummary: String {
        var parts: [String] = []
        if gained > 0 { parts.append(gainedText) }
        if let live = target.live, let started = MQTime.date(from: live.startedAt) {
            let minutes = max(1, Int(Date().timeIntervalSince(started) / 60))
            parts.append("in \(MQTime.clock(minutes: minutes))")
        }
        let detail = parts.joined(separator: " ")
        return detail.isEmpty ? "Session saved" : detail
    }
}
