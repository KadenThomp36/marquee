import XCTest

/// Screens the app has to survive: the light appearance, accessibility text sizes,
/// and Reduce Motion. These take screenshots rather than asserting pixel values —
/// the point is that a person can look at the result and see nothing is clipped.
final class AppearanceTests: MarqueeUITestCase {

    override func tearDown() {
        XCUIDevice.shared.appearance = .dark
        app = nil
    }

    /// The pairing screen is the one screen a stranger sees, so it's the one that has
    /// to hold up in both appearances at any text size.
    func testPairingInLightAndLargeText() {
        XCUIDevice.shared.appearance = .light
        app.launchArguments += ["-UIPreferredContentSizeCategoryName",
                                "UICTContentSizeCategoryAccessibilityL"]
        app.launch()

        let address = app.textFields["pairing.address"]
        XCTAssertTrue(address.waitForExistence(timeout: 10))
        attach(name: "10-pairing-light-axl")

        XCTAssertTrue(app.buttons["pairing.connect"].isHittable,
                      "Connect must still be reachable at accessibility text sizes")
    }

    func testPairingWithReduceMotion() {
        app.launchArguments += ["-UIAccessibilityReduceMotionEnabled", "1"]
        app.launch()
        XCTAssertTrue(app.textFields["pairing.address"].waitForExistence(timeout: 10))
        attach(name: "11-pairing-reduce-motion")
    }

    /// The whole app in light mode, once there's a server to talk to.
    func testAppInLightMode() throws {
        let (host, user, secret) = try pairingCredentials()

        XCUIDevice.shared.appearance = .light
        app.launch()
        pair(host: host, user: user, secret: secret)

        attach(name: "12-light-watch-next")
        // Scrolled: the heading should have faded out and the top should have grown a
        // soft blur where content passes under it.
        app.swipeUp(velocity: .slow)
        sleep(1)
        attach(name: "12b-light-scrolled")
        // Back to the top, or the minimised tab bar has no buttons to tap.
        app.swipeDown(velocity: .fast)
        sleep(1)
        for tab in ["Library", "You"] {
            let button = app.tabBars.buttons[tab]
            guard button.waitForExistence(timeout: 3) else { continue }
            button.tap()
            sleep(2)
            attach(name: "13-light-\(tab.lowercased())")
            if tab == "You" {
                app.swipeUp(velocity: .slow)
                sleep(1)
                attach(name: "13b-you-mid")
                app.swipeUp(velocity: .slow)
                sleep(1)
                attach(name: "13c-you-stats")
            }
        }
    }

    /// Everything at an accessibility text size, where a fixed-height row or a
    /// non-wrapping chip row shows up immediately.
    func testAppAtAccessibilityTextSize() throws {
        let (host, user, secret) = try pairingCredentials()

        app.launchArguments += ["-UIPreferredContentSizeCategoryName",
                                "UICTContentSizeCategoryAccessibilityXL"]
        app.launch()
        pair(host: host, user: user, secret: secret)

        attach(name: "14-axxl-watch-next")

        let card = app.buttons.matching(
            NSPredicate(format: "identifier BEGINSWITH %@", "card.show.")).firstMatch
        if card.waitForExistence(timeout: 5) {
            card.tap()
            sleep(4)
            attach(name: "15-axxl-show")
            app.navigationBars.buttons.firstMatch.tap()
            sleep(1)
        }

        for tab in ["Library", "You"] {
            let button = app.tabBars.buttons[tab]
            guard button.waitForExistence(timeout: 3) else { continue }
            button.tap()
            sleep(2)
            attach(name: "16-axxl-\(tab.lowercased())")
        }
    }
}
