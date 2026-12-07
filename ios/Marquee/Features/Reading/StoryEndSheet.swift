import SwiftUI

/// The quiet line under a book's progress control: where its story ends, and who said so.
/// Tapping it opens `StoryEndSheet`.
struct StoryEndRow: View {
    let pages: Int
    let storyEnd: Int?
    let storyEndBy: String?
    let action: () -> Void

    private var known: Bool { (storyEnd ?? 0) > 0 && (storyEnd ?? 0) < pages }

    var body: some View {
        Button(action: action) {
            HStack(alignment: .firstTextBaseline, spacing: 6) {
                if known, let storyEnd {
                    Text("Story ends on \(Text("p. \(storyEnd)").bold().foregroundStyle(Color.mqInk))")
                    Text("of \(pages) · \(storyEndBy == "folio" ? "found by Folio" : "set by you")")
                        .foregroundStyle(Color.mqInkMuted)
                } else {
                    Text("Where does the story end?")
                    Text("skip the notes and index").foregroundStyle(Color.mqInkMuted)
                }
                Image(systemName: "pencil")
                    .font(.system(size: 11, weight: .semibold))
                    .foregroundStyle(Color.mqInkMuted)
            }
            .font(.mqCaption)
            .foregroundStyle(Color.mqInkSoft)
            .monospacedDigit()
            .lineLimit(2)
            .contentShape(.rect)
        }
        .buttonStyle(.plain)
        .accessibilityLabel(known
            ? "Story ends on page \(storyEnd ?? 0) of \(pages), \(storyEndBy == "folio" ? "found by Folio" : "set by you")"
            : "Set where the story ends")
        .accessibilityHint("Progress and pages read count to the end of the story, not the back matter")
    }
}

/// Where a book's story ends, before the acknowledgments, notes and index. Folio finds it
/// in the epub on its own; this is for paper books, or when Folio got it wrong.
/// `POST /api/book/{id}/end`.
struct StoryEndSheet: View {
    let bookID: Int
    let pages: Int
    let storyEnd: Int?
    let storyEndBy: String?
    let onSaved: (StoryEndResponse) async -> Void

    @Environment(Session.self) private var session
    @Environment(\.dismiss) private var dismiss
    @State private var page: Int?
    @State private var busy = false
    @State private var failure: String?
    @FocusState private var focused: Bool

    private var valid: Bool { (page ?? 0) >= 1 && (page ?? 0) <= pages }

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    HStack {
                        Text("Last page of the story")
                        Spacer()
                        TextField("e.g. \(Int((Double(pages) * 0.94).rounded()))", value: $page, format: .number)
                            .keyboardType(.numberPad)
                            .multilineTextAlignment(.trailing)
                            .monospacedDigit()
                            .focused($focused)
                            .frame(width: 110)
                    }
                } footer: {
                    Text("The last page of the story itself, before the acknowledgments, notes, index or a preview of the next book. Progress, finish forecasts and pages read count to here, not to page \(pages).")
                }
                if let failure {
                    Section {
                        Label(failure, systemImage: "exclamationmark.triangle")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqVelvet)
                    }
                }
                if storyEndBy == "you" {
                    Section {
                        Button("Forget it — use Folio's, or the last page") {
                            Task { await save(nil) }
                        }
                        .disabled(busy)
                    }
                }
            }
            .scrollContentBackground(.hidden)
            .background(Color.mqGround)
            .navigationTitle("Where the story ends")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") { Task { await save(page) } }
                        .fontWeight(.bold)
                        .disabled(!valid || busy)
                }
            }
        }
        .presentationDetents([.medium])
        .presentationBackground(Color.mqGround)
        .onAppear {
            page = storyEnd.flatMap { $0 < pages ? $0 : nil }
            focused = true
        }
    }

    private func save(_ value: Int?) async {
        guard let client = session.client else { return }
        busy = true
        defer { busy = false }
        failure = nil
        do {
            let response = try await client.post("book/\(bookID)/end",
                                                 body: StoryEndRequest(endPage: value),
                                                 as: StoryEndResponse.self)
            await onSaved(response)
            dismiss()
        } catch {
            failure = "Couldn't save that. Try again in a moment."
        }
    }
}
