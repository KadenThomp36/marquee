import XCTest

/// Photographs the You page through a full pull-to-refresh, because the banner's
/// behaviour under the spinner can't be asserted on — it has to be looked at.
/// Launched with `-mq-slow-refresh` so the spinner stays up for three seconds.
final class RefreshStretchDiagnosticTests: MarqueeUITestCase {

    override func setUp() {
        super.setUp()
        app.launchArguments += ["-mq-slow-refresh"]
    }

    func testBannerDuringRefreshSpinner() throws {
        let (host, user, secret) = try pairingCredentials()

        app.launch()
        pair(host: host, user: user, secret: secret)

        app.tabBars.buttons["You"].tap()
        sleep(4)                      // profile + banner art
        attach(name: "40-refresh-00-rest")

        // Photograph continuously while the main thread performs the pull.
        // app.screenshot() waits for idle; XCUIScreen from another thread doesn't.
        var frames: [UIImage] = []
        let lock = NSLock()
        let capturing = expectation(description: "captured")
        DispatchQueue.global(qos: .userInitiated).async {
            for _ in 0..<24 {
                let shot = XCUIScreen.main.screenshot().image
                lock.lock(); frames.append(shot); lock.unlock()
                Thread.sleep(forTimeInterval: 0.25)
            }
            capturing.fulfill()
        }

        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.30))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.85))
        start.press(forDuration: 0.05, thenDragTo: end,
                    withVelocity: .slow, thenHoldForDuration: 0.1)

        wait(for: [capturing], timeout: 20)
        lock.lock()
        for (index, frame) in frames.enumerated() {
            attach(frame, name: String(format: "40-refresh-%02d", index + 1))
        }
        lock.unlock()
    }
}
