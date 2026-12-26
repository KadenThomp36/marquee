import SwiftUI

/// A film. The same hero as a show, minus everything about episodes.
struct MovieScreen: View {
    let movieID: Int

    @Environment(Session.self) private var session
    @Environment(\.dynamicTypeSize) private var typeSize
    @Environment(\.colorScheme) private var colorScheme

    @State private var movie: MovieDetail?
    @State private var providers: WatchProviders?
    @State private var requestStatus: RequestStatus?
    @State private var error: String?
    @State private var showingGallery = false
    @State private var showingRequestSheet = false
    @State private var rating: Int?
    @State private var gate = SpoilerGate()
    /// Taking a watched film off your shelf loses when you saw it and what you gave it.
    @State private var confirmingRemove = false
    /// Why the last change didn't go through.
    @State private var failure: String?
    /// Counts changes made here, so a load that was out when one was made doesn't undo it.
    @State private var edits = 0

    var body: some View {
        MarqueeScreen {
            if let movie {
                FoldSpread(refresh: { await load() }) {
                    hero(movie)
                    about(movie)
                } trailing: {
                    ReviewsSection(itemType: "movie", itemID: movieID, subject: "this movie")
                }
                // See ShowScreen: the wash belongs behind the page, not inside the
                // scrolling column, or the safe area can't be reached.
                .background(alignment: .top) {
                    heroBackdrop(movie).ignoresSafeArea(edges: .top)
                }
            } else if let error {
                LoadFailure(message: error) { await load() }
            } else {
                SkeletonBlock(height: 240).padding(MQ.gutter)
            }
        }
        .navigationTitle(movie?.displayTitle ?? "Movie")
        .navigationBarTitleDisplayMode(.inline)
        .environment(gate)
        .onChange(of: movie?.isWatched) { _, watched in gate.earned = watched ?? false }
        .loads { await load() }
        .task { await loadProviders() }
        .task {
            await session.loadRequestConfig()
            await refreshRequest()
        }
        .task(id: requestStatus?.isBusy) { await pollRequest() }
        .failureBanner($failure)
        .confirmationDialog("Remove \(movie?.displayTitle ?? "this movie")?", isPresented: $confirmingRemove,
                            titleVisibility: .visible) {
            Button("Remove movie", role: .destructive) { Task { await setState("none") } }
        } message: {
            Text("Its watch date and your rating are deleted.")
        }
        .fullScreenCover(isPresented: $showingGallery) {
            ArtworkGallery(itemType: "movie", itemID: movieID, title: movie?.displayTitle ?? "")
        }
        .sheet(isPresented: $showingRequestSheet) {
            if let status = requestStatus {
                MovieRequestSheet(movieID: movieID, status: status) { await refreshRequest() }
            }
        }
    }

    @ViewBuilder
    private func heroBackdrop(_ movie: MovieDetail) -> some View {
        if let backdrop = movie.info?.backdrop {
            BackdropWash(url: backdrop, height: 250 + 120,
                         opacity: colorScheme == .light ? 0.15 : 0.28, blur: 3)
        }
    }

    @ViewBuilder
    private func hero(_ movie: MovieDetail) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack(alignment: .top, spacing: 16) {
                Button { showingGallery = true } label: {
                    PosterArt(url: movie.poster, radius: 14)
                        .frame(width: MQ.heroPoster(typeSize))
                        .overlay(alignment: .bottomTrailing) { ArtworkMark().padding(6) }
                }
                .buttonStyle(.plain)
                .accessibilityLabel("\(movie.displayTitle) poster. Opens the artwork gallery.")

                VStack(alignment: .leading, spacing: 7) {
                    if let tagline = movie.info?.tagline, !tagline.isEmpty {
                        Text(tagline)
                            .font(.mqCaption).italic()
                            .foregroundStyle(Color.mqInkMuted)
                            .lineLimit(2)
                    }
                    ChipRow {
                        if let cert = movie.info?.contentRating, !cert.isEmpty {
                            MetaChip(text: cert)
                        }
                        RatingChip(imdb: movie.info?.imdb, tmdbVote: movie.info?.vote)
                        if let runtime = LibraryFormat.runtime(movie.info?.runtime ?? movie.runtime) {
                            MetaChip(text: runtime)
                        }
                        if let genres = movie.info?.genres, !genres.isEmpty {
                            MetaChip(text: genres.prefix(2).joined(separator: ", "))
                        }
                    }
                    Text(facts(movie))
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkSoft)
                        .fixedSize(horizontal: false, vertical: true)

                    // Beside the poster, where there's room, rather than in the
                    // empty band underneath it.
                    if movie.isWatched {
                        StarRating(rating: $rating) { value in
                            Task { await rate(value) }
                        }
                        .padding(.top, 2)
                    }
                }
            }

            HStack(spacing: 8) {
                Button {
                    if movie.isWatched { confirmingRemove = true } else { Task { await setState("watched") } }
                } label: {
                    Label(movie.isWatched ? "Watched" : "Mark watched", systemImage: "checkmark")
                        .font(.mqSub)
                }
                .buttonStyle(.borderedProminent)
                .tint(movie.isWatched ? Color.mqPanelRaised : Color.mqBrassFill)
                .foregroundStyle(movie.isWatched ? Color.mqInkSoft : Color.mqBrassOnFill)

                if movie.state == nil {
                    Button {
                        Task { await setState("watchlist") }
                    } label: {
                        Label("Watchlist", systemImage: "bookmark")
                            .font(.mqSub)
                    }
                    .buttonStyle(.bordered)
                    .tint(Color.mqBrass)
                }

                if session.requestConfig?.enabled == true, let status = requestStatus {
                    RequestButton(status: status) { showingRequestSheet = true }
                }
            }

            ChipRow {
                FavoriteChip(itemType: "movie", itemID: movieID)
                AddToListChip(itemType: "movie", itemID: movieID)
                if let url = session.webLink("movie/\(movieID)") {
                    ShareLink(item: url) {
                        Label("Share", systemImage: "square.and.arrow.up")
                            .labelStyle(.titleAndIcon)
                    }
                    .buttonStyle(.mqChip)
                }
                if let imdbID = movie.info?.imdbID, !imdbID.isEmpty,
                   let url = URL(string: "https://www.imdb.com/title/\(imdbID)/") {
                    Link(destination: url) {
                        Label("IMDb", systemImage: "arrow.up.right.square")
                            .labelStyle(.titleAndIcon)
                    }
                    .buttonStyle(.mqChip)
                }
                if movie.state != nil {
                    ChipButton(title: "Remove", symbol: "trash", isDestructive: true) {
                        if movie.isWatched { confirmingRemove = true } else { Task { await setState("none") } }
                    }
                }
            }
        }
        .padding(.horizontal, MQ.gutter)
        .padding(.top, 12)
    }

    @ViewBuilder
    private func about(_ movie: MovieDetail) -> some View {
        if let overview = movie.info?.overview, !overview.isEmpty {
            ExpandableText(text: overview).padding(.horizontal, MQ.gutter)
        }

        WhereToWatch(providers: providers, isOnPlex: requestStatus?.state == .available)

        if let cast = movie.info?.cast, !cast.isEmpty {
            DetailSection(title: "Cast") { CastStrip(people: cast) }
        }
    }

    private func facts(_ movie: MovieDetail) -> String {
        var parts: [String] = []
        if let year = movie.year?.value { parts.append(String(year)) }
        if let directors = movie.info?.directors, !directors.isEmpty {
            parts.append("directed by \(directors.joined(separator: ", "))")
        }
        return parts.joined(separator: ", ")
    }

    // MARK: - Actions

    private func load() async {
        guard let client = session.client else { return }
        let store = OfflineStore.shared
        let generation = store.generation
        // The copy from last time, until the server answers.
        if movie == nil, let cached = store.cached(MovieDetail.self, for: "movie-\(movieID)") {
            movie = cached
            rating = cached.myRating
        }
        let before = edits
        do {
            let fresh: MovieDetail = try await client.get("movie/\(movieID)")
            guard edits == before else { return }
            movie = fresh
            rating = fresh.myRating
            error = nil
            store.cacheLater(fresh, for: "movie-\(movieID)", generation: generation)
        } catch {
            if movie == nil, !Task.isCancelled { self.error = error.localizedDescription }
        }
    }

    private func loadProviders() async {
        guard providers == nil, let client = session.client else { return }
        providers = try? await client.get("watch_providers/movie/\(movieID)", as: WatchProviders.self)
    }

    /// While something is in flight, keep asking so the bar moves.
    private func pollRequest() async {
        while requestStatus?.isBusy == true {
            try? await Task.sleep(for: .seconds(8))
            guard !Task.isCancelled else { return }
            await refreshRequest()
        }
    }

    private func refreshRequest() async {
        guard session.requestConfig?.enabled == true, let client = session.client else { return }
        // Keep the last answer through a blip, or the button vanishes and the polling stops.
        guard let fresh = try? await client.get("request/status/movie/\(movieID)", as: RequestStatus.self)
        else { return }
        requestStatus = fresh
        guard let status = requestStatus, let movie else { return }
        if status.download != nil {
            LiveDownloads.shared.follow(itemType: "movie", itemID: movieID,
                                        title: movie.displayTitle,
                                        subtitle: movie.year?.text,
                                        poster: movie.poster, status: status, session: session)
        } else if status.state == .available {
            LiveDownloads.shared.finish(itemType: "movie", itemID: movieID)
        }
    }

    private func setState(_ state: String) async {
        let before = movie
        edits += 1
        movie?.state = state == "none" ? nil : state
        settle(await session.deliver(.movieState(movieID: movieID, state: state, rating: nil)), before: before)
    }

    private func rate(_ value: Int?) async {
        let before = movie
        edits += 1
        movie?.myRating = value
        settle(await session.deliver(
            .movieState(movieID: movieID, state: "watched", rating: value,
                        clearsRating: value == nil)), before: before)
    }

    /// A refusal puts the page back and says why.
    private func settle(_ delivery: Session.Delivery, before: MovieDetail?) {
        failure = delivery.refusal
        guard failure != nil else { return }
        movie = before
        rating = before?.myRating
    }
}
