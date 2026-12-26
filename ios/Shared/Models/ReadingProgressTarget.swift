import Foundation

/// One title, as the progress sheet and the "end session" intent need to see it.
///
/// The server stores a book's position in pages and a manga's in chapters, whatever
/// the reader thinks in. Everything here converts for display only, and hands the
/// stored value straight back when the reader didn't move it — a round trip through
/// percent or chapters drifts the number otherwise.
struct ReadingProgressTarget: Identifiable, Equatable {
    let kind: ReadingKind
    let itemID: Int
    let title: String
    /// The stored position: pages for a book, chapters for manga.
    let progress: Int
    let pages: Int?
    /// Where a book's story ends, before the back matter, when that's known.
    var storyEnd: Int?
    /// A manga's chapter count, or a book's table-of-contents length.
    let chapters: Int?
    /// The unit saved for this title. The sheet changes it when the reader picks another.
    var rawMode: String?
    /// Set when this sheet is ending a live session.
    let live: ActiveSession?
    /// Chapter number → title, when the book has a TOC or the series a chapter list.
    var chapterTitles: [Int: String] = [:]

    var id: String { "\(kind.rawValue):\(itemID):\(live?.id ?? 0)" }

    init(kind: ReadingKind, itemID: Int, title: String, progress: Int, pages: Int?,
         chapters: Int?, rawMode: String?, live: ActiveSession?, storyEnd: Int? = nil) {
        self.kind = kind
        self.itemID = itemID
        self.title = title
        self.progress = progress
        self.pages = pages
        self.storyEnd = storyEnd
        self.chapters = chapters
        self.rawMode = rawMode
        self.live = live
    }

    /// From a shelf card or a Home rail card.
    init(item: ReadingItem, kind: ReadingKind, live: ActiveSession? = nil) {
        self.init(kind: kind, itemID: item.id, title: item.displayTitle,
                  progress: item.progress ?? 0, pages: item.pages, chapters: item.chapters,
                  rawMode: item.mode, live: live, storyEnd: item.storyEnd)
    }

    /// From a running session, when the shelf copy of the title isn't to hand.
    init(session: ActiveSession, progress: Int?) {
        self.init(kind: session.readingKind, itemID: session.itemID,
                  title: session.title ?? "Reading",
                  progress: progress ?? session.startPos ?? 0,
                  pages: session.pages,
                  chapters: session.readingKind == .book ? session.bookChapters : session.chapters,
                  rawMode: session.mode, live: session, storyEnd: session.storyEnd)
    }

    // MARK: - Units

    /// The stored total — for a book, the page its story ends on (short of the printed
    /// count when there's back matter); chapters for manga. Nil when unknown (an ongoing
    /// series with no count yet). Chapter conversions still use the printed `pages`.
    var canonicalTotal: Int? {
        let total = kind == .book ? storyEndPage(pages: pages, storyEnd: storyEnd) : chapters
        guard let total, total > 0 else { return nil }
        return total
    }

    /// The unit the reader chose for this title, falling back to one that works with
    /// what's actually known about it.
    var mode: ProgressMode {
        let natural: ProgressMode = kind == .manga ? .chapters : .pages
        let preferred = ProgressMode(rawValue: rawMode ?? "") ?? natural
        switch preferred {
        case .pct:
            return canonicalTotal == nil ? natural : .pct
        case .chapters:
            if kind == .manga { return .chapters }
            return (pages ?? 0) > 0 && (chapters ?? 0) > 0 ? .chapters : .pages
        case .pages:
            return natural
        }
    }

    /// The units this title can be counted in, given what's known about it.
    var availableModes: [ProgressMode] {
        guard kind == .book else { return canonicalTotal == nil ? [.chapters] : [.chapters, .pct] }
        guard (pages ?? 0) > 0 else { return [.pages] }
        return (chapters ?? 0) > 0 ? [.pages, .pct, .chapters] : [.pages, .pct]
    }

    /// The top of the track in display units.
    var displayTotal: Int? {
        switch mode {
        case .pct: return 100
        case .chapters: return kind == .book ? chapters : canonicalTotal
        case .pages: return canonicalTotal
        }
    }

    func display(_ stored: Int) -> Int {
        switch mode {
        case .pct:
            guard let total = canonicalTotal else { return stored }
            return min(100, Int((Double(stored) / Double(total) * 100).rounded()))
        case .chapters where kind == .book:
            guard let pages, pages > 0, let chapters else { return stored }
            return min(chapters, Int((Double(stored) / Double(pages) * Double(chapters)).rounded()))
        default:
            return stored
        }
    }

    func stored(_ shown: Int) -> Int {
        switch mode {
        case .pct:
            guard let total = canonicalTotal else { return shown }
            return min(total, Int((Double(shown) / 100 * Double(total)).rounded()))
        case .chapters where kind == .book:
            guard let pages, let chapters, chapters > 0 else { return shown }
            return min(pages, Int((Double(shown) / Double(chapters) * Double(pages)).rounded()))
        default:
            return shown
        }
    }

    /// The story ends before the last printed page.
    var endKnown: Bool {
        guard kind == .book, let storyEnd, let pages else { return false }
        return storyEnd < pages
    }

    func unitName(_ count: Int) -> String {
        switch mode {
        case .pct: return "%"
        case .chapters: return count == 1 ? "chapter" : "chapters"
        case .pages: return count == 1 ? "page" : "pages"
        }
    }

    /// "p. 214", "ch 12", "40%" — a position in words.
    func positionLabel(_ shown: Int) -> String {
        switch mode {
        case .pct: return "\(shown)%"
        case .chapters: return "ch \(shown)"
        case .pages: return "p. \(shown)"
        }
    }
}
