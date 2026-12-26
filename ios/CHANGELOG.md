# iOS changelog

## 1.0 (9) — closing fixes (2026-12-26)

- A very slow book says its finish is more than a year away even when its pace rounds to 0, and a
  pace under 0.1 pages a day is no longer shown as 0.
- Pairing help names the web app's section as it is now: Settings, Account and devices.
- If a Plex sign-in expires while you're in the browser, the message waits until you're back in the app
  instead of vanishing first.
- "Canceled", "Select all not on Plex", and "Try again in a minute", the same words as the web app.

## 1.0 (8) — requests through Plex, and a simpler book page (2026-12-26)

Asks people to link Plex before a movie or TV request on servers that need it
(web build `20261226a` or newer). Works as before with older ones.

- Requesting a movie or show needs a linked Plex account. The request page says so before you pick
  anything, with a button to link it, and shows the server's reason if it still says no.
- The Pages / % switch moved from the book page into the progress sheet, so it's also there when
  you update progress from Home or the Library, or end a session. Switching keeps your exact page.
- Choosing another copy of a requested book is a page with Back, not a second sheet. If a copy is
  refused, the list stays up so you can pick another.
- A book request's sheet keeps moving after you pick a copy.
- A slow reader's stats say the finish is more than a year away, instead of asking for more sittings.
- "Sign in" instead of "Take your seat", "Take a bow" instead of "Nice", and "movie" and
  "favorite" everywhere.
- The screening room's clock fits a session of ten hours or more, and main buttons shrink to fit
  at the largest text sizes instead of being cut off.

## 1.0 (7) — widgets, the Lock Screen and Settings (2026-12-25)

Same servers as build 6.

- The small Up Next widget's poster fills the widget instead of floating inside a border.
- The medium Currently Reading widget no longer cuts off its first title, and the small one has
  room for a full title. Tapping a title opens that book or series.
- Lock Screen widgets open the show or book they name, instead of just the app.
- A download on the Lock Screen says "15 min left" instead of "00:14:40 left", and its
  percentage fits the folding iPhone's narrow island.
- Shortcuts lists each Marquee shortcut once instead of twice.
- Settings shows three devices with "Show all" for the rest, so a long list of sign-ins no longer
  buries everything below it.
- Folio's readers and pairing code fit at the largest text sizes.
- A person with no credits says so, instead of "Filmography 0".
- After unpairing, the next person to sign in starts on Next.

## 1.0 (6) — two crashes fixed, and a full tidy-up (2026-12-25)

Works with any server on web build `20261011a` or newer. On `20261225c` or newer, Hardcover
being down is reported as that rather than as no results.

**Crashes**

- Opening a notification with the app closed no longer crashes it.
- Opening another page after a manga's no longer crashes. The chapter list is now part of
  the page: the chapters around where you are, with "Show all" for the rest.

**Your history is safer**

- A show you've only watched specials of is no longer treated as unstarted, which let one tap
  delete it and its history. The Library checks with the server before removing a show, too.
- Taking a watched film off your shelf, unmarking a whole season, deleting a reading log entry
  and unlinking Plex all ask first.
- Episodes marked offline keep the day you watched them, not the day they synced.
- Marks and edits are no longer undone by a page that was still loading, or by an older
  offline change replaying later.
- Typing a page number replaces the old one instead of adding digits to it.
- Tapping + or − quickly on a book or series counts every tap.

**Fresher, and better offline**

- Up Next stays on what's next when you come back to the app or fold the phone.
- Going back to a screen shows changes made since: a film marked watched on its page has left
  the watchlist behind it. Screens also refresh after time in the background.
- Offline, the Library keeps Reading and Games, and your profile, films and episodes open.
- Lists, Reading, Upcoming and Profile say when they couldn't load, with a way to retry.
- Changes the server refuses are put back, and the message is readable over artwork.
- Waiting changes are sent as soon as the network returns.

**Notifications and the Lock Screen**

- An episode airing soon is announced once, and without having to open Upcoming first.
- A download that fails or is still importing no longer says it's ready to watch, and
  activities carry on after the app restarts.
- In the large Up Next widget, each row opens its own show.

**Calmer screens**

- Sentence-case headings, no labels in capitals, no glowing or pulsing dots, plain number
  tiles, and shorter explanations throughout, most of all in Settings.
- Spoilers sit behind one line and one button. Ratings show half stars. Charts draw straight
  lines between real points.
- Settings can sign out every other device.
- Home cards, buttons and Library rows keep their words at the largest text sizes.

**Lighter**

- Launch makes 8 requests instead of 13, returning to You makes none instead of 7, and the
  app uses about a third less memory in the same tour.

## 1.0 (5) — fixes and a tidy-up (2026-12-24)

Needs a server on web build `20261011a` or newer. The Shows grid kept for older servers
is gone.

- **The Up Next widget** no longer marks the following episode if you tap its check twice.
- **Offline changes stick.** Undoing a removal made offline keeps the title, "mark all up
  to here" survives a later change to the same episode, and a signed-out session leaves
  nothing behind for the next person on the phone.
- **Failed changes say so** and go back to what the server has, instead of looking saved.
- Shared links open the show or episode rather than the web app's home page, and links
  opened from a cold launch land on the right tab.
- Notifications aren't repeated on every background refresh, and local air-date alerts
  follow the airing preference and its lead time.
- Portrait photos keep their shape as avatars, history pages keep their dates and tabs
  straight, and a recap with nothing in it says so.
- At the largest text sizes, the season and series complete card scrolls instead of
  running off the screen.

## 1.0 (4) — faster, better search (2026-12-10)

Works with any server; on web build `20261210b` or newer, results carry a `rank` (title
match plus popularity) and the kind that matches best leads under All.

- **Results appear as each source answers** instead of waiting for the slowest one; the
  previous query's results stay up, dimmed, until the new ones land.
- **Snappier typing.** A shorter pause before searching, the last query's requests are
  cancelled on the next keystroke, and backspacing to an earlier query is instant.
- Books and manga search from the second letter, like shows and films.

## 1.0 (3) — where the story ends (2026-12-07)

Needs web build `20261207a` (`story_end` / `story_end_by` on books, `end_page` on the
state endpoint, `POST /api/book/{id}/end`). An older server sends none of it, and
books measure to their last page as before.

- **Finish line.** A book's progress, percent, "days left" and finishing now run to
  where its story ends rather than its last printed page: Folio finds the back matter
  in the epub, or you set the page. The page-count chip still shows the whole book.
- **Finished here.** In the progress sheet, move to a page past halfway and a
  "Finished — the story ended here" button finishes the book on that page and saves
  it as the story's end, so the acknowledgments and index don't count as pages read.
  Close to the end of a book with no known end, it's highlighted.
- **Book page.** A line under the progress control says where the story ends and who
  found it ("found by Folio" / "set by you"); tap it to type the page, or forget yours.
- **Book stats.** The ribbon shades the back matter and puts "you're here" in the right
  place; "page X · story ends on Y".
- Shortcuts: "I'm 60% through" means 60% of the story.

## Unreleased — games, redesigned

Works with the current server: every new field is decoded optionally, so an older
server just shows less.

- **Game page.** A backdrop hero (the game's artwork, or its cover blurred into a wash)
  with the cover, title, studio and shelf chips, your rating, and a stat strip: hours
  played, sessions, first played, and how far through the main story you are (or when
  you last played). Shelf and Log controls match the film and show pages. Then the
  house, screenshots, and an About section with genres, modes, platforms and
  time to beat. On the Duo opened out, the game is the left page and its play history
  the right.
- **League.** A summary card over the splash art of your most-played champion: a
  win-rate ring, KDA, games (Mayhem counted apart), the last ten results as W/L pills,
  and queue chips. Top champions in a rail of loading-screen cards with win rate and
  games. Sessions are cards with the date and time range, a strip of champion portraits
  ringed in their result colour, the W–L record, and a timeline track of the matches
  across the evening (green win, red loss, brass Mayhem, grey remake). Open one for
  compact match rows: champion art fading into the panel, a result accent, K/D/A with
  KDA and CS, queue, length and start time. Mayhem rows carry a brass tag and say
  "Inferred", with an approximate length and no result. TFT gets a placement card.
- **Shelf.** The most recently played game leads as a Now playing card (League shows
  the champion from your last match, with how it went), above tidier cover tiles with
  hours, a main-story progress line and when you last played.
- Accessibility text sizes stack the match rows and enlarge the ring and champion
  cards. VoiceOver reads each session and match as one sentence, Mayhem included.
- `Tools/seed_dev_server.py` seeds a games shelf and a month of League matches
  shaped like the Riot sync's rows, Mayhem and a remake included.

## Unreleased — under the rail, request details

Needs web build `20261120i` (`/api/request/detail`, the two delete endpoints, and
`in_calibre` formats and size).

- **Under the rail.** On the iPhone Duo the tab bar is a rail down the trailing edge
  on both displays. Art and scrolling rows now run under it to the screen edge
  instead of stopping at its column: the film, show and episode backdrops, the
  profile banner, and Home's Up Next rail (its fade mask was clipping it). Every
  horizontal row still ends with a margin as wide as the rail, so the last card
  scrolls fully clear of it. The rail is detected by measuring the trailing
  safe-area inset, not by size class, so it works on the narrow outer display too.
- **Settings in the rail.** On the Duo, Profile's gear is a toolbar item that lives
  in the rail with the back buttons. Other phones keep the floating gear.
- **A better fade.** Banner and backdrop art fades into the page along an eased,
  many-stop curve instead of a straight two-stop ramp, so there's no line where the
  fade starts or stops. The profile banner's progressive blur now stacks its levels
  so the page never shows through between them, with opaque blurs (no see-through
  sides), a separate legibility scrim, and a dissolve into the page by opacity
  rather than through grey. In light and dark.
- **Request details.** Tapping a film's or show's request pill, **On Plex**
  included, opens a sheet with what's on Plex ("4K · Dolby Vision · HEVC · EAC3
  5.1 · 58.2 GB"), each download with its release name, size, progress and time
  left, and each request with who asked and when. Season controls sit below. A
  request you may delete has **Delete request**, with a confirmation that what's on
  Plex stays.
- **Book request details.** Every pill on a book's page (Finding, Downloading,
  Adding to Calibre, In Calibre, No copy yet, Choose a copy) opens the same kind of
  sheet: the book, who asked and when, the copy (title, format, size, seeders, and
  how many others were found), and what Calibre holds (formats and size). The
  actions are Choose another copy, Try again, Cancel, **Delete request** (a book
  already in Calibre stays) and **Request another copy**, which moved here from the
  old dialog. The pills themselves are unchanged.
- Debug gallery (`marquee://debug/requests`): sample detail payloads for films,
  shows and books, and the gallery's pills open their sheets.

## Unreleased — book requests, series and authors

Needs web build `20261120h`.

- **Book requests.** Ask for an ebook and the server finds a copy through Shelfmark,
  downloads it and files it into Calibre, where the Palma's Calibre tab can Get it.
  A book's page has a **Request** button; once asked, it follows the request live
  (polled every 4 s while it moves): finding copies, downloading with a progress bar,
  adding to Calibre, in Calibre. When no copy matched well enough, **Choose a copy**
  lists what the indexers found, good matches first and the ones already tried
  marked; a request that failed offers **Retry**. If the server can't place the book,
  it says so and offers the search instead.
- **You › Book requests** (also from Library › Reading): search the downloader, tap a
  result to request it, and see every request in the house as a card — cover, who
  asked, where it stands, Cancel on your own. On the Duo opened out the search is the
  left page and the requests the right. Hidden entirely when the server has no book
  downloader.
- **Series and author pages.** On a book's page the series is a chip with the series
  mark and the book's number, and each author's name is a link (several authors,
  several links). Both open a page with your copies first, then the rest of the
  series or bibliography from Hardcover to add from; a series runs in order with
  "#N" badges (#1.5 novellas included). Two pages on the open Duo.
- **Film and TV requests, redesigned** in the same language as book requests: a
  status pill with an icon (Requested, Searching, Downloading, Partly on Plex, On
  Plex), a proper progress bar with the time left in words ("1 h 22 min left", not
  `01:22:05`), and a season sheet with a strip showing every season at a glance,
  select-all, each season's own state, and a Request bar that says how many. A
  request lands with a check and a haptic.

## Unreleased — Year in Review, and a tidier Duo

Needs web build `20261120d`.

- **Year in Review, rebuilt.** A night at the pictures: a countdown leader rolls it
  in, a guessing game ("how many hours do you think…?"), then show of the year, your
  persona stamp (Night Owl, Binger, Bookworm…), prime time, the big month, genres,
  films, your reading year, where you rank in the household, the records, and a
  ticket to share. Drawn on one canvas fitted to the screen, so it looks the same on
  every phone; on the Duo opened out it reads like a programme, two slides a spread.
- **It premieres by itself, once.** After release day (Boxing Day unless the admin
  picks another) the recap opens on its own the next time you launch, then never
  again on any device. Opening it in January still counts.
- **Duo, opened out:** Settings moved from the top of your profile to the rail; your
  numbers sit in two columns either side of the crease; the month-by-month chart
  labels each January instead of every month.
- **Reading stats, cleaner:** no bar title over the hero, sittings with the source as
  a quiet dot and chapters on their own line, chapter pace in aligned columns, no
  scroll bar running down the crease.

## Unreleased — Folio v1.1: nothing gets stuck

Needs web build `20261120b`.

- **Settings › Folio › Waiting for a book.** Sittings Folio sent for a file Marquee
  can't place yet (Hardcover down, or a book it doesn't know) are kept on the server
  and listed here by file — title, author, sittings, time, why it's waiting and when
  Marquee looks again. **Match** opens a picker with your own shelf first (it works
  while Hardcover is down) and Hardcover's search under it; the sittings land on the
  book you pick. **Ignore** is for personal documents: they're dropped and Folio's
  later sittings in that file aren't kept. **Look now** asks Hardcover straight away.
- *Record sittings automatically* now says it controls recording on the reader.
- Stats: chapter pace is printed pages an hour (or % an hour) from Folio's chapter
  positions, screens an hour only when it didn't send them; long chapter lists show
  12 with *Show all*.

## Unreleased — Folio, and one book's reading in depth

Needs a server with the Folio integration (web build `20261120a`). Everything new
decodes as optional, so an older server just doesn't show it.

### Reading stats for a book
- **A stats page per book** (from the book's page: *Reading stats*). The finish date
  is the headline — Limelight, lit like an opening date on a marquee, with the
  arithmetic under it ("11 days at your recent 6.8 pages a day — about 1 h 12 min of
  reading left"), or the finish date once it's done.
- Reading time, sittings, pace (pages an hour, or % an hour for a book with no page
  count) and a typical sitting; the **whole book as one strip** with every sitting
  laid across the stretch it covered, coloured by where it came from, and a
  *you're here* marker; a **calendar** of the days you read it; and **chapter by
  chapter** time and pace when Folio sent chapters.
- **Sittings** as a timeline grouped by month, each with its length, pages, the
  chapters it crossed, a sliver of where in the book it ran, and a source pill
  (Folio by the reader's own name, iPhone, Web). Tap one to fix it — the same edit
  sheet as the reading log. Folio sittings say how much idle time was left out.
- **On the iPhone Duo opened out it's a two-page spread** (the same `FoldSpread`
  as the show/film/book pages): summary and pace on the leading page, the sittings
  on the facing one, the gutter on the fold. Closed, it's one column.

### Folio
- **Settings › Folio** (with Books on): switch it on, *Record sittings
  automatically*, the paired readers with last sync and sittings synced, Unpair,
  and **Pair a reader** — a six-digit code for Folio's setup, using the same pairing
  flow as this app. The reader appears the moment Folio registers.
- A book's page says when Folio just synced it: "Read on Boox Palma 2 hours ago —
  40 min, 14 pages, up to Chapter 19". The reading log marks Folio rows, and shows
  percentages for a book without a page count.

## Unreleased — iPhone Duo

Built against the iOS 27.1 SDK and tried on the iPhone Duo simulator in every pose.
Everything below is gated on iOS 27.1 and on the device actually having a hinge, so
every other phone (and anything older) behaves exactly as before.

### Two pages, either side of the crease
- On the Duo's inner display the **show, film, book and manga pages become an open
  book**: the hero, overview, where-to-watch and cast on the leading page; ratings,
  seasons, chapters and reviews on the facing one. Each page scrolls on its own, and
  the gutter sits exactly over the fold (from the system's division region, asked for
  *including inactive* so the columns don't reflow as the hinge moves). An iPad gets
  the same two columns either side of the middle. Phone-sized, it's the one column it
  always was, in the same order.
- Film and reading pages gained pull-to-refresh on the way.

### The screening room
- **Prop the Duo half-open and Up Next becomes a little cinema.** The standing half is
  a marquee — the poster, the show in Limelight, the episode, bulbs chasing round the
  sign in steps like a real one. The flat half is the box office: a **showtime clock**
  that knows the episode's length ("of 48 min · ends 9:46 PM"), a brass **Mark
  watched**, and arrows through the rest of the queue.
- Laid on a table like a laptop, the sign sits above the controls; held like a book,
  they face each other. Either way the crease is the line between them.
- Marking an episode stamps **Watched** across the sign, advances to the next one,
  raises any celebration, queues offline, refreshes the widget — and Home refetches
  when you leave (`Session.watchRevision`).
- **Reading lamp:** with a reading session running, the room opens on the book instead
  — cover, "Page 244 of 331" (or "74% read"), and a ring of how far through you are
  round the session's running time, with **End session** opening the usual progress
  sheet. With both a show and a book to hand, a Watching / Reading switch.
- Folding the phone further dims the **house lights** and the bulbs glow harder. The
  clock keeps the screen awake only while it's running, survives a relaunch, and the
  room keeps the house lights down for its own sheet.
- **Leave the screening room** stays left until the phone stops being half-open. VoiceOver
  can't reach the app underneath while it's up; two-finger scrub leaves.

### Curtain up
- **Opening the phone raises a velvet curtain** whose two halves meet exactly on the
  crease and draw back from it. Keyed off the fold appearing (the outer display reports
  none), so it lands with the new screen rather than whenever the hinge reports.
  Skipped with Reduce Motion.

### Rotation on the inner display
- The app now turns on the Duo's inner display (it's iPad-sized — regular × regular),
  which is what lets the screening room go from book to tabletop. Every other phone is
  still portrait-only (`OrientationDelegate`).

### Settings
- **When it folds** — Screening room and Curtain up switches, shown only on a phone
  with a hinge.

### Fixes
- Show page: your star rating was blank on every visit after the first. The page
  opens from cache with the rating already set, and a plain `onChange` never fired for
  it (`initial: true` now).
- Upcoming: days more than a week out printed their date twice ("Oct 31, 2026
  Oct 31, 2026"); they now read "Saturday  Oct 31, 2026".

### Verify on the device
- Tabletop pose: the simulator can't rotate the Duo, so the stacked layout was checked
  by forcing it — confirm on hardware that rotating the half-open phone stacks the sign
  over the box office, and that the app really does rotate on the inner display.
- Hinge angle → house lights: the simulator reports only the three poses, so the dimming
  hasn't been seen at in-between angles.

## Unreleased — watchlist, reading on Home, sessions that end

Brings the web app's builds `20261011a`–`20261011d` to the native client, without
giving up what iOS already did better (segmented Library, widgets, App Intents, the
offline queue, haptics, pull-to-refresh). Everything new is additive against the API:
new model fields are optional, so an older server still decodes.

### Shows: a real watchlist
- **Library › Shows** is now shelves from `GET /api/shows`: **Watchlist** (default,
  remembered between launches) · Watching · Caught up · Finished · Stopped, as scrolling
  chips with counts. The library search field filters every shelf.
- The watchlist is grouped **Ready to binge / Airing now / Coming soon**, each headed with
  its count and hours. Rows show the poster, "2 seasons · 19 eps · ~16 hrs", where it
  streams (or the network), the IMDb score, and the household on one line
  ("Mia finished it · ★9", "On Jo's watchlist too", "Jo is on S2 E3").
- A big **Start** button off the art marks the first episode watched — same success
  haptic, punch receipt and celebration handling as Home — and the show moves to
  Watching. Watching rows show the next episode, what's left, hours and a progress bar.
- **Swipe to remove** (or long-press). Removing a show you never started happens at once
  with an **Undo** banner that restores it in place (re-follow with its `added_at`).
  Removing a show you've watched deletes its history, so that asks first. Watching rows
  also swipe to **Stop**, stopped rows swipe to **Resume**; stopping offers Undo.
- **Can't decide?** deals three random Ready-to-binge shows in a sheet; deal again with
  a haptic, tap one to open it.
- A server without `/api/shows` falls back to the old watched-shows grid.
- Library now opens on Shows (was Films).

### Films
- Watchlist is the default shelf, grouped **Out now / Coming soon** (soonest first).
  Watchlist tiles show runtime and certification, the streaming service, and housemates'
  faces on the art (their line is in the long-press menu and the VoiceOver label).
- Removing a film offers Undo, which restores its rating, watch date and `added_at`.
- Fixed: "Move to watchlist" removed the film from both shelves instead of moving it.

### Show page
- Watchlist language: **Add to watchlist** → **On your watchlist** (tap to take it off)
  → **Watching ▾** (Stop watching lives in the menu, never a single mis-tap) →
  **Resume watching**. Search tiles say "Add to watchlist" too.
- Clearing your star rating now actually clears it (`"rating": null`), for shows and
  reading alike.

### Home
- **Continue reading** rail after Up Next (reading users only): cover card with
  progress, "~3 days left at your pace" or "4 new chapters". The button is **+1 chapter**
  for manga and chapter-mode books, otherwise it opens the progress sheet; with a session
  running it's a **stop** button that ends it into the sheet.
- **On your watchlist** rail, whose "All" opens the Shows watchlist. When Up Next is
  empty but the watchlist isn't, Home points there instead of just saying "done".

### Reading
- New states **Paused** and **Didn't finish** — model, shelves, tiles, long-press menu,
  and the detail page (segmented Want/Reading/Finished plus a "…" menu; a paused title
  gets a "Pick it back up" button). `ReadingState` decoding is tolerant: an unknown
  state no longer fails the shelf.
- **One progress sheet** (`ReadingProgressSheet`) for every way progress gets logged —
  the detail page's bar and number, a shelf tile, Home, ending a session. Mode-aware
  readout (pages / % / chapters, with TOC chapter titles), a native slider with
  unit-scaled haptic ticks, jump chips, tap-the-number exact entry, medium/large
  detents. Offline, a progress save is queued like any other write.
- **Sessions end.** The detail page shows a running session with a live timer and
  **End session**; the sheet shows elapsed time, units gained and pace above **Save
  session**, a short "Nice session" moment only after the server confirms, and a
  failure message (the session keeps running) if it doesn't. **Discard** asks first.
- **One tap never finishes a book.** The shelf tile's checkmark is gone — it's now the
  progress sheet; "+1" that would reach the last chapter opens the sheet; "Finished it"
  only appears there at 100%. Choosing Finished from the detail page's shelf control
  asks unless you're already at the end.
- **Remove has Undo** on the shelf, via `POST /{kind}/{id}/restore` (falls back to a
  plain state write on servers without it). Removing from the detail page asks first.
- Ratings decode leniently — a book can carry a half score (`7.5`), which used to fail
  the whole shelf — and are always sent as numbers.
- Search results open the right book: Hardcover results now route to the preview
  endpoint (`book/hc/{id}`) instead of treating the Hardcover id as a local one.

### Search
- With reading on, Search covers **Books** and **Manga** too, with All / Shows & films /
  Books / Manga segments; tiles add straight to Want to read (or Reading).

### Upcoming
- **New chapters out** at the top for manga you're reading.

### Shortcuts
- New **End a Reading Session** App Intent ("I'm on page 214") — the other half of
  Start a Reading Session. Position is in the title's own unit and converted like the
  app does; leave the title empty to end whichever session is running.
- There is no reading Live Activity yet, so nothing else needed ending.

### Verify in Xcode (written on Linux, not compiled)
- Builds clean under Swift 6 strict concurrency — especially the `UndoToast` closures
  (`@MainActor () async -> Void` captured into `Task {}`), the `async let` search fan-out
  in `SearchScreen`, and `.task(id:)` closures in `UndoHost` / `ShowsShelf`.
- `ShowsShelf`'s `List`: the hidden `NavigationLink` row trick (no chevron, whole row
  opens the show) while the Start button (`.borderless`) still takes its own taps;
  swipe actions; sticky group headers look right on the Midnight ground.
- `Menu` with `.menuStyle(.button).buttonStyle(.borderedProminent)` renders as the brass
  "Watching ▾" pill on the show page.
- `@AppStorage` with the `ShowShelf` enum; `navigationDestination(item:)` from the deal
  sheet pushes onto the Library (and Home's pushed watchlist) stack.
- The progress sheet's `Slider` + `.sensoryFeedback(.selection, trigger:)` feel; the
  number-pad keyboard toolbar "Done"; detents.
- VoiceOver: Shows rows read as one button plus a separate Start button.
- `EndReadingSessionIntent` appears in Shortcuts with its parameter summary and asks
  for the position.
