import XCTest

/// Photographs a chart's readout mid-press, in both appearances.
final class ChartScrubDiagnosticTests: MarqueeUITestCase {

    override func tearDown() {
        XCUIDevice.shared.appearance = .dark
        app = nil
    }

    func testReadoutInDarkMode() throws {
        try scrubAndShoot(appearance: .dark, prefix: "44-scrub-dark")
    }

    func testReadoutInLightMode() throws {
        try scrubAndShoot(appearance: .light, prefix: "45-scrub-light")
    }

    // MARK: - The scrub

    private func scrubAndShoot(appearance: XCUIDevice.Appearance, prefix: String) throws {
        let (host, user, secret) = try pairingCredentials()

        XCUIDevice.shared.appearance = appearance
        app.launch()
        pair(host: host, user: user, secret: secret)

        app.tabBars.buttons["You"].tap()
        sleep(3)

        // The whole chart must sit between the heading zone and the tab bar before
        // a drag on it means anything — a swipe's momentum overshoots wildly, so
        // rough placement first, then small held drags to fine-position.
        let chart = app.otherElements["chart.months"].firstMatch
        var hops = 0
        while !chart.exists, hops < 8 {
            app.swipeUp(velocity: .fast)
            sleep(1)
            hops += 1
        }
        XCTAssertTrue(chart.exists, "months chart should be reachable by scrolling")

        let safeBottom = app.frame.maxY - 170
        let safeTop: CGFloat = 140
        var nudges = 0
        while nudges < 12 {
            let frame = chart.frame
            if frame.maxY <= safeBottom, frame.minY >= safeTop { break }
            let dy: CGFloat = frame.maxY > safeBottom ? -0.18 : 0.18
            let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.55))
            let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.55 + dy))
            start.press(forDuration: 0.05, thenDragTo: end, withVelocity: .slow,
                        thenHoldForDuration: 0.3)
            sleep(1)
            nudges += 1
        }
        XCTAssertLessThan(chart.frame.maxY, safeBottom, "chart should sit above the tab bar")

        // The readout only exists while a finger is on the plot, and `app.screenshot()`
        // waits for idle, so the frame is grabbed from another thread mid-press.
        let frame = chart.frame
        let atRest = XCUIScreen.main.screenshot()
        var held: XCUIScreenshot?
        let captured = expectation(description: "readout captured")
        DispatchQueue.global(qos: .userInitiated).asyncAfter(deadline: .now() + 1.5) {
            held = XCUIScreen.main.screenshot()
            captured.fulfill()
        }
        chart.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.5)).press(forDuration: 3)
        wait(for: [captured], timeout: 10)

        let shot = try XCTUnwrap(held)
        attach(shot.image, name: "\(prefix)-selected")
        // Compared as pixels: Charts doesn't promise an annotation its own element.
        XCTAssertNotEqual(pixels(of: shot, in: frame), pixels(of: atRest, in: frame),
                          "Holding the chart should select a month and put its readout up")
    }

    private func pixels(of shot: XCUIScreenshot, in frame: CGRect) -> Data? {
        let scale = shot.image.scale
        let area = frame.applying(CGAffineTransform(scaleX: scale, y: scale))
        return shot.image.cgImage?.cropping(to: area).flatMap { UIImage(cgImage: $0).pngData() }
    }
}
