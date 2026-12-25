import XCTest

/// Does the Up Next rail come to rest on something, or wherever it happens to stop?
///
/// A detent is a feel, not a picture, so this asserts what produces the feel: after a
/// drag the rail should settle with a card edge on the leading edge rather than a card
/// sliced arbitrarily. Cards are a known width, so "settled" is measurable — the gap
/// between the screen edge and the first full card is either ~0 or it isn't.
final class RailDetentTests: MarqueeUITestCase {

    func testRailSettlesOnACardEdge() throws {
        let (host, user, secret) = try pairingCredentials()

        app.launch()
        pair(host: host, user: user, secret: secret)

        let rail = app.scrollViews["rail.upnext"]
        XCTAssertTrue(rail.waitForExistence(timeout: 10))
        sleep(2)

        // Three different drags: whatever the rail does, it should never come to rest
        // part-way across a card.
        for (index, distance) in [0.55, 0.35, 0.7].enumerated() {
            let from = rail.coordinate(withNormalizedOffset: CGVector(dx: 0.2, dy: 0.5))
            let to = rail.coordinate(withNormalizedOffset: CGVector(dx: 0.2 + distance, dy: 0.5))
            from.press(forDuration: 0.08, thenDragTo: to, withVelocity: 320,
                       thenHoldForDuration: 0.05)
            sleep(2)
            attach(name: String(format: "42-rail-settled-%d", index + 1))

            let leading = rail.frame.minX
            // Poster cards in this rail; the leftmost fully-visible one's edge.
            let edges = rail.buttons.allElementsBoundByIndex
                .map { $0.frame.minX }
                .filter { $0 > leading - 4 }
                .sorted()
            let first = try XCTUnwrap(edges.first, "The rail should have cards in it")

            // Either a card flush against the gutter, or a day divider there with its
            // card right behind it (gutter 18, divider 22, gap 13). What it must not be
            // is somewhere arbitrary in between.
            let gap = first - leading
            XCTAssertTrue(gap < 30 || abs(gap - 53) < 4,
                          "Drag \(index + 1) left the leading card \(Int(gap))pt in, "
                          + "so the rail is resting mid-card rather than on an edge")
        }
    }
}
