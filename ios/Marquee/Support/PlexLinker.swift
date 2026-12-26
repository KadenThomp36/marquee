import UIKit
import Observation

/// Links this person's Plex account: opens Plex to approve a code, then asks the server
/// until it has been. Settings and the request sheets both use it.
@MainActor
@Observable
final class PlexLinker {
    private(set) var waiting = false
    /// Why the last try didn't work.
    private(set) var failure: String?
    private var pin: PlexPin?

    /// True once the account is linked.
    func link(_ client: MarqueeClient?) async -> Bool {
        guard let client else { return false }
        failure = nil
        let pin: PlexPin
        do {
            pin = try await client.post("plex/pin")
        } catch {
            failure = error.localizedDescription
            return false
        }
        self.pin = pin
        waiting = true
        if let url = URL(string: pin.url) {
            await UIApplication.shared.open(url)
        }
        // Poll until Plex says the PIN was approved, or two and a half minutes pass.
        for _ in 0..<50 {
            try? await Task.sleep(for: .seconds(3))
            // A second tap asked for a new PIN, and is waiting on that one instead.
            guard self.pin?.id == pin.id else { return false }
            do {
                let poll: PlexPinPoll = try await client.get("plex/pin/\(pin.id)")
                if poll.linked {
                    waiting = false
                    return true
                }
            } catch let refusal as APIError where !refusal.isTransient {
                // The PIN expired; asking again can't bring it back.
                waiting = false
                failure = refusal.localizedDescription
                return false
            } catch {
                // Approving happens in another app, so a request is easily cut off here.
            }
        }
        waiting = false
        failure = "Plex didn't confirm the link in time. Try again."
        return false
    }
}
