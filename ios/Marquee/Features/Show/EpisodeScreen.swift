import SwiftUI

/// One episode. The still runs to the edges, the overview stays behind a curtain
/// until you've watched it, and the only button that matters is the big one.
struct EpisodeScreen: View {
    let showID: Int
    let season: Int
    let number: Int

    @Environment(Session.self) private var session
    @State private var episode: EpisodeDetail?
    @State private var error: String?
    @State private var aheadPrompt = false
    @State private var busy = false
    /// Why the last mark didn't go through.
    @State private var failure: String?
    /// Counts marks made here, so a load that was out when one was made doesn't undo it.
    @State private var edits = 0
    /// One decision for the whole page: summary and comments reveal together.
    @State private var gate = SpoilerGate()

    var body: some View {
        MarqueeScreen {
            if let episode {
                ScrollView {
                    VStack(alignment: .leading, spacing: 20) {
                        Color.clear.frame(height: 214)
                        details(episode)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.bottom, 30)
                }
                .scrollEdgeEffectStyle(.soft, for: .top)
                .mqTopEdgeBlur()
                .background(alignment: .top) {
                    still(episode).ignoresSafeArea(edges: .top)
                }
            } else if let error {
                LoadFailure(message: error) { await load() }
            } else {
                VStack(spacing: 14) {
                    SkeletonBlock(height: 210, radius: 0)
                    SkeletonBlock(height: 24).frame(width: 240).padding(.horizontal, MQ.gutter)
                }
            }
        }
        // The page names the show itself, and a title up here sits on the art.
        .mqUntitledNavigationBar()
        .environment(gate)
        .onChange(of: episode?.watched) { _, watched in gate.earned = watched ?? false }
        .loads { await load() }
        .failureBanner($failure)
        .confirmationDialog(aheadMessage, isPresented: $aheadPrompt, titleVisibility: .visible) {
            if let episode, let behind = episode.earlierUnwatched {
                Button("Mark all \(behind + 1) up to here") {
                    Task { await mark(watched: true, previous: true) }
                }
                Button("Just this episode") {
                    Task { await mark(watched: true, previous: false) }
                }
                Button("Cancel", role: .cancel) {}
            }
        }
    }

    // MARK: - Pieces

    @ViewBuilder
    private func still(_ episode: EpisodeDetail) -> some View {
        // Still → season poster → show backdrop → show poster: whatever exists, so a
        // show with no episode art still gets a hero rather than a grey box.
        let art = [episode.still, episode.seasonPoster, episode.showBackdrop, episode.showPoster]
            .compactMap { $0 }.first { !$0.isEmpty }
        // Tall enough to cover the bar it reaches up under as well as the hero.
        BackdropWash(url: art, height: 214 + 120, fadeFrom: 0.5)
    }

    @ViewBuilder
    private func details(_ episode: EpisodeDetail) -> some View {
        VStack(alignment: .leading, spacing: 16) {
            VStack(alignment: .leading, spacing: 6) {
                // The way up to the series: Back doesn't lead there if you arrived from
                // search, a notification or a widget.
                NavigationLink(value: Navigator.Route.show(showID)) {
                    HStack(spacing: 4) {
                        Text(episode.showTitle ?? "Show")
                            .lineLimit(1)
                        Image(systemName: "chevron.right")
                            .font(.system(size: 10, weight: .bold))
                    }
                    .font(MarqueeFont.body(13, .bold, relativeTo: .caption))
                    .foregroundStyle(Color.mqBrass)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("\(episode.showTitle ?? "Show"). Opens the series.")

                Text(episode.displayTitle)
                    .font(MarqueeFont.body(24, .bold, relativeTo: .title))
                    .foregroundStyle(Color.mqInk)

                HStack(spacing: 12) {
                    Text(episode.code)
                        .foregroundStyle(Color.mqBrass)
                        .fontWeight(.bold)
                    if let runtime = episode.runtime, runtime > 0 {
                        Text("\(runtime) min")
                    }
                    if let air = episode.airDate, !air.isEmpty {
                        Text(MQTime.medium(air))
                    }
                }
                .font(.mqSub)
                .foregroundStyle(Color.mqInkSoft)

                HStack(spacing: 8) {
                    RatingChip(imdb: episode.imdb, tmdbVote: episode.extra?.vote ?? episode.rating)
                    if episode.watched, let watchedAt = episode.watchedAt {
                        Text("Watched \(MQTime.medium(watchedAt))")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkMuted)
                    }
                }
                .padding(.top, 2)
            }

            if let overview = episode.overview, !overview.isEmpty {
                SpoilerCover(what: "The summary",
                             subject: episode.code) {
                    Text(overview)
                        .font(.mqBody)
                        .foregroundStyle(Color.mqInkSoft)
                        .lineSpacing(3)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
            }

            credits(episode)
            markButton(episode)

            if let guests = episode.extra?.guests, !guests.isEmpty {
                VStack(alignment: .leading, spacing: 10) {
                    SectionHeader("Guest stars")
                    CastStrip(people: guests)
                        .padding(.horizontal, -MQ.gutter)
                }
            }

            ReviewsSection(itemType: "episode", itemID: episode.reviewKey,
                           subject: episode.code)
                .padding(.horizontal, -MQ.gutter)

            episodeNav(episode)
        }
        .padding(.horizontal, MQ.gutter)
        .padding(.top, -44)
    }

    @ViewBuilder
    private func credits(_ episode: EpisodeDetail) -> some View {
        let directors = episode.extra?.directors ?? []
        let writers = episode.extra?.writers ?? []
        if !directors.isEmpty || !writers.isEmpty {
            FlowLayout(spacing: 18, lineSpacing: 10) {
                if !directors.isEmpty {
                    creditBlock("Directed by", directors.joined(separator: ", "))
                }
                if !writers.isEmpty {
                    creditBlock("Written by", writers.joined(separator: ", "))
                }
            }
        }
    }

    private func creditBlock(_ label: String, _ names: String) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(label).mqLabelStyle()
            Text(names)
                .font(.mqSub)
                .foregroundStyle(Color.mqInkSoft)
        }
        .accessibilityElement(children: .combine)
    }

    private func markButton(_ episode: EpisodeDetail) -> some View {
        HStack(spacing: 10) {
            Button {
                Task { await tapMark(episode) }
            } label: {
                Label(episode.watched ? "Watched" : "Mark watched", systemImage: "checkmark")
                    .font(MarqueeFont.body(15, .bold, relativeTo: .headline))
                    .padding(.vertical, 4)
            }
            .buttonStyle(.borderedProminent)
            .tint(episode.watched ? Color.mqPanelRaised : Color.mqBrassFill)
            .foregroundStyle(episode.watched ? Color.mqInkSoft : Color.mqBrassOnFill)
            .disabled(busy)
            .sensoryFeedback(.success, trigger: episode.watched)

            if let url = session.webLink("show/\(showID)/e/\(season)/\(number)") {
                ShareLink(item: url) {
                    Image(systemName: "square.and.arrow.up")
                        .frame(width: 18, height: 18)
                }
                .buttonStyle(.mqChip)
                .accessibilityLabel("Share episode")
            }
        }
    }

    private func episodeNav(_ episode: EpisodeDetail) -> some View {
        HStack {
            if let prev = episode.prev {
                NavigationLink(value: Navigator.Route.episode(showID: showID,
                                                              season: prev.season,
                                                              number: prev.number)) {
                    Label("Previous", systemImage: "chevron.left")
                        .labelStyle(.titleAndIcon)
                        .font(.mqSub)
                }
                .buttonStyle(.mqChip)
            }
            Spacer(minLength: 8)
            if let next = episode.next {
                NavigationLink(value: Navigator.Route.episode(showID: showID,
                                                              season: next.season,
                                                              number: next.number)) {
                    HStack(spacing: 5) {
                        Text("Next episode")
                        Image(systemName: "chevron.right")
                    }
                    .font(.mqSub)
                }
                .buttonStyle(.mqChip)
            }
        }
        .padding(.top, 8)
    }

    private var aheadMessage: String {
        guard let behind = episode?.earlierUnwatched, behind > 0 else { return "" }
        return ShowModel.aheadMessage(behind: behind)
    }

    // MARK: - Actions

    private func load() async {
        guard let client = session.client else { return }
        let store = OfflineStore.shared
        let generation = store.generation
        let key = "episode-\(showID)-\(season)-\(number)"
        // The copy from last time, until the server answers.
        if episode == nil { episode = store.cached(EpisodeDetail.self, for: key) }
        let before = edits
        do {
            let fresh = try await client.get("show/\(showID)/episode/\(season)/\(number)",
                                             as: EpisodeDetail.self)
            guard edits == before else { return }
            episode = fresh
            error = nil
            store.cacheLater(fresh, for: key, generation: generation)
        } catch {
            if episode == nil, !Task.isCancelled { self.error = error.localizedDescription }
        }
    }

    private func tapMark(_ episode: EpisodeDetail) async {
        if !episode.watched, season > 0, (episode.earlierUnwatched ?? 0) > 0 {
            aheadPrompt = true
            return
        }
        await mark(watched: !episode.watched, previous: false)
    }

    private func mark(watched: Bool, previous: Bool) async {
        busy = true
        defer { busy = false }
        let before = episode
        edits += 1
        episode?.watched = watched
        episode?.watchedAt = watched ? MQTime.stamp() : nil
        if previous { episode?.earlierUnwatched = 0 }

        failure = await session.deliver(
            .markEpisode(showID: showID, season: season, number: number,
                         unwatch: !watched, previous: previous)).refusal
        if failure != nil { episode = before }
    }
}
