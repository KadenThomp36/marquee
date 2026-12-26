import Network
import SwiftUI

/// Decides which of the app's three states you're in, and hosts the one overlay that
/// can appear over any of them: the completion fanfare.
struct RootView: View {
    @Environment(Session.self) private var session
    @Environment(\.scenePhase) private var scenePhase
    /// This year's Year in Review, presented by itself once after it premieres.
    @State private var premiere: RecapPremiere?
    /// A recap that's due but hasn't gone up yet.
    @State private var duePremiere: RecapPremiere?

    /// The app has been in the background since it was last active.
    @State private var wentAway = false

    /// The due recap, once no finish-line fanfare is playing: the cover would hide the
    /// fanfare, which still counts as seen when its time runs out.
    private var curtainCall: RecapPremiere? {
        session.celebrationQueue.isEmpty ? duePremiere : nil
    }

    var body: some View {
        Group {
            switch session.phase {
            case .starting:
                SplashView()
            case .unpaired:
                PairingView()
                    .transition(.opacity)
            case .ready:
                MainTabView()
                    .transition(.opacity)
            }
        }
        .animation(.easeInOut(duration: 0.3), value: session.phase)
        .fullScreenCover(item: $premiere) { premiere in
            NavigationStack { RecapScreen(year: premiere.year) }
        }
        .celebrationHost()
        .observesHinge()
        .curtainUpOnUnfold()
        .task { await session.start() }
        .task(id: session.phase) {
            guard session.phase == .ready else { return }
            LiveDownloads.shared.resume(session: session)
            async let membership: Void = session.refreshListMembership()
            async let finished: Void = catchUp()
            _ = await (membership, finished)
        }
        .task(id: session.phase) {
            // Back on a network with the app open: send what was waiting for one.
            guard session.phase == .ready else { return }
            var wasCut = false
            for await path in NWPathMonitor() {
                if path.status != .satisfied { wasCut = true; continue }
                guard wasCut else { continue }
                wasCut = false
                await SyncCoordinator.shared.replayPending(session: session)
            }
        }
        .task(id: curtainCall) {
            guard let curtainCall else { return }
            // let the app settle before the curtain goes up
            try? await Task.sleep(for: .seconds(1.2))
            guard !Task.isCancelled else { return }
            duePremiere = nil
            if session.phase == .ready { premiere = curtainCall }
        }
        .onChange(of: scenePhase) { _, phase in
            if phase == .background { wentAway = true }
            // Only on the way back in: a launch and a glance at Control Center become
            // active too, with nothing new to ask about.
            guard phase == .active, wentAway, session.phase == .ready else { return }
            wentAway = false
            // Plex may have finished a season for you while you were away, or a feature
            // been switched on from another device.
            Task {
                async let me: Void = session.refreshMe()
                async let finished: Void = catchUp()
                _ = await (me, finished)
            }
        }
    }
}

extension RootView {
    /// What happened while the app was away, and what it couldn't send. Sent first: a mark
    /// made offline can finish a season.
    fileprivate func catchUp() async {
        await SyncCoordinator.shared.replayPending(session: session)
        await session.checkCelebrations()
        await checkPremiere()
    }

    /// The server says which recap (if any) is still unseen and fresh — from release
    /// day to the end of January. Opening it marks it seen, so it shows once across
    /// every device: whichever one you open first.
    fileprivate func checkPremiere() async {
        guard premiere == nil, session.phase == .ready, let client = session.client,
              let index: RecapIndex = try? await client.get("recap"), let year = index.autoshow,
              premiere == nil
        else { return }
        duePremiere = RecapPremiere(year: year)
    }
}

struct RecapPremiere: Identifiable, Equatable {
    let year: Int
    var id: Int { year }
}

/// A held beat on the wordmark while the Keychain is read. Deliberately quiet — this
/// is on screen for a frame or two.
struct SplashView: View {
    var body: some View {
        ZStack {
            Color.mqGround.ignoresSafeArea()
            Text("Marquee")
                .font(MarqueeFont.wordmark(34, relativeTo: .largeTitle))
                .foregroundStyle(Color.mqBrass)
                .tracking(2)
        }
        .accessibilityLabel("Marquee, starting")
    }
}
