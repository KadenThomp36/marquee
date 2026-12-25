import XCTest

/// What every UI test here starts from: the app, unpaired, and the steps for pairing
/// it and photographing it.
class MarqueeUITestCase: XCTestCase {

    var app: XCUIApplication!

    override func setUp() {
        continueAfterFailure = false
        app = XCUIApplication()
        // Every test starts from genuinely unpaired, so one test's session can't make
        // the next one pass (or fail) for the wrong reason.
        app.launchArguments += ["-mq-reset-pairing"]
    }

    /// Signs in from the pairing screen and clears whatever covers Watch Next.
    func pair(host: String, user: String, secret: String) {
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
        dismissSystemPrompts()
        let nice = app.buttons["Nice"]
        // By coordinate: the celebration may be on its way out by itself, and asking a
        // leaving button whether it can be tapped fails the test.
        if nice.waitForExistence(timeout: 4), app.frame.contains(nice.frame) {
            nice.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
            sleep(1)
        }
    }

    /// iOS offers to save the password after a sign-in; it sits over the app and
    /// would otherwise photobomb every screenshot from here on.
    func dismissSystemPrompts() {
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        for _ in 0..<3 {
            for host in [app, springboard] {
                for label in ["Not Now", "Not now", "Never for This Website"] {
                    let button = host!.buttons[label]
                    if button.waitForExistence(timeout: 2), button.isHittable {
                        button.tap()
                        sleep(1)
                        return
                    }
                }
            }
        }
    }

    func attach(name: String) {
        keep(XCTAttachment(screenshot: app.screenshot()), name: name)
    }

    func attach(_ image: UIImage, name: String) {
        keep(XCTAttachment(image: image), name: name)
    }

    private func keep(_ shot: XCTAttachment, name: String) {
        shot.name = name
        shot.lifetime = .keepAlways
        add(shot)
    }
}
