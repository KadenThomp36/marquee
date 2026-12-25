import XCTest

/// Walks the Year in Review slideshow end to end, screenshotting every slide. The
/// card on the profile used to link straight back to the profile, so the point of
/// this test is that tapping it goes somewhere and that each slide draws.
final class RecapTests: MarqueeUITestCase {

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
}
