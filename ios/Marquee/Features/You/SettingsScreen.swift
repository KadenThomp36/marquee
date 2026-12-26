import SwiftUI
import UIKit

/// Everything about how this install behaves: which devices are paired, what gets
/// tracked, what you're told about, and how Plex and Overseerr are wired up.
struct SettingsScreen: View {
    @Environment(Session.self) private var session

    @State private var loading = true
    /// Why the last change didn't go through.
    @State private var failure: String?
    @State private var plex: PlexStatus?
    @State private var overseerr: OverseerrAccount?
    @State private var imdb: IMDbStatus?
    @State private var featureError: String?
    @State private var savingFeature = false
    @State private var prefs: [NotificationPref] = []
    @State private var devices: [DeviceSession] = []
    @State private var hiddenDevices = 0
    @State private var pendingWrites = 0
    @State private var plexPin: PlexPin?
    @State private var plexWaiting = false
    @State private var confirmingUnpair = false
    @State private var revoking: DeviceSession?
    @State private var confirmingOthers = false
    @State private var showingAllDevices = false
    @State private var confirmingUnlink = false
    /// Set when iOS has already been told no — a toggle here can't undo that.
    @State private var notificationsBlocked = false
    @State private var hinge = Hinge.shared
    @AppStorage(DuoSettings.screeningRoomKey) private var screeningRoom = true
    @AppStorage(DuoSettings.curtainKey) private var curtainUp = true

    var body: some View {
        MarqueeScreen {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 22) {
                    PageHeading(title: "Settings")
                    devicesPanel
                    offlinePanel
                    plexPanel
                    // The reader app reports books, so it lives with the books feature.
                    if session.me?.features?.tracksBooks == true { FolioPanel() }
                    if let imdb { imdbPanel(imdb) }
                    notificationsPanel
                    trackingPanel.disabled(savingFeature)
                    // Only on a phone that folds.
                    if hinge.posture != .none { foldPanel }
                    aboutPanel
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.vertical, 12)
                .padding(.bottom, 30)
            }
        }
        .mqUntitledNavigationBar()
        .failureBanner($failure)
        .loads { await loadAll() }
        .task(id: imdb?.running) { await followIMDbSync() }
        .task(id: prefs.first { $0.type == "airing" }) { await rescheduleAirDates() }
        .confirmationDialog("Unpair this device?", isPresented: $confirmingUnpair,
                            titleVisibility: .visible) {
            Button("Unpair", role: .destructive) {
                Task { await session.unpair() }
            }
        } message: {
            Text(Session.unpairWarning)
        }
        .confirmationDialog("Sign out \(revoking?.deviceName ?? "")?",
                            isPresented: .init(get: { revoking != nil },
                                               set: { if !$0 { revoking = nil } }),
                            titleVisibility: .visible) {
            Button("Sign it out", role: .destructive) {
                if let device = revoking { Task { await revoke(device.id) } }
                revoking = nil
            }
        }
        .confirmationDialog("Sign out every other device?", isPresented: $confirmingOthers,
                            titleVisibility: .visible) {
            Button("Sign them out", role: .destructive) { Task { await revoke("others") } }
        } message: {
            Text("Browsers, phones and readers signed in as you have to sign in again.")
        }
        .confirmationDialog("Unlink Plex?", isPresented: $confirmingUnlink, titleVisibility: .visible) {
            Button("Unlink", role: .destructive) { Task { await unlinkPlex() } }
        } message: {
            Text("What you watch in Plex stops being marked here. Your history stays.")
        }
    }

    // MARK: - Panels

    /// Stands in for a panel's contents until the server has answered once.
    @ViewBuilder
    private var notLoaded: some View {
        if loading {
            Text("Loading…").font(.mqCaption).foregroundStyle(Color.mqInkMuted)
        } else {
            HStack {
                Text("Couldn't load this from your server.")
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
                Spacer(minLength: 6)
                Button("Try again") { Task { await loadAll() } }
                    .buttonStyle(.mqChip)
            }
        }
    }

    /// A few, this one first: old sign-ins pile up, and a full list pushes every other
    /// setting off the screen.
    private static let deviceCap = 3
    private var shownDevices: [DeviceSession] {
        guard !showingAllDevices, devices.count > Self.deviceCap else { return devices }
        return Array((devices.filter(\.current) + devices.filter { !$0.current }).prefix(Self.deviceCap))
    }

    private var devicesPanel: some View {
        Panel(title: "Devices", symbol: "lock.shield",
              note: nil) {
            VStack(spacing: 0) {
                ForEach(shownDevices) { device in
                    HStack(spacing: 11) {
                        Image(systemName: device.current ? "checkmark.seal.fill" : "iphone")
                            .foregroundStyle(device.current ? Color.mqBrass : Color.mqInkMuted)
                            .frame(width: 24)
                        VStack(alignment: .leading, spacing: 1) {
                            Text(device.deviceName + (device.current ? " (this device)" : ""))
                                .font(MarqueeFont.body(13.5, .semibold, relativeTo: .caption))
                                .foregroundStyle(Color.mqInk)
                            Text(detail(for: device))
                                .font(.mqCaption)
                                .foregroundStyle(Color.mqInkMuted)
                        }
                        Spacer(minLength: 6)
                        Button {
                            if device.current { confirmingUnpair = true } else { revoking = device }
                        } label: {
                            Image(systemName: "xmark")
                                .font(.system(size: 12, weight: .bold))
                                .foregroundStyle(Color.mqInkMuted)
                                .frame(width: 30, height: 30)
                                .contentShape(.rect)
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel("Sign out \(device.deviceName)")
                    }
                    .padding(.vertical, 10)
                    if device.id != shownDevices.last?.id {
                        Divider().overlay(Color.mqHairline)
                    }
                }
                if devices.isEmpty { notLoaded }
                if devices.count > shownDevices.count {
                    Button("Show all \(devices.count) devices") { showingAllDevices = true }
                        .buttonStyle(.mqChip)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.top, 4)
                }
                if hiddenDevices > 0, showingAllDevices || devices.count <= Self.deviceCap {
                    Divider().overlay(Color.mqHairline)
                    // One literal, not two joined with `+`: concatenation produces a
                    // plain String, which takes the non-localized Text initialiser and
                    // prints the inflection markup verbatim instead of applying it.
                    Text("^[\(hiddenDevices) older session](inflect: true) not shown.")
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkMuted)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.top, 10)
                }
                if devices.count + hiddenDevices > 1 {
                    Button("Sign out every other device") { confirmingOthers = true }
                        .buttonStyle(.mqChip(on: false, destructive: true))
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.top, 10)
                }
            }
        }
    }

    @ViewBuilder
    private var offlinePanel: some View {
        if pendingWrites > 0 {
            Panel(title: "Waiting to sync", symbol: "arrow.triangle.2.circlepath",
                  note: "These go to your server the next time it answers.") {
                HStack {
                    Text("\(pendingWrites) change\(pendingWrites == 1 ? "" : "s")")
                        .font(.mqSub)
                        .foregroundStyle(Color.mqInk)
                    Spacer()
                    Button("Try now") {
                        Task {
                            await SyncCoordinator.shared.replayPending(session: session)
                            pendingWrites = SyncCoordinator.shared.pendingCount
                        }
                    }
                    .buttonStyle(.mqChip)
                }
            }
        }
    }

    private var plexPanel: some View {
        Panel(title: "Plex sync", symbol: "play.tv",
              note: "What you watch in Plex is marked watched here.") {
            VStack(alignment: .leading, spacing: 12) {
                if let plex, plex.isLinked {
                    HStack(spacing: 10) {
                        Image(systemName: "checkmark.circle.fill").foregroundStyle(Color.mqPlex)
                        VStack(alignment: .leading, spacing: 2) {
                            Text("Linked to \(plex.plexUsername ?? "")")
                                .font(MarqueeFont.body(13.5, .bold, relativeTo: .caption))
                                .foregroundStyle(Color.mqInk)
                            Text(plex.directSync == true
                                 ? "Checked every minute."
                                 : "Linked by name only. Link again for faster syncing.")
                                .font(.mqCaption)
                                .foregroundStyle(Color.mqInkMuted)
                            if let last = plex.lastEvent, !last.isEmpty {
                                Text("Last sync \(MQTime.medium(last))"
                                     + (plex.lastEventUser.map { " by \($0)" } ?? ""))
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqInkMuted)
                            }
                        }
                    }
                    HStack(spacing: 8) {
                        if plex.hasOwnToken != true {
                            Button("Link again") { Task { await startPlexLink() } }
                                .buttonStyle(.mqChip)
                        }
                        Button("Unlink") { confirmingUnlink = true }
                            .buttonStyle(.mqChip(on: false, destructive: true))
                    }
                } else if plex != nil {
                    Button { Task { await startPlexLink() } } label: {
                        Label("Link with Plex", systemImage: "link")
                            .font(.mqSub)
                    }
                    .buttonStyle(.mqChip)
                } else {
                    notLoaded
                }

                if plexWaiting {
                    Text("Waiting for you to approve it in Plex…")
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqBrass)
                }

                if let overseerr, overseerr.enabled {
                    Divider().overlay(Color.mqHairline)
                    HStack(spacing: 10) {
                        Image(systemName: "arrow.down.circle")
                            .foregroundStyle(Color.mqOverseerr)
                            .frame(width: 24)
                        VStack(alignment: .leading, spacing: 1) {
                            Text("Requests" + (overseerr.account.map { " as \($0)" } ?? ""))
                                .font(MarqueeFont.body(13.5, .bold, relativeTo: .caption))
                                .foregroundStyle(Color.mqInk)
                            Text(overseerr.linked == true
                                 ? "Your requests are sent to Overseerr as you."
                                 : (overseerr.reason ?? "Link your Plex account to request media."))
                                .font(.mqCaption)
                                .foregroundStyle(Color.mqInkMuted)
                        }
                        Spacer(minLength: 4)
                        if overseerr.linked == true {
                            Image(systemName: "checkmark").foregroundStyle(Color.mqBrass)
                        }
                    }
                }
            }
        }
    }

    private func imdbPanel(_ imdb: IMDbStatus) -> some View {
        Panel(title: "IMDb ratings", symbol: "star.circle",
              note: nil) {
            HStack(spacing: 18) {
                VStack(alignment: .leading, spacing: 1) {
                    Text((imdb.episodesRated ?? 0).mqGrouped)
                        .font(MarqueeFont.body(17, .bold, relativeTo: .title3))
                        .foregroundStyle(Color.mqInk)
                    Text("of \((imdb.episodes ?? 0).mqGrouped) episodes rated")
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkMuted)
                }
                VStack(alignment: .leading, spacing: 1) {
                    Text(imdb.last.map { MQTime.short($0) } ?? "Never")
                        .font(MarqueeFont.body(17, .bold, relativeTo: .title3))
                        .foregroundStyle(Color.mqInk)
                    Text("last sync")
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkMuted)
                }
                Spacer(minLength: 4)
                if session.me?.isAdmin == true {
                    Button(imdb.running ? "Syncing…" : "Sync now") {
                        Task { await syncIMDb() }
                    }
                    .buttonStyle(.mqChip)
                    .disabled(imdb.running)
                }
            }
        }
    }

    private var notificationsPanel: some View {
        Panel(title: "Notifications", symbol: "bell",
              note: nil) {
            VStack(spacing: 0) {
                if notificationsBlocked {
                    // A switch that silently does nothing is worse than no switch.
                    HStack(spacing: 9) {
                        Image(systemName: "bell.slash")
                            .foregroundStyle(Color.mqInkMuted)
                        Text("Notifications are off for Marquee in iOS Settings.")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkMuted)
                            .fixedSize(horizontal: false, vertical: true)
                        Spacer(minLength: 6)
                        Button("Open") {
                            if let url = URL(string: UIApplication.openSettingsURLString) {
                                UIApplication.shared.open(url)
                            }
                        }
                        .buttonStyle(.mqChip)
                    }
                    .padding(.bottom, 12)
                }
                ForEach(prefs) { pref in
                    VStack(alignment: .leading, spacing: 8) {
                        Toggle(isOn: Binding(
                            get: { pref.enabled },
                            set: { value in Task { await setPref(pref, enabled: value) } })) {
                            featureLabel(pref.label, pref.help)
                        }
                        .tint(Color.mqBrassFill)

                        if pref.hasDays, pref.enabled {
                            FlowLayout(spacing: 7, lineSpacing: 7) {
                                ForEach(leadOptions, id: \.0) { value, label in
                                    let on = pref.leadDays.contains(value)
                                    Button {
                                        Task { await toggleLead(pref, value: value) }
                                    } label: {
                                        Text(label)
                                            .font(.mqCaption)
                                            .padding(.horizontal, 10).padding(.vertical, 6)
                                            .foregroundStyle(on ? Color.mqBrass : Color.mqInkSoft)
                                            .background(on ? Color.mqBrassSoft : Color.mqPanelRaised,
                                                        in: .capsule)
                                    }
                                    .buttonStyle(.plain)
                                    .accessibilityAddTraits(on ? .isSelected : [])
                                }
                            }
                        }
                    }
                    .padding(.vertical, 11)
                    if pref.id != prefs.last?.id { Divider().overlay(Color.mqHairline) }
                }
                if prefs.isEmpty { notLoaded }
            }
        }
    }

    private var leadOptions: [(String, String)] {
        [("0", "When it airs"), ("1", "1 day before"),
         ("3", "3 days before"), ("7", "1 week before")]
    }

    private var trackingPanel: some View {
        Panel(title: "Tracking extras", symbol: "books.vertical",
              note: "Each one you switch on gets its own shelf in your Library.") {
            VStack(spacing: 0) {
                Toggle(isOn: Binding(
                    get: { session.me?.features?.tracksBooks == true },
                    set: { value in Task { await setFeature(books: value) } })) {
                    featureLabel("Books",
                                 "Details from Hardcover.")
                }
                .tint(Color.mqBrassFill)
                Divider().overlay(Color.mqHairline).padding(.vertical, 8)
                Toggle(isOn: Binding(
                    get: { session.me?.features?.tracksManga == true },
                    set: { value in Task { await setFeature(manga: value) } })) {
                    featureLabel("Manga, manhwa and manhua", "Details from AniList and MangaDex.")
                }
                .tint(Color.mqBrassFill)
                Divider().overlay(Color.mqHairline).padding(.vertical, 8)
                Toggle(isOn: Binding(
                    get: { session.me?.features?.tracksGames == true },
                    set: { value in Task { await setFeature(games: value) } })) {
                    featureLabel("Video games", "Shelves, play sessions and match history.")
                }
                .tint(Color.mqBrassFill)
                if let featureError {
                    Text(featureError).font(.mqCaption).foregroundStyle(Color.mqChartRed)
                }
            }
        }
    }

    private var foldPanel: some View {
        Panel(title: "When it folds", symbol: "iphone.gen3",
              note: nil) {
            VStack(spacing: 0) {
                Toggle(isOn: $screeningRoom) {
                    featureLabel("Screening room",
                                 "Prop the phone half-open for a clock and a button to mark the episode watched.")
                }
                .tint(Color.mqBrassFill)
                Divider().overlay(Color.mqHairline).padding(.vertical, 8)
                Toggle(isOn: $curtainUp) {
                    featureLabel("Curtain up",
                                 "Opening the phone raises a curtain.")
                }
                .tint(Color.mqBrassFill)
            }
        }
    }

    private func featureLabel(_ title: String, _ detail: String) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(title)
                .font(MarqueeFont.body(13.5, .semibold, relativeTo: .caption))
                .foregroundStyle(Color.mqInk)
            Text(detail)
                .font(.mqCaption)
                .foregroundStyle(Color.mqInkMuted)
                .fixedSize(horizontal: false, vertical: true)
        }
    }

    private var aboutPanel: some View {
        Panel(title: "About", symbol: "info.circle", note: nil) {
            VStack(alignment: .leading, spacing: 8) {
                row("Signed in as", session.me?.name ?? "Unknown")
                row("This device", session.server?.deviceName ?? "Unknown")
                row("App version",
                    (Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String) ?? "1.0")
                Text("Marquee only talks to your server and the image hosts it points at. No analytics and no crash reporting.")
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
                    .padding(.top, 4)
            }
        }
    }

    private func row(_ label: String, _ value: String) -> some View {
        HStack {
            Text(label).font(.mqCaption).foregroundStyle(Color.mqInkMuted)
            Spacer()
            Text(value).font(.mqCaption).foregroundStyle(Color.mqInkSoft)
        }
    }

    private func detail(for device: DeviceSession) -> String {
        var parts: [String] = []
        if let created = device.createdAt, !created.isEmpty {
            parts.append("Paired \(MQTime.medium(created))")
        }
        if let seen = device.lastSeen, !seen.isEmpty {
            parts.append("last used \(MQTime.relative(seen))")
        }
        return parts.joined(separator: ", ")
    }

    // MARK: - Loading

    /// Each panel keeps what it has unless its own request delivers: a failed refresh
    /// mustn't turn a linked Plex account into "Link with Plex".
    private func loadAll() async {
        pendingWrites = SyncCoordinator.shared.pendingCount
        guard let client = session.client else { return }
        loading = true
        async let plexTask: PlexStatus? = try? await client.get("plex/status")
        async let overseerrTask: OverseerrAccount? = try? await client.get("overseerr/me")
        async let imdbTask: IMDbStatus? = try? await client.get("imdb/status")
        async let prefsTask: NotificationPrefsResponse? = try? await client.get("notifications/prefs")
        async let devicesTask: DeviceSessions? = try? await client.get("sessions")

        if let fresh = await plexTask { plex = fresh }
        if let fresh = await overseerrTask { overseerr = fresh }
        if let fresh = await imdbTask { imdb = fresh }
        if let fresh = await prefsTask { prefs = fresh.prefs }
        if let fresh = await devicesTask {
            devices = fresh.sessions
            hiddenDevices = fresh.hidden
        }
        if !Task.isCancelled { loading = false }
    }

    // MARK: - Actions

    private func setPref(_ pref: NotificationPref, enabled: Bool) async {
        guard let client = session.client else { return }
        // Turning a preference on is the moment to ask. Nothing else does, and without
        // permission every notification is dropped.
        if enabled {
            let granted = await Notifications.shared.requestPermission()
            notificationsBlocked = !granted
        }
        if let index = prefs.firstIndex(where: { $0.id == pref.id }) { prefs[index].enabled = enabled }
        failure = nil
        do {
            try await client.post("notifications/prefs",
                                  body: SetNotificationPref(type: pref.type, enabled: enabled,
                                                            value: pref.value),
                                  as: Empty.self)
        } catch {
            if let index = prefs.firstIndex(where: { $0.id == pref.id }) {
                prefs[index].enabled = pref.enabled
            }
            failure = error.localizedDescription
        }
    }

    private func toggleLead(_ pref: NotificationPref, value: String) async {
        guard let client = session.client,
              let index = prefs.firstIndex(where: { $0.id == pref.id }) else { return }
        var days = pref.leadDays
        if days.contains(value) { days.remove(value) } else { days.insert(value) }
        // At least one lead time, or "airing" would be on but never fire.
        if days.isEmpty { days = [value] }
        let joined = days.sorted { (Int($0) ?? 0) < (Int($1) ?? 0) }.joined(separator: ",")
        prefs[index].value = joined
        failure = nil
        do {
            try await client.post("notifications/prefs",
                                  body: SetNotificationPref(type: pref.type, enabled: true,
                                                            value: joined),
                                  as: Empty.self)
        } catch {
            if let index = prefs.firstIndex(where: { $0.id == pref.id }) {
                prefs[index].value = pref.value
            }
            failure = error.localizedDescription
        }
    }

    /// Air-date alerts are already registered with iOS, up to weeks ahead, so a change
    /// here has to reach them now rather than the next time Upcoming is opened.
    private func rescheduleAirDates() async {
        guard let airing = prefs.first(where: { $0.type == "airing" }),
              let upcoming = OfflineStore.shared.cached(UpcomingResponse.self, for: "upcoming")
        else { return }
        await Notifications.shared.scheduleAirDates(upcoming.episodes, for: airing)
    }

    private func setFeature(books: Bool? = nil, manga: Bool? = nil, games: Bool? = nil) async {
        guard !savingFeature, let client = session.client else { return }
        savingFeature = true
        defer { savingFeature = false }
        featureError = nil
        let request = FeaturesRequest(books: books.map { $0 ? 1 : 0 },
                                      manga: manga.map { $0 ? 1 : 0 },
                                      games: games.map { $0 ? 1 : 0 })
        do {
            let saved: FeaturesResponse = try await client.post("profile/features", body: request)
            if games == true, !saved.features.tracksGames {
                featureError = "Update your Marquee server to enable game tracking."
            }
            await session.refreshMe()
        } catch { featureError = error.localizedDescription }
    }

    private func startPlexLink() async {
        guard let client = session.client else { return }
        failure = nil
        let pin: PlexPin
        do {
            pin = try await client.post("plex/pin")
        } catch {
            failure = error.localizedDescription
            return
        }
        plexPin = pin
        plexWaiting = true
        if let url = URL(string: pin.url) {
            await UIApplication.shared.open(url)
        }
        // Poll until Plex says the PIN was approved, or two and a half minutes pass.
        for _ in 0..<50 {
            try? await Task.sleep(for: .seconds(3))
            // A second tap asked for a new PIN, and is waiting on that one instead.
            guard plexPin?.id == pin.id else { return }
            do {
                let poll: PlexPinPoll = try await client.get("plex/pin/\(pin.id)")
                if poll.linked {
                    plexWaiting = false
                    await loadAll()
                    return
                }
            } catch let refusal as APIError where !refusal.isTransient {
                // The PIN expired; asking again can't bring it back.
                plexWaiting = false
                failure = refusal.localizedDescription
                return
            } catch {
                // Approving happens in another app, so a request is easily cut off here.
            }
        }
        plexWaiting = false
        failure = "Plex didn't confirm the link in time. Try again."
    }

    private func unlinkPlex() async {
        guard let client = session.client else { return }
        failure = nil
        do {
            try await client.post("plex/unlink", as: Empty.self)
        } catch {
            failure = error.localizedDescription
        }
        await loadAll()
    }

    private func syncIMDb() async {
        guard let client = session.client else { return }
        failure = nil
        do {
            try await client.post("imdb/sync", as: Empty.self)
            imdb?.running = true
        } catch {
            failure = error.localizedDescription
        }
    }

    private func followIMDbSync() async {
        guard let client = session.client else { return }
        while !Task.isCancelled, imdb?.running == true {
            try? await Task.sleep(for: .seconds(5))
            if let fresh: IMDbStatus = try? await client.get("imdb/status") { imdb = fresh }
        }
    }

    /// One session by id, or "others" for all but this one.
    private func revoke(_ id: String) async {
        guard let client = session.client else { return }
        failure = nil
        do {
            try await client.delete("sessions/\(id)", as: Empty.self)
            devices.removeAll { id == "others" ? !$0.current : $0.id == id }
        } catch {
            failure = error.localizedDescription
        }
        await loadAll()
    }
}

/// A titled block with a short explanation — the shape every settings group uses.
struct Panel<Content: View>: View {
    let title: String
    let symbol: String
    var note: String?
    @ViewBuilder var content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Label(title, systemImage: symbol)
                .font(MarqueeFont.body(15, .bold, relativeTo: .headline))
                .foregroundStyle(Color.mqInk)
            if let note {
                Text(note)
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
                    .fixedSize(horizontal: false, vertical: true)
            }
            content
        }
        .padding(15)
        .frame(maxWidth: .infinity, alignment: .leading)
        .mqPanel(radius: MQ.radius)
        .padding(.horizontal, MQ.gutter)
    }
}

/// The bell inbox.
struct NotificationsScreen: View {
    @Environment(Session.self) private var session
    @State private var response: NotificationsResponse?
    @State private var error: String?

    var body: some View {
        MarqueeScreen {
            ScrollView {
                LazyVStack(spacing: 8) {
                    if let error, response == nil {
                        LoadFailure(message: error) { await load() }
                    }
                    if response == nil, error == nil {
                        ForEach(0..<5, id: \.self) { _ in SkeletonBlock(height: 64) }
                    }
                    ForEach(response?.items ?? []) { item in
                        row(item)
                    }
                    if response?.items.isEmpty == true {
                        VStack(spacing: 10) {
                            Text("New episodes, replies and finished requests show up here.")
                                .font(.mqSub)
                                .foregroundStyle(Color.mqInkMuted)
                            NavigationLink(value: Navigator.Route.settings) {
                                Text("Choose what you're notified about")
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqBrass)
                            }
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 40)
                    }
                }
                .padding(MQ.gutter)
            }
        }
        .navigationTitle("Notifications")
        .navigationBarTitleDisplayMode(.inline)
        .task { await load() }
    }

    @ViewBuilder
    private func row(_ item: AppNotification) -> some View {
        let destination = item.link.flatMap { Navigator.route(fromLink: $0) }
        Group {
            if let destination {
                NavigationLink(value: destination) { content(item) }
            } else {
                content(item)
            }
        }
        .buttonStyle(.plain)
    }

    private func content(_ item: AppNotification) -> some View {
        HStack(alignment: .top, spacing: 11) {
            Image(systemName: symbol(for: item.type))
                .foregroundStyle(item.read ? Color.mqInkMuted : Color.mqBrass)
                .frame(width: 24)
            VStack(alignment: .leading, spacing: 2) {
                Text(item.title)
                    .font(MarqueeFont.body(13.5, .semibold, relativeTo: .caption))
                    .foregroundStyle(Color.mqInk)
                    .multilineTextAlignment(.leading)
                if let body = item.body, !body.isEmpty {
                    Text(body)
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkSoft)
                }
                Text(MQTime.relative(item.createdAt).capitalizedFirst)
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
            }
            Spacer(minLength: 4)
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(item.read ? Color.mqPanel : Color.mqBrassSoft,
                    in: .rect(cornerRadius: MQ.radiusSmall))
        .accessibilityElement(children: .combine)
        .accessibilityLabel([item.read ? "" : "Unread", item.title, item.body ?? "",
                             MQTime.relative(item.createdAt)]
            .filter { !$0.isEmpty }.joined(separator: ". "))
    }

    private func symbol(for type: String) -> String {
        switch type {
        case "reply": "arrowshape.turn.up.left"
        case "comment": "text.bubble"
        case "airing": "bell"
        case "new_season": "star"
        case "available": "checkmark.circle"
        case "plex": "play.tv"
        default: "bell"
        }
    }

    private func load() async {
        guard let client = session.client else { return }
        do {
            response = try await client.get("notifications", as: NotificationsResponse.self)
            error = nil
        } catch {
            if !Task.isCancelled { self.error = error.localizedDescription }
            return
        }
        if (response?.unread ?? 0) > 0 {
            _ = try? await client.post("notifications/read",
                                       body: MarkNotificationsRead(), as: Empty.self)
        }
    }
}
