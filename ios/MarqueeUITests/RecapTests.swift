import XCTest

/// Walks the Year in Review slideshow end to end, screenshotting every slide. The
/// card on the profile used to link straight back to the profile, so the point of
/// this test is that tapping it goes somewhere and that each slide draws.
final class RecapTests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments += ["-mq-reset-pairing"]
    }

    func testWrappedOpensAndPlaysThrough() throws {
        let (host, user, secret) = try pairingCredentials()

        app.launch()
        pair(host: host, user: user, secret: secret)

        app.tabBars.buttons["You"].tap()

        let card = app.buttons["card.recap"]
        XCTAssertTrue(card.waitForExistence(timeout: 8),
                      "The profile should offer a Year in Review card")
        card.tap()

        // Only on screen once the slides have loaded.
        XCTAssertTrue(slideCounter().waitForExistence(timeout: 15),
                      "Tapping wrapped should open the slideshow, not reload the profile")

        // The deck's length depends on the year; "Watch again" is only on its last slide.
        var slide = 1
        while true {
            sleep(1)   // the slide's entrance
            attach(name: String(format: "20-recap-%02d", slide))
            if app.buttons["Watch again"].exists { break }

            // The guessing game holds its slide until it's answered.
            let guess = app.buttons.matching(
                NSPredicate(format: "label MATCHES %@", "[0-9,]+ ?(hours)?")).firstMatch
            if guess.exists { guess.tap() }

            let current = slideCounter().label
            // Right half advances.
            app.coordinate(withNormalizedOffset: CGVector(dx: 0.8, dy: 0.55)).tap()
            XCTAssertTrue(slideCounter(after: current).waitForExistence(timeout: 5),
                          "A tap should move on from \(current)")
            slide += 1
        }
    }

    // MARK: - Helpers

    /// The progress bar along the top, labelled "Slide N of M", or "Slides N and N of M"
    /// on a spread.
    private func slideCounter(after previous: String = "") -> XCUIElement {
        app.descendants(matching: .any).matching(
            NSPredicate(format: "label MATCHES %@ AND label != %@",
                        "Slides? [0-9]+( and [0-9]+)? of [0-9]+", previous)).firstMatch
    }

    private func pair(host: String, user: String, secret: String) {
        let address = app.textFields["pairing.address"]
        XCTAssertTrue(address.waitForExistence(timeout: 10))
        address.tap()
        address.typeText(host)
        app.buttons["pairing.connect"].tap()
        let signIn = app.buttons["pairing.method.password"]
        XCTAssertTrue(signIn.waitForExistence(timeout: 20))
        signIn.tap()
        let usernameField = app.textFields["pairing.username"]
        XCTAssertTrue(usernameField.waitForExistence(timeout: 5))
        usernameField.tap()
        usernameField.typeText(user)
        let passwordField = app.secureTextFields["pairing.password"]
        passwordField.tap()
        passwordField.typeText(secret)
        app.buttons["pairing.signIn"].tap()
        XCTAssertTrue(app.tabBars.buttons["Next"].waitForExistence(timeout: 25))

        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        for target in [app, springboard] {
            for title in ["Not Now", "Not now"] {
                let button = target!.buttons[title]
                if button.waitForExistence(timeout: 2), button.isHittable {
                    button.tap(); sleep(1); break
                }
            }
        }
        let nice = app.buttons["Nice"]
        if nice.waitForExistence(timeout: 4), nice.exists, nice.isHittable { nice.tap(); sleep(1) }   // re-checked: the celebration can auto-dismiss between existence and tap
    }

    private func attach(name: String) {
        let shot = XCTAttachment(screenshot: app.screenshot())
        shot.name = name
        shot.lifetime = .keepAlways
        add(shot)
    }
}
