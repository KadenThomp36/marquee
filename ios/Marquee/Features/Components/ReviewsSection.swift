import SwiftUI

/// The household's own reviews, then the wider world's.
///
/// The rule that shapes this: a review body is a spoiler until you've earned it. A
/// show's reviews stay veiled until you're caught up on every aired episode, an
/// episode's until you've watched it — and your own review is never veiled, because
/// you wrote it.
struct ReviewsSection: View {
    let itemType: String
    let itemID: Int
    /// What is being spoiled, said plainly on the cover: "S2 E6", "this film".
    var subject = "this"

    @Environment(Session.self) private var session
    @State private var reviews: [Review] = []
    @State private var external: [ExternalReview] = []
    @State private var editing: EditingReview?
    @State private var replyingTo: Review?
    @State private var deleteTarget: Review?
    /// Why the last change to a review didn't go through.
    @State private var failure: String?
    /// A review written offline isn't on the page yet, so say where it went.
    @State private var notice: String?

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            DetailSection(title: "Reviews", count: reviews.isEmpty ? nil : "\(reviews.count)") {
                VStack(spacing: 10) {
                    if let mine = reviews.first(where: \.mine) {
                        ReviewCard(review: mine,
                                   baseURL: session.server?.baseURL,
                                   onEdit: { editing = EditingReview(existing: mine) },
                                   onDelete: { deleteTarget = mine },
                                   onReply: { replyingTo = mine })
                    } else {
                        Button {
                            editing = EditingReview(existing: nil)
                        } label: {
                            Label("Write a review", systemImage: "square.and.pencil")
                                .font(.mqSub)
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 13)
                        }
                        .buttonStyle(.plain)
                        .foregroundStyle(Color.mqBrass)
                        .mqPanel()
                    }

                    let others = reviews.filter { !$0.mine }
                    if !others.isEmpty {
                        SpoilerCover(what: others.count == 1
                                           ? "1 review" : "\(others.count) reviews",
                                     subject: subject) {
                            VStack(spacing: 10) {
                                ForEach(others) { review in
                                    ReviewCard(review: review,
                                               baseURL: session.server?.baseURL,
                                               onEdit: nil, onDelete: nil,
                                               onReply: { replyingTo = review })
                                }
                            }
                        }
                    }

                    if let notice {
                        Label(notice, systemImage: "clock")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqInkSoft)
                            .frame(maxWidth: .infinity, alignment: .leading)
                    }
                    if let failure {
                        Label(failure, systemImage: "exclamationmark.triangle")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqVelvet)
                            .frame(maxWidth: .infinity, alignment: .leading)
                    }
                }
                .padding(.horizontal, MQ.gutter)
            }

            if !external.isEmpty {
                DetailSection(title: "From the community", count: "\(external.count)") {
                    SpoilerCover(what: external.count == 1
                                       ? "1 comment" : "\(external.count) comments",
                                 subject: subject) {
                        VStack(spacing: 10) {
                            ForEach(external.prefix(12)) { review in
                                ExternalReviewCard(review: review)
                            }
                        }
                    }
                    .padding(.horizontal, MQ.gutter)
                }
            }
        }
        .task { await load() }
        .sheet(item: $editing) { draft in
            ReviewEditor(draft: draft) { rating, body in
                try await post(rating: rating, body: body)
            }
        }
        .sheet(item: $replyingTo) { review in
            ReplyEditor(review: review) { body in
                try await reply(to: review, body: body)
            }
        }
        .confirmationDialog("Delete your review?", isPresented: .init(
            get: { deleteTarget != nil },
            set: { if !$0 { deleteTarget = nil } }), titleVisibility: .visible) {
            Button("Delete", role: .destructive) {
                if let target = deleteTarget { Task { await delete(target) } }
                deleteTarget = nil
            }
        }
    }

    // MARK: - Data

    private func load() async {
        guard let client = session.client else { return }
        async let house: ReviewsResponse? = try? await client.get("reviews/\(itemType)/\(itemID)")
        async let world: ExternalReviewsResponse? =
            try? await client.get("external_reviews/\(itemType)/\(itemID)")
        if let house = await house { reviews = house.reviews }
        if let world = await world { external = world.reviews }
    }

    /// Throws when the server said no, so the editor stays open with what was typed.
    private func post(rating: Int?, body: String) async throws {
        failure = nil
        notice = nil
        switch await session.deliver(
            .review(itemType: itemType, itemID: itemID, rating: rating, body: body)) {
        case .sent: await load()
        case .queued: notice = "Your review is saved here and will post when your server answers."
        case .refused(let why): throw APIError.http(status: 400, detail: why)
        }
    }

    private func reply(to review: Review, body: String) async throws {
        guard let client = session.client else { return }
        try await client.post("review/\(review.id)/reply",
                              body: PostReplyRequest(body: body), as: Empty.self)
        await load()
    }

    private func delete(_ review: Review) async {
        guard let client = session.client else { return }
        failure = nil
        do {
            try await client.delete("review/\(review.id)", as: Empty.self)
        } catch {
            failure = error.localizedDescription
        }
        await load()
    }
}

struct EditingReview: Identifiable {
    let id = UUID()
    let existing: Review?
}

// MARK: - Cards

private struct ReviewCard: View {
    let review: Review
    let baseURL: URL?
    let onEdit: (() -> Void)?
    let onDelete: (() -> Void)?
    let onReply: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 9) {
            HStack(spacing: 9) {
                AvatarView(person: review.author, size: 30, baseURL: baseURL)
                VStack(alignment: .leading, spacing: 1) {
                    Text(review.author.name)
                        .font(MarqueeFont.body(13, .bold, relativeTo: .caption))
                        .foregroundStyle(Color.mqInk)
                    Text(MQTime.medium(review.updatedAt ?? review.createdAt))
                        .font(.mqCaption)
                        .foregroundStyle(Color.mqInkMuted)
                }
                Spacer(minLength: 6)
                if let rating = review.rating {
                    HStack(spacing: 3) {
                        Image(systemName: "star.fill").font(.system(size: 11))
                        Text("\(rating)").fontWeight(.bold)
                        Text("/10").font(.mqCaption).foregroundStyle(Color.mqInkMuted)
                    }
                    .font(MarqueeFont.body(13, .semibold, relativeTo: .caption))
                    .foregroundStyle(Color.mqBrass)
                }
                if onEdit != nil {
                    Menu {
                        Button("Edit", systemImage: "pencil") { onEdit?() }
                        Button("Delete", systemImage: "trash", role: .destructive) { onDelete?() }
                    } label: {
                        Image(systemName: "ellipsis")
                            .foregroundStyle(Color.mqInkMuted)
                            .frame(width: 28, height: 28)
                            .contentShape(.rect)
                    }
                    .accessibilityLabel("Review actions")
                }
            }

            if let body = review.body, !body.isEmpty {
                Text(body)
                    .font(.mqBody)
                    .foregroundStyle(Color.mqInkSoft)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }

            if let replies = review.replies, !replies.isEmpty {
                VStack(alignment: .leading, spacing: 8) {
                    ForEach(replies) { reply in
                        HStack(alignment: .top, spacing: 8) {
                            AvatarView(person: reply.author, size: 22, baseURL: baseURL)
                            VStack(alignment: .leading, spacing: 2) {
                                HStack(spacing: 6) {
                                    Text(reply.author.name)
                                        .font(MarqueeFont.body(12, .bold, relativeTo: .caption2))
                                        .foregroundStyle(Color.mqInk)
                                    Text(MQTime.short(reply.createdAt))
                                        .font(MarqueeFont.body(11, .regular, relativeTo: .caption2))
                                        .foregroundStyle(Color.mqInkMuted)
                                }
                                Text(reply.body)
                                    .font(.mqSub)
                                    .foregroundStyle(Color.mqInkSoft)
                            }
                        }
                    }
                }
                .padding(.leading, 39)
            }

            Button(action: onReply) {
                Label("Reply", systemImage: "arrowshape.turn.up.left")
                    .font(.mqCaption)
            }
            .buttonStyle(.plain)
            .foregroundStyle(Color.mqInkMuted)
        }
        .padding(13)
        .frame(maxWidth: .infinity, alignment: .leading)
        .mqPanel()
    }
}

private struct ExternalReviewCard: View {
    let review: ExternalReview

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) {
                Text(review.source)
                    .font(MarqueeFont.body(11, .bold, relativeTo: .caption2))
                    .foregroundStyle(Color.mqInkMuted)
                Text(review.author ?? "Someone")
                    .font(MarqueeFont.body(12.5, .semibold, relativeTo: .caption))
                    .foregroundStyle(Color.mqInkSoft)
                Spacer(minLength: 4)
                if let rating = review.rating {
                    Label("\(rating)", systemImage: "star.fill")
                        .font(MarqueeFont.body(12, .semibold, relativeTo: .caption))
                        .foregroundStyle(Color.mqBrass)
                }
                if let likes = review.likes, likes > 0 {
                    Label("\(likes)", systemImage: "heart.fill")
                        .font(MarqueeFont.body(11, .medium, relativeTo: .caption2))
                        .foregroundStyle(Color.mqInkMuted)
                }
            }

            ExpandableText(text: review.body, lineLimit: 6)
                .frame(maxWidth: .infinity, alignment: .leading)
        }
        .padding(13)
        .frame(maxWidth: .infinity, alignment: .leading)
        .mqPanel()
    }
}


// MARK: - Editors

private extension View {
    /// The box a review or a reply is typed into.
    func mqEditorField(minHeight: CGFloat) -> some View {
        font(.mqBody)
            .foregroundStyle(Color.mqInk)
            .scrollContentBackground(.hidden)
            .frame(minHeight: minHeight)
            .padding(10)
            .background(Color.mqPanel, in: .rect(cornerRadius: MQ.radiusSmall))
            .overlay(RoundedRectangle(cornerRadius: MQ.radiusSmall)
                .strokeBorder(Color.mqHairline, lineWidth: 1))
    }
}

private struct ReviewEditor: View {
    let draft: EditingReview
    let save: (Int?, String) async throws -> Void

    @Environment(\.dismiss) private var dismiss
    @State private var rating: Int?
    @State private var text = ""
    @State private var busy = false
    @State private var failure: String?

    private var trimmed: String { text.trimmingCharacters(in: .whitespacesAndNewlines) }

    var body: some View {
        NavigationStack {
            MarqueeScreen {
                VStack(alignment: .leading, spacing: 16) {
                    HStack {
                        Text("Your rating").mqLabelStyle()
                        Spacer()
                        StarRating(rating: $rating) { _ in }
                    }

                    TextEditor(text: $text)
                        .mqEditorField(minHeight: 140)
                        .overlay(alignment: .topLeading) {
                            if text.isEmpty {
                                Text("What did you think?")
                                    .font(.mqBody)
                                    .foregroundStyle(Color.mqInkMuted)
                                    .padding(.horizontal, 15)
                                    .padding(.vertical, 18)
                                    .allowsHitTesting(false)
                            }
                        }
                    if let failure {
                        Label(failure, systemImage: "exclamationmark.triangle")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqVelvet)
                    }
                    Spacer()
                }
                .padding(MQ.gutter)
            }
            .navigationTitle(draft.existing == nil ? "Write a review" : "Edit your review")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(draft.existing == nil ? "Post" : "Save") {
                        busy = true
                        failure = nil
                        Task {
                            do {
                                try await save(rating, trimmed)
                                dismiss()
                            } catch {
                                failure = error.localizedDescription
                                busy = false
                            }
                        }
                    }
                    .fontWeight(.bold)
                    .disabled(busy || (rating == nil && trimmed.isEmpty))
                }
            }
        }
        .presentationBackground(Color.mqGround)
        .onAppear {
            rating = draft.existing?.rating
            text = draft.existing?.body ?? ""
        }
    }
}

private struct ReplyEditor: View {
    let review: Review
    let save: (String) async throws -> Void

    @Environment(\.dismiss) private var dismiss
    @State private var text = ""
    @State private var busy = false
    @State private var failure: String?

    private var trimmed: String { text.trimmingCharacters(in: .whitespacesAndNewlines) }

    var body: some View {
        NavigationStack {
            MarqueeScreen {
                VStack(alignment: .leading, spacing: 14) {
                    Text("Replying to \(review.author.name)")
                        .font(.mqSub)
                        .foregroundStyle(Color.mqInkMuted)
                    TextEditor(text: $text)
                        .mqEditorField(minHeight: 110)
                    if let failure {
                        Label(failure, systemImage: "exclamationmark.triangle")
                            .font(.mqCaption)
                            .foregroundStyle(Color.mqVelvet)
                    }
                    Spacer()
                }
                .padding(MQ.gutter)
            }
            .navigationTitle("Reply")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Post") {
                        busy = true
                        failure = nil
                        Task {
                            do {
                                try await save(trimmed)
                                dismiss()
                            } catch {
                                failure = error.localizedDescription
                                busy = false
                            }
                        }
                    }
                    .fontWeight(.bold)
                    .disabled(busy || trimmed.isEmpty)
                }
            }
        }
        .presentationDetents([.medium])
        .presentationBackground(Color.mqGround)
    }
}
