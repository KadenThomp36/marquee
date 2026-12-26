import SwiftUI

/// The Up Next rail, and the one piece of this app that had to be ported exactly.
///
/// It is a single horizontal scroll view holding two things: everything you've
/// already watched, laid out oldest-to-newest off-screen to the *left*, and the
/// queue itself starting at the gutter. On load it parks so the first queue card sits
/// where your thumb is; scroll left and you fall backwards through Today, Yesterday,
/// This week, Last month, each capped by a vertical divider naming it.
struct UpNextRail: View {
    let upNext: [ShowCard]
    let recent: [WatchEntry]
    let onPunch: (ShowCard) async -> Void
    /// Handed up to the screen, which flies the ticket above everything.
    let onLift: (PunchFlight) -> Void

    @Environment(\.mqRailWidth) private var rail
    @State private var anchor: RailEntry.ID?
    @State private var hasParked = false
    /// Where `park()` just sent the rail, until the anchor reports it.
    @State private var parkingOn: RailEntry.ID?
    /// Whether the rail is where the app put it, at the front of the queue. Only a finger
    /// changes it. The page is resized behind your back when the phone folds or iOS takes
    /// its app-switcher picture, and the rail drifts back into history when that happens.
    @State private var isAtQueue = true
    @Environment(\.scenePhase) private var scenePhase
    /// Bumped each time the rail comes to rest on a date barrier.
    @State private var barrierTicks = 0

    var body: some View {
        ScrollView(.horizontal) {
            // A plain HStack, deliberately. This rail is a few dozen fixed-size
            // cards, so laziness buys nothing — and under iOS 26, a lazy stack
            // wrapped in viewAligned + scrollPosition could fall into an endless
            // placement loop after a drag (anchor translation nudges content,
            // placements invalidate, the graph re-runs, the main thread never
            // returns). Sampled twice, the storm was entirely inside
            // LazySubviewPlacements; a static stack has none of that machinery.
            HStack(alignment: .center, spacing: MQ.railGap) {
                ForEach(entries) { entry in
                    switch entry {
                    case .past(let watch):
                        WatchedMiniCard(entry: watch, showsWho: false, isPast: true)
                    case .divider(let label, _):
                        DayDivider(label: label)
                    case .next(let show):
                        PunchCard(show: show, onPunch: onPunch, onLift: onLift)
                            .frame(width: MQ.showCardWidth,
                                   height: MQ.showCardWidth / MQ.posterAspect)
                    }
                }
            }
            .padding(.vertical, MQ.railShadowRoom)
            .scrollTargetLayout()
        }
        .accessibilityIdentifier("rail.upnext")
        .contentMargins(.horizontal, MQ.gutter, for: .scrollContent)
        .scrollIndicators(.hidden)
        // The system's own snapping, rather than a hand-rolled target behaviour. It
        // is the documented partner of scrollTargetLayout and scrollPosition, which
        // this rail already had; a custom one fought scrollPosition every frame and
        // locked the rail up. Every entry becomes a place the rail can rest, so it
        // always settles tidily — and the date dividers are entries too, which is
        // what gives the barriers their catch.
        .scrollTargetBehavior(.viewAligned)
        // History scrolls up into the leading margin, which left a card sliced off
        // square against the screen edge. Fading it there reads as "there's more
        // behind you" instead of as a clipping bug.
        //
        // A mask clips to the rail's own frame, which ends at the content column. On
        // the Duo that's the tab rail's edge, so the mask runs on under the tab rail
        // too. Otherwise the cards would stop in a hard line there instead of
        // scrolling under it like every other rail.
        .mask {
            LinearGradient(stops: [.init(color: .clear, location: 0),
                                   .init(color: .black, location: 0.05),
                                   .init(color: .black, location: 1)],
                           startPoint: .leading, endPoint: .trailing)
                .underTabRail(rail)
        }
        .padding(.vertical, -MQ.railShadowRoom)
        .scrollPosition(id: $anchor, anchor: .leading)
        // Resting on a barrier is the crossing. No offsets, no arithmetic: the rail
        // tells us what it settled on, and only barriers are worth a knock. Parking
        // isn't one: nobody touched the rail.
        .onChange(of: anchor) { _, settled in
            let parked = settled == parkingOn
            parkingOn = nil
            guard !parked, let settled, isBarrier(settled) else { return }
            barrierTicks += 1
        }
        .sensoryFeedback(.impact(flexibility: .rigid, intensity: 0.85), trigger: barrierTicks)
        .onAppear(perform: park)
        .onScrollPhaseChange { old, new in
            guard new == .idle, old == .interacting || old == .decelerating else { return }
            isAtQueue = anchor == firstQueueID
        }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active { returnToQueue() }
        }
        .onGeometryChange(for: CGFloat.self) { $0.size.width } action: { _ in returnToQueue() }
        // The rail can appear with history and no queue yet, which leaves nothing to
        // park on. Try again when the entries change.
        .onChange(of: entries.count) { _, _ in park() }
        .onChange(of: upNext.first?.id) { _, _ in
            // The first card changing means one was crossed off — re-park so the
            // queue stays under your thumb instead of drifting.
            hasParked = false
            isAtQueue = true
            park()
        }
    }

    /// Put the rail back where it was left, if that was the front of the queue. By way of
    /// nothing, since the position may still name the right card from the wrong place.
    private func returnToQueue() {
        guard hasParked, isAtQueue, let first = firstQueueID else { return }
        anchor = nil
        Task {
            parkingOn = first
            anchor = first
        }
    }

    /// The queue's first card and every date divider. Leaving Up Next is the first
    /// of these; the rest are the days receding behind it.
    private func isBarrier(_ id: RailEntry.ID) -> Bool {
        id.hasPrefix("div:") || id == firstQueueID
    }

    private var firstQueueID: RailEntry.ID? {
        entries.first(where: { if case .next = $0 { true } else { false } })?.id
    }

    /// Park on the first queue card, so history starts off-screen to the left.
    private func park() {
        guard !hasParked else { return }
        guard let first = firstQueueID else { return }
        hasParked = true
        guard anchor != first else { return }
        parkingOn = first
        anchor = first
    }

    /// Past watches oldest-first with a divider closing each bucket on its right,
    /// then the queue.
    private var entries: [RailEntry] {
        var out: [RailEntry] = []

        // `recent` arrives newest first; walk it into consecutive same-bucket runs.
        var buckets: [(label: String, items: [WatchEntry])] = []
        for watch in recent {
            let label = MQTime.bucketLabel(watch.watchedAt)
            if buckets.last?.label == label {
                buckets[buckets.count - 1].items.append(watch)
            } else {
                buckets.append((label, [watch]))
            }
        }

        for (index, bucket) in buckets.reversed().enumerated() {
            out.append(contentsOf: bucket.items.reversed().map(RailEntry.past))
            out.append(.divider(bucket.label, index))
        }
        out.append(contentsOf: upNext.map(RailEntry.next))
        return out
    }
}

/// The card's face at the instant it was punched.
struct PunchedCardValues {
    let poster: String?
    let title: String
    let episodeLine: String
    let subline: String?
    let progress: Double
}

enum RailEntry: Identifiable, Hashable {
    case past(WatchEntry)
    case divider(String, Int)
    case next(ShowCard)

    var id: String {
        switch self {
        case .past(let watch): "past:\(watch.id)"
        case .divider(let label, let index): "div:\(index):\(label)"
        case .next(let show): "next:\(show.id)"
        }
    }
}

/// A rail of punch cards with no history behind it — "haven't watched in a while".
struct ShowCardRail: View {
    let shows: [ShowCard]
    let onPunch: (ShowCard) async -> Void
    let onLift: (PunchFlight) -> Void

    var body: some View {
        HorizontalRail {
            ForEach(shows) { show in
                PunchCard(show: show, onPunch: onPunch, onLift: onLift)
                    .frame(width: MQ.showCardWidth,
                           height: MQ.showCardWidth / MQ.posterAspect)
            }
        }
    }
}

// MARK: - The card

/// Poster, progress, and the one button that matters.
struct PunchCard: View {
    let show: ShowCard
    let onPunch: (ShowCard) async -> Void
    let onLift: (PunchFlight) -> Void

    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.colorScheme) private var colorScheme
    @State private var punching = false
    @State private var punched = false
    /// Where this card sits on screen, so the ticket can start exactly here.
    ///
    /// A plain box, not view state, and that is load-bearing: the rail scrolls this
    /// frame continuously, and a state write per scroll frame from every card fed a
    /// layout loop — a lazy stack nudges its anchor translation, every card's
    /// frame moves, every card writes, the graph re-runs, and the main thread never
    /// comes back. Nothing draws from this value; it's read exactly once, at the
    /// punch, so mutating the box invalidates nothing.
    private final class FrameBox { var rect: CGRect = .zero }
    @State private var frameBox = FrameBox()
    /// True while the screen is flying this card's ticket.
    @State private var lifted = false

    /// Centre of the punch button: 7pt of padding plus half of its 44pt frame.
    static let holeInset = CGSize(width: 29, height: 29)
    @Namespace private var glass

    var body: some View {
        // The poster is the card's geometry, with everything else hung off it as an
        // overlay. As ZStack siblings the art contributed no intrinsic size — it has
        // none until something proposes a width — so the *title* decided the card's
        // height, and the 2:3 art then letterboxed inside it with bars either side.
        NavigationLink(value: Navigator.Route.show(show.id)) {
            PosterArt(url: show.poster, radius: MQ.radius)
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("card.show.\(show.id)")
        .overlay { CardScrim() }
        .overlay(alignment: .bottom) {
            CardCaption(title: show.displayTitle, line: episodeLine,
                        subline: subline, progress: show.progress)
        }
        // Clip the art and its scrim, then hang the controls on top — clipping last
        // would shave the punch button against the card's rounded corner.
        .clipShape(.rect(cornerRadius: MQ.radius))
        .overlay(alignment: .topLeading) {
            if show.isEnded { EndedTag().padding(9) }
        }
        .overlay(alignment: .topTrailing) {
            if show.nextEp != nil, !lifted { punchButton.padding(7) }
        }
        .shadow(color: .black.opacity(colorScheme == .light ? 0.12 : 0.3),
                radius: colorScheme == .light ? 7 : 12,
                y: colorScheme == .light ? 3 : 6)
        // Measured against the screen rather than the rail: the ticket is flown by
        // the screen, which is the only layer nothing clips.
        .onGeometryChange(for: CGRect.self) { proxy in
            proxy.frame(in: .named(MQ.punchSpace))
        } action: { frameBox.rect = $0 }
        .sensoryFeedback(.success, trigger: punched)
        .accessibilityElement(children: .contain)
        .accessibilityLabel(accessibilityLabel)
    }

    /// Punch, lift, sail. The mark itself goes to the server in parallel — the
    /// animation is not allowed to slow down the thing you actually asked for.
    /// Hand the punch to the screen, which owns the flight, and get this card's own
    /// button out of the way for the duration.
    private func punch() async {
        guard !reduceMotion, frameBox.rect != .zero else {
            punched.toggle()
            await onPunch(show)
            punching = false
            return
        }

        lifted = true
        onLift(PunchFlight(frame: frameBox.rect,
                           values: PunchedCardValues(poster: show.poster,
                                                     title: show.displayTitle,
                                                     episodeLine: episodeLine,
                                                     subline: subline,
                                                     progress: show.progress)))

        // Sent now, and not awaited by the animation: the flight is decoration and
        // must never be the reason a mark reaches the server late.
        let mark = Task { await onPunch(show) }

        try? await Task.sleep(for: PunchTiming.total)
        lifted = false
        punched.toggle()
        // Until the mark is settled the card still shows the episode just punched.
        await mark.value
        punching = false
    }

    private var punchButton: some View {
        GlassEffectContainer {
            Button {
                guard !punching else { return }
                punching = true
                Task { await punch() }
            } label: {
                Image(systemName: "checkmark")
                    .font(.system(size: 17, weight: .bold))
                    // Dark ink, to read against the brass glass rather than the art.
                    .foregroundStyle(Color.mqBrassOnFill)
                    .frame(width: 44, height: 44)
                    .contentShape(.circle)
            }
            .buttonStyle(.plain)
            // Tinted rather than clear: over pale poster art a neutral glass circle
            // all but disappeared, and this is the one control that has to be findable.
            .glassEffect(.regular.tint(Color.mqBrassOnArt.opacity(0.78)).interactive(),
                         in: .circle)
            .glassEffectID("punch-\(show.id)", in: glass)
            .opacity(punching ? 0.45 : 1)
            .scaleEffect(punching && !reduceMotion ? 0.86 : 1)
            .animation(.spring(duration: 0.3), value: punching)
            .accessibilityLabel(show.nextEp.map { "Mark \($0.code) of \(show.displayTitle) watched" }
                                ?? "Mark watched")
        }
    }

    private var episodeLine: String {
        if let episode = show.nextEp {
            let title = episode.title.map { " \($0)" } ?? ""
            return episode.code + title
        }
        // Marked offline: only the server knows which episode comes after it.
        if show.remaining > 0 { return "Waiting to sync" }
        if let next = show.nextAir, !next.isEmpty {
            return "Returns \(MQTime.medium(next))"
        }
        return show.isEnded ? "Series complete" : "Waiting for new episodes"
    }

    private var subline: String? {
        guard show.remaining > 0 else { return nil }
        var text = "\(show.remaining) left"
        if let hours = show.hoursRemaining, hours >= 1 {
            text += hours < 10
                ? ", \(String(format: "%.1f", hours)) hrs"
                : ", \(Int(hours.rounded())) hrs"
        }
        return text
    }

    private var accessibilityLabel: String {
        [show.displayTitle, episodeLine,
         "\(show.watched) of \(show.aired) watched, \(show.percent) percent"].joined(separator: ". ")
    }
}

/// The dark foot of a card's poster, which its caption is read against.
struct CardScrim: View {
    var body: some View {
        LinearGradient(
            stops: [.init(color: .clear, location: 0.36),
                    .init(color: Color.mqScrim.opacity(0.55), location: 0.62),
                    .init(color: Color.mqScrim.opacity(0.95), location: 0.9)],
            startPoint: .top, endPoint: .bottom)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}

/// The words on a punch card. Shared with `PunchedTicket`, which has to wear the same
/// face as the card it lifts off.
struct CardCaption: View {
    let title: String
    let line: String
    let subline: String?
    let progress: Double

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(title)
                .font(MarqueeFont.body(14.5, .bold, relativeTo: .subheadline))
                .foregroundStyle(Color.mqInkOnArt)
                .lineLimit(2)

            Text(line)
                .font(MarqueeFont.body(11.5, .semibold, relativeTo: .caption))
                .foregroundStyle(Color.mqBrassOnArt)
                .lineLimit(2)

            if let subline {
                Text(subline)
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkSoftOnArt)
                    .lineLimit(1)
            }

            ProgressBar(fraction: progress, percentLabel: true, onArtwork: true)
                .padding(.top, 5)
        }
        .padding(.horizontal, 12)
        .padding(.bottom, 11)
        .frame(maxWidth: .infinity, alignment: .leading)
        .allowsHitTesting(false)
    }
}

/// The amber fill that every progress reading in the app uses.
struct ProgressBar: View {
    let fraction: Double
    var percentLabel = false
    var tint: ProgressTint = .brass
    var height: CGFloat = 6
    /// Set when the bar is drawn over poster art rather than over the page, so the
    /// percentage doesn't use a brass cut for contrast against paper.
    var onArtwork = false

    enum ProgressTint {
        case brass, complete, stopped

        var gradient: [Color] {
            switch self {
            case .brass: [.mqBrassDim, .mqBrassFill, .mqBrassBright]
            case .complete: [.mqChartViolet.opacity(0.7), .mqChartViolet]
            case .stopped: [.mqVelvet.opacity(0.7), .mqVelvet]
            }
        }
    }

    var body: some View {
        let clamped = min(max(fraction, 0), 1)
        HStack(spacing: 8) {
            GeometryReader { geometry in
                ZStack(alignment: .leading) {
                    Capsule().fill(.black.opacity(0.45))
                    Capsule()
                        .fill(LinearGradient(colors: tint.gradient,
                                             startPoint: .leading, endPoint: .trailing))
                        .frame(width: geometry.size.width * clamped)
                }
            }
            .frame(height: height)

            if percentLabel {
                Text("\(Int((clamped * 100).rounded()))%")
                    .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
                    .foregroundStyle(onArtwork ? Color.mqBrassOnArt : Color.mqBrassBright)
                    .monospacedDigit()
                    .frame(minWidth: 30, alignment: .trailing)
            }
        }
        .animation(.spring(duration: 0.55), value: fraction)
        .accessibilityHidden(true)
    }
}

struct EndedTag: View {
    var body: some View {
        Text("Ended")
        .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
        .foregroundStyle(.white.opacity(0.85))
        .padding(.horizontal, 7)
        .padding(.vertical, 3)
        .background(.ultraThinMaterial, in: .rect(cornerRadius: 7))
        .accessibilityLabel("Ended")
    }
}

/// The vertical rule that names a bucket of past watches.
struct DayDivider: View {
    let label: String

    var body: some View {
        VStack(spacing: 8) {
            Rectangle().fill(Color.mqHairline).frame(width: 1)
            Text(label)
                .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
                .foregroundStyle(Color.mqInkMuted)
                .fixedSize()
                // Rotation doesn't change a view's layout bounds, so the column has to
                // reserve the *rotated* footprint or the label spills over its neighbours.
                .rotationEffect(.degrees(90))
                .frame(width: 12, height: 92)
            Rectangle().fill(Color.mqHairline).frame(width: 1)
        }
        .frame(width: 22)
        .padding(.vertical, 6)
        .accessibilityElement()
        .accessibilityLabel(label)
        .accessibilityAddTraits(.isHeader)
    }
}

/// A small card for something already watched — yours, or a housemate's.
struct WatchedMiniCard: View {
    let entry: WatchEntry
    var showsWho = false
    var isPast = false

    @Environment(Session.self) private var session

    var body: some View {
        NavigationLink(value: destination) {
            VStack(alignment: .leading, spacing: 6) {
                PosterArt(url: entry.poster)
                    .overlay {
                        if isPast { PosterDate(date: entry.watchedAt) }
                    }
                .overlay(alignment: .topTrailing) {
                    if entry.count > 1 {
                        Text("\(entry.count)")
                            .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
                            .foregroundStyle(Color.mqBrassOnFill)
                            .padding(.horizontal, 5)
                            .padding(.vertical, 2)
                            .background(Color.mqBrassFill, in: .capsule)
                            .padding(5)
                    }
                }
                .overlay(alignment: .bottomLeading) {
                    if showsWho, let who = entry.by {
                        AvatarView(person: who, size: 20, baseURL: session.server?.baseURL)
                            .overlay(Circle().strokeBorder(Color.mqGround, lineWidth: 2))
                            .padding(5)
                    }
                }
                .clipShape(.rect(cornerRadius: MQ.radiusSmall))
                // A past watch is history, not a call to action — it recedes.
                .saturation(isPast ? 0.55 : 1)
                .opacity(isPast ? 0.78 : 1)

                Text(entry.displayTitle)
                    .font(.mqTile)
                    .foregroundStyle(isPast ? Color.mqInkSoft : Color.mqInk)
                    .lineLimit(1)

                if let code = entry.code {
                    Text(code + (entry.count > 1 ? " +\(entry.count - 1)" : ""))
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqBrassBright)
                        .lineLimit(1)
                }

                if showsWho, let who = entry.by {
                    Text("\(who.name), \(MQTime.short(entry.watchedAt))")
                        .font(MarqueeFont.body(11, .medium, relativeTo: .caption2))
                        .foregroundStyle(Color.mqInkMuted)
                        .lineLimit(1)
                }
            }
            .frame(width: MQ.watchedWidth)
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
        .accessibilityLabel(accessibilityLabel)
    }

    private var destination: Navigator.Route {
        if isPast, let season = entry.season, let number = entry.number {
            return .episode(showID: entry.showID, season: season, number: number)
        }
        return .show(entry.showID)
    }

    private var accessibilityLabel: String {
        var parts = [entry.displayTitle]
        if let code = entry.code { parts.append(code) }
        if entry.count > 1 { parts.append("\(entry.count) episodes") }
        if let who = entry.by { parts.append("watched by \(who.name)") }
        parts.append(MQTime.relative(entry.watchedAt))
        return parts.joined(separator: ", ")
    }
}

/// When it was watched, or when it airs, along the foot of a small poster.
private struct PosterDate: View {
    let date: String

    var body: some View {
        ZStack(alignment: .bottom) {
            LinearGradient(colors: [.clear, Color.mqScrim.opacity(0.9)],
                           startPoint: .center, endPoint: .bottom)
            Text(MQTime.short(date))
                .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
                .foregroundStyle(Color.mqBrassOnArt)
                .padding(.bottom, 4)
        }
    }
}

/// An episode airing soon.
struct CalendarCard: View {
    let episode: UpcomingEpisode

    var body: some View {
        NavigationLink(value: Navigator.Route.episode(showID: episode.showID,
                                                      season: episode.season,
                                                      number: episode.number)) {
            VStack(alignment: .leading, spacing: 6) {
                PosterArt(url: episode.poster)
                    .overlay { PosterDate(date: episode.airDate) }
                    .clipShape(.rect(cornerRadius: MQ.radiusSmall))

                Text(episode.showTitle ?? "")
                    .font(.mqTile)
                    .foregroundStyle(Color.mqInk)
                    .lineLimit(1)
                Text(episode.code)
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqBrassBright)
                    .lineLimit(1)
            }
            .frame(width: MQ.watchedWidth)
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
        .accessibilityLabel("\(episode.showTitle ?? ""), \(episode.code), airs \(MQTime.medium(episode.airDate))")
    }
}

/// A household review on the home screen.
struct ReviewTeaserRow: View {
    let review: ReviewTeaser
    @Environment(Session.self) private var session

    var body: some View {
        NavigationLink(value: review.type == "show"
                       ? Navigator.Route.show(review.id) : Navigator.Route.movie(review.id)) {
            HStack(alignment: .top, spacing: 11) {
                PosterArt(url: review.poster, radius: 7)
                    .frame(width: 46)

                VStack(alignment: .leading, spacing: 3) {
                    HStack(spacing: 6) {
                        AvatarView(person: review.by, size: 20, baseURL: session.server?.baseURL)
                        Text(review.by.name)
                            .font(MarqueeFont.body(12.5, .semibold, relativeTo: .caption))
                            .foregroundStyle(Color.mqInk)
                        Spacer(minLength: 4)
                        if let rating = review.rating {
                            Label("\(rating)", systemImage: "star.fill")
                                .font(MarqueeFont.body(12, .bold, relativeTo: .caption))
                                .foregroundStyle(Color.mqBrass)
                                .labelStyle(.titleAndIcon)
                        }
                    }
                    Text(review.title ?? "")
                        .font(MarqueeFont.body(13, .bold, relativeTo: .subheadline))
                        .foregroundStyle(Color.mqInk)
                        .lineLimit(1)
                    if let body = review.body, !body.isEmpty {
                        Text(body)
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkSoft)
                            .lineLimit(2)
                            .multilineTextAlignment(.leading)
                    }
                }
            }
            .padding(11)
            .frame(maxWidth: .infinity, alignment: .leading)
            .mqPanel()
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
    }
}

/// The search/discover tile: poster, type badge, list bookmark, quick-add.
struct PosterTile: View {
    let result: SearchResult

    @Environment(Session.self) private var session

    var body: some View {
        NavigationLink(value: result.isShow ? Navigator.Route.show(result.id)
                                            : Navigator.Route.movie(result.id)) {
            VStack(alignment: .leading, spacing: 6) {
                PosterArt(url: result.poster)
                    .overlay(alignment: .topLeading) {
                        TypeBadge(isShow: result.isShow).padding(6)
                    }
                    .overlay(alignment: .topTrailing) {
                        if let vote = result.vote, vote > 0 {
                            PosterBadge(text: String(format: "%.1f", vote), symbol: "star.fill")
                                .padding(6)
                        }
                    }
                    .overlay(alignment: .bottomTrailing) {
                        ListBookmark(count: session.listCount(result.type, result.id))
                            .padding(6)
                    }

                Text(result.displayTitle)
                    .font(.mqTile)
                    .foregroundStyle(Color.mqInk)
                    .lineLimit(2, reservesSpace: true)
                    .multilineTextAlignment(.leading)

                Text([result.year?.text, result.stateLabel].compactMap { $0 }
                        .filter { !$0.isEmpty }.joined(separator: ", "))
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
                    .mqSecondaryLine()
            }
            .frame(width: MQ.tileWidth, alignment: .leading)
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
        .accessibilityLabel("\(result.displayTitle), \(result.isShow ? "TV" : "film")\(result.year?.text.isEmpty == false ? ", \(result.year!.text)" : "")")
    }
}

struct TypeBadge: View {
    let isShow: Bool

    var body: some View {
        Text(isShow ? "TV" : "Film")
            .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
            .foregroundStyle(.white.opacity(0.9))
            .padding(.horizontal, 6)
            .padding(.vertical, 3)
            .background(.ultraThinMaterial, in: .capsule)
            .accessibilityHidden(true)
    }
}

/// A rating in a poster's corner: yours as "8/10", everyone's with a star.
struct PosterBadge: View {
    let text: String
    var symbol: String?

    var body: some View {
        Group {
            if let symbol {
                Label(text, systemImage: symbol)
            } else {
                Text(text)
            }
        }
        .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
        .foregroundStyle(Color.mqBrassOnArt)
        .padding(.horizontal, 6)
        .padding(.vertical, 3)
        .background(.ultraThinMaterial, in: .capsule)
    }
}

/// The round button drawn on a poster, for something you'd do without opening it.
struct PosterButton: View {
    let symbol: String
    let label: String
    var size: CGFloat = 28
    var glyph: CGFloat = 11
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: glyph, weight: .bold))
                .foregroundStyle(Color.mqInk)
                .frame(width: size, height: size)
                .background(.ultraThinMaterial, in: .circle)
        }
        .buttonStyle(.plain)
        .accessibilityLabel(label)
    }
}

/// Want it or start it, on a book or manga cover, until it's on your shelf.
struct QuickAddButtons: View {
    let added: Bool
    let add: (ReadingState) async -> Void

    var body: some View {
        if added {
            Image(systemName: "checkmark")
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(Color.mqBrassOnArt)
                .frame(width: 28, height: 28)
                .background(.ultraThinMaterial, in: .circle)
                .accessibilityLabel("On your shelf")
        } else {
            VStack(spacing: 6) {
                PosterButton(symbol: "bookmark", label: "Want to read") {
                    Task { await add(.want) }
                }
                PosterButton(symbol: "book", label: "Start reading now") {
                    Task { await add(.reading) }
                }
            }
        }
    }
}

/// "This is already on one of your lists" — the marker every tile carries.
struct ListBookmark: View {
    let count: Int

    var body: some View {
        if count > 0 {
            HStack(spacing: 2) {
                Image(systemName: "bookmark.fill").font(.system(size: 9))
                if count > 1 {
                    Text("\(count)")
                        .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
                        .monospacedDigit()
                }
            }
            .foregroundStyle(Color.mqBrassBright)
            .padding(.horizontal, 5)
            .padding(.vertical, 3)
            .background(.ultraThinMaterial, in: .rect(cornerRadius: 6))
            .accessibilityLabel(count > 1 ? "On \(count) of your lists" : "On one of your lists")
        }
    }
}
