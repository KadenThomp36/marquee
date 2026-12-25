import XCTest

extension XCTestCase {

    /// The development server and login a paired test runs against, from the
    /// environment. Skips the test when any of them is missing.
    func pairingCredentials() throws -> (host: String, user: String, secret: String) {
        func value(_ key: String) throws -> String {
            let value = (ProcessInfo.processInfo.environment[key] ?? "")
                .trimmingCharacters(in: .whitespacesAndNewlines)
            try XCTSkipIf(value.isEmpty, "set TEST_RUNNER_\(key) to run this")
            return value
        }
        return (host: try value("MARQUEE_TEST_SERVER"),
                user: try value("MARQUEE_TEST_USER"),
                secret: try value("MARQUEE_TEST_PASSWORD"))
    }
}
