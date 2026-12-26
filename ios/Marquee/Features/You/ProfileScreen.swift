import SwiftUI

/// Who you are on this server: the identity strip, the favourites you picked, what
/// you've watched, and the numbers behind it. Someone else's profile is the same
/// screen with the editing taken away.
struct ProfileScreen: View {
    /// nil means "me".
    var username: String?

    @Environment(Session.self) private var session
    @Environment(\.dynamicTypeSize) private var typeSize
    @Environment(\.mqTopInset) private var topInset
    @Environment(\.colorScheme) private var colorScheme
    /// The tab rail's width, when the tab bar is a rail down the trailing edge (the
    /// Duo, on both displays). Bar buttons live in the rail there, so Settings goes in
    /// with them instead of floating on the art. Measured, not inferred from the size
    /// class: the outer display has the rail but a compact size class.
    @State private var railWidth: CGFloat = 0
    @State private var profileData: RemoteData<ProfilePayload>
    @State private var statsData: RemoteData<Stats>
    @State private var advancedData: RemoteData<AdvancedStats>
    @State private var showsData: RemoteData<WatchedPage>
    @State private var filmsData: RemoteData<WatchedPage>
    @State private var listsData: RemoteData<UserListsResponse>
    @State private var membersData: RemoteData<MembersResponse>
    @State private var editing = false
    @State private var refreshing = false
    @State private var pickingBanner = false
    @State private var pickingFavorite = false
    @State private var confirmingUnpair = false
    @State private var failure: String?

    /// Your own profile is kept for when the server is out of reach. Other people's aren't.
    init(username: String? = nil) {
        self.username = username
        func key(_ name: String) -> String? { username == nil ? "profile-\(name)" : nil }
        _profileData = State(initialValue: RemoteData(cacheKey: key("main")))
        _statsData = State(initialValue: RemoteData(cacheKey: key("stats")))
        _advancedData = State(initialValue: RemoteData(cacheKey: key("advanced")))
        _showsData = State(initialValue: RemoteData(cacheKey: key("shows")))
        _filmsData = State(initialValue: RemoteData(cacheKey: key("films")))
        _listsData = State(initialValue: RemoteData(cacheKey: key("lists")))
        _membersData = State(initialValue: RemoteData(cacheKey: key("members")))
    }

    private var profile: ProfilePayload? { profileData.value }
    private var stats: Stats? { statsData.value }
    private var advanced: AdvancedStats? { advancedData.value }
    private var shows: WatchedPage? { showsData.value }
    private var films: WatchedPage? { filmsData.value }
    private var lists: [ListCard] { listsData.value?.lists ?? [] }
    private var members: [Person] { membersData.value?.members ?? [] }

    private var isMe: Bool {
        guard let username else { return true }
        return username.lowercased() == (session.me?.username ?? "").lowercased()
    }
    private var who: String { isMe ? "me" : (username ?? "me") }
    private var hasBanner: Bool { profile?.banner?.isEmpty == false }
    private var railLayout: Bool { railWidth > 0 }

    var body: some View {
        MarqueeScreen {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 24) {
                    if let profile {
                        identity(profile)
                        favorites(profile)
                        recapTeaser(profile)
                        watchedRails
                        listsSection
                        if isMe { hubLinks }
                        household
                        numbers(profile)
                        if isMe { signOut }
                        if profileData.isOffline { StaleFooter(cachedAt: profileData.cachedAt) }
                    } else if let error = profileData.error {
                        LoadFailure(message: error) { await loadAll(force: true) }
                        // The one screen that has to work without a server.
                        if isMe { signOut }
                    } else {
                        VStack(spacing: 14) {
                            SkeletonBlock(height: 190, radius: 0)
                            SkeletonBlock(height: 90).padding(.horizontal, MQ.gutter)
                        }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.bottom, 30)
            }
            .scrollEdgeEffectStyle(.soft, for: .top)
            .mqTopEdgeBlur()
            // The refresh spinner claims its space by pushing the scroll view's own
            // top edge down — and the scroll view clips there, cutting the head off
            // the stretched banner while the spinner runs. The scroll view fills the
            // screen, so nothing else can escape: this only frees the banner to keep
            // reaching the screen top behind the spinner.
            .scrollClipDisabled()
            .ignoresSafeArea(.container, edges: hasBanner ? .top : [])
            .refreshable {
                refreshing = true
                defer { refreshing = false }
                // Unstructured on purpose. Mutating state from in here rebuilds the
                // view, which cancels the refresh task — and a cancelled task makes
                // every awaited request in loadAll fail instantly. The work runs in
                // its own task so nothing the system does to this one can gut it.
                let job = Task {
                    #if DEBUG
                    // Diagnostics only: hold the spinner open long enough to photograph.
                    if ProcessInfo.processInfo.arguments.contains("-mq-slow-refresh") {
                        try? await Task.sleep(for: .seconds(3))
                    }
                    #endif
                    await loadAll(force: true)
                }
                await job.value
            }

        }
        .readsTabRail(into: $railWidth)
        .mqUntitledNavigationBar()
        .toolbar(railLayout ? .visible : .hidden, for: .navigationBar)
        .toolbar {
            if isMe, railLayout {
                ToolbarItem(placement: .topBarTrailing) {
                    NavigationLink(value: Navigator.Route.settings) {
                        Image(systemName: "gearshape")
                    }
                    .accessibilityLabel("Settings")
                }
            }
        }
        // The system spinner sits behind the scrolled content, so on a bannered
        // profile the stretch bleed covers it completely. This one floats above
        // the art in the same spot instead. Bannerless profiles keep the stock
        // spinner — there's nothing covering it there.
        .overlay(alignment: .top) {
            if hasBanner, refreshing {
                ProgressView()
                    .controlSize(.regular)
                    .tint(Color.mqInkOnArt)
                    .padding(.top, 8)
                    .transition(.opacity)
            }
        }
        .animation(.easeInOut(duration: 0.2), value: refreshing)
        .overlay(alignment: .topTrailing) {
            if isMe, !railLayout {
                NavigationLink(value: Navigator.Route.settings) {
                    Image(systemName: "gearshape")
                        .font(.system(size: 18))
                        .foregroundStyle(Color.mqInk)
                        .frame(width: 40, height: 40)
                        .glassEffect(.regular, in: .circle)
                }
                .buttonStyle(.plain)
                .padding(.trailing, MQ.gutter)
                .accessibilityLabel("Settings")
            }
        }
        .failureBanner($failure)
        .loads { await loadAll() }
        .sheet(isPresented: $editing) {
            EditProfileSheet(profile: profile) { await loadProfile(force: true) }
        }
        .sheet(isPresented: $pickingBanner) {
            BannerPickerSheet { await loadProfile(force: true) }
        }
        .sheet(isPresented: $pickingFavorite) {
            FavoritePickerSheet { await loadProfile(force: true) }
        }
    }

    // MARK: - Identity

    private func identity(_ profile: ProfilePayload) -> some View {
        ZStack(alignment: .top) {
            if let banner = profile.banner, !banner.isEmpty {
                ProfileBanner(url: resolved(banner), height: 530 + topInset)
            }

            VStack(spacing: 10) {
                AvatarView(person: profile.person, size: 96, baseURL: session.server?.baseURL)
                    .overlay(Circle().strokeBorder(Color.mqGround, lineWidth: 3))
                    .padding(.top, hasBanner ? 196 + topInset : 12)

                VStack(spacing: 2) {
                    Text(profile.person.name)
                        .font(MarqueeFont.body(21, .bold, relativeTo: .title2))
                        .foregroundStyle(hasBanner ? Color.mqInkOnArt : Color.mqInk)
                    // Muted inks are cut against the page. Over a photograph they're
                    // nearly gone, so on a banner this line takes a pinned light ink
                    // and a little shadow to lift it off whatever is behind it.
                    Text(subtitle(profile))
                        .font(.mqCaption)
                        .foregroundStyle(hasBanner ? Color.mqInkSoftOnArt : Color.mqInkMuted)
                }
                .shadow(color: .black.opacity(hasBanner ? 0.5 : 0), radius: 6, y: 1)

                if let headline = profile.headline { headlineRow(headline) }

                if isMe {
                    ButtonPair(alignment: .center) {
                        bannerButton("Edit profile", "square.and.pencil") { editing = true }
                        bannerButton("Change banner", "photo") { pickingBanner = true }
                    }
                    .padding(.top, 2)
                }
            }
            .frame(maxWidth: .infinity)
            .padding(.horizontal, MQ.gutter)
            // Over banner art the identity block is reading against a dark image, not
            // against the page. Flipping the scheme for this subtree turns every
            // semantic ink light at once, which is what the web client does by hand.
            .environment(\.colorScheme, hasBanner ? .dark : colorScheme)
        }
    }

    /// Glass over the art rather than a filled chip. A solid pill on a photograph
    /// reads as a sticker; glass reads as something resting on it.
    private func bannerButton(_ title: String, _ symbol: String,
                              action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Label(title, systemImage: symbol)
                .font(MarqueeFont.body(12.5, .semibold, relativeTo: .caption))
                .foregroundStyle(hasBanner ? Color.mqInkOnArt : Color.mqInk)
                .padding(.horizontal, 13)
                .padding(.vertical, 9)
        }
        .buttonStyle(.plain)
        .glassEffect(.regular.interactive(), in: .capsule)
    }

    private func subtitle(_ profile: ProfilePayload) -> String {
        var parts = ["@\(profile.username)"]
        if profile.isAdmin == true { parts.append("admin") }
        if let since = profile.memberSince, !since.isEmpty {
            parts.append("here since \(MQTime.medium(since))")
        }
        return parts.joined(separator: ", ")
    }

    private func headlineRow(_ headline: Headline) -> some View {
        FlowLayout(spacing: typeSize.isAccessibilitySize ? 24 : 10,
                   lineSpacing: 8, alignment: .center) {
            headlinePill(headline.shows, "shows")
            headlinePill(headline.episodes, "episodes")
            headlinePill(headline.movies, "movies")
            headlinePill(headline.hours, "hours")
        }
        .frame(maxWidth: .infinity)
        .padding(.top, 4)
    }

    private func headlinePill(_ value: Int, _ label: String) -> some View {
        VStack(spacing: 1) {
            Text(value.mqGrouped)
                .font(MarqueeFont.body(17, .bold, relativeTo: .title3))
                .foregroundStyle(hasBanner ? Color.mqBrassOnArt : Color.mqBrass)
                .monospacedDigit()
            Text(label)
                .font(MarqueeFont.body(11, .semibold, relativeTo: .caption2))
                .foregroundStyle(hasBanner ? Color.mqInkSoftOnArt : Color.mqInkMuted)
        }
        .shadow(color: .black.opacity(hasBanner ? 0.5 : 0), radius: 6, y: 1)
        .frame(minWidth: 70)
        .accessibilityElement(children: .combine)
        .accessibilityLabel("\(value) \(label)")
    }

    // MARK: - Sections

    @ViewBuilder
    private func favorites(_ profile: ProfilePayload) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader("Favorites").padding(.horizontal, MQ.gutter)
            if profile.favorites.isEmpty, !isMe {
                Text("No favorites picked yet.")
                    .font(.mqSub)
                    .foregroundStyle(Color.mqInkMuted)
                    .padding(.horizontal, MQ.gutter)
            } else {
                HorizontalRail {
                    ForEach(profile.favorites) { favorite in
                        NavigationLink(value: favorite.type == "show"
                                       ? Navigator.Route.show(favorite.id)
                                       : Navigator.Route.movie(favorite.id)) {
                            VStack(alignment: .leading, spacing: 5) {
                                PosterArt(url: favorite.poster)
                                Text(favorite.displayTitle)
                                    .font(.mqTile)
                                    .foregroundStyle(Color.mqInk)
                                    .lineLimit(1)
                                Text(favorite.year?.text ?? "")
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqInkMuted)
                            }
                            .frame(width: 104)
                        }
                        .buttonStyle(.plain)
                        .contextMenu {
                            if isMe {
                                Button("Remove favorite", systemImage: "star.slash", role: .destructive) {
                                    Task { await removeFavorite(favorite) }
                                }
                            }
                        }
                    }
                    if isMe {
                        Button { pickingFavorite = true } label: {
                            VStack(spacing: 6) {
                                Image(systemName: "plus")
                                    .font(.system(size: 20))
                                    .foregroundStyle(Color.mqBrass)
                                Text("Add favorite")
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqInkSoft)
                            }
                            .frame(width: 104, height: 156)
                            .background(Color.mqPanel, in: .rect(cornerRadius: MQ.radiusSmall))
                            .overlay(RoundedRectangle(cornerRadius: MQ.radiusSmall)
                                .strokeBorder(Color.mqHairline, style: StrokeStyle(lineWidth: 1, dash: [4, 3])))
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
        }
    }

    @ViewBuilder
    private func recapTeaser(_ profile: ProfilePayload) -> some View {
        if let year = profile.recapYears.first {
            NavigationLink(value: Navigator.Route.recap(year: year,
                                                        username: isMe ? nil : profile.username)) {
                recapCard(kicker: "Year in Review",
                          title: "\(isMe ? "Your" : profile.person.shortName + "'s") \(year), now showing",
                          detail: nil,
                          locked: false)
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("card.recap")
            .padding(.horizontal, MQ.gutter)
        } else if isMe, profile.recapSoon == true {
            recapCard(kicker: "Year in Review",
                      title: "\(profile.recapYear ?? Calendar.current.component(.year, from: Date())) is still being written",
                      detail: "Premieres \(profile.recapRelease.flatMap(MQTime.date(from:))?.formatted(.dateTime.month(.wide).day()) ?? "in December")",
                      locked: true)
                .padding(.horizontal, MQ.gutter)
        }
    }

    private func recapCard(kicker: String, title: String, detail: String?, locked: Bool) -> some View {
        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 3) {
                Text(kicker).mqLabelStyle().foregroundStyle(Color.mqBrass)
                Text(title)
                    .font(MarqueeFont.wordmark(19, relativeTo: .title3))
                    .foregroundStyle(Color.mqInk)
                if let detail {
                    Text(detail)
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkMuted)
                }
            }
            Spacer(minLength: 6)
            Image(systemName: locked ? "lock.fill" : "chevron.right")
                .foregroundStyle(Color.mqBrass)
        }
        .padding(15)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background {
            RoundedRectangle(cornerRadius: MQ.radius)
                .fill(Color.mqPanel)
        }
        .overlay(RoundedRectangle(cornerRadius: MQ.radius)
            .strokeBorder(Color.mqBrassDim.opacity(0.6), lineWidth: 1))
        .accessibilityElement(children: .combine)
    }

    @ViewBuilder
    private var watchedRails: some View {
        if let shows, !shows.items.isEmpty {
            watchedRail(shows, kind: "shows",
                        title: isMe ? "Shows you've watched" : "Shows watched")
        }
        if let films, !films.items.isEmpty {
            watchedRail(films, kind: "movies",
                        title: isMe ? "Movies you've watched" : "Movies watched")
        }
    }

    private func watchedRail(_ page: WatchedPage, kind: String, title: String) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader(title, count: "\(page.total)") {
                NavigationLink(value: Navigator.Route.watched(username: username, kind: kind)) {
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
            .padding(.horizontal, MQ.gutter)

            HorizontalRail {
                ForEach(page.items, id: \.uniqueID) { item in
                    WatchedTile(item: item, kind: kind).frame(width: MQ.watchedWidth)
                }
            }
        }
    }

    @ViewBuilder
    private var listsSection: some View {
        if !lists.isEmpty {
            VStack(alignment: .leading, spacing: 12) {
                SectionHeader(isMe ? "My lists" : "Shared lists", count: "\(lists.count)")
                    .padding(.horizontal, MQ.gutter)
                HorizontalRail {
                    ForEach(lists) { list in
                        ListCardView(list: list).frame(width: 172)
                    }
                }
            }
        }
    }

    private var hubLinks: some View {
        VStack(spacing: 0) {
            hubLink("Lists", "bookmark", destination: .lists)
            Divider().overlay(Color.mqHairline).padding(.leading, 46)
            hubLink("History", "clock.arrow.circlepath", destination: .history)
            if session.bookRequestConfig?.isEnabled == true {
                Divider().overlay(Color.mqHairline).padding(.leading, 46)
                hubLink("Book requests", "tray.and.arrow.down", destination: .bookRequests(query: nil))
            }
        }
        .mqPanel()
        .padding(.horizontal, MQ.gutter)
        .task { await session.loadBookRequestConfig(force: true) }
    }

    private func hubLink(_ title: String, _ symbol: String,
                         destination: Navigator.Route) -> some View {
        NavigationLink(value: destination) { hubLabel(title, symbol) }
            .buttonStyle(.plain)
    }

    private func hubLabel(_ title: String, _ symbol: String) -> some View {
        HStack(spacing: 12) {
            Image(systemName: symbol)
                .foregroundStyle(Color.mqBrass)
                .frame(width: 22)
            Text(title)
                .font(.mqSub)
                .foregroundStyle(Color.mqInk)
            Spacer()
            Image(systemName: "chevron.right")
                .font(.system(size: 12, weight: .semibold))
                .foregroundStyle(Color.mqInkMuted)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 14)
        .contentShape(.rect)
    }

    @ViewBuilder
    private var household: some View {
        if members.count > 1 {
            VStack(alignment: .leading, spacing: 12) {
                SectionHeader("Household", count: "\(members.count)")
                    .padding(.horizontal, MQ.gutter)
                HorizontalRail(spacing: 16) {
                    ForEach(members) { member in
                        NavigationLink(value: Navigator.Route.profile(member.username ?? "")) {
                            VStack(spacing: 6) {
                                AvatarView(person: member, size: 54,
                                           baseURL: session.server?.baseURL)
                                Text(member.name + (member.isMe == true ? " (you)" : ""))
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqInkSoft)
                                    .lineLimit(1)
                            }
                            .frame(width: 76)
                        }
                        .buttonStyle(.plain)
                        .disabled(member.username == nil)
                    }
                }
            }
        }
    }

    @ViewBuilder
    private func numbers(_ profile: ProfilePayload) -> some View {
        VStack(alignment: .leading, spacing: 16) {
            SectionHeader(isMe ? "Your numbers" : "\(profile.person.shortName)\u{2019}s numbers")
                .padding(.horizontal, MQ.gutter)
            if let stats {
                StatsSection(stats: stats, advanced: advanced)
            } else {
                VStack(spacing: 10) {
                    SkeletonBlock(height: 86, radius: MQ.radius)
                    SkeletonBlock(height: 190, radius: MQ.radius)
                }
                .padding(.horizontal, MQ.gutter)
            }
        }
    }

    private var signOut: some View {
        Button(role: .destructive) { confirmingUnpair = true } label: {
            Text("Unpair this device")
                .frame(maxWidth: .infinity)
        }
        .buttonStyle(.mqQuiet)
        .padding(.horizontal, MQ.gutter)
        .confirmationDialog("Unpair this device?", isPresented: $confirmingUnpair,
                            titleVisibility: .visible) {
            Button("Unpair", role: .destructive) {
                Task { await session.unpair() }
            }
        } message: {
            Text(Session.unpairWarning + " Your history stays on the server.")
        }
    }

    private func resolved(_ path: String) -> String {
        path.hasPrefix("http") ? path : (session.server?.baseURL.absoluteString ?? "") + path
    }

    // MARK: - Loading

    private func loadAll(force: Bool = false) async {
        guard let client = session.client else { return }
        let stats = isMe ? "stats" : "profile/\(username ?? "")/stats"
        let watched = "watched/\(who)"
        async let profile: Void = loadProfile(force: force)
        async let numbers: Void = statsData.load(force: force) { try await client.get(stats) }
        async let deeper: Void = advancedData.load(force: force) { try await client.get("\(stats)/advanced") }
        async let shows: Void = showsData.load(force: force) {
            try await client.get("\(watched)/shows", query: ["limit": "14"])
        }
        async let films: Void = filmsData.load(force: force) {
            try await client.get("\(watched)/movies", query: ["limit": "14"])
        }
        async let house: Void = membersData.load(force: force) { try await client.get("members") }
        // Lists are asked for by name, and only the server knows yours for certain.
        _ = await profile
        if let name = self.profile?.username {
            await listsData.load(force: force) { try await client.get("user/\(name)/lists") }
        }
        _ = await (numbers, deeper, shows, films, house)
    }

    private func loadProfile(force: Bool = false) async {
        guard let client = session.client else { return }
        let path = isMe ? "profile" : "profile/\(username ?? "")"
        await profileData.load(force: force) { try await client.get(path) }
    }

    private func removeFavorite(_ favorite: Favorite) async {
        guard let before = profile?.favorites else { return }
        profileData.mutate { $0.favorites.removeAll { $0.uniqueID == favorite.uniqueID } }
        failure = await session.deliver(
            .favorite(itemType: favorite.type, itemID: favorite.id, remove: true)).refusal
        if failure != nil { profileData.mutate { $0.favorites = before } }
    }
}

/// `GET /api/user/{username}/lists`
struct UserListsResponse: Codable, Sendable, Equatable {
    var user: Person
    var isMe: Bool
    var lists: [ListCard]

    enum CodingKeys: String, CodingKey {
        case user, lists
        case isMe = "is_me"
    }
}
