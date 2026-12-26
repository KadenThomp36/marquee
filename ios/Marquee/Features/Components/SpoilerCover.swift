import SwiftUI

/// Whether this screen's spoilers have been shown.
///
/// One gate per screen, shared by everything that could give the plot away — the
/// episode summary and every review under it. Revealing is a decision you make once
/// about this episode, not a thing you do twenty times to twenty cards.
@MainActor
@Observable
final class SpoilerGate {
    /// True when there is nothing to hide: you've already watched it. Set by the
    /// screen once its data arrives, since it isn't known at first render.
    var earned = false
    var revealed = false

    var hiding: Bool { !earned && !revealed }
}

/// One cover over everything it protects.
///
/// It does not blur. A blur is a tease: it shows the shape of the thing, smears the
/// layout, and still leaves a badge on top of whatever it lands on. This hides the content
/// outright and puts one line and one deliberate button in its place.
struct SpoilerCover<Content: View>: View {
    /// What's behind it, in plain words: "3 reviews", "The summary".
    let what: String
    /// What you'd be spoiling: "S2 E6", "this film".
    let subject: String
    @ViewBuilder var content: Content

    @Environment(SpoilerGate.self) private var gate
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        Group {
            if gate.hiding {
                cover
            } else {
                content
            }
        }
        .animation(reduceMotion ? nil : .easeOut(duration: 0.28), value: gate.hiding)
    }

    private var cover: some View {
        HStack(spacing: 12) {
            Image(systemName: "eye.slash")
                .font(.system(size: 15, weight: .semibold))
                .foregroundStyle(Color.mqInkMuted)
                .accessibilityHidden(true)
            Text("\(what) may spoil \(subject)")
                .font(.mqSub)
                .foregroundStyle(Color.mqInkSoft)
                .fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 6)
            Button("Show") { gate.revealed = true }
                .buttonStyle(.mqChip)
                .accessibilityLabel("Show spoilers for \(subject)")
        }
        .padding(.leading, 14)
        .padding(.trailing, 10)
        .padding(.vertical, 10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .mqPanel()
    }
}
