import Foundation
import os

public enum APIError: LocalizedError, Sendable, Equatable {
    /// The token was rejected — the session was revoked, or the server was rebuilt.
    case unauthorized
    /// Reached the host, but it doesn't look like a Marquee server.
    case notMarquee
    /// It *is* Marquee, but an older build without the app-pairing endpoints.
    case needsServerUpdate
    case http(status: Int, detail: String)
    case offline(String)
    case decoding(String)
    case badAddress

    public var errorDescription: String? {
        switch self {
        case .unauthorized: "Your session has expired. Sign in again."
        case .notMarquee: "That address answered, but it isn't a Marquee server."
        case .needsServerUpdate:
            "That Marquee server is running an older build that can't pair with the app yet. Update it (main.py and static/) and restart it, then try again."
        case .http(_, let detail): detail
        case .offline(let why): why
        case .decoding(let what): "The server sent something unexpected (\(what))."
        case .badAddress: "That doesn't look like a web address."
        }
    }

    /// True when retrying later could plausibly work — the offline queue only holds
    /// on to writes that failed for this kind of reason.
    public var isTransient: Bool {
        switch self {
        case .offline: true
        case .http(let status, _): status >= 500 || status == 429
        default: false
        }
    }
}

/// Thin, typed wrapper over the Marquee JSON API. One instance per paired server;
/// it holds the address and token and nothing else, so signing out is just dropping it.
public struct MarqueeClient: Sendable {

    public let server: PairedServer
    private let session: URLSession
    private static let logger = Logger(subsystem: "dev.kadenthompson.marquee", category: "client")

    public init(server: PairedServer, session: URLSession = .marqueeShared) {
        self.server = server
        self.session = session
    }

    // MARK: - Requests

    public func get<T: Decodable & Sendable>(_ path: String,
                                             query: [String: String] = [:],
                                             as type: T.Type = T.self) async throws -> T {
        try await send(request(path, query: query), as: T.self)
    }

    @discardableResult
    public func post<T: Decodable & Sendable>(_ path: String,
                                              body: (any Encodable & Sendable)? = nil,
                                              as type: T.Type = T.self) async throws -> T {
        var req = request(path)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        // Several endpoints read the body unconditionally, so an empty POST still
        // has to carry `{}` rather than nothing at all.
        req.httpBody = try body.map { try JSONEncoder().encode($0) } ?? Data("{}".utf8)
        return try await send(req, as: T.self)
    }

    @discardableResult
    public func delete<T: Decodable & Sendable>(_ path: String,
                                                as type: T.Type = T.self) async throws -> T {
        var req = request(path)
        req.httpMethod = "DELETE"
        return try await send(req, as: T.self)
    }

    /// Multipart upload — avatars, banners, TV Time and Goodreads imports.
    @discardableResult
    public func upload<T: Decodable & Sendable>(_ path: String,
                                                fileData: Data,
                                                filename: String,
                                                mimeType: String,
                                                as type: T.Type = T.self) async throws -> T {
        let boundary = "marquee.\(UUID().uuidString)"
        var req = request(path)
        req.httpMethod = "POST"
        req.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        var body = Data()
        body.append("--\(boundary)\r\n")
        body.append("Content-Disposition: form-data; name=\"file\"; filename=\"\(filename)\"\r\n")
        body.append("Content-Type: \(mimeType)\r\n\r\n")
        body.append(fileData)
        body.append("\r\n--\(boundary)--\r\n")
        req.httpBody = body
        return try await send(req, as: T.self)
    }

    // MARK: - Plumbing

    private func request(_ path: String, query: [String: String] = [:]) -> URLRequest {
        var components = URLComponents(
            url: server.apiURL.appendingPathComponent(path.hasPrefix("/") ? String(path.dropFirst()) : path),
            resolvingAgainstBaseURL: false)
        if !query.isEmpty {
            components?.queryItems = query.map { URLQueryItem(name: $0.key, value: $0.value) }
                .sorted { $0.name < $1.name }
        }
        var req = URLRequest(url: components?.url ?? server.apiURL)
        req.setValue("Bearer \(server.token)", forHTTPHeaderField: "Authorization")
        req.setValue("application/json", forHTTPHeaderField: "Accept")
        req.timeoutInterval = 30
        return req
    }

    private func send<T: Decodable & Sendable>(_ req: URLRequest, as type: T.Type) async throws -> T {
        do {
            let answer: T = try await Self.perform(req, on: session)
            if req.httpMethod != "GET" { WriteClock.tick(after: req.url?.path ?? "") }
            return answer
        } catch APIError.http(401, _) {
            throw APIError.unauthorized
        }
    }

    /// One round trip. Pairing calls this without a token, where a 401 is a wrong
    /// password and its detail says so, not a session that expired.
    static func perform<T: Decodable & Sendable>(_ req: URLRequest,
                                                 on session: URLSession) async throws -> T {
        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await session.data(for: req)
        } catch let error as URLError {
            throw APIError.offline(reason(for: error))
        }
        guard let http = response as? HTTPURLResponse else { throw APIError.notMarquee }
        guard (200..<300).contains(http.statusCode) else {
            throw APIError.http(status: http.statusCode, detail: detail(from: data, status: http.statusCode))
        }
        if T.self == Empty.self, let empty = Empty() as? T { return empty }
        do {
            return try JSONDecoder().decode(T.self, from: data)
        } catch {
            let expected = String(describing: T.self)
            logger.error("couldn't decode \(expected, privacy: .public): \(mismatch(error), privacy: .public)")
            throw APIError.decoding(expected)
        }
    }

    /// Where decoding stopped and why — never the payload itself.
    private static func mismatch(_ error: any Error) -> String {
        switch error {
        case DecodingError.typeMismatch(_, let context),
             DecodingError.valueNotFound(_, let context),
             DecodingError.keyNotFound(_, let context),
             DecodingError.dataCorrupted(let context):
            let path = context.codingPath.map(\.stringValue).joined(separator: ".")
            return "\(path): \(context.debugDescription)"
        default:
            return error.localizedDescription
        }
    }

    /// FastAPI puts its message in `detail`; anything else falls back to the status.
    private static func detail(from data: Data, status: Int) -> String {
        if let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           let detail = object["detail"] as? String, !detail.isEmpty {
            return detail
        }
        return HTTPURLResponse.localizedString(forStatusCode: status).capitalizedFirst
    }

    private static func reason(for error: URLError) -> String {
        switch error.code {
        case .notConnectedToInternet: "You're offline."
        case .timedOut: "The server didn't answer in time."
        case .cannotFindHost, .cannotConnectToHost, .dnsLookupFailed:
            "Couldn't reach your Marquee server. Is it on, and are you on the right network?"
        case .secureConnectionFailed, .serverCertificateUntrusted, .serverCertificateHasBadDate,
             .serverCertificateNotYetValid, .serverCertificateHasUnknownRoot:
            "That server's HTTPS certificate wasn't accepted."
        case .appTransportSecurityRequiresSecureConnection:
            "iOS blocked a plain http:// connection to that address."
        default: "Couldn't reach your Marquee server."
        }
    }
}

/// Counts the changes this app has made on the server.
///
/// A screen remembers the count it loaded at. When you come back to it and the count has
/// moved, what it shows may be out of date (a film marked watched on its own page is still
/// on the shelf behind it), so it asks again.
public enum WriteClock {
    private static let count = OSAllocatedUnfairLock(initialState: 0)

    /// Bookkeeping that changes nothing any screen shows.
    private static let quiet = ["/seen", "/read", "/logout", "/pair/start"]

    public static var now: Int { count.withLock { $0 } }

    static func tick(after path: String) {
        guard !quiet.contains(where: path.hasSuffix) else { return }
        count.withLock { $0 += 1 }
    }
}

/// For endpoints whose body we don't care about (`{"ok": true}` and friends).
public struct Empty: Codable, Sendable, Equatable {
    public init() {}
    public init(from decoder: any Decoder) throws {}
    public func encode(to encoder: any Encoder) throws {}
}

public extension URLSession {
    /// One session for the whole app: no cookies (the token is the credential and a
    /// stray `sid` cookie would only confuse things), no URL cache of API responses
    /// — the offline layer owns caching and knows what's safe to reuse.
    static let marqueeShared: URLSession = {
        let config = URLSessionConfiguration.ephemeral
        config.httpCookieAcceptPolicy = .never
        config.httpShouldSetCookies = false
        config.timeoutIntervalForRequest = 30
        config.timeoutIntervalForResource = 120
        return URLSession(configuration: config)
    }()
}

extension Data {
    mutating func append(_ string: String) {
        append(Data(string.utf8))
    }
}

extension String {
    var capitalizedFirst: String {
        guard let first else { return self }
        return first.uppercased() + dropFirst()
    }
}
