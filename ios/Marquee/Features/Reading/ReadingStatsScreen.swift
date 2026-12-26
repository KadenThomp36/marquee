import Charts
import SwiftUI

/// The in-depth reading numbers: pace, streaks, the clock, month by month.
///
/// Books count in pages and manga in chapters, so the same block is rendered twice
/// with a different unit rather than merged into one meaningless total.
struct ReadingStatsScreen: View {
    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss
    @State private var stats = RemoteData<ReadingStatsResponse>(cacheKey: "reading-stats")

    var body: some View {
        NavigationStack {
            MarqueeScreen {
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 26) {
                        if let value = stats.value {
                            if session.me?.features?.tracksBooks == true, let books = value.books {
                                block("Books", books, unit: "pages")
                            }
                            if session.me?.features?.tracksManga == true, let manga = value.manga {
                                block("Manga", manga, unit: "chapters")
                            }
                        } else if let error = stats.error {
                            LoadFailure(message: error) { await load() }
                        } else {
                            VStack(spacing: 12) {
                                ForEach(0..<3, id: \.self) { _ in SkeletonBlock(height: 92) }
                            }
                            .padding(.horizontal, MQ.gutter)
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.vertical, 10)
                }
            }
            .navigationTitle("Reading")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } }
            }
            .loads { await load() }
        }
        .presentationBackground(Color.mqGround)
    }

    @ViewBuilder
    private func block(_ name: String, _ stats: ReadingStats, unit: String) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            SectionHeader(name).padding(.horizontal, MQ.gutter)

            if stats.isEmpty {
                EmptyLine("Your pace, streaks and records appear once you\u{2019}ve logged some \(unit).")
            } else {
                StatTileGrid(tiles: tiles(stats, unit: unit))

                if let daily = stats.daily30, daily.contains(where: { $0.units > 0 }) {
                    ChartCard(title: "Last 30 days",
                              badge: "\(stats.totals.month.mqGrouped) \(unit)") {
                        Chart(daily) { day in
                            BarMark(x: .value("Day", MQTime.date(from: day.date) ?? Date(),
                                              unit: .day),
                                    y: .value(unit.capitalized, day.units))
                                .foregroundStyle(Color.mqChartAmber)
                                .cornerRadius(2)
                        }
                        .chartYAxis { AxisMarks(position: .leading) }
                        .frame(height: 130)
                    }
                }

                if let monthly = stats.monthly, monthly.count > 1 {
                    ChartCard(title: "Month by month",
                              badge: "\(monthly.reduce(0) { $0 + $1.units }.mqGrouped) total") {
                        Chart(monthly) { month in
                            AreaMark(x: .value("Month", month.key),
                                     y: .value(unit.capitalized, month.units))
                                .foregroundStyle(LinearGradient(
                                    colors: [Color.mqBrass.opacity(0.35), Color.mqBrass.opacity(0.02)],
                                    startPoint: .top, endPoint: .bottom))
                            LineMark(x: .value("Month", month.key),
                                     y: .value(unit.capitalized, month.units))
                                .foregroundStyle(Color.mqBrass)
                        }
                        .chartXAxis {
                            AxisMarks(values: .automatic(desiredCount: 4)) { value in
                                AxisValueLabel {
                                    if let key = value.as(String.self) {
                                        Text(key.suffix(2)).font(.mqCaption)
                                    }
                                }
                            }
                        }
                        .frame(height: 140)
                    }
                }

                if let clock = stats.clock, clock.contains(where: { $0 > 0 }) {
                    ChartCard(title: "Reading clock", badge: nil,
                              subtitle: "Minutes in timed sessions, by hour") {
                        Chart(Array(clock.enumerated()), id: \.offset) { hour, minutes in
                            BarMark(x: .value("Hour", hour),
                                    y: .value("Minutes", minutes))
                                .foregroundStyle(Color.mqChartBlue)
                                .cornerRadius(2)
                        }
                        .chartXAxis {
                            AxisMarks(values: [0, 6, 12, 18]) { value in
                                AxisValueLabel {
                                    if let hour = value.as(Int.self) {
                                        Text(WatchClock.hourLabel(hour, compact: true)).font(.mqCaption)
                                    }
                                }
                            }
                        }
                        .frame(height: 120)
                    }
                }

                records(stats, unit: unit)
            }
        }
    }

    private func tiles(_ stats: ReadingStats, unit: String) -> [StatTile] {
        var out: [StatTile] = [
            StatTile(value: stats.totals.month.mqGrouped, unit: unit,
                     label: "this month", detail: "\(stats.totals.week) this week, \(stats.totals.all.mqGrouped) all time", isWide: true),
            StatTile(value: "\(stats.finished.year)", unit: nil, label: "finished this year",
                     detail: "\(stats.finished.all) all time, \(stats.readingNow) in progress"),
            StatTile(value: "\(stats.streak.current)", unit: stats.streak.current == 1 ? "day" : "days", label: "reading streak",
                     detail: "Best \(stats.streak.longest) days"),
        ]
        if let pace = stats.pace {
            out.append(StatTile(value: String(format: "%.1f", pace), unit: "\(unit)/hr",
                                label: "reading pace",
                                detail: stats.avgSessionMin.map { "Average session \($0) min" }))
        } else {
            out.append(StatTile(value: "\(stats.totals.sessions)", unit: nil,
                                label: "progress updates",
                                detail: "\(stats.totals.timedSessions) timed sessions"))
        }
        return out
    }

    @ViewBuilder
    private func records(_ stats: ReadingStats, unit: String) -> some View {
        let items: [StatTile] = [
            stats.fastest.map { StatTile(value: "\($0.days)", unit: $0.days == 1 ? "day" : "days",
                                         label: "fastest finish", detail: $0.title) },
            stats.longest.map { StatTile(value: $0.units.mqGrouped, unit: unit,
                                         label: "longest finished", detail: $0.title) },
            stats.bigDay.map { StatTile(value: "\($0.units)", unit: unit,
                                        label: "biggest day", detail: MQTime.medium($0.date)) },
        ].compactMap { $0 }
        if !items.isEmpty { StatTileGrid(tiles: items) }
    }

    private func load() async {
        guard let client = session.client else { return }
        await stats.load { try await client.get("reading/stats", as: ReadingStatsResponse.self) }
    }
}

// MARK: - Shared stat pieces

struct StatTile: Identifiable {
    var id: String { label }
    var value: String
    var unit: String?
    /// Unique within a grid: it's what keeps a tile the same tile between body passes.
    var label: String
    var detail: String?
    var isWide = false
}

/// The headline numbers: what it is, a label, and the context underneath.
struct StatTileGrid: View {
    let tiles: [StatTile]

    @Environment(\.dynamicTypeSize) private var gridTypeSize

    private var columns: [GridItem] { MQ.adaptiveColumns(gridTypeSize, minimum: 150, spacing: 10) }

    var body: some View {
        LazyVGrid(columns: columns, spacing: 10) {
            ForEach(tiles) { tile in
                VStack(alignment: .leading, spacing: 3) {
                    HStack(alignment: .firstTextBaseline, spacing: 3) {
                        Text(tile.value)
                            .font(MarqueeFont.body(tile.isWide ? 27 : 22, .bold, relativeTo: .title))
                            .foregroundStyle(Color.mqInk)
                            .monospacedDigit()
                        if let unit = tile.unit {
                            Text(unit)
                                .font(MarqueeFont.body(11, .semibold, relativeTo: .caption2))
                                .foregroundStyle(Color.mqInkMuted)
                        }
                    }
                    Text(tile.label)
                        .font(MarqueeFont.body(12, .semibold, relativeTo: .caption))
                        .foregroundStyle(Color.mqInkSoft)
                    if let detail = tile.detail {
                        Text(detail)
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkMuted)
                            .lineLimit(2)
                            .multilineTextAlignment(.leading)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(14)
                .frame(maxHeight: .infinity, alignment: .top)
                .mqPanel(radius: MQ.radius)
                .accessibilityElement(children: .combine)
                .accessibilityLabel("\(tile.value) \(tile.unit ?? "") \(tile.label). \(tile.detail ?? "")")
            }
        }
        .padding(.horizontal, MQ.gutter)
    }
}

/// The bubble a scrubbed chart puts up.
///
/// Hung off a `RuleMark` annotation rather than positioned by hand: Charts keeps it
/// with the rule and, told to fit, keeps it inside the plot at either end — which is
/// the whole of the geometry work that would otherwise be needed.
struct ChartReadout: View {
    let caption: String
    let value: String

    var body: some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(caption)
                .font(.mqCaption)
                .foregroundStyle(Color.mqInkMuted)
            Text(value)
                .font(MarqueeFont.body(13.5, .bold, relativeTo: .caption))
                .foregroundStyle(Color.mqInk)
        }
        .padding(.horizontal, 9)
        .padding(.vertical, 6)
        // Opaque panel, not material: a chart annotation renders where a material
        // has no backdrop to sample, and the fallback comes out dark in both
        // appearances — a black bubble around light-mode black text.
        .background(Color.mqPanelRaised, in: .rect(cornerRadius: 9))
        .overlay(RoundedRectangle(cornerRadius: 9).strokeBorder(Color.mqHairline, lineWidth: 1))
        .shadow(color: .black.opacity(0.22), radius: 8, y: 2)
        .fixedSize()
        .allowsHitTesting(false)
    }
}

/// A titled card that holds one chart.
struct ChartCard<Content: View>: View {
    let title: String
    var badge: String?
    var subtitle: String?
    @ViewBuilder var content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .firstTextBaseline) {
                Text(title)
                    .font(MarqueeFont.body(15, .bold, relativeTo: .headline))
                    .foregroundStyle(Color.mqInk)
                Spacer(minLength: 8)
                if let badge {
                    Text(badge)
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqBrass)
                        .monospacedDigit()
                }
            }
            if let subtitle {
                Text(subtitle)
                    .font(.mqCaption)
                    .foregroundStyle(Color.mqInkMuted)
            }
            content
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .mqPanel()
        .padding(.horizontal, MQ.gutter)
    }
}
