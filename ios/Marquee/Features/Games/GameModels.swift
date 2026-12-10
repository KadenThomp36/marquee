import Foundation

enum GameShelfState: String, CaseIterable, Identifiable {
    case playing, want, paused, finished, dropped, played
    var id: Self { self }
    var title: String {
        switch self {
        case .playing: "Playing"
        case .want: "Want to play"
        case .paused: "Paused"
        case .finished: "Beaten"
        case .dropped: "Dropped"
        case .played: "Played"
        }
    }
    var symbol: String {
        switch self {
        case .playing: "play.fill"
        case .want: "bookmark.fill"
        case .paused: "pause.fill"
        case .finished: "checkmark.seal.fill"
        case .dropped: "xmark"
        case .played: "clock.arrow.circlepath"
        }
    }
}

/// A game as the shelf and the detail page see it. Everything past `summary` arrived
/// with the games redesign; all of it is optional so an older server still decodes.
struct TrackedGame: Codable, Sendable, Equatable, Identifiable {
    struct TimeToBeat: Codable, Sendable, Equatable {
        let main, extra, complete: Double?
    }

    let id: Int
    let title: String
    let cover: String?
    let year: FlexInt?
    let minutes: Int?
    let state: String?
    let platform: String?
    let summary: String?
    var backdrop: String?
    var genres: String?
    var developer: String?
    var publisher: String?
    var franchise: String?
    var platforms: [String]?
    var themes: [String]?
    var modes: [String]?
    var screens: [String]?
    var ttb: TimeToBeat?
    var ttbMain: Double?
    var releaseDate: String?
    var lastPlayedAt: String?
    var recentMinutes: Int?
    var recentSessions: Int?
    var last: LastPlay?
    /// Search only: the server's relevance, for ordering sections.
    var rank: Double?

    enum CodingKeys: String, CodingKey {
        case id, title, cover, year, minutes, state, platform, summary, backdrop, genres, developer,
             publisher, franchise, platforms, themes, modes, screens, ttb, last, rank
        case ttbMain = "ttb_main"
        case releaseDate = "release_date"
        case lastPlayedAt = "last_played_at"
        case recentMinutes = "recent_minutes"
        case recentSessions = "recent_sessions"
    }

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = try c.decode(Int.self, forKey: .id)
        title = try c.decode(String.self, forKey: .title)
        cover = try? c.decodeIfPresent(String.self, forKey: .cover)
        year = try? c.decodeIfPresent(FlexInt.self, forKey: .year)
        minutes = try? c.decodeIfPresent(Int.self, forKey: .minutes)
        state = try? c.decodeIfPresent(String.self, forKey: .state)
        platform = try? c.decodeIfPresent(String.self, forKey: .platform)
        summary = try? c.decodeIfPresent(String.self, forKey: .summary)
        // Lenient from here on: these are presentation extras, and a shape change in
        // one of them should cost that one flourish, not the whole page.
        backdrop = try? c.decodeIfPresent(String.self, forKey: .backdrop)
        genres = try? c.decodeIfPresent(String.self, forKey: .genres)
        developer = try? c.decodeIfPresent(String.self, forKey: .developer)
        publisher = try? c.decodeIfPresent(String.self, forKey: .publisher)
        franchise = try? c.decodeIfPresent(String.self, forKey: .franchise)
        platforms = try? c.decodeIfPresent([String].self, forKey: .platforms)
        themes = try? c.decodeIfPresent([String].self, forKey: .themes)
        modes = try? c.decodeIfPresent([String].self, forKey: .modes)
        screens = try? c.decodeIfPresent([String].self, forKey: .screens)
        ttb = try? c.decodeIfPresent(TimeToBeat.self, forKey: .ttb)
        ttbMain = try? c.decodeIfPresent(Double.self, forKey: .ttbMain)
        releaseDate = try? c.decodeIfPresent(String.self, forKey: .releaseDate)
        lastPlayedAt = try? c.decodeIfPresent(String.self, forKey: .lastPlayedAt)
        recentMinutes = try? c.decodeIfPresent(Int.self, forKey: .recentMinutes)
        recentSessions = try? c.decodeIfPresent(Int.self, forKey: .recentSessions)
        last = try? c.decodeIfPresent(LastPlay.self, forKey: .last)
        rank = try? c.decodeIfPresent(Double.self, forKey: .rank)
    }

    var genreList: [String] {
        (genres ?? "").split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
    }

    /// Wide art for a hero: the IGDB artwork when there is one.
    var wideArt: String? { backdrop?.isEmpty == false ? backdrop : nil }

    /// Share of the main story's usual length played, when IGDB knows it.
    var mainStoryFraction: Double? {
        guard let main = ttb?.main ?? ttbMain, main > 0, let minutes, minutes > 0 else { return nil }
        return min(1, Double(minutes) / 60 / main)
    }
}

/// The newest session on a Playing card: "Win · Darius 7/2/9" or "2 h yesterday".
struct LastPlay: Codable, Sendable, Equatable {
    let minutes: Int?
    let startedAt: String?
    let source: String?
    let meta: GamePlaySession.Meta?
    enum CodingKeys: String, CodingKey {
        case minutes, source, meta
        case startedAt = "started_at"
    }
}

struct GameShelves: Codable, Sendable, Equatable {
    let games: [String: [TrackedGame]]
}

struct GameSearchResponse: Decodable, Sendable {
    let results: [TrackedGame]
}

struct GameDetails: Codable, Sendable, Equatable {
    struct State: Codable, Sendable, Equatable {
        let state: String
        let minutes: Int
        var platform: String?
        var rating: Int?
        var startedAt, finishedAt, lastPlayedAt: String?
        var completed: Bool?
        enum CodingKeys: String, CodingKey {
            case state, minutes, platform, rating, completed
            case startedAt = "started_at"
            case finishedAt = "finished_at"
            case lastPlayedAt = "last_played_at"
        }
    }
    struct Totals: Codable, Sendable, Equatable {
        let sessions, minutes: Int?
        let first: String?
    }
    let item: TrackedGame
    var state: State?
    let sessions: [GamePlaySession]
    var leagueSessions: LeagueHistory?
    var totals: Totals?
    var household: [GameHouseMember]?
    var riot: RiotSummary?

    enum CodingKeys: String, CodingKey {
        case item, state, sessions, totals, household, riot
        case leagueSessions = "league_sessions"
    }

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        item = try c.decode(TrackedGame.self, forKey: .item)
        state = try c.decodeIfPresent(State.self, forKey: .state)
        sessions = try c.decode([GamePlaySession].self, forKey: .sessions)
        leagueSessions = try c.decodeIfPresent(LeagueHistory.self, forKey: .leagueSessions)
        totals = try? c.decodeIfPresent(Totals.self, forKey: .totals)
        household = try? c.decodeIfPresent([GameHouseMember].self, forKey: .household)
        riot = try? c.decodeIfPresent(RiotSummary.self, forKey: .riot)
    }
}

struct GameHouseMember: Codable, Sendable, Equatable, Identifiable {
    let username: String
    let displayName: String?
    let avatar: String?
    let state: String?
    let rating: Int?
    let minutes: Int?
    var id: String { username }
    var person: Person {
        Person(id: nil, username: username, displayName: displayName, avatar: avatar,
               banner: nil, features: nil, isAdmin: nil, isMe: false)
    }
    var stateLabel: String { state.flatMap { GameShelfState(rawValue: $0)?.title } ?? "" }
    enum CodingKeys: String, CodingKey {
        case username, avatar, state, rating, minutes
        case displayName = "display_name"
    }
}

/// Win rate, form and favourite champions from synced matches (`_gm_riot_summary`).
struct RiotSummary: Codable, Sendable, Equatable {
    struct League: Codable, Sendable, Equatable {
        struct Champion: Codable, Sendable, Equatable, Identifiable {
            let name: String
            let games, wins: Int
            let kda: Double?
            var id: String { name }
            var winRate: Double { games > 0 ? Double(wins) / Double(games) : 0 }
        }
        struct Queue: Codable, Sendable, Equatable, Identifiable {
            let name: String
            let count: Int
            var id: String { name }
            /// `["Ranked Solo/Duo", 23]` on the wire.
            init(from decoder: any Decoder) throws {
                var c = try decoder.unkeyedContainer()
                name = try c.decode(String.self)
                count = try c.decode(Int.self)
            }
            func encode(to encoder: any Encoder) throws {
                var c = encoder.unkeyedContainer()
                try c.encode(name)
                try c.encode(count)
            }
        }
        let games, wins: Int
        var hidden: Int?
        var kda: Double?
        var form: [Bool]?
        var champions: [Champion]?
        var queues: [Queue]?

        var losses: Int { games - wins }
        var winRate: Double? { games > 0 ? Double(wins) / Double(games) : nil }
    }
    struct TFT: Codable, Sendable, Equatable {
        let games: Int
        var top4, wins: Int?
        var avg: Double?
        var form: [Int]?
    }
    var lol: League?
    var tft: TFT?

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        lol = try? c.decodeIfPresent(League.self, forKey: .lol)
        tft = try? c.decodeIfPresent(TFT.self, forKey: .tft)
    }
}

struct LeagueHistory: Codable, Sendable, Equatable {
    var groups: [LeagueSitting]
    var next: String?
    let count, minutes, breakMinutes: Int
    let estimated: Bool
    enum CodingKeys: String, CodingKey {
        case groups, next, count, minutes, estimated
        case breakMinutes = "break_minutes"
    }
}

struct LeagueSitting: Codable, Sendable, Equatable, Identifiable {
    let startedAt, endedAt: String
    let minutes, activeMinutes: Int
    let estimated: Bool
    let matches: [GamePlaySession]
    var id: String { startedAt }

    enum CodingKeys: String, CodingKey {
        case minutes, estimated, matches
        case startedAt = "started_at"
        case endedAt = "ended_at"
        case activeMinutes = "active_minutes"
    }

    var wins: Int { matches.filter { $0.leagueResult == .win }.count }
    var losses: Int { matches.filter { $0.leagueResult == .loss }.count }
    var mayhem: Int { matches.filter { $0.leagueResult == .mayhem }.count }
}

struct GamePlaySession: Codable, Sendable, Equatable, Identifiable {
    struct Meta: Codable, Sendable, Equatable {
        let product, champion, queue, note: String?
        let hidden, remake, win: Bool?
        let k, d, a, placement: Int?
        var cs, level: Int?
    }
    let id, minutes: Int
    let startedAt, source: String
    var endedAt: String?
    let meta: Meta?

    enum CodingKeys: String, CodingKey {
        case id, minutes, source, meta
        case startedAt = "started_at"
        case endedAt = "ended_at"
    }

    enum LeagueResult { case win, loss, remake, mayhem, unknown }

    var leagueResult: LeagueResult {
        guard let meta else { return .unknown }
        if meta.hidden == true { return .mayhem }
        if meta.remake == true { return .remake }
        guard let win = meta.win else { return .unknown }
        return win ? .win : .loss
    }

    var title: String {
        if meta?.product == "lol" { return meta?.champion.map(LeagueArt.displayName) ?? "League match" }
        if meta?.product == "tft" { return meta?.queue ?? "TFT match" }
        switch source {
        case "manual": return "Logged session"
        case "psn": return "PlayStation"
        default: return source.capitalized
        }
    }

    var sourceLabel: String {
        switch source {
        case "manual": "Logged"
        case "psn": "PlayStation"
        case "riot": "Riot"
        case "steam": "Steam"
        case "xbox": "Xbox"
        case "nintendo": "Nintendo"
        default: source.capitalized
        }
    }

    var subtitle: String? {
        guard let meta else { return nil }
        if meta.product == "tft", let place = meta.placement { return "Placement \(place)" }
        guard meta.product == "lol" else { return meta.note }
        var parts = [meta.queue].compactMap { $0 }
        if meta.hidden == true {
            parts.append("Inferred")
        } else {
            if meta.remake == true { parts.append("Remake") }
            else if let win = meta.win { parts.append(win ? "Victory" : "Defeat") }
            if let k = meta.k, let d = meta.d, let a = meta.a { parts.append("\(k)/\(d)/\(a) KDA") }
        }
        return parts.joined(separator: " · ")
    }
}

/// Champion art from Riot's public Data Dragon CDN — no key, and the URLs that don't
/// carry a patch version, so there's no versions.json round trip before the first draw.
enum LeagueArt {
    private static let base = "https://ddragon.leagueoflegends.com/cdn/img/champion"

    /// Data Dragon ids are bare alphanumerics; anything else isn't a champion we can draw.
    private static func id(_ name: String?) -> String? {
        guard var name, !name.isEmpty, name.allSatisfy({ $0.isASCII && ($0.isLetter || $0.isNumber) })
        else { return nil }
        if name == "FiddleSticks" { name = "Fiddlesticks" }
        return name
    }

    /// A square crop of the splash: portraits and row art.
    static func tile(_ name: String?) -> String? { id(name).map { "\(base)/tiles/\($0)_0.jpg" } }
    /// The splash re-centred on the champion, 16:9: card backgrounds.
    static func centered(_ name: String?) -> String? { id(name).map { "\(base)/centered/\($0)_0.jpg" } }
    /// The tall loading-screen portrait: champion cards.
    static func loading(_ name: String?) -> String? { id(name).map { "\(base)/loading/\($0)_0.jpg" } }

    private static let names: [String: String] = [
        "MonkeyKing": "Wukong", "KSante": "K'Sante", "Chogath": "Cho'Gath", "Kaisa": "Kai'Sa",
        "Khazix": "Kha'Zix", "Velkoz": "Vel'Koz", "RekSai": "Rek'Sai", "KogMaw": "Kog'Maw",
        "Belveth": "Bel'Veth", "Leblanc": "LeBlanc", "JarvanIV": "Jarvan IV", "DrMundo": "Dr. Mundo",
        "Nunu": "Nunu & Willump", "FiddleSticks": "Fiddlesticks",
    ]

    /// The queue as a narrow row can hold it: "Ranked Solo/Duo" → "Solo/Duo".
    static func shortQueue(_ queue: String) -> String {
        switch queue {
        case "Ranked Solo/Duo": "Solo/Duo"
        case "Ranked Flex": "Flex"
        case "Normal Draft": "Draft"
        case "Normal Blind": "Blind"
        default: queue
        }
    }

    /// "MasterYi" → "Master Yi", with the handful of ids that aren't just camel case.
    static func displayName(_ id: String) -> String {
        if let known = names[id] { return known }
        var out = ""
        for (index, char) in id.enumerated() {
            if index > 0, char.isUppercase, out.last.map({ !$0.isUppercase }) == true { out.append(" ") }
            out.append(char)
        }
        return out
    }
}

func gameTime(_ minutes: Int) -> String {
    Duration.seconds(minutes * 60).formatted(.units(allowed: [.hours, .minutes], width: .abbreviated))
}

/// "2h 40m", "45m" — sittings and match totals, where a dozen sit in a column.
func leagueTime(_ minutes: Int) -> String {
    let hours = minutes / 60, rest = minutes % 60
    if hours == 0 { return "\(rest)m" }
    return rest == 0 ? "\(hours)h" : "\(hours)h \(rest)m"
}

/// "31 h", "45 min" — whole hours once there are a few of them, for stat strips and tiles.
func gameHours(_ minutes: Int) -> String {
    if minutes < 60 { return "\(minutes) min" }
    if minutes < 600 {
        let hours = Double(minutes) / 60
        return hours.truncatingRemainder(dividingBy: 1) < 0.05 || hours >= 10
            ? "\(Int(hours.rounded())) h" : String(format: "%.1f h", hours)
    }
    return "\(Int((Double(minutes) / 60).rounded()).formatted()) h"
}

struct GameSessionRequest: Encodable, Sendable {
    let minutes: Int
    let date: String
    let note: String
}

/// A rating, or an explicit null to clear it — a missing key means "leave it".
struct GameRatingRequest: Encodable, Sendable {
    let rating: Int?
    func encode(to encoder: any Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(rating, forKey: .rating)
    }
    enum CodingKeys: String, CodingKey { case rating }
}
