import Foundation

// MARK: - Overseerr

/// `GET /api/request/config` — whether the household has Overseerr wired up at all.
public struct RequestConfig: Codable, Sendable, Equatable {
    public var enabled: Bool
    public var url: String?
}

/// `GET /api/overseerr/me` — Overseerr attributes requests by Plex identity, so this
/// is really "is your Plex account known to the request server".
public struct OverseerrAccount: Codable, Sendable, Equatable {
    public var enabled: Bool
    public var linked: Bool?
    public var account: String?
    /// Why there's no account, in the server's words.
    public var reason: String?
    /// Which reason it is. Set only by servers that refuse a request without an account.
    public var problem: String?

    /// This person can't request movies or shows as things stand.
    public var isBlocked: Bool { enabled && problem?.isEmpty == false }
    public var needsPlexLink: Bool { problem == "plex_not_linked" }
}

public enum RequestState: String, Sendable {
    case none
    case pending
    case processing
    case partial
    case downloading
    case available
    case unknown

    /// Anything already asked for — the button becomes "Manage request".
    public var isRequested: Bool {
        self == .pending || self == .processing || self == .partial || self == .downloading
    }
}

/// `GET /api/request/status/{type}/{id}`
public struct RequestStatus: Codable, Sendable, Equatable {
    public var enabled: Bool
    public var status: String?
    public var download: DownloadProgress?
    /// Shows only.
    public var seasons: [SeasonRequestState]?

    public var state: RequestState { RequestState(rawValue: status ?? "none") ?? .unknown }

    /// A running download outranks whatever Overseerr calls the request overall.
    public var shownState: RequestState { download != nil ? .downloading : state }

    /// True while something is genuinely in flight — the only time it's worth polling.
    public var isBusy: Bool {
        download != nil
            || (seasons ?? []).contains { $0.state == .downloading }
            || state == .pending || state == .processing
    }
}

public struct DownloadProgress: Codable, Sendable, Hashable {
    /// How many grabs are running.
    public var active: Int
    /// 0–100, averaged across them.
    public var progress: Int
    /// Sonarr/Radarr's own estimate, e.g. "00:04:12".
    public var eta: String?

    public var fraction: Double { Double(min(max(progress, 0), 100)) / 100 }
}

public struct SeasonRequestState: Codable, Sendable, Hashable, Identifiable {
    public var number: Int
    public var episodes: Int
    public var status: String
    public var progress: Int?
    public var eta: String?

    public var id: Int { number }
    public var state: RequestState { RequestState(rawValue: status) ?? .unknown }
    /// Only a season that's on nobody's list yet can be selected to request.
    public var isSelectable: Bool { state == .none }
}

public struct MakeRequest: Codable, Sendable, Equatable {
    public var itemType: String
    public var itemID: Int
    /// Season numbers, or nil for a film.
    public var seasons: [Int]?

    public init(itemType: String, itemID: Int, seasons: [Int]? = nil) {
        self.itemType = itemType
        self.itemID = itemID
        self.seasons = seasons
    }

    enum CodingKeys: String, CodingKey {
        case seasons
        case itemType = "item_type"
        case itemID = "item_id"
    }
}

public struct RequestResult: Codable, Sendable, Equatable {
    public var ok: Bool?
    public var status: String?
}

/// `GET /api/request/detail/{movie|show}/{tmdb_id}`: everything behind a request
/// pill. Who asked and when, what's downloading, and what's on Plex now. Every
/// field is optional so an older server, or one without Overseerr, decodes cleanly.
public struct RequestDetail: Codable, Sendable, Equatable {
    public var enabled: Bool?
    /// Overseerr is configured but didn't answer.
    public var unavailable: Bool?
    public var status: String?
    public var requests: [OverseerrRequest]?
    public var downloads: [RequestDownload]?
    public var file: PlexFile?

    public init(enabled: Bool? = true, unavailable: Bool? = nil, status: String? = nil,
                requests: [OverseerrRequest]? = nil, downloads: [RequestDownload]? = nil,
                file: PlexFile? = nil) {
        self.enabled = enabled
        self.unavailable = unavailable
        self.status = status
        self.requests = requests
        self.downloads = downloads
        self.file = file
    }

    public var isEmpty: Bool {
        (requests ?? []).isEmpty && (downloads ?? []).isEmpty && file == nil
    }
}

/// One request in Overseerr.
public struct OverseerrRequest: Codable, Sendable, Hashable, Identifiable {
    public var id: Int
    /// Already in words: "Waiting for approval", "Approved", "Declined".
    public var status: String?
    public var requestedBy: String?
    /// ISO 8601 in UTC, the way Overseerr writes it. Not a Marquee stamp.
    public var createdAt: String?
    public var is4k: Bool?
    public var seasons: [Int]?
    public var mine: Bool?
    public var canDelete: Bool?

    enum CodingKeys: String, CodingKey {
        case id, status, seasons, mine
        case is4k
        case requestedBy = "requested_by"
        case createdAt = "created_at"
        case canDelete = "can_delete"
    }
}

/// One grab in Sonarr or Radarr.
public struct RequestDownload: Codable, Sendable, Hashable {
    /// The release name, which is where the quality shows: "…1080p.WEB-DL…".
    public var title: String?
    public var status: String?
    /// Already formatted: "4.2 GB".
    public var size: String?
    /// 0–100, or nil when it can't be measured yet.
    public var progress: Int?
    /// Sonarr/Radarr's `HH:MM:SS`.
    public var eta: String?
    public var season: Int?
    public var episode: Int?
}

/// What's on Plex. A film reports its best copy. A show reports the most common
/// resolution across its episodes and the total size.
public struct PlexFile: Codable, Sendable, Hashable {
    public var resolution: String?
    public var video: String?
    public var audio: String?
    public var hdr: String?
    public var container: String?
    public var size: String?
    public var bitrate: String?
    public var copies: Int?
    /// Shows: the episodes aren't all the same resolution.
    public var mixed: Bool?
    public var episodes: Int?
}

// MARK: - Plex

/// `GET /api/plex/status`
public struct PlexStatus: Codable, Sendable, Equatable {
    public var plexUsername: String?
    /// This user has their own token, which is what enables direct history polling.
    public var hasOwnToken: Bool?
    public var directSync: Bool?
    public var lastEvent: String?
    public var lastEventUser: String?
    public var lastPoll: String?

    public var isLinked: Bool { plexUsername?.isEmpty == false }

    enum CodingKeys: String, CodingKey {
        case plexUsername = "plex_username"
        case hasOwnToken = "has_own_token"
        case directSync = "direct_sync"
        case lastEvent = "last_event"
        case lastEventUser = "last_event_user"
        case lastPoll = "last_poll"
    }
}

/// `POST /api/plex/pin` — the four-character code you approve on plex.tv.
public struct PlexPin: Codable, Sendable, Equatable {
    public var id: Int
    public var code: String
    public var url: String
}

public struct PlexPinPoll: Codable, Sendable, Equatable {
    public var linked: Bool
    public var username: String?
    public var thumb: String?
    public var email: String?
}

// MARK: - IMDb

/// `GET /api/imdb/status` — the daily dataset pull, in numbers.
public struct IMDbStatus: Codable, Sendable, Equatable {
    public var last: String?
    public var running: Bool
    public var episodes: Int?
    public var episodesRated: Int?

    enum CodingKeys: String, CodingKey {
        case last, running, episodes
        case episodesRated = "episodes_rated"
    }
}
