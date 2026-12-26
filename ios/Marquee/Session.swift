import Foundation
import SwiftUI
import UIKit
import os

/// App-wide state: who we're paired with, who we are, and the queue of celebrations
/// waiting to be shown. Everything that needs the server goes through `client`, which
/// only exists once a server is paired — so an unpaired build genuinely cannot reach
/// anything.
@MainActor
@Observable
public final class Session {

    public enum Phase: Equatable {
        /// Reading the Keychain on launch.
        case starting
        /// No server yet — show the pairing screen.
        case unpaired
        /// Paired and usable.
        case ready
    }

    public private(set) var phase: Phase = .starting
    public private(set) var server: PairedServer?
    public private(set) var me: Person?
    /// Set when the session was rejected, so the pairing screen can say why.
    public private(set) var signedOutReason: String?

    /// Celebrations waiting their turn. The fanfare shows one at a time.
    public var celebrationQueue: [Celebration] = []
    /// Titles already on one of your lists — one small fetch, reused by every tile.
    public private(set) var listMembership: [String: Int] = [:]
    /// Overseerr availability, fetched once per launch.
    public private(set) var requestConfig: RequestConfig?
    /// Who movie and TV requests are made as, or why they can't be.
    public private(set) var requestAccount: OverseerrAccount?
    /// Whether the server has a book downloader (Shelfmark) wired up.
    public private(set) var bookRequestConfig: BookRequestConfig?
    /// Bumped whenever an episode is marked somewhere Watch Next can't see — the
    /// screening room — so Home refetches instead of showing the old card.
    public private(set) var watchRevision = 0

    private let logger = Logger(subsystem: "dev.kadenthompson.marquee", category: "session")
    private static let meKey = "me"
    private static let membershipKey = "list-membership"

    public var client: MarqueeClient? { server.map { MarqueeClient(server: $0) } }
    public var isPaired: Bool { server != nil }

    /// The name this device registers under, and the placeholder in the pairing field.
    public static var suggestedDeviceName: String {
        let name = UIDevice.current.name
        return name.isEmpty ? UIDevice.current.model : name
    }

    public init() {}

    // MARK: - Lifecycle

    public func start() async {
        #if DEBUG
        // A hermetic starting point for the UI tests. Debug-only, opt-in per launch,
        // and it only ever *removes* a pairing — it can't create or point at one.
        if ProcessInfo.processInfo.arguments.contains("-mq-reset-pairing") {
            Vault.clear()
            OfflineStore.shared.clearAll()
        }
        #endif
        guard let stored = Vault.load() else {
            phase = .unpaired
            return
        }
        server = stored
        // The cached copy carries the feature flags, without which the Library has no Reading
        // or Games until the server answers, and none at all offline.
        let cached = OfflineStore.shared.cached(MeResponse.self, for: Self.meKey)
        me = cached.flatMap { $0.username == stored.username ? $0.person : nil }
            ?? Person(id: nil, username: stored.username, displayName: stored.displayName,
                      avatar: nil, banner: nil, features: nil, isAdmin: stored.isAdmin, isMe: true)
        listMembership = OfflineStore.shared.cached(ListMembership.self, for: Self.membershipKey)?.members ?? [:]
        // MainTabView re-reads /api/me as soon as it appears.
        phase = .ready
    }

    /// Re-read `/api/me`: it's the session check *and* the source of the feature flags
    /// that decide whether Reading exists at all.
    public func refreshMe() async {
        guard let client else { return }
        do {
            let response: MeResponse = try await client.get("me")
            // Unpaired while it was out: this answer is about someone who has left.
            guard client.server.token == server?.token else { return }
            if me != response.person { me = response.person }
            OfflineStore.shared.cache(response, for: Self.meKey)
            if var server {
                server.username = response.username
                server.displayName = response.person.name
                server.isAdmin = response.isAdmin ?? false
                if server != self.server {
                    self.server = server
                    Vault.save(server)
                }
            }
        } catch APIError.unauthorized {
            OfflineStore.shared.keep(for: client.server.username)
            signOutLocally(reason: "That device was unpaired from the server.")
        } catch let error as APIError where error.isTransient {
            // Offline: keep going with what the Keychain remembered.
        } catch {
            // Carry on the same way, but `me` may be missing its feature flags.
            logger.error("couldn't refresh /api/me: \(error.localizedDescription, privacy: .public)")
        }
    }

    /// Take a freshly-paired server. Throws if the Keychain refused it — pairing that
    /// only lives in memory would silently unpair on the next launch.
    public func adopt(server: PairedServer, me person: Person?) throws {
        let status = Vault.save(server)
        guard status == errSecSuccess else {
            throw VaultError.keychain(status)
        }
        OfflineStore.shared.claim(for: server.username)
        self.server = server
        self.me = person
        signedOutReason = nil
        phase = .ready
    }

    /// What unpairing costs, counting changes that would never reach the server.
    public static var unpairWarning: String {
        let waiting = OfflineStore.shared.pending().count
        let cost = "Marquee forgets your server address and signs this device out."
        guard waiting > 0 else { return cost }
        return cost + " \(waiting) change\(waiting == 1 ? " that hasn\u{2019}t" : "s that haven\u{2019}t") synced will be lost."
    }

    /// Unpair: revoke server-side first so the token dies even if the app is deleted
    /// straight after, then forget everything locally.
    public func unpair() async {
        if let client {
            _ = try? await client.post("logout", as: Empty.self)
        }
        OfflineStore.shared.clearAll()
        signOutLocally(reason: nil)
    }

    public func signOutLocally(reason: String?) {
        Vault.clear()
        // Art is cached to disk now, and some of it — banners, uploads — came from
        // the server itself. Unpairing forgets everything, including the pictures.
        ArtLoader.shared.clear()
        WidgetBridge.clear()
        Notifications.shared.clearAll()
        server = nil
        me = nil
        listMembership = [:]
        requestConfig = nil
        requestAccount = nil
        bookRequestConfig = nil
        celebrationQueue = []
        Navigator.shared.reset()
        signedOutReason = reason
        phase = .unpaired
    }

    // MARK: - Changes

    /// How a change went.
    public enum Delivery {
        /// The server has it. The answer is only there for an episode or season mark.
        case sent(MarkResponse?)
        /// The server couldn't be reached, so it's waiting on this device.
        case queued(PendingWrite)
        /// The server said no, and would again. Put the screen back and say why.
        case refused(String)

        public var refusal: String? {
            if case .refused(let why) = self { why } else { nil }
        }
    }

    /// Send one change, or hold on to it until the server is back. Anything a mark earns is
    /// celebrated from here, so no screen has to remember to.
    @discardableResult
    public func deliver(_ kind: PendingWrite.Kind) async -> Delivery {
        guard let client else { return .refused("This device isn't paired.") }
        do {
            let answer = try await SyncCoordinator.perform(kind, with: client)
            OfflineStore.shared.settle(kind)
            if let earned = answer?.celebrate, !earned.isEmpty { enqueue(earned) }
            // The server is answering again, so anything still waiting can go too.
            if !OfflineStore.shared.pending().isEmpty {
                Task { await SyncCoordinator.shared.replayPending(session: self) }
            }
            return .sent(answer)
        } catch APIError.decoding {
            // It went through; only the reply was unreadable.
            OfflineStore.shared.settle(kind)
            return .sent(nil)
        } catch let error as APIError where !error.isTransient && error != .unauthorized {
            return .refused(error.localizedDescription)
        } catch {
            let write = PendingWrite(kind)
            OfflineStore.shared.enqueue(write)
            // Finds out whether the session is really over, and says so if it is.
            if case APIError.unauthorized = error { await refreshMe() }
            return .queued(write)
        }
    }

    // MARK: - Shared lookups

    /// A page of the web client, for sharing. A plain path, which the web client turns
    /// into its own hash route when it opens — a "#" in a path component would be
    /// percent-encoded and land on Home.
    public func webLink(_ route: String) -> URL? {
        server?.baseURL.appendingPathComponent(route)
    }

    public func refreshListMembership() async {
        guard let client else { return }
        if let response: ListMembership = try? await client.get("lists/members") {
            if listMembership != response.members { listMembership = response.members }
            OfflineStore.shared.cacheLater(response, for: Self.membershipKey,
                                           generation: OfflineStore.shared.generation)
        }
    }

    public func listCount(_ type: String, _ id: Int) -> Int {
        listMembership["\(type):\(id)"] ?? 0
    }

    /// Asked again whenever a request sheet opens: linking Plex changes the answer, and so
    /// does the server's owner. A failed ask keeps the last one.
    public func loadRequestAccount() async {
        guard let client,
              let fresh = try? await client.get("overseerr/me", as: OverseerrAccount.self) else { return }
        requestAccount = fresh
    }

    public func loadRequestConfig() async {
        guard requestConfig == nil, let client else { return }
        requestConfig = try? await client.get("request/config", as: RequestConfig.self)
        // Not waited for: the page only needs it once someone goes to request.
        if requestConfig?.enabled == true { Task { await loadRequestAccount() } }
    }

    /// Asked again on `force` — an admin can switch the downloader on mid-session.
    public func loadBookRequestConfig(force: Bool = false) async {
        guard force || bookRequestConfig == nil, let client else { return }
        do {
            bookRequestConfig = try await client.get("book-requests/config", as: BookRequestConfig.self)
        } catch APIError.http(status: 404, detail: _) {
            // An older server has no such endpoint: treat it as off.
            bookRequestConfig = BookRequestConfig(enabled: false)
        } catch {
            // Not an answer: leave it as it was, so the next screen asks again.
        }
    }

    // MARK: - Celebrations

    /// Anything finished while the app was closed (Plex marking your last episode
    /// overnight) is banked server-side and celebrated on next launch.
    public func checkCelebrations() async {
        guard let client else { return }
        guard let response: CelebrationsResponse = try? await client.get("celebrations") else { return }
        enqueue(response.celebrations)
    }

    public func noteWatched() {
        watchRevision &+= 1
    }

    public func enqueue(_ celebrations: [Celebration]) {
        guard !celebrations.isEmpty else { return }
        let known = Set(celebrationQueue.map(\.id))
        celebrationQueue.append(contentsOf: celebrations.filter { !known.contains($0.id) })
    }

    /// Mark one as seen and drop it from the queue.
    public func finishCelebration(_ celebration: Celebration) {
        celebrationQueue.removeAll { $0.id == celebration.id }
        guard let client else { return }
        Task { _ = try? await client.post("celebrations/seen",
                                          body: CelebrationSeen(ids: [celebration.id]),
                                          as: Empty.self) }
    }
}

public struct CelebrationSeen: Codable, Sendable {
    public var ids: [Int]
}
