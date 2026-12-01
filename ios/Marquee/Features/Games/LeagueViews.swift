import SwiftUI

// MARK: - Result colours

/// Win, loss and Mayhem in two cuts: the adaptive chart hues for anything on the page,
/// and pinned bright ones for anything over champion art, which is dark in either
/// appearance (the same reason `mqBrassOnArt` exists).
enum LeagueTone {
    static let winOnArt = Color(red: 0.373, green: 0.804, blue: 0.494)
    static let lossOnArt = Color(red: 0.937, green: 0.408, blue: 0.369)
    /// A fixed dark ground under art that hasn't arrived yet, so on-art text never
    /// lands on paper in light mode.
    static let artGround = Color(red: 0.075, green: 0.067, blue: 0.059)
}

extension GamePlaySession.LeagueResult {
    var tint: Color {
        switch self {
        case .win: .mqChartGreen
        case .loss: .mqChartRed
        case .mayhem: .mqBrass
        case .remake, .unknown: .mqInkMuted
        }
    }
    var label: String {
        switch self {
        case .win: "Victory"
        case .loss: "Defeat"
        case .mayhem: "Mayhem"
        case .remake: "Remake"
        case .unknown: "No result"
        }
    }
    /// One short word for a narrow row.
    var shortLabel: String {
        switch self {
        case .win: "Win"
        case .loss: "Loss"
        case .mayhem: "Mayhem"
        case .remake: "Remake"
        case .unknown: "—"
        }
    }
}

// MARK: - Header card

/// The League summary over the splash art of the most-played champion: win rate, KDA,
/// games (Mayhem counted apart), the last ten results and the queues played.
struct LeagueHeaderCard: View {
    let league: RiotSummary.League

    @Environment(\.dynamicTypeSize) private var typeSize

    private var topChampion: String? { league.champions?.first?.name }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            let layout = typeSize.isAccessibilitySize
                ? AnyLayout(VStackLayout(alignment: .leading, spacing: 14))
                : AnyLayout(HStackLayout(alignment: .center, spacing: 18))
            layout {
                WinRateRing(wins: league.wins, losses: league.losses)
                    .frame(width: typeSize.isAccessibilitySize ? 118 : 84,
                           height: typeSize.isAccessibilitySize ? 118 : 84)
                VStack(alignment: .leading, spacing: 10) {
                    HStack(alignment: .top, spacing: 18) {
                        stat(league.kda.map { String(format: "%.2f", $0) } ?? "–", "KDA")
                        VStack(alignment: .leading, spacing: 2) {
                            stat("\(league.games + (league.hidden ?? 0))", "Games")
                            if let hidden = league.hidden, hidden > 0 {
                                Text("incl. \(hidden) Mayhem")
                                    .font(MarqueeFont.body(10.5, .semibold, relativeTo: .caption2))
                                    .foregroundStyle(Color.mqBrassOnArt)
                            }
                        }
                    }
                    HStack(spacing: 6) {
                        Text("\(league.wins)W").foregroundStyle(LeagueTone.winOnArt)
                        Text("\(league.losses)L").foregroundStyle(LeagueTone.lossOnArt)
                        if let top = topChampion {
                            Text("· mostly \(LeagueArt.displayName(top))")
                                .foregroundStyle(Color.mqInkSoftOnArt)
                                .lineLimit(1)
                        }
                    }
                    .font(MarqueeFont.body(12.5, .bold, relativeTo: .caption))
                    .monospacedDigit()
                }
            }

            if let form = league.form, !form.isEmpty { FormStrip(form: form) }

            if let queues = league.queues, !queues.isEmpty {
                FlowLayout(spacing: 6, lineSpacing: 6) {
                    ForEach(queues) { queue in
                        HStack(spacing: 5) {
                            Text(queue.name).foregroundStyle(Color.mqInkOnArt)
                            Text("\(queue.count)").foregroundStyle(Color.mqBrassOnArt).monospacedDigit()
                        }
                        .font(MarqueeFont.body(11, .semibold, relativeTo: .caption2))
                        .padding(.horizontal, 9)
                        .padding(.vertical, 4.5)
                        .background(.black.opacity(0.38), in: .capsule)
                        .overlay(Capsule().strokeBorder(.white.opacity(0.14), lineWidth: 1))
                        .accessibilityElement(children: .combine)
                    }
                }
            }
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background {
            ZStack {
                LeagueTone.artGround
                RemoteImage(url: LeagueArt.centered(topChampion))
                    .opacity(0.9)
                // Darkest where the numbers are, so the art shows on the right and
                // the text always has a floor under it.
                LinearGradient(stops: Scrim.stops(from: 0.86, to: 0.25, start: 0, end: 1),
                               startPoint: .leading, endPoint: .trailing)
                LinearGradient(stops: Scrim.stops(from: 0, to: 0.7, start: 0.35, end: 1),
                               startPoint: .top, endPoint: .bottom)
            }
            .accessibilityHidden(true)
        }
        .clipShape(.rect(cornerRadius: MQ.radius))
        .overlay(RoundedRectangle(cornerRadius: MQ.radius).strokeBorder(Color.mqBrassDim.opacity(0.55), lineWidth: 1))
        .environment(\.colorScheme, .dark)
    }

    private func stat(_ value: String, _ label: String) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(value)
                .font(MarqueeFont.body(21, .bold, relativeTo: .title2))
                .foregroundStyle(Color.mqInkOnArt)
                .monospacedDigit()
            Text(label)
                .font(MarqueeFont.body(9.5, .bold, relativeTo: .caption2))
                .tracking(1.4)
                .textCase(.uppercase)
                .foregroundStyle(Color.mqInkSoftOnArt)
        }
        .accessibilityElement(children: .combine)
    }
}

/// Wins and losses as one ring: green for the wins, red for the rest, the rate inside.
struct WinRateRing: View {
    let wins: Int
    let losses: Int
    var lineWidth: CGFloat = 8

    private var rate: Double {
        wins + losses > 0 ? Double(wins) / Double(wins + losses) : 0
    }

    var body: some View {
        ZStack {
            ZStack {
                Circle().stroke(.white.opacity(0.12), lineWidth: lineWidth)
                if wins + losses > 0 {
                    // a hairline gap either side, so the two arcs read as two
                    let gap = 0.012
                    Circle()
                        .trim(from: rate + gap, to: max(rate + gap, 1 - gap))
                        .stroke(LeagueTone.lossOnArt.opacity(0.85),
                                style: StrokeStyle(lineWidth: lineWidth, lineCap: .round))
                    Circle()
                        .trim(from: 0, to: rate)
                        .stroke(LeagueTone.winOnArt,
                                style: StrokeStyle(lineWidth: lineWidth, lineCap: .round))
                }
            }
            // arcs start at twelve o'clock
            .rotationEffect(.degrees(-90))
            VStack(spacing: 0) {
                Text("\(Int((rate * 100).rounded()))%")
                    .font(MarqueeFont.body(20, .bold, relativeTo: .title3))
                    .foregroundStyle(Color.mqInkOnArt)
                    .monospacedDigit()
                    .minimumScaleFactor(0.6)
                Text("win rate")
                    .font(MarqueeFont.body(9, .bold, relativeTo: .caption2))
                    .textCase(.uppercase)
                    .tracking(0.8)
                    .foregroundStyle(Color.mqInkSoftOnArt)
                    .minimumScaleFactor(0.6)
            }
            .lineLimit(1)
            .padding(lineWidth + 4)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("Win rate \(Int((rate * 100).rounded())) percent, \(wins) wins, \(losses) losses")
    }
}

/// The last ten results, newest first, as W/L pills that fill the card's width.
struct FormStrip: View {
    let form: [Bool]
    @Environment(\.dynamicTypeSize) private var typeSize

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text("Form · last \(form.count)")
                Spacer()
                if !typeSize.isAccessibilitySize { Text("newest first") }
            }
            .font(MarqueeFont.body(9.5, .bold, relativeTo: .caption2))
            .tracking(1.2)
            .textCase(.uppercase)
            .foregroundStyle(Color.mqInkSoftOnArt)
            HStack(spacing: 4) {
                ForEach(Array(form.enumerated()), id: \.offset) { index, win in
                    Text(win ? "W" : "L")
                        .font(MarqueeFont.body(11, .heavy, relativeTo: .caption2))
                        .foregroundStyle(.black.opacity(0.78))
                        .frame(maxWidth: 34)
                        .frame(maxWidth: .infinity, minHeight: 22)
                        .background((win ? LeagueTone.winOnArt : LeagueTone.lossOnArt)
                            .opacity(index == 0 ? 1 : 0.82), in: .rect(cornerRadius: 5))
                }
            }
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(accessibilityText)
    }

    private var accessibilityText: String {
        let wins = form.filter { $0 }.count
        return "Last \(form.count) games: \(wins) wins, \(form.count - wins) losses. "
            + "Most recent: \(form.first == true ? "win" : "loss")."
    }
}

// MARK: - Champions

/// The most-played champions as tall loading-screen cards.
struct ChampionRail: View {
    let champions: [RiotSummary.League.Champion]

    var body: some View {
        HorizontalRail(spacing: 10) {
            ForEach(champions) { champion in ChampionCard(champion: champion) }
        }
    }
}

struct ChampionCard: View {
    let champion: RiotSummary.League.Champion
    @Environment(\.dynamicTypeSize) private var typeSize

    var body: some View {
        ZStack(alignment: .bottomLeading) {
            LeagueTone.artGround
            RemoteImage(url: LeagueArt.loading(champion.name), placeholderSymbol: "person.fill")
            LinearGradient(stops: Scrim.stops(from: 0, to: 0.92, start: 0.42, end: 1),
                           startPoint: .top, endPoint: .bottom)
            VStack(alignment: .leading, spacing: 3) {
                Text(LeagueArt.displayName(champion.name))
                    .font(MarqueeFont.body(12.5, .bold, relativeTo: .caption))
                    .foregroundStyle(Color.mqInkOnArt)
                    .lineLimit(2)
                    .minimumScaleFactor(0.8)
                HStack(spacing: 4) {
                    Text("\(Int((champion.winRate * 100).rounded()))%")
                        .foregroundStyle(champion.winRate >= 0.5 ? LeagueTone.winOnArt : LeagueTone.lossOnArt)
                    Text("· \(champion.games) G").foregroundStyle(Color.mqInkSoftOnArt)
                }
                .font(MarqueeFont.body(10.5, .bold, relativeTo: .caption2))
                .monospacedDigit()
                .lineLimit(1)
                .minimumScaleFactor(0.7)
                // a bar the width of the card, filled to the win rate
                GeometryReader { proxy in
                    ZStack(alignment: .leading) {
                        Capsule().fill(.white.opacity(0.16))
                        Capsule().fill(champion.winRate >= 0.5 ? LeagueTone.winOnArt : LeagueTone.lossOnArt)
                            .frame(width: proxy.size.width * champion.winRate)
                    }
                }
                .frame(height: 3)
                .padding(.top, 2)
            }
            .padding(8)
        }
        .frame(width: typeSize.isAccessibilitySize ? 150 : 96,
               height: typeSize.isAccessibilitySize ? 230 : 158)
        .clipShape(.rect(cornerRadius: MQ.radiusSmall))
        .overlay(RoundedRectangle(cornerRadius: MQ.radiusSmall).strokeBorder(.white.opacity(0.1), lineWidth: 1))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(LeagueArt.displayName(champion.name)): \(champion.games) games, "
            + "\(Int((champion.winRate * 100).rounded())) percent wins"
            + (champion.kda.map { ", KDA \(String(format: "%.1f", $0))" } ?? ""))
    }
}

/// Riot hides ARAM: Mayhem, so those games come from mastery. Said once, plainly.
struct MayhemNote: View {
    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 8) {
            MayhemTag()
            Text("Riot hides Mayhem games, so they're inferred from champion mastery: real champion and time, a typical length, no result.")
                .font(.mqCaption)
                .foregroundStyle(Color.mqInkMuted)
                .fixedSize(horizontal: false, vertical: true)
        }
        .accessibilityElement(children: .combine)
    }
}

struct MayhemTag: View {
    var onArt = false
    var body: some View {
        Text("Mayhem")
            .font(MarqueeFont.body(9.5, .heavy, relativeTo: .caption2))
            .tracking(0.8)
            .textCase(.uppercase)
            .foregroundStyle(onArt ? Color.mqBrassOnArt : Color.mqBrass)
            .padding(.horizontal, 6)
            .padding(.vertical, 2)
            .background((onArt ? Color.mqBrassOnArt : Color.mqBrass).opacity(0.14), in: .rect(cornerRadius: 4))
            .overlay(RoundedRectangle(cornerRadius: 4).strokeBorder(Color.mqBrassDim, lineWidth: 1))
    }
}

// MARK: - Sittings

/// One sitting: when, who, how it went, and a track of its matches along the evening.
/// Tap to open the match rows.
struct SittingCard: View {
    let sitting: LeagueSitting

    @State private var expanded = false
    @Environment(\.colorScheme) private var colorScheme
    @Environment(\.dynamicTypeSize) private var typeSize
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    /// Oldest first: the strip and the track both read left to right through the night.
    private var chronological: [GamePlaySession] { sitting.matches.reversed() }

    private var start: Date? { MQTime.date(from: sitting.startedAt) }
    private var end: Date? { MQTime.date(from: sitting.endedAt) }

    private var mainChampion: String? {
        let counts = Dictionary(grouping: sitting.matches.compactMap { $0.meta?.champion }, by: { $0 })
        return counts.max { $0.value.count < $1.value.count }?.key
    }

    var body: some View {
        VStack(spacing: 0) {
            Button {
                withAnimation(reduceMotion ? nil : .snappy(duration: 0.28)) { expanded.toggle() }
            } label: {
                summary.contentShape(.rect)
            }
            .buttonStyle(.plain)
            .accessibilityLabel(accessibilitySummary)
            .accessibilityHint(expanded ? "Hides the matches" : "Shows the matches")

            if expanded {
                details
                    .transition(.opacity.combined(with: .move(edge: .top)))
            }
        }
        .background(Color.mqPanel)
        .clipShape(.rect(cornerRadius: MQ.radius - 2))
        .overlay(RoundedRectangle(cornerRadius: MQ.radius - 2)
            .strokeBorder(expanded ? Color.mqBrassDim.opacity(0.7) : Color.mqHairline, lineWidth: 1))
    }

    private var summary: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .firstTextBaseline) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(MQTime.dayLabel(String(sitting.startedAt.prefix(10))))
                        .font(MarqueeFont.body(15.5, .bold, relativeTo: .headline))
                        .foregroundStyle(Color.mqInk)
                    Text(timeRange)
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkSoft)
                        .monospacedDigit()
                }
                Spacer(minLength: 8)
                VStack(alignment: .trailing, spacing: 2) {
                    Text((sitting.estimated ? "≈ " : "") + leagueTime(sitting.minutes))
                        .font(MarqueeFont.body(15.5, .bold, relativeTo: .headline))
                        .foregroundStyle(Color.mqBrass)
                        .monospacedDigit()
                    Text("\(sitting.matches.count) \(sitting.matches.count == 1 ? "match" : "matches")")
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkMuted)
                }
            }

            HStack(spacing: 10) {
                PortraitStrip(matches: chronological)
                Spacer(minLength: 4)
                record
                Image(systemName: "chevron.down")
                    .font(.system(size: 11, weight: .bold))
                    .foregroundStyle(Color.mqInkMuted)
                    .rotationEffect(.degrees(expanded ? 180 : 0))
            }

            if let start, let end, end > start, sitting.matches.count > 0 {
                SittingTrack(matches: chronological, start: start, end: end)
                    .frame(height: 8)
            }
        }
        .padding(14)
        .background(alignment: .trailing) {
            // The night's main champion, faint, dissolving leftward into the panel.
            RemoteImage(url: LeagueArt.centered(mainChampion))
                .frame(width: 230)
                .mask(LinearGradient(stops: Scrim.stops(from: 0, to: 1, start: 0, end: 0.85),
                                     startPoint: .leading, endPoint: .trailing))
                .opacity(colorScheme == .dark ? 0.26 : 0.13)
                .allowsHitTesting(false)
                .accessibilityHidden(true)
        }
    }

    @ViewBuilder
    private var record: some View {
        HStack(spacing: 5) {
            if sitting.wins + sitting.losses > 0 {
                Text("\(sitting.wins)W").foregroundStyle(sitting.wins > 0 ? Color.mqChartGreen : Color.mqInkMuted)
                Text("\(sitting.losses)L").foregroundStyle(sitting.losses > 0 ? Color.mqChartRed : Color.mqInkMuted)
            }
            if sitting.mayhem > 0 {
                Text("\(sitting.mayhem)M").foregroundStyle(Color.mqBrass)
            }
        }
        .font(MarqueeFont.body(13, .heavy, relativeTo: .footnote))
        .monospacedDigit()
        .lineLimit(1)
        .fixedSize()
    }

    private var details: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text("\(sitting.estimated ? "≈ " : "")\(leagueTime(sitting.activeMinutes)) in matches · "
                 + "\(leagueTime(max(0, sitting.minutes - sitting.activeMinutes))) between games")
                .font(.mqCaption)
                .foregroundStyle(Color.mqInkMuted)
                .padding(.horizontal, 14)
                .padding(.bottom, 8)
            VStack(spacing: 6) {
                ForEach(chronological) { match in LeagueMatchRow(match: match) }
            }
            .padding(.horizontal, 8)
            .padding(.bottom, 8)
        }
    }

    private var timeRange: String {
        guard let start, let end else { return "" }
        let sameDay = Calendar.current.isDate(start, inSameDayAs: end)
        return start.formatted(date: .omitted, time: .shortened) + " – "
            + (sameDay ? end.formatted(date: .omitted, time: .shortened)
                       : end.formatted(.dateTime.weekday(.abbreviated).hour().minute()))
    }

    private var accessibilitySummary: String {
        var parts = [MQTime.dayLabel(String(sitting.startedAt.prefix(10))), timeRange,
                     "\(sitting.matches.count) matches"]
        if sitting.wins + sitting.losses > 0 { parts.append("\(sitting.wins) wins, \(sitting.losses) losses") }
        if sitting.mayhem > 0 { parts.append("\(sitting.mayhem) Mayhem, inferred") }
        parts.append((sitting.estimated ? "about " : "") + gameTime(sitting.minutes))
        return parts.joined(separator: ", ")
    }
}

/// Champion faces for a sitting, overlapping, each ringed in its result colour.
struct PortraitStrip: View {
    let matches: [GamePlaySession]
    var size: CGFloat = 28
    var limit = 7

    var body: some View {
        HStack(spacing: -size * 0.28) {
            ForEach(matches.prefix(limit)) { match in
                RemoteImage(url: LeagueArt.tile(match.meta?.champion), placeholderSymbol: "person.fill")
                    .frame(width: size, height: size)
                    .clipShape(.circle)
                    .overlay(Circle().strokeBorder(match.leagueResult.tint, lineWidth: 2))
                    .background(Circle().fill(Color.mqPanel).padding(-1.5))
            }
            if matches.count > limit {
                Text("+\(matches.count - limit)")
                    .font(MarqueeFont.body(10.5, .bold, relativeTo: .caption2))
                    .foregroundStyle(Color.mqInkSoft)
                    .frame(width: size, height: size)
                    .background(Color.mqPanelRaised, in: .circle)
                    .overlay(Circle().strokeBorder(Color.mqHairlineBold, lineWidth: 1))
            }
        }
        .accessibilityHidden(true)
    }
}

/// The sitting as a strip of time: each match a block where it fell, coloured by result.
struct SittingTrack: View {
    let matches: [GamePlaySession]
    let start: Date
    let end: Date

    var body: some View {
        GeometryReader { proxy in
            let span = end.timeIntervalSince(start)
            ZStack(alignment: .leading) {
                Capsule().fill(Color.mqInk.opacity(0.07))
                ForEach(matches) { match in
                    if let from = MQTime.date(from: match.startedAt) {
                        let to = MQTime.date(from: match.endedAt) ?? from.addingTimeInterval(Double(match.minutes) * 60)
                        let x = max(0, from.timeIntervalSince(start) / span) * proxy.size.width
                        let width = max(3, to.timeIntervalSince(from) / span * proxy.size.width - 1.5)
                        RoundedRectangle(cornerRadius: 2.5)
                            .fill(match.leagueResult.tint.opacity(match.leagueResult == .mayhem ? 0.8 : 1))
                            .frame(width: min(width, proxy.size.width - x))
                            .offset(x: x)
                    }
                }
            }
        }
        .accessibilityHidden(true)
    }
}

/// A match inside an opened sitting: the champion's art fading into the panel, a result
/// accent down the edge, then K/D/A, queue, length and start time.
struct LeagueMatchRow: View {
    let match: GamePlaySession

    @Environment(\.dynamicTypeSize) private var typeSize
    @Environment(\.colorScheme) private var colorScheme

    private var meta: GamePlaySession.Meta? { match.meta }
    private var result: GamePlaySession.LeagueResult { match.leagueResult }
    private var isMayhem: Bool { result == .mayhem }
    private var score: (Int, Int, Int)? {
        guard !isMayhem, result != .remake, let k = meta?.k, let d = meta?.d, let a = meta?.a else { return nil }
        return (k, d, a)
    }
    private var whenLine: String {
        var parts = [(isMayhem ? "~" : "") + "\(match.minutes)m"]
        if let start = MQTime.date(from: match.startedAt) { parts.append(start.formatted(date: .omitted, time: .shortened)) }
        return parts.joined(separator: " · ")
    }

    var body: some View {
        HStack(spacing: 0) {
            Rectangle().fill(result.tint).frame(width: 3)
            Group {
                if typeSize.isAccessibilitySize {
                    // Stacked: at these sizes three columns side by side don't fit.
                    VStack(alignment: .leading, spacing: 4) {
                        nameBlock
                        if let score { scoreBlock(score.0, score.1, score.2) }
                        Text(whenLine)
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkMuted)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                } else {
                    HStack(spacing: 10) {
                        nameBlock
                        Spacer(minLength: 0)
                        if let score { scoreBlock(score.0, score.1, score.2) }
                        VStack(alignment: .trailing, spacing: 2) {
                            Text((isMayhem ? "~" : "") + "\(match.minutes)m")
                                .font(.mqNumeric)
                                .foregroundStyle(isMayhem ? Color.mqInkSoft : Color.mqInk)
                            if let start = MQTime.date(from: match.startedAt) {
                                Text(start, format: .dateTime.hour().minute())
                                    .font(.mqCaption)
                                    .foregroundStyle(Color.mqInkMuted)
                            }
                        }
                        .monospacedDigit()
                        .fixedSize()
                    }
                }
            }
            .padding(.leading, 58)
            .padding(.trailing, 12)
            .padding(.vertical, 9)
        }
        .frame(maxWidth: .infinity, minHeight: 52, alignment: .leading)
        .background(alignment: .leading) {
            RemoteImage(url: LeagueArt.tile(meta?.champion), placeholderSymbol: "person.fill")
                .frame(width: 92)
                .mask(LinearGradient(stops: Scrim.stops(from: 1, to: 0, start: 0.15, end: 1),
                                     startPoint: .leading, endPoint: .trailing))
                .opacity(isMayhem ? 0.7 : 1)
                .padding(.leading, 3)
                .accessibilityHidden(true)
        }
        .background(result.tint.opacity(colorScheme == .dark ? 0.08 : 0.06))
        .background(Color.mqPanelRaised)
        .clipShape(.rect(cornerRadius: 9))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(accessibilityText)
    }

    private var nameBlock: some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(match.title)
                .font(MarqueeFont.body(14, .bold, relativeTo: .subheadline))
                .foregroundStyle(Color.mqInk)
                .lineLimit(1)
            HStack(spacing: 5) {
                if isMayhem {
                    MayhemTag()
                    Text("Inferred")
                        .font(.mqCaption)
                        .italic()
                        .foregroundStyle(Color.mqInkMuted)
                } else {
                    Text(result.shortLabel)
                        .font(MarqueeFont.body(10.5, .heavy, relativeTo: .caption2))
                        .tracking(0.6)
                        .textCase(.uppercase)
                        .foregroundStyle(result.tint)
                        .lineLimit(1)
                        .fixedSize()
                    if let queue = meta?.queue {
                        Text(LeagueArt.shortQueue(queue))
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkSoft)
                            .lineLimit(1)
                    }
                }
            }
        }
        .layoutPriority(1)
    }

    private func scoreBlock(_ k: Int, _ d: Int, _ a: Int) -> some View {
        VStack(alignment: typeSize.isAccessibilitySize ? .leading : .trailing, spacing: 2) {
            HStack(spacing: 3) {
                Text("\(k)").foregroundStyle(Color.mqInk)
                Text("/").foregroundStyle(Color.mqInkMuted)
                Text("\(d)").foregroundStyle(Color.mqChartRed)
                Text("/").foregroundStyle(Color.mqInkMuted)
                Text("\(a)").foregroundStyle(Color.mqInk)
            }
            .font(MarqueeFont.body(13.5, .bold, relativeTo: .subheadline))
            Text(scoreLine(k, d, a))
                .font(.mqCaption)
                .foregroundStyle(Color.mqInkMuted)
        }
        .monospacedDigit()
        .fixedSize(horizontal: !typeSize.isAccessibilitySize, vertical: false)
    }

    private func scoreLine(_ k: Int, _ d: Int, _ a: Int) -> String {
        var parts = [String(format: "%.1f KDA", Double(k + a) / Double(max(1, d)))]
        if let cs = meta?.cs { parts.append("\(cs) CS") }
        return parts.joined(separator: " · ")
    }

    private var accessibilityText: String {
        var parts = [match.title]
        if isMayhem {
            parts += ["ARAM: Mayhem", "inferred from champion mastery, no result", "about \(match.minutes) minutes"]
        } else {
            parts.append(result.label)
            if let queue = meta?.queue { parts.append(queue) }
            if let k = meta?.k, let d = meta?.d, let a = meta?.a, result != .remake {
                parts.append("\(k) kills, \(d) deaths, \(a) assists")
            }
            parts.append("\(match.minutes) minutes")
        }
        if let start = MQTime.date(from: match.startedAt) {
            parts.append(start.formatted(date: .omitted, time: .shortened))
        }
        return parts.joined(separator: ", ")
    }
}

// MARK: - TFT

/// Teamfight Tactics has placements rather than wins, so it gets its own small card.
struct TFTSummaryCard: View {
    let tft: RiotSummary.TFT

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 22) {
                stat(tft.avg.map { String(format: "%.1f", $0) } ?? "–", "Avg place")
                stat(tft.games > 0 ? "\(Int((Double(tft.top4 ?? 0) / Double(tft.games) * 100).rounded()))%" : "–",
                     "Top four")
                stat("\(tft.wins ?? 0)", "Firsts")
                stat("\(tft.games)", "Games")
            }
            if let form = tft.form, !form.isEmpty {
                HStack(spacing: 4) {
                    ForEach(Array(form.enumerated()), id: \.offset) { _, place in
                        Text("\(place)")
                            .font(MarqueeFont.body(11, .heavy, relativeTo: .caption2))
                            .foregroundStyle(place <= 4 ? Color.mqChartGreen : Color.mqChartRed)
                            .frame(maxWidth: 34)
                            .frame(maxWidth: .infinity, minHeight: 22)
                            .background((place <= 4 ? Color.mqChartGreen : Color.mqChartRed).opacity(0.14),
                                        in: .rect(cornerRadius: 5))
                    }
                }
                .accessibilityElement(children: .ignore)
                .accessibilityLabel("Last placements, newest first: "
                    + form.map(String.init).joined(separator: ", "))
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .mqPanel(radius: MQ.radius - 2)
    }

    private func stat(_ value: String, _ label: String) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(value)
                .font(MarqueeFont.body(18, .bold, relativeTo: .title3))
                .foregroundStyle(Color.mqInk)
                .monospacedDigit()
            Text(label).mqEyebrowStyle()
        }
        .accessibilityElement(children: .combine)
    }
}
