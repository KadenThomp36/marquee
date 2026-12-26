import Foundation
import os

/// Drains the offline write queue whenever there's a server to drain it into.
///
/// Replay is safe because of how the server is built: episode marks are
/// `INSERT OR IGNORE` rows keyed by (user, show, season, number), and state changes
/// are last-write-wins. So a write that already landed simply does nothing the second
/// time, and the only thing this has to get right is *stopping* — a write the server
/// rejects outright is dropped rather than retried forever.
public actor SyncCoordinator {

    public static let shared = SyncCoordinator()

    private var running = false
    private let logger = Logger(subsystem: "dev.kadenthompson.marquee", category: "sync")

    private init() {}

    /// How many writes are still waiting — Settings shows this so a queue that can't
    /// drain is visible rather than silent.
    public nonisolated var pendingCount: Int { OfflineStore.shared.pending().count }

    @MainActor
    public func replayPending(session: Session) async {
        guard let client = session.client else { return }
        await drain(with: client, session: session)
    }

    private func drain(with client: MarqueeClient, session: Session) async {
        guard !running else { return }
        running = true
        defer { running = false }

        let queue = OfflineStore.shared.pending().sorted { $0.createdAt < $1.createdAt }
        guard !queue.isEmpty else { return }
        logger.info("replaying \(queue.count) queued write(s)")

        var celebrations: [Celebration] = []
        var landed = 0
        for write in queue {
            // An undo or a newer write may have taken this one off the queue since the replay began.
            guard OfflineStore.shared.pending().contains(where: { $0.id == write.id }) else { continue }
            do {
                let answer = try await Self.perform(write.kind, with: client,
                                                    markedAt: MQTime.stamp(write.createdAt))
                celebrations.append(contentsOf: answer?.celebrate ?? [])
                OfflineStore.shared.remove(write.id)
                landed += 1
            } catch let error as APIError where error.isTransient {
                // Still offline, or the server is unhappy in a way that might pass.
                logger.info("replay paused: \(error.localizedDescription, privacy: .public)")
                break
            } catch APIError.unauthorized {
                logger.error("replay hit an expired session; stopping")
                break
            } catch {
                // A permanent rejection: the show was removed, the list was deleted.
                // Dropping it is the only way the queue ever empties.
                logger.error("dropping unreplayable write \(write.summary, privacy: .public)")
                OfflineStore.shared.remove(write.id)
            }
        }

        guard landed > 0 else { return }
        let earned = celebrations
        await MainActor.run {
            session.enqueue(earned)
            // What's on screen was drawn before these reached the server.
            session.noteWatched()
        }
    }

    /// Sends one change. The answer is only there for a mark, which can earn a celebration.
    ///
    /// `markedAt` is when a queued mark was really made. The server dates a plain mark at the
    /// moment it arrives, so an episode watched on a flight would otherwise be logged for
    /// whenever the phone next found the server.
    static func perform(_ kind: PendingWrite.Kind, with client: MarqueeClient,
                        markedAt: String? = nil) async throws -> MarkResponse? {
        switch kind {
        case let .markEpisode(showID, season, number, unwatch, previous):
            let date = unwatch || previous ? nil : markedAt
            return try await client.post(
                "show/\(showID)/watch",
                body: MarkEpisodeRequest(season: season, number: number,
                                         unwatch: unwatch ? true : nil,
                                         previous: previous ? true : nil,
                                         setDate: date),
                as: MarkResponse.self)

        case let .markSeason(showID, season, unwatch):
            return try await client.post(
                "show/\(showID)/season/\(season)/watch",
                body: MarkSeasonRequest(unwatch: unwatch ? true : nil),
                as: MarkResponse.self)

        case let .rateShow(showID, rating):
            let request = rating.map { FollowRequest(rating: $0) } ?? FollowRequest.clearRating
            try await client.post("show/\(showID)/follow", body: request, as: Empty.self)
            return nil

        case let .archiveShow(showID, archived):
            try await client.post("show/\(showID)/follow",
                                  body: FollowRequest(archived: archived), as: Empty.self)
            return nil

        case let .movieState(movieID, state, rating, watchedAt, addedAt, clearsRating):
            try await client.post("movie/\(movieID)/state",
                                  body: MovieStateRequest(state: state, rating: rating,
                                                          watchedAt: watchedAt, addedAt: addedAt,
                                                          clearsRating: clearsRating == true),
                                  as: Empty.self)
            return nil

        case let .listToggle(listID, itemType, itemID, remove):
            try await client.post("list/\(listID)/item",
                                  body: ListItemToggle(itemType: itemType, itemID: itemID,
                                                       remove: remove ? true : nil),
                                  as: Empty.self)
            return nil

        case let .favorite(itemType, itemID, remove):
            if remove {
                try await client.delete("favorites/\(itemType)/\(itemID)", as: Empty.self)
            } else {
                try await client.post("favorites",
                                      body: FavoriteRequest(itemType: itemType, itemID: itemID),
                                      as: Empty.self)
            }
            return nil

        case let .readingProgress(kind, itemID, progress):
            try await client.post("\(kind)/\(itemID)/state",
                                  body: ReadingStateRequest(progress: progress), as: Empty.self)
            return nil

        case let .readingState(kind, itemID, state):
            let request = state == "none"
                ? ReadingStateRequest.remove
                : ReadingStateRequest(state: ReadingState(rawValue: state))
            try await client.post("\(kind)/\(itemID)/state", body: request, as: Empty.self)
            return nil

        case let .readingRestore(kind, itemID, request):
            try await client.post("\(kind)/\(itemID)/restore", body: request, as: Empty.self)
            return nil

        case let .storyEnd(bookID, page):
            try await client.post("book/\(bookID)/end",
                                  body: StoryEndRequest(endPage: page), as: Empty.self)
            return nil

        case let .review(itemType, itemID, rating, body):
            try await client.post("reviews/\(itemType)/\(itemID)",
                                  body: PostReviewRequest(rating: rating, body: body),
                                  as: Empty.self)
            return nil
        }
    }
}
