import Foundation
import SwiftUI

/// Everything the show screen knows and every way it changes.
///
/// Marking lives here rather than in the views because three different controls do
/// it — the continue-watching carousel, the episode tick, and "mark all" — and they
/// all have to agree instantly, before the server has answered.
@MainActor
@Observable
final class ShowModel {

    let showID: Int
    private(set) var detail: ShowDetail?
    private(set) var ratings: ShowRatings?
    private(set) var providers: WatchProviders?
    private(set) var requestStatus: RequestStatus?
    private(set) var error: String?
    /// Why the last change didn't go through. `error` is only for a page that never loaded.
    var failure: String?
    /// The last load failed, so this is an earlier copy.
    private(set) var isOffline = false
    private(set) var cachedAt: Date?
    /// Counts changes made here, so a load that was already out when one was made is asked
    /// for again instead of undoing it.
    @ObservationIgnored private var edits = 0

    /// Which season is expanded. Opens on the one holding your next episode.
    var openSeason: Int?
    /// Aired episodes, in order — the spine everything else indexes into.
    private(set) var watchable: [EpisodeRow] = []

    private let today = MQTime.today()
    private let generation = OfflineStore.shared.generation
    private var cacheKey: String { "show-\(showID)" }

    init(showID: Int) {
        self.showID = showID
        if let cached = OfflineStore.shared.cached(ShowDetail.self, for: cacheKey) {
            apply(cached, openingSeason: true)
            cachedAt = OfflineStore.shared.cacheDate(for: cacheKey)
        }
    }

    // MARK: - Derived

    var title: String { detail?.displayTitle ?? "" }
    var watchedCount: Int { watchable.count(where: \.watched) }
    /// Anything marked at all, specials included. Taking the show off the watchlist deletes
    /// every mark, so "not started" has to mean none, not none of the regular episodes.
    var hasHistory: Bool { detail?.hasHistory == true }
    var totalWatchable: Int { watchable.count }
    var progress: Double {
        totalWatchable > 0 ? Double(watchedCount) / Double(totalWatchable) : 0
    }
    var remaining: Int { max(0, totalWatchable - watchedCount) }
    var isComplete: Bool { totalWatchable > 0 && watchedCount == totalWatchable }

    /// Red once you've stopped watching, violet once a finished series is finished.
    var progressTint: ProgressBar.ProgressTint {
        if detail?.archived == true { return .stopped }
        if isComplete, detail?.isEnded == true { return .complete }
        return .brass
    }

    var nextEpisode: EpisodeRow? { watchable.first { !$0.watched } }

    /// The years a show ran, the way the hero states it: "2016–2021", or "2021–" for
    /// something still going.
    var yearsSpan: String {
        guard let info = detail?.info else { return detail?.year?.text ?? "" }
        guard let first = info.firstAir?.prefix(4), !first.isEmpty else {
            return detail?.year?.text ?? ""
        }
        guard let last = info.lastAir?.prefix(4), last != first else { return String(first) }
        return detail?.status == "Returning Series" ? "\(first)–" : "\(first)–\(last)"
    }

    /// How many aired episodes before this one are still unmarked — the "you're
    /// ahead" prompt exists so a jump never silently marks a whole run.
    func earlierUnwatched(before episode: EpisodeRow) -> Int {
        watchable.count { row in
            !row.watched && (row.season < episode.season
                             || (row.season == episode.season && row.number < episode.number))
        }
    }

    nonisolated static func aheadMessage(behind: Int) -> String {
        "\(behind) earlier episode\(behind == 1 ? " isn't" : "s aren't") marked yet"
    }

    func episode(season: Int, number: Int) -> EpisodeRow? {
        detail?.seasons.first { $0.season == season }?.episodes
            .first { $0.number == number }
    }

    // MARK: - Loading

    func load(session: Session, force: Bool = false) async {
        guard let client = session.client else { return }
        do {
            for _ in 0..<4 {
                let before = edits
                let fresh: ShowDetail = try await client.get("show/\(showID)")
                guard edits == before else { continue }
                if fresh != detail { apply(fresh, openingSeason: detail == nil || force) }
                store()
                isOffline = false
                cachedAt = Date()
                error = nil
                return
            }
        } catch {
            guard !Task.isCancelled else { return }
            if detail == nil { self.error = error.localizedDescription } else { isOffline = true }
        }
    }

    func loadRatings(session: Session) async {
        guard ratings == nil, let client = session.client else { return }
        ratings = try? await client.get("show/\(showID)/ratings", as: ShowRatings.self)
    }

    func loadProviders(session: Session) async {
        guard providers == nil, let client = session.client else { return }
        providers = try? await client.get("watch_providers/show/\(showID)", as: WatchProviders.self)
    }

    func loadRequestStatus(session: Session) async {
        guard session.requestConfig?.enabled == true else { return }
        await refreshRequestStatus(session: session)
    }

    /// Download progress is live data — while something is genuinely in flight, keep
    /// asking so the bar moves instead of sitting where it was when the page loaded.
    func pollRequestStatus(session: Session) async {
        while requestStatus?.isBusy == true {
            try? await Task.sleep(for: .seconds(8))
            guard !Task.isCancelled else { return }
            await refreshRequestStatus(session: session)
        }
    }

    func refreshRequestStatus(session: Session) async {
        guard let client = session.client else { return }
        // Keep the last answer through a blip, or the button vanishes and the polling stops.
        guard let fresh = try? await client.get("request/status/show/\(showID)", as: RequestStatus.self)
        else { return }
        requestStatus = fresh
        followDownload(session: session)
    }

    /// Something actually downloading belongs on the Lock Screen, not behind a page
    /// you have to keep open.
    func followDownload(session: Session) {
        guard let status = requestStatus, let detail else { return }
        if status.download != nil {
            LiveDownloads.shared.follow(itemType: "show", itemID: showID,
                                        title: detail.displayTitle,
                                        subtitle: detail.info?.networks?.first,
                                        poster: detail.poster, status: status, session: session)
        } else if status.state == .available {
            LiveDownloads.shared.finish(itemType: "show", itemID: showID)
        }
    }

    private func apply(_ fresh: ShowDetail, openingSeason: Bool) {
        var trimmed = fresh
        // Seasons TMDB lists but never produced come back empty — they'd render as
        // an accordion row that opens onto nothing.
        trimmed.seasons = fresh.seasons.filter { !$0.episodes.isEmpty }
        detail = trimmed
        rebuildWatchable()
        if openingSeason {
            openSeason = nextEpisode?.season ?? trimmed.seasons.last?.season
        }
    }

    private func rebuildWatchable() {
        watchable = (detail?.seasons ?? [])
            .flatMap(\.episodes)
            .filter { $0.season > 0 && $0.hasAired(asOf: today) }
            .sorted { ($0.season, $0.number) < ($1.season, $1.number) }
    }

    // MARK: - Marking

    enum MarkScope {
        /// Just this one.
        case single
        /// This one and every aired episode before it.
        case throughHere
    }

    func setWatched(_ watched: Bool, season: Int, number: Int,
                    scope: MarkScope = .single, session: Session) async {
        let before = detail
        applyLocally(watched: watched, season: season, number: number, scope: scope)
        settle(await session.deliver(
            .markEpisode(showID: showID, season: season, number: number,
                         unwatch: !watched, previous: scope == .throughHere)), before: before)
    }

    func setSeasonWatched(_ watched: Bool, season: Int, session: Session) async {
        guard let index = detail?.seasons.firstIndex(where: { $0.season == season }) else { return }
        let before = detail
        edit { detail in
            for episode in detail.seasons[index].episodes.indices {
                // Marking a season doesn't reach into the future; unmarking clears it all.
                if watched, !detail.seasons[index].episodes[episode].hasAired(asOf: today) { continue }
                detail.seasons[index].episodes[episode].mark(watched)
            }
            if watched { detail.followed = true }
        }
        settle(await session.deliver(
            .markSeason(showID: showID, season: season, unwatch: !watched)), before: before)
    }

    /// After a change was sent or queued, what's on screen is what this device believes, so
    /// it's what the next visit opens with. A refusal puts the page back and says why.
    private func settle(_ delivery: Session.Delivery, before: ShowDetail?) {
        failure = delivery.refusal
        guard failure != nil else { return store() }
        edits += 1
        detail = before
        rebuildWatchable()
    }

    private func store() {
        guard let detail else { return }
        OfflineStore.shared.cacheLater(detail, for: cacheKey, generation: generation)
    }

    private func edit(_ change: (inout ShowDetail) -> Void) {
        guard var current = detail else { return }
        change(&current)
        edits += 1
        detail = current
        rebuildWatchable()
    }

    /// Change a watch's date without toggling it.
    func setWatchDate(_ date: String, season: Int, number: Int, session: Session) async {
        guard let client = session.client else { return }
        let previous = episode(season: season, number: number)?.watchedAt
        mutateEpisode(season: season, number: number) { $0.watchedAt = date }
        failure = nil
        do {
            try await client.post("show/\(showID)/watch",
                                  body: MarkEpisodeRequest(season: season, number: number,
                                                           setDate: date),
                                  as: MarkResponse.self)
            store()
        } catch {
            mutateEpisode(season: season, number: number) { $0.watchedAt = previous }
            failure = error.localizedDescription
        }
    }

    private func applyLocally(watched: Bool, season: Int, number: Int, scope: MarkScope) {
        edit { detail in
            for block in detail.seasons.indices {
                for index in detail.seasons[block].episodes.indices {
                    let episode = detail.seasons[block].episodes[index]
                    let isTarget = episode.season == season && episode.number == number
                    let isEarlier = scope == .throughHere && watched && !episode.watched
                        && episode.season > 0 && episode.hasAired(asOf: today)
                        && (episode.season, episode.number) < (season, number)
                    guard isTarget || isEarlier else { continue }
                    detail.seasons[block].episodes[index].mark(watched)
                }
            }
            // The server follows a show for you the moment you mark any of it.
            if watched { detail.followed = true }
        }
    }

    private func mutateEpisode(season: Int, number: Int, _ change: (inout EpisodeRow) -> Void) {
        edit { detail in
            guard let block = detail.seasons.firstIndex(where: { $0.season == season }),
                  let index = detail.seasons[block].episodes.firstIndex(where: { $0.number == number })
            else { return }
            change(&detail.seasons[block].episodes[index])
        }
    }

    // MARK: - Show-level actions

    func follow(session: Session) async {
        guard let client = session.client else { return }
        detail?.followed = true
        failure = nil
        do {
            try await client.post("show/\(showID)/follow", body: FollowRequest(), as: Empty.self)
        } catch {
            detail?.followed = false
            failure = error.localizedDescription
        }
        await load(session: session)
    }

    func setArchived(_ archived: Bool, session: Session) async {
        let before = detail
        edit { $0.archived = archived }
        settle(await session.deliver(.archiveShow(showID: showID, archived: archived)), before: before)
    }

    func rate(_ rating: Int?, session: Session) async {
        let before = detail
        edit { $0.rating = rating }
        settle(await session.deliver(.rateShow(showID: showID, rating: rating)), before: before)
    }

    /// Take a show you haven't started back off your watchlist. Nothing's been
    /// watched, so there's no history to lose and no need to ask.
    func removeFromWatchlist(session: Session) async {
        guard let client = session.client else { return }
        detail?.followed = false
        detail?.archived = false
        failure = nil
        do {
            try await client.post("show/\(showID)/follow",
                                  body: FollowRequest(unfollow: true, ifUnwatched: true), as: Empty.self)
            store()
        } catch {
            detail?.followed = true
            failure = error.localizedDescription
        }
    }

    /// Unfollow removes the show *and every watch of it* — the server is explicit
    /// about that, so the confirmation has to be too. False when it's still there.
    func remove(session: Session) async -> Bool {
        guard let client = session.client else { return false }
        failure = nil
        do {
            try await client.post("show/\(showID)/follow",
                                  body: FollowRequest(unfollow: true), as: Empty.self)
        } catch {
            failure = error.localizedDescription
            return false
        }
        OfflineStore.shared.forget(cacheKey)
        return true
    }
}
