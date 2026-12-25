import XCTest

/// Photographs a chart's readout in both appearances. A tap on the plot puts the
/// readout up and leaves it there, so an ordinary screenshot at idle catches it.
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

        // A tap selects that x-value and the selection persists after the finger
        // lifts, so the readout can be photographed at idle — no racing frames.
        let unselected = chart.screenshot().pngRepresentation
        chart.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.5)).tap()
        attach(name: "\(prefix)-selected")
        // Compared as pixels: Charts doesn't promise an annotation its own element.
        XCTAssertNotEqual(chart.screenshot().pngRepresentation, unselected,
                          "Tapping the chart should select a month and put its readout up")
    }
}
