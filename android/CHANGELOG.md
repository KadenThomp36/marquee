# Android changelog

## 0.6.2 — The same words as iPhone (2026-12-26)

Works with any server the last release did.

- When Hardcover or Overseerr doesn't answer, the message says when to try again in the same
  words as the iPhone app.

## 0.6.1 — Request fits, and the watch clock works (2026-12-26)

Works with any server the last release did.

- **Request has room again.** On a movie that was on your watchlist, the button was squeezed to
  a sliver with nothing on it. Buttons on movie and episode pages now wrap, at any text size.
- **The watch clock shows.** It read the server's numbers wrongly and never appeared. It also
  says when you're busiest.
- A Plex code that expired says so at once, and Settings notices straight away when the Plex
  account you link isn't in Overseerr.
- A book on its last page no longer says it's more than a year away, and a very slow pace reads
  0.05 pages a day, not 0.0.
- A dozen labels now read the same as on the web and iPhone.

## 0.6.0 — Settings in sections (2026-12-26)

Works with any server the last release did. Asking for Plex before a request needs a server
that says why it would refuse (any build from 2026-12-26 on).

- **Settings is a short list** that opens a screen for each part: account and devices,
  appearance, notifications, connections, requests, the app, and admin. A line under one means
  something in it needs you, like an update or a reader that signed out. Opened out, a foldable
  keeps the list beside the section.
- **Requests ask for Plex first.** They're sent from your own Plex account, so the request
  sheet links it there and then, before you pick anything. If the server refuses for another
  reason, you see what it said.
- Tonight's feature, Fresh reviews, The watch clock, Deeper cuts and Take a bow are back, and
  it's movies and favorites everywhere, as on the web.
- A book more than a year away at your pace says so, where it used to promise a forecast.
- Long page titles shrink a little at large text sizes before they're cut off.

## 0.5.1 — screen readers, and Folio (2026-12-25)

Works with any server the last release did.

- **Better with TalkBack.** Buttons say what they act on ("Sign out Pixel 9", "Mark all of
  Season 2"), your page and your rating are read out, search and sign-in fields have names, and
  Up Next cards aren't read twice.
- **Folio asks before it ignores a book**, since that deletes the sittings it sent. It also
  says why a book is still waiting, and when a search finds nothing.
- Matching a Folio book no longer puts that book's title at the top of the page.
- Taking a show off your watchlist in one tap is refused if something was marked on another
  device meanwhile (server build `20261225d` or newer).
- A book's hidden comments say "until you've finished it", and a mistyped date says how to write one.

## 0.5.0 — simpler screens, and nothing gets lost (2026-12-25)

Works with any server the last release did.

- **Calmer pages.** Titles, headings and facts read in plain sentence case, each fact shows
  once, and Settings, pairing, stats and requests say less.
- **Marks finish even if you leave.** Ticking an episode and going straight back used to leave
  Home behind. One that fails goes back to unticked, with the reason.
- **Reading progress keeps up with your thumb.** Quick taps on + or − all count, in order.
- **Errors you can read.** On detail pages the message was hidden under the top bar. Inbox,
  lists, reading and Discover no longer load forever when the server is out of reach.
- **You opens at once** from its last copy, and Reading stays in Library when you're offline.
- Search results, History and watched grids are where you left them when you come back.
- A show with only a special watched can't be removed, history and all, by one tap.
- Large photos work as a profile picture, a film's rating can be cleared, and unmarking a
  film asks first.
- Light appearance has dark status bar icons, large text fits, and on an opened foldable both
  halves of the Year in Review turn together.
- Show pages scroll more smoothly.

## 0.4.2 — fixes and a tidy-up (2026-12-24)

Works with any server the last release did.

- **Episode reviews land on the right episode.** Android used to save and read them under
  another id, so they never matched the web or iOS.
- **Failed changes say so.** Lists, reviews, ratings, watch dates, shelves and settings go
  back to what the server has, with a message, instead of looking saved.
- History, watched grids and search keep going after a dropped connection, and "nothing
  found" now only means nothing was found.
- Books without a Hardcover id can be added, "Request another copy" works from the
  Book requests page, and Check for updates says when it couldn't reach the server.

## 0.4.1 — faster, better search (2026-12-10)

Works with any server; on build `20261210b` or newer the server also ranks results by title
match plus popularity, and the kind that matches best leads under All.

- **Results appear as each source answers** instead of waiting for the slowest one. The
  previous query's results stay up, dimmed, until the new ones land, rather than blanking.
- **Snappier typing.** A shorter pause before searching, the last query's requests are
  cancelled on the next keystroke, and backspacing to an earlier query is instant.
- Books and manga search from the second letter, like shows and films.

## 0.4.0 — where the story ends (2026-12-07)

Needs a server on build `20261207a` or newer; older servers just keep the last page as the end.

- **Books measure to where the story ends.** Progress bars, percent, the Finished line and
  the finish forecast run to the story's last page, not the acknowledgments and index after
  it. Folio finds it in the epub; the book page shows "Story ends on p. 393 of 432 · found by
  Folio" (or "Where does the story end?") and lets you set or forget it.
- **Finished it, right here.** In the progress sheet, move to the page you finished on (past
  halfway) and tap **Finished it on p. N**: the book finishes there and the rest is saved as
  back matter. It's lit when you're close to the end of a book with no known story end.
- The reading-stats ribbon shades the back matter and puts "you're here" in the right place.

## 0.3.0 — downloadable, and updates itself (2026-12-05)

- **Download from the web app.** Settings on the web (anywhere but an iPhone or iPad)
  ends with **Download the Android app**, served by your own server to signed-in people.
- **Self-updating.** Every six hours on Wi-Fi, while the app isn't on screen, Marquee asks
  its server for a newer build, downloads it, checks its SHA-256 and installs it. The
  first update asks you to allow installs from Marquee and confirm. After that, Android
  12 and later install updates without asking. When a tap is needed you get one
  notification per version, and the app offers the update when you open it.
- Settings › App updates shows your version, with **Check for updates** / **Update now**.
- Release builds are now signed with the household release key, not the debug key. A
  phone holding an older debug-signed release must uninstall it once.

## 0.2.0 — widgets, notifications, shortcuts (Unreleased)

- **Home-screen widgets.**
  - **Up Next** adapts to its size: one show with its art, two rows at 2×2, three across
    when wide, four rows when tall. The brass check marks the episode watched without
    opening the app, and the widget moves on to the next one.
  - **Episodes waiting** shows how many episodes you're behind, and what's next.
  - **Reading** shows what's on the go with progress, plus +1 for manga.
  - Settings › Home screen pins any of the three. "Not paired" and "All caught up"
    faces cover the empty states.
- **Notifications.**
  - Real push through UnifiedPush (ntfy and other distributors), using the Web Push
    the server already sends. Messages are end-to-end encrypted and need no Firebase or
    server change.
  - Without a distributor, Marquee checks the inbox every half hour instead.
  - Tapping a notification opens what it's about. "Send a test" and system-settings
    shortcuts sit in Settings.
  - Unpairing unsubscribes the device from the server before the token is revoked.
- **Launcher shortcuts.**
  - Up Next and Search, plus shortcuts that follow your queue: mark the next episode of
    your top show, or start a reading session, without opening the app.
  - An Assistant capability lets you say "open my reading in Marquee" (Up Next,
    upcoming, reading, book requests, history, lists, settings).
- **Fix:** widgets that were already running didn't redraw with fresh data. Updates now
  bump each widget's state so it re-reads the snapshot.
- When Up Next is empty, the widgets also list shows from "Haven't watched in a while",
  so a backlog doesn't read as "All caught up".

## 0.1.0 — first build, at parity with iOS (Unreleased)

Needs a Marquee server on build `20260727a` or newer to pair. Book requests and request
details need web build `20261120i`, the Year in Review needs `20261120d` and Folio needs
`20261120b`. Everything newer decodes as optional, so an older server just doesn't show it.

### Pairing and plumbing
- Pairing works like the iOS app's: server address (https first, then http), then a
  six-digit pairing code or your password, then a device name.
- The token is sent as a Bearer header and kept in DataStore under an Android Keystore
  AES-GCM key. It's excluded from backups. Unpair revokes the token server-side first.
- Screens open on their last good copy and revalidate in the background. A launch
  without the server shows what was last synced.
- Midnight Marquee in dark (the default) and light, with Limelight and variable Archivo.
- Navigation: a bottom bar on phones and a navigation rail when the window is wide.
  Each tab keeps its own back stack, and tapping the tab you're on returns to its top.
- `marquee://` deep links and web hash routes; notification links open in place.

### Next
- A greeting, the notification bell with its unread count, and **Up Next**, which
  scrolls left into history with day dividers and opens on the first card in the queue.
- The **punch**: a WATCHED stamp, a haptic and an undoable snackbar receipt. The mark
  goes to the server straight away and any celebration it earns is queued.
- **Continue reading**: +1 chapter, log progress, or stop a running session.
- Rails: On your watchlist, Haven't watched in a while, On the calendar, Because you
  watched, Around the house, Fresh reviews. When the queue is empty, the screen points
  you to the watchlist instead.

### Detail pages
- **Show**: the hero with chips (status, certification, IMDb with vote count, networks,
  seasons, origin), your star rating, a progress bar, and the watchlist control (Add →
  On your watchlist → Watching ▾ with Stop in the menu → Resume). Also Favourite, List,
  Share, Episodes (admins), IMDb and Remove; the overview; Continue watching; Where to
  watch; the cast; and the artwork gallery behind the poster.
- **Ratings chart**: per-episode lines by season, IMDb points filled and TMDB points
  hollow, season averages coloured on the quality ramp, and the best episode marked.
- **Seasons**: an accordion with ticks, mark/unmark all, request state per season, a
  "you're ahead" prompt, and a long press to edit the watch date.
- **Episode**: the still behind a spoiler-veiled overview, credits, guest stars, Mark
  watched, and previous/next.
- **Film**: Mark watched, Watchlist, rating, request, where to watch, cast, reviews.
- **Person**: bio and credits filtered by TV or films.
- **Reviews**: write, edit, delete and reply. The house's reviews and the community's
  are veiled until you've watched it.

### Requests (Overseerr)
- A status pill with an icon (Requested, Searching, Downloading, Partly on Plex, On
  Plex) and a progress bar with the time left in words. It updates every 8 s while busy.
- The season sheet shows a strip of every season, select-all, each season's state and a
  counted Request bar. A request lands with a check.
- The details panel shows what's on Plex (resolution, HDR, codecs, size), current
  downloads, and who asked, with **Delete request** (it asks first).

### Library
- **Shows**: Watchlist (grouped Ready to binge / Airing now / Coming soon, with hours),
  Watching, Caught up, Finished and Stopped. Your last shelf is remembered. Rows show
  provider, IMDb, household and Start/punch. A long press stops, resumes or removes,
  and removing an unstarted show can be undone. **Can't decide?** deals three.
- **Films**: Watchlist (Out now / Coming soon) and Watched, with household faces;
  removing can be undone.
- **Reading**: books and manga shelves (Reading, Want, Paused, Finished, Didn't
  finish), a live session strip, an add field searching Hardcover/AniList, +1 and log
  on tiles, a long-press move/remove with Undo, and the door to book requests.

### Reading
- **Book/manga page**: shelf states (Paused and Didn't finish under "…"), progress in
  pages, % or chapters, a session timer and End session, the Folio sync line, the Reading
  stats door, rating, dates, the manga chapter list, the reading log with a sitting
  editor, Around the house, **Wrong book?**, and Hardcover/AniList links.
- **One progress sheet** for every way of logging: a mode-aware readout, a slider with
  haptic ticks, jump chips, exact entry and session stats. "Finished it" appears only at
  the end; discarding a session asks first.
- **Reading stats per book**: the finish date lit on a marquee sign, the numbers, the
  whole book as one strip coloured by source, the calendar, chapter pace, and every
  sitting grouped by month (tap one to fix it).
- **Series and author pages**: your copies first with #N badges, then the rest from
  Hardcover to add from.
- **Reading stats**: totals, pace, streaks, the last 30 days, by month, the clock,
  weekdays and the ratings histogram.
- **Book requests (Shelfmark)**: the Request button sits in the book's action area. The
  status pill is polled every 4 s while the request moves and opens the detail sheet:
  the copy, In Calibre, who asked, **Choose a copy** (good matches first, tried copies
  marked), Try again, Cancel, Delete and Request another copy. **You › Book requests**
  searches the downloader and lists every request in the house; it shows two panes when
  the window is wide.

### Upcoming, Search
- Upcoming shows new chapters, then days (Tonight, Tomorrow, weekday, date) of episodes
  and films.
- Search covers shows and films, plus books and manga for readers (All / Shows & films
  / Books / Manga), with quick-add. Discover sections show when the field is empty.

### You
- **Profile**: a banner (choose one, or remove it), an avatar (photo picker), headline
  counts, favourites (long-press to remove), the Year in Review teaser, watched rails
  (opening a full grid with year dividers), lists, links (lists, history, notifications,
  book requests), the household, and **the numbers**: tiles, records, month by month,
  the watch clock, most watched, genres, your shows, films by decade, ratings, and
  deeper cuts.
- **Lists**: your lists and shared ones, New list, visibility with a collab audience,
  remove items, delete a list. Add to list from any title.
- **History**: TV runs grouped by month and day, a Films tab, endless scroll.
- **Notifications**: the inbox, Mark all read, links followed.
- **Settings**: this device and Unpair, devices (sign one out or every other one, pair
  a new one), the Plex link (PIN flow), Overseerr, IMDb sync, notification preferences
  with lead days, tracking extras (books/manga), Folio, appearance.
- **Folio**: switch it on, auto capture, paired readers with last sync and Unpair,
  **Pair a reader** (a six-digit code; the reader appears when it registers), and
  **Waiting for a book** with Match (your shelf first, then Hardcover), Look now and
  Ignore.

### Year in Review
- A countdown leader rolls it in. Then: a guessing game, the count, show of the year,
  your persona stamp, prime time, the big month, genres, films, your reading year and
  record, your rank in the household, the records, and a ticket to share (text only;
  it never names the server).
- It's drawn on a fixed 360×640 canvas fitted to the screen. Tap to go on, tap the left
  edge to go back. Opened out, it reads two slides a spread.
- After release day it opens by itself, once, on whichever device opens first.

### Celebrations
- Finishing a season or a series raises a fanfare: chasing bulbs, spotlight rays, a foil
  COMPLETE stamp slammed over the poster with a shake and a haptic, confetti, run stats,
  and "your 12th season finished in 2026". A series finale gets red velvet. Completions
  banked server-side (Plex overnight) celebrate on the next launch.

### Not yet (follow-ups)
- An offline write queue: iOS queues marks made offline and replays them. Android
  shows the error and refreshes instead.
- The screening room and curtain (iOS's half-open Duo modes). Tabletop posture is
  detected (`isTabletop()`) but nothing uses it yet.
- A Live Update for downloads, and ending a reading session at a page from a shortcut
  ("I'm on page 214"); the shortcut for that opens the book instead.
- Imports (TV Time zip, Goodreads CSV) and household admin aren't in iOS Settings
  either; they stay in the web app.
