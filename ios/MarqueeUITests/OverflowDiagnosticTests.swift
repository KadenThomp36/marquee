import XCTest

/// A diagnostic, not a guarantee: walks into a show page and reports every element
/// whose frame pokes outside the screen. Horizontal overflow on a vertical page is
/// invisible in a screenshot — the content is simply clipped — so this is how the
/// offender gets named.
final class OverflowDiagnosticTests: MarqueeUITestCase {

    override func setUp() {
        super.setUp()
        continueAfterFailure = true
    }

    func testNothingOverflowsTheShowPage() throws {
        let (host, user, secret) = try pairingCredentials()

        app.launch()
        pair(host: host, user: user, secret: secret)

        let card = app.buttons.matching(
            NSPredicate(format: "identifier BEGINSWITH %@", "card.show.")).firstMatch
        XCTAssertTrue(card.waitForExistence(timeout: 10))
        card.tap()

        let poster = app.buttons.matching(
            NSPredicate(format: "label CONTAINS %@", "Opens the artwork gallery")).firstMatch
        guard poster.waitForExistence(timeout: 15) else {
            return XCTFail("The show page never loaded, so there is nothing to measure")
        }
        // Ratings, providers and request status each arrive after the page itself.
        sleep(4)

        report(label: "SHOW")
    }

    /// Walk the whole tree and print anything crossing the screen's edges.
    private func report(label: String) {
        let screen = app.frame
        var offenders: [String] = []

        func walk(_ element: XCUIElement, depth: Int) {
            guard depth < 12 else { return }
            let children = element.children(matching: .any).allElementsBoundByIndex
            for child in children {
                guard child.exists else { continue }
                let box = child.frame
                if box.width > 0, box.minX < -0.5 || box.maxX > screen.maxX + 0.5 {
                    offenders.append(String(
                        format: "%@%@ '%@' x=%.1f…%.1f (screen 0…%.1f)",
                        String(repeating: "  ", count: depth),
                        String(describing: child.elementType),
                        child.identifier.isEmpty ? child.label.prefix(40).description
                                                 : child.identifier,
                        box.minX, box.maxX, screen.maxX))
                }
                walk(child, depth: depth + 1)
            }
        }
        walk(app, depth: 0)

        let attachment = XCTAttachment(string: offenders.joined(separator: "\n"))
        attachment.name = "overflow-\(label.lowercased())"
        attachment.lifetime = .keepAlways
        add(attachment)

        XCTAssertTrue(offenders.isEmpty,
                      "\(label): \(offenders.count) element(s) cross the screen edge:\n"
                      + offenders.prefix(25).joined(separator: "\n"))
    }
}
