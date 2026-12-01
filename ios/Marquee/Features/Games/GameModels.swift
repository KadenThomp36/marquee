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
}

struct TrackedGame: Codable, Sendable, Equatable, Identifiable {
    let id: Int
    let title: String
    let cover: String?
    let year: FlexInt?
    let minutes: Int?
    let state: String?
    let platform: String?
    let summary: String?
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
    }
    let item: TrackedGame
    let state: State?
    let sessions: [GamePlaySession]
    var leagueSessions: LeagueHistory?

    enum CodingKeys: String, CodingKey {
        case item, state, sessions
        case leagueSessions = "league_sessions"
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
}

struct GamePlaySession: Codable, Sendable, Equatable, Identifiable {
    struct Meta: Codable, Sendable, Equatable {
        let product, champion, queue, note: String?
        let hidden, remake, win: Bool?
        let k, d, a, placement: Int?
    }
    let id, minutes: Int
    let startedAt, source: String
    let meta: Meta?

    enum CodingKeys: String, CodingKey {
        case id, minutes, source, meta
        case startedAt = "started_at"
    }

    var title: String {
        if meta?.product == "lol" { return meta?.champion ?? "League match" }
        if meta?.product == "tft" { return meta?.queue ?? "TFT match" }
        switch source {
        case "manual": return "Logged session"
        case "psn": return "PlayStation"
        default: return source.capitalized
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

func gameTime(_ minutes: Int) -> String {
    Duration.seconds(minutes * 60).formatted(.units(allowed: [.hours, .minutes], width: .abbreviated))
}

struct GameSessionRequest: Encodable, Sendable {
    let minutes: Int
    let date: String
    let note: String
}
