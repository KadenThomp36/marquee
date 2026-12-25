import XCTest

/// Punches an episode and photographs the stub on its way out.
///
/// An animation can't be asserted on, so this is a contact sheet: rapid screenshots
/// across the ~700ms flight, to be looked at. If the stub never appears, or appears
/// and doesn't move, that shows up immediately.
final class PunchAnimationTests: MarqueeUITestCase {

    override func setUp() {
        super.setUp()
        // Ten times slower, so a 700ms flight can actually be photographed. This is
        // UIKit's own debug knob, not anything the app knows about.
        app.launchArguments += ["-UIAnimationDragCoefficient", "10"]
    }

    func testPunchTearsOffAStub() throws {
        let (host, user, secret) = try pairingCredentials()

        app.launch()
        pair(host: host, user: user, secret: secret)

        // The punch button lives on the first queue card.
        let punch = app.buttons.matching(
            NSPredicate(format: "label BEGINSWITH %@", "Mark ")).firstMatch
        XCTAssertTrue(punch.waitForExistence(timeout: 10),
                      "The first Up Next card should offer a punch button")
        let episode = punch.label

        attach(name: "30-punch-00-before")

        // `app.screenshot()` waits for the app to go idle, and an animation is not
        // idle — so every frame taken after `tap()` returns is of the aftermath.
        // `XCUIScreen` does no such synchronisation, so grab from another thread
        // while the main one taps.
        var frames: [XCUIScreenshot] = []
        let lock = NSLock()
        let capturing = expectation(description: "flight captured")

        DispatchQueue.global(qos: .userInitiated).async {
            for _ in 0..<16 {
                let shot = XCUIScreen.main.screenshot()
                lock.lock(); frames.append(shot); lock.unlock()
                Thread.sleep(forTimeInterval: 0.16)
            }
            capturing.fulfill()
        }

        punch.tap()
        wait(for: [capturing], timeout: 30)

        lock.lock()
        let captured = frames
        lock.unlock()
        for (index, shot) in captured.enumerated() {
            let attachment = XCTAttachment(screenshot: shot)
            attachment.name = String(format: "30-punch-%02d", index + 1)
            attachment.lifetime = .keepAlways
            add(attachment)
        }

        sleep(2)
        attach(name: "30-punch-99-after")
        XCTAssertFalse(app.buttons.matching(NSPredicate(format: "label == %@", episode)).firstMatch.exists,
                       "The punched episode should have left the queue")
    }
}
