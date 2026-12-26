import ActivityKit
import Foundation

/// A Live Activity for something you asked Overseerr to fetch.
///
/// The web client polls a progress bar while the page is open; on a phone that
/// belongs on the Lock Screen, where you can watch a download land without keeping
/// the app in front of you. The activity ends itself when the download completes.
public struct DownloadAttributes: ActivityAttributes {
    public struct ContentState: Codable, Hashable, Sendable {
        /// 0–100.
        public var progress: Int
        /// Sonarr/Radarr's own estimate, e.g. "00:04:12".
        public var eta: String?
        /// How many separate grabs are in flight.
        public var active: Int
        /// True once the server reports it as available on Plex.
        public var finished: Bool

        public init(progress: Int, eta: String?, active: Int, finished: Bool) {
            self.progress = progress
            self.eta = eta
            self.active = active
            self.finished = finished
        }

        public var fraction: Double { Double(min(max(progress, 0), 100)) / 100 }
    }

    /// "show" or "movie".
    public var itemType: String
    public var itemID: Int
    public var title: String
    public var subtitle: String?
    /// Absolute poster URL from the API.
    public var poster: String?

    public init(itemType: String, itemID: Int, title: String,
                subtitle: String?, poster: String?) {
        self.itemType = itemType
        self.itemID = itemID
        self.title = title
        self.subtitle = subtitle
        self.poster = poster
    }
}

/// Sonarr and Radarr report time left as `HH:MM:SS`, or `D.HH:MM:SS` past a day.
public enum RequestETA {
    public static func readable(_ raw: String?) -> String? {
        guard let raw = raw?.trimmingCharacters(in: .whitespaces), !raw.isEmpty else { return nil }
        var days = 0.0
        var clock = Substring(raw)
        if let colon = raw.firstIndex(of: ":"), let dot = raw[..<colon].firstIndex(of: ".") {
            days = Double(raw[..<dot]) ?? 0
            clock = raw[raw.index(after: dot)...]
        }
        let parts = clock.split(separator: ":").compactMap { Double($0) }
        guard parts.count == 3 else { return raw }
        let seconds = days * 86_400 + parts[0] * 3600 + parts[1] * 60 + parts[2]
        if seconds < 60 { return "under a minute left" }
        let minutes = Int((seconds / 60).rounded())
        if minutes < 60 { return "\(minutes) min left" }
        let hours = minutes / 60, rest = minutes % 60
        if hours < 24 { return rest == 0 ? "\(hours) h left" : "\(hours) h \(rest) min left" }
        let wholeDays = hours / 24, restHours = hours % 24
        return restHours == 0 ? "\(wholeDays) d left" : "\(wholeDays) d \(restHours) h left"
    }
}
