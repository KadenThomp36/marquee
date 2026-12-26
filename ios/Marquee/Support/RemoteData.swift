import Foundation
import SwiftUI

/// One screen's worth of data, with the web client's caching behaviour carried over:
/// show the last good copy immediately, fetch in the background, and only redraw when
/// something actually changed — so back-navigation never flashes a skeleton.
///
/// It also satisfies the offline rule: a launch with no server shows the cached state
/// rather than a spinner or an error.
@MainActor
@Observable
public final class RemoteData<Value: Codable & Sendable & Equatable> {

    public typealias Fetch = @Sendable () async throws -> Value

    public private(set) var value: Value?
    /// Why there's nothing to show. Only set while there's no value.
    public private(set) var error: String?
    /// The last load failed, so what's on screen is an earlier copy. The caller says so in
    /// a footer rather than a red banner.
    public private(set) var isOffline = false
    public private(set) var cachedAt: Date?

    private let cacheKey: String?
    private let generation = OfflineStore.shared.generation
    /// The load in progress. It outlives the screen that asked, so leaving halfway through
    /// doesn't throw the answer away.
    @ObservationIgnored private var running: Task<Void, Never>?
    /// A forced reload asked for while another load was out.
    @ObservationIgnored private var queued: Fetch?
    /// Counts edits made on screen, so an answer that predates one is asked for again
    /// instead of undoing it.
    @ObservationIgnored private var edits = 0
    /// When the value came from the server, and `WriteClock` at the time.
    @ObservationIgnored private var loaded: (at: Date, clock: Int)?

    /// How long an answer is good for when nothing here has changed: another device, Plex
    /// or a housemate can move things too.
    private static var shelfLife: TimeInterval { 300 }

    public init(cacheKey: String? = nil) {
        self.cacheKey = cacheKey
        if let cacheKey, let cached = OfflineStore.shared.cached(Value.self, for: cacheKey) {
            value = cached
            cachedAt = OfflineStore.shared.cacheDate(for: cacheKey)
        }
    }

    /// Nothing to show and nothing gone wrong yet: the only state that deserves a skeleton.
    public var isEmpty: Bool { value == nil && error == nil }

    private var isFresh: Bool {
        guard let loaded, value != nil, !isOffline else { return false }
        return loaded.clock == WriteClock.now && Date().timeIntervalSince(loaded.at) < Self.shelfLife
    }

    /// Fetches unless what's here is still good. Cheap to call every time a screen appears.
    public func load(force: Bool = false, _ fetch: @escaping Fetch) async {
        if let running {
            if force { queued = fetch }
            await running.value
            return
        }
        guard force || !isFresh else { return }
        let task = Task { await run(fetch) }
        running = task
        await task.value
    }

    private func run(_ first: @escaping Fetch) async {
        defer { running = nil }
        var fetch = first
        // Bounded, so editing without a pause can't keep it asking.
        for _ in 0..<4 {
            let editsBefore = edits
            let clock = WriteClock.now
            do {
                let fresh = try await fetch()
                if edits != editsBefore { continue }
                accept(fresh, clock: clock)
            } catch {
                if value == nil { self.error = error.localizedDescription } else { isOffline = true }
            }
            guard let next = queued else { return }
            queued = nil
            fetch = next
        }
    }

    private func accept(_ fresh: Value, clock: Int) {
        error = nil
        if isOffline { isOffline = false }
        cachedAt = Date()
        loaded = (Date(), clock)
        guard fresh != value else {
            if let cacheKey { OfflineStore.shared.touchCache(for: cacheKey, generation: generation) }
            return
        }
        value = fresh
        store(fresh)
    }

    /// Patch what's on screen without a refetch: used after a punch, a rating or a list
    /// edit, so the card advances in place.
    public func mutate(_ change: (inout Value) -> Void) {
        guard var current = value else { return }
        change(&current)
        edits += 1
        guard current != value else { return }
        value = current
        store(current)
    }

    /// Encoded and written off the main thread: a dashboard is a few hundred kilobytes.
    private func store(_ value: Value) {
        guard let cacheKey else { return }
        OfflineStore.shared.cacheLater(value, for: cacheKey, generation: generation)
    }
}

// MARK: - Loading on appearance

/// Loads when the screen appears, and again when the app comes back from the background
/// with that screen showing. Without the second half, a screen left open overnight still
/// shows yesterday.
private struct LoadsOnAppear: ViewModifier {
    let action: () async -> Void

    @Environment(\.scenePhase) private var scenePhase
    @State private var isShowing = false
    @State private var wentAway = false

    func body(content: Content) -> some View {
        content
            .onAppear { isShowing = true }
            .onDisappear { isShowing = false }
            .task { await action() }
            .onChange(of: scenePhase) { _, phase in
                if phase == .background { wentAway = true }
                guard phase == .active, wentAway else { return }
                wentAway = false
                if isShowing { Task { await action() } }
            }
    }
}

extension View {
    func loads(_ action: @escaping () async -> Void) -> some View {
        modifier(LoadsOnAppear(action: action))
    }
}

// MARK: - Screen chrome

/// Every screen sits on the same ground and shares the same gutter.
struct MarqueeScreen<Content: View>: View {
    @ViewBuilder var content: Content

    var body: some View {
        // Publish the top inset so hero art can bleed up under the status and
        // navigation bars. Measured here, outside the scroll view: a GeometryReader
        // inside one reports zero, because the scroll view has already eaten the inset.
        GeometryReader { proxy in
            ZStack {
                Color.mqGround.ignoresSafeArea()
                content
            }
            // `safeAreaInsets` reads zero here, because by the time a screen is inside
            // a NavigationStack the inset has already been applied to its frame. What's
            // left that still describes it is how far down the window this screen starts.
            .environment(\.mqTopInset, max(proxy.safeAreaInsets.top,
                                           proxy.frame(in: .global).minY))
            // On the Duo the tab bar is a rail down the trailing edge, and it arrives
            // here as a trailing inset. See TabRail.
            .environment(\.mqRailWidth, TabRail.width(trailingInset: proxy.safeAreaInsets.trailing))
        }
    }
}

private struct TopInsetKey: EnvironmentKey {
    static let defaultValue: CGFloat = 0
}

extension EnvironmentValues {
    /// Height of the status bar plus navigation bar above the current screen.
    var mqTopInset: CGFloat {
        get { self[TopInsetKey.self] }
        set { self[TopInsetKey.self] = newValue }
    }
}

/// The heading over a section of a page, with how many there are beside it when that's
/// worth knowing.
struct SectionHeader<Trailing: View>: View {
    let title: String
    var count: String?
    @ViewBuilder var trailing: Trailing

    init(_ title: String, count: String? = nil, @ViewBuilder trailing: () -> Trailing) {
        self.title = title
        self.count = count
        self.trailing = trailing()
    }

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 8) {
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                Text(title)
                    .font(.mqSection)
                    .foregroundStyle(Color.mqInk)
                    .fixedSize(horizontal: false, vertical: true)
                if let count {
                    Text(count)
                        .font(.mqSub)
                        .foregroundStyle(Color.mqInkMuted)
                        .monospacedDigit()
                }
            }
            .accessibilityElement(children: .combine)
            .accessibilityAddTraits(.isHeader)
            Spacer(minLength: 8)
            trailing
        }
    }
}

extension SectionHeader where Trailing == EmptyView {
    init(_ title: String, count: String? = nil) {
        self.init(title, count: count) { EmptyView() }
    }
}

/// A rail's title, and the way to everything in it.
struct RailHeader: View {
    enum Destination {
        case route(Navigator.Route)
        /// A tab of its own. Pushing a second copy of it here would leave no way back, since
        /// a tab's own screen has no navigation bar.
        case tab(Navigator.Destination)
    }

    let title: String
    let destination: Destination

    var body: some View {
        SectionHeader(title) {
            switch destination {
            case .route(let route):
                NavigationLink(value: route) { all }
            case .tab(let tab):
                Button { Navigator.shared.selected = tab } label: { all }.buttonStyle(.plain)
            }
        }
        .padding(.horizontal, MQ.gutter)
    }

    private var all: some View {
        HStack(spacing: 2) {
            Text("All")
            Image(systemName: "chevron.right").font(.system(size: 11, weight: .bold))
        }
        .font(.mqCaption)
        .foregroundStyle(Color.mqBrass)
        .padding(.vertical, 6)
        .contentShape(.rect)
        .accessibilityLabel("All, \(title)")
    }
}

struct PlainRailHeader: View {
    let title: String

    var body: some View {
        SectionHeader(title).padding(.horizontal, MQ.gutter)
    }
}

/// The shimmer placeholder used while a screen has genuinely nothing to draw.
struct SkeletonBlock: View {
    var height: CGFloat = 64
    var radius: CGFloat = MQ.radiusSmall
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var shift = false

    var body: some View {
        RoundedRectangle(cornerRadius: radius)
            .fill(Color.mqPanel)
            .frame(height: height)
            .overlay {
                LinearGradient(colors: [.clear, Color.mqInk.opacity(0.05), .clear],
                               startPoint: .leading, endPoint: .trailing)
                    .offset(x: shift ? 260 : -260)
                    .clipShape(.rect(cornerRadius: radius))
            }
            .task {
                guard !reduceMotion else { return }
                withAnimation(.linear(duration: 1.1).repeatForever(autoreverses: false)) {
                    shift = true
                }
            }
            .accessibilityHidden(true)
    }
}

/// A one-line footer for a screen showing cached data while offline.
struct StaleFooter: View {
    let cachedAt: Date?

    var body: some View {
        if let cachedAt {
            Label {
                Text("Can\u{2019}t reach your server. Last synced \(cachedAt.formatted(.relative(presentation: .named))).")
            } icon: {
                Image(systemName: "wifi.slash")
            }
            .font(.mqCaption)
            .foregroundStyle(Color.mqInkMuted)
            .frame(maxWidth: .infinity)
            .padding(.vertical, 14)
        }
    }
}
