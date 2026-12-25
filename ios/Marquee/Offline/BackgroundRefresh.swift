@preconcurrency import BackgroundTasks
import Foundation
import UserNotifications
import os

/// Phase one of notifications, per the brief: rather than standing up APNs, the app
/// wakes periodically, asks the server what it missed, and raises local notifications.
///
/// That keeps the promise the rest of the app makes — nothing leaves the household —
/// because there's no push service in the middle holding your server's address.
enum BackgroundRefresh {

    private static let logger = Logger(subsystem: "dev.kadenthompson.marquee",
                                       category: "background")

    static func register(id: String) {
        BGTaskScheduler.shared.register(forTaskWithIdentifier: id, using: nil) { task in
            guard let refresh = task as? BGAppRefreshTask else { return }
            handle(refresh, id: id)
        }
    }

    static func schedule(id: String) {
        let request = BGAppRefreshTaskRequest(identifier: id)
        // iOS treats this as "not before", not "at". Asking sooner gives it more
        // chances to say yes; it will still throttle to whatever it thinks is fair.
        request.earliestBeginDate = Date(timeIntervalSinceNow: 3600)
        do {
            try BGTaskScheduler.shared.submit(request)
        } catch {
            logger.error("background refresh not scheduled: \(error.localizedDescription, privacy: .public)")
        }
    }

    private static func handle(_ task: BGAppRefreshTask, id: String) {
        schedule(id: id)

        // BGTask predates Sendable; the whole handler stays on the main actor so the
        // capture is safe in practice, and the pre-concurrency import says so.
        let work = Task { @MainActor in
            await run()
            task.setTaskCompleted(success: true)
        }
        task.expirationHandler = {
            work.cancel()
        }
    }

    /// What has already been raised. An item stays unread until the inbox is opened, so
    /// without this it would sound again at every slot. Kept with the cached payloads,
    /// which unpairing wipes.
    private struct Announced: Codable {
        static let cacheKey = "announced"
        var notifications: Set<Int> = []
        var celebrations: Set<Int> = []
    }

    /// Ask for what's new, and say it out loud only if the user asked to be told.
    private static func run() async {
        guard let server = Vault.load() else { return }
        let client = MarqueeClient(server: server)

        var announced = OfflineStore.shared.cached(Announced.self, for: Announced.cacheKey) ?? Announced()

        if let response: CelebrationsResponse = try? await client.get("celebrations") {
            announced.celebrations.formIntersection(response.celebrations.map(\.id))
            if let next = response.celebrations.first(where: { !announced.celebrations.contains($0.id) }),
               await notify(title: next.isSeries
                                ? "You finished \(next.show.displayTitle)"
                                : "\(next.show.displayTitle) — season complete",
                            body: "\(next.episodes) episodes · \(MQTime.clock(minutes: next.minutes))",
                            link: "show/\(next.show.id)",
                            id: "celebration-\(next.id)") {
                announced.celebrations.insert(next.id)
            }
        }

        if let inbox: NotificationsResponse = try? await client.get("notifications") {
            announced.notifications.formIntersection(inbox.items.map(\.id))
            for item in inbox.items.prefix(5)
            where !item.read && !announced.notifications.contains(item.id) {
                if await notify(title: item.title, body: item.body ?? "",
                                link: item.link ?? "", id: "notification-\(item.id)") {
                    announced.notifications.insert(item.id)
                }
            }
        }

        OfflineStore.shared.cache(announced, for: Announced.cacheKey)

        // Keep the widgets honest while the app is asleep.
        if let dashboard: Dashboard = try? await client.get("dashboard") {
            let upNext = dashboard.upNext.prefix(6).map { show in
                WidgetShow(id: show.id, title: show.displayTitle, poster: show.poster,
                           episodeCode: show.nextEp?.code, episodeTitle: show.nextEp?.title,
                           season: show.nextEp?.season, number: show.nextEp?.number,
                           watched: show.watched, aired: show.aired)
            }
            let existing = OfflineStore.shared.readWidgetSnapshot()
            OfflineStore.shared.writeWidgetSnapshot(
                WidgetSnapshot(updatedAt: Date(), upNext: Array(upNext),
                               reading: existing?.reading ?? [],
                               episodesWaiting: dashboard.upNext.reduce(0) { $0 + $1.remaining },
                               isPaired: true))
            await ArtCache.shared.warm(upNext.map(\.poster))
            MarqueeWidgetRefresh.request()
        }

        logger.info("background refresh finished")
    }

    /// Whether the system took it.
    private static func notify(title: String, body: String, link: String, id: String) async -> Bool {
        let centre = UNUserNotificationCenter.current()
        let settings = await centre.notificationSettings()
        guard settings.authorizationStatus == .authorized else { return false }

        let content = UNMutableNotificationContent()
        content.title = title
        if !body.isEmpty { content.body = body }
        content.userInfo = ["link": link]
        content.sound = .default
        do {
            try await centre.add(UNNotificationRequest(identifier: id, content: content, trigger: nil))
            return true
        } catch {
            return false
        }
    }

    /// Asked for once, the first time someone turns a notification preference on.
    static func requestPermission() async -> Bool {
        (try? await UNUserNotificationCenter.current()
            .requestAuthorization(options: [.alert, .sound, .badge])) ?? false
    }
}
