import AppIntents

/// What Siri and the Shortcuts app offer without any setup.
///
/// In the app target only: compiled into the widget extension as well, Shortcuts lists
/// every one of them twice.
struct MarqueeShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: WhatsUpNextIntent(),
                    phrases: ["What's up next on \(.applicationName)",
                              "\(.applicationName) up next"],
                    shortTitle: "What's Up Next",
                    systemImageName: "play.rectangle.on.rectangle")
        AppShortcut(intent: MarkNextEpisodeIntent(),
                    phrases: ["Mark the next episode watched in \(.applicationName)",
                              "Punch an episode in \(.applicationName)"],
                    shortTitle: "Mark Next Episode",
                    systemImageName: "checkmark.circle")
        AppShortcut(intent: StartReadingSessionIntent(),
                    phrases: ["Start a reading session in \(.applicationName)",
                              "\(.applicationName) start reading"],
                    shortTitle: "Start Reading",
                    systemImageName: "book")
        AppShortcut(intent: EndReadingSessionIntent(),
                    phrases: ["End my reading session in \(.applicationName)",
                              "\(.applicationName) stop reading"],
                    shortTitle: "End Reading",
                    systemImageName: "book.closed")
    }
}
