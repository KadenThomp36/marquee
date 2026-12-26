package dev.kadenthompson.marquee.features.browse

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.EmptyState
import dev.kadenthompson.marquee.design.ErrorState
import dev.kadenthompson.marquee.design.MQ
import dev.kadenthompson.marquee.design.MQTime
import dev.kadenthompson.marquee.design.Poster
import dev.kadenthompson.marquee.design.SectionHeader
import dev.kadenthompson.marquee.design.Segmented
import dev.kadenthompson.marquee.design.Skeleton
import dev.kadenthompson.marquee.design.StaleFooter
import dev.kadenthompson.marquee.design.StatusBarScrim
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.features.common.PosterTile
import dev.kadenthompson.marquee.features.common.Rail
import dev.kadenthompson.marquee.features.common.fullBleed
import dev.kadenthompson.marquee.features.library.FilterField
import dev.kadenthompson.marquee.features.reading.AddableTile
import dev.kadenthompson.marquee.features.reading.bookAddBody
import dev.kadenthompson.marquee.model.BookSearchResponse
import dev.kadenthompson.marquee.model.BookSearchResult
import dev.kadenthompson.marquee.model.DiscoverResponse
import dev.kadenthompson.marquee.model.MangaSearchResponse
import dev.kadenthompson.marquee.model.MangaSearchResult
import dev.kadenthompson.marquee.model.SearchResponse
import dev.kadenthompson.marquee.model.SearchResult
import dev.kadenthompson.marquee.model.UpcomingResponse
import dev.kadenthompson.marquee.nav.BookRoute
import dev.kadenthompson.marquee.nav.EpisodeRoute
import dev.kadenthompson.marquee.nav.LocalNav
import dev.kadenthompson.marquee.nav.MangaRoute
import dev.kadenthompson.marquee.nav.MovieRoute
import dev.kadenthompson.marquee.nav.push
import dev.kadenthompson.marquee.net.body
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.session.LocalSnackbar
import dev.kadenthompson.marquee.session.rememberRemote
import dev.kadenthompson.marquee.session.rememberRetained
import dev.kadenthompson.marquee.session.say
import java.time.LocalDate
import java.time.format.TextStyle
import java.util.Locale
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonObject

/** The calendar of what's airing for shows you follow, films coming out, and new chapters. */
@Composable
fun UpcomingScreen() {
    val nav = LocalNav.current
    val data = rememberRemote<UpcomingResponse>("upcoming", true) { it.get("upcoming") }
    val v = data.value
    // Grouped once per answer, rather than filtered again for every day on every pass.
    val days = remember(v) {
        v?.let { (it.episodes.map { e -> e.airDate.take(10) } + it.movies.map { m -> m.releaseDate.take(10) }).distinct().sorted() }.orEmpty()
    }
    val episodes = remember(v) { v?.episodes.orEmpty().distinctBy { it.key }.groupBy { it.airDate.take(10) } }
    val films = remember(v) { v?.movies.orEmpty().distinctBy { it.id }.groupBy { it.releaseDate.take(10) } }
    Box(Modifier.fillMaxSize()) {
    PullToRefreshBox(data.refreshing, { data.refresh() }, Modifier.fillMaxSize()) {
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, bottom = 32.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            item { Text("Upcoming", style = T.title, color = C.ink, modifier = Modifier.statusBarsPadding().padding(top = 12.dp)) }
            if (v != null) {
                v.chapters?.takeIf { it.isNotEmpty() }?.let { ch ->
                    item {
                        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            SectionHeader("New chapters")
                            ch.forEach { s ->
                                UpRow(s.cover, s.displayTitle, "${s.behind} new chapter${if (s.behind == 1) "" else "s"}${s.latestCh?.let { ", up to $it" } ?: ""}") { nav.push(MangaRoute(s.id)) }
                            }
                        }
                    }
                }
                if (days.isEmpty() && v.chapters.isNullOrEmpty()) item { EmptyState(Icons.Filled.CalendarMonth, "Nothing on the calendar", "Follow a show that's still airing and its next episodes appear here.") }
                days.forEach { day ->
                    item(key = "d$day") {
                        val d = runCatching { LocalDate.parse(day) }.getOrNull()
                        val far = d != null && d.isAfter(LocalDate.now().plusDays(6))
                        Row(Modifier.padding(top = 8.dp), verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text(if (far && d != null) d.dayOfWeek.getDisplayName(TextStyle.FULL, Locale.getDefault()) else MQTime.upcomingLabel(day), style = T.headline, color = C.brass)
                            Text(MQTime.medium(day), style = T.caption, color = C.inkMuted)
                        }
                    }
                    items(episodes[day].orEmpty(), key = { "e" + it.key }) { e ->
                        UpRow(e.poster, e.showTitle ?: "", "${e.code}${e.title?.let { " $it" } ?: ""}") { nav.push(EpisodeRoute(e.showId, e.season, e.number)) }
                    }
                    items(films[day].orEmpty(), key = { "m${it.id}" }) { m ->
                        UpRow(m.poster, m.title ?: "", "Movie release") { nav.push(MovieRoute(m.id)) }
                    }
                }
            } else if (data.error != null) item { ErrorState(data.error!!) { data.refresh() } }
            else items(5) { Skeleton(height = 68.dp) }
            item { StaleFooter(data.stale && v != null && !data.loading) }
        }
    }
    StatusBarScrim()
    }
}

@Composable
private fun UpRow(poster: String?, title: String, sub: String, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().mqPanel().clickable(onClick = onClick).padding(10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Poster(poster, Modifier.width(40.dp), radius = 6.dp)
        Column(Modifier.weight(1f)) {
            Text(title, style = T.body(14.5f, 700), color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(sub, style = T.caption, color = C.inkSoft, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

// ================= Search & Discover

@Composable
fun SearchScreen(initial: String?) {
    val session = LocalSession.current
    val nav = LocalNav.current
    val snackbar = LocalSnackbar.current
    var query by rememberSaveable { mutableStateOf(initial ?: "") }
    val scopes = buildList { add("All"); add("Shows and movies"); if (session.tracksBooks) add("Books"); if (session.tracksManga) add("Manga") }
    var scopeIdx by rememberSaveable { mutableIntStateOf(0) }
    // Kept while a result is open on top, so Back returns to the results and not to Discover.
    val kept = rememberRetained("search") { SearchKept() }
    var screen by kept.screen
    var books by kept.books
    var manga by kept.manga
    // Which kind leads under "All": the one whose best rows the server ranked highest.
    var order by kept.order
    val memoS = kept.memoS; val memoB = kept.memoB; val memoM = kept.memoM
    // Still waiting on at least one source / showing the previous query's results.
    var loading by remember { mutableStateOf(false) }
    var stale by remember { mutableStateOf(false) }
    // Sources that failed this query, and why: an outage must not read as "nothing found".
    var failed by remember { mutableStateOf<Map<String, String>>(emptyMap()) }
    var attempt by remember { mutableIntStateOf(0) }
    val discover = rememberRemote<DiscoverResponse>("discover", true) { it.get("discover") }
    // A link's query fills the field once. Coming back to this page mustn't undo what you typed since.
    var linked by rememberSaveable { mutableStateOf(initial) }
    LaunchedEffect(initial) { if (initial != null && initial != linked) { linked = initial; query = initial } }
    // Each source answers at its own pace (TMDB fast, Hardcover and AniList slower). The
    // results paint as soon as the first lands plus a short grace for the rest to join in
    // order; anything slower fills in its section after. A new keystroke cancels this
    // effect, and with it the previous query's requests.
    LaunchedEffect(query, attempt) {
        val q = query.trim()
        if (q.length < 2) { screen = null; books = emptyList(); manga = emptyList(); loading = false; stale = false; kept.answered = null; return@LaunchedEffect }
        if (kept.answered == q && attempt == 0) return@LaunchedEffect
        delay(200)
        val c = session.client ?: return@LaunchedEffect
        if (memoS.size > 60) { memoS.clear(); memoB.clear(); memoM.clear() }
        failed = emptyMap()
        suspend fun <T> ask(kind: String, fetch: suspend () -> List<T>): List<T> = try {
            fetch()
        } catch (e: Exception) {
            currentCoroutineContext().ensureActive()      // superseded by a new keystroke, not failed
            failed = failed + (kind to e.friendly)
            emptyList()
        }
        var gs: List<SearchResult>? = memoS[q]
        var gb: List<BookSearchResult>? = if (session.tracksBooks) memoB[q] else emptyList()
        var gm: List<MangaSearchResult>? = if (session.tracksManga) memoM[q] else emptyList()
        var painted = false
        fun top(k: String): Double = when (k) {
            "screen" -> gs?.take(3)?.maxOfOrNull { it.rank ?: 0.0 }
            "books" -> gb?.take(3)?.maxOfOrNull { it.rank ?: 0.0 }
            else -> gm?.take(3)?.maxOfOrNull { it.rank ?: 0.0 }
        } ?: -1e9
        fun paint() {
            if (painted) return
            painted = true
            val arrived = listOf("screen" to gs, "books" to gb, "manga" to gm).filter { it.second != null }.map { it.first }
            order = arrived.sortedByDescending { top(it) } + listOf("screen", "books", "manga").filter { it !in arrived }
            if (gs != null && gb != null && gm != null && failed.isEmpty()) kept.answered = q
            screen = gs ?: emptyList(); books = gb ?: emptyList(); manga = gm ?: emptyList()
            stale = false
        }
        if (gs != null && gb != null && gm != null) { paint(); loading = false; return@LaunchedEffect }
        loading = true
        if (screen == null) screen = emptyList() else stale = true
        coroutineScope {
            var grace: kotlinx.coroutines.Job? = null
            fun landed() {
                if (painted) return
                if (gs != null && gb != null && gm != null) { grace?.cancel(); paint() }
                else if (grace == null) grace = launch { delay(450); paint() }
            }
            if (gs == null) launch {
                val r = ask("screen") { c.get<SearchResponse>("search", mapOf("q" to q)).results }
                if (r.isNotEmpty()) memoS[q] = r
                gs = r; if (painted) screen = r else landed()
            }
            if (gb == null) launch {
                val r = ask("books") {
                    val a = c.get<BookSearchResponse>("books/search", mapOf("q" to q))
                    if (a.unavailable == true) failed = failed + ("books" to "Hardcover didn’t answer. Try again in a moment.")
                    a.results
                }
                if (r.isNotEmpty()) memoB[q] = r
                gb = r; if (painted) books = r else landed()
            }
            if (gm == null) launch {
                val r = ask("manga") { c.get<MangaSearchResponse>("manga/search", mapOf("q" to q)).results }
                if (r.isNotEmpty()) memoM[q] = r
                gm = r; if (painted) manga = r else landed()
            }
            landed()      // some came from the memo: start the grace clock now
        }
        paint()
        if (failed.isEmpty()) kept.answered = q
        loading = false
    }
    fun quickAdd(path: String, what: JsonObject, undo: () -> Unit) = session.scope.launch {
        val r = runCatching { session.client?.send(path, what) }
        session.noteReading()
        r.onFailure { undo(); session.handle(it); snackbar.say("Couldn't add it: ${it.friendly}") }
    }
    val sel = scopes.getOrElse(scopeIdx) { "All" }
    val dim = Modifier.alpha(if (stale) 0.5f else 1f)
    Box(Modifier.fillMaxSize()) {
    LazyVerticalGrid(GridCells.Adaptive(108.dp), Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, bottom = 32.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        item(span = { GridItemSpan(maxLineSpan) }) {
            Column(Modifier.statusBarsPadding().padding(top = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Search", style = T.title, color = C.ink)
                FilterField(query, { query = it }, if (session.tracksReading) "Shows, movies, books" else "Shows and movies", icon = Icons.Filled.Search)
                if (scopes.size > 2) Segmented(scopes, scopeIdx) { scopeIdx = it }
            }
        }
        val s = screen
        if (s == null) {
            // Discover
            discover.value?.sections?.forEach { sec ->
                item(span = { GridItemSpan(maxLineSpan) }, key = "sec-${sec.title}") {
                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text(sec.title, style = T.rail, color = C.ink)
                        Rail(Modifier.fullBleed()) { items(sec.items.distinctBy { it.type to it.id }, key = { "${it.type}:${it.id}" }) { r -> AddingPosterTile(r) } }
                    }
                }
            }
            if (discover.value == null) {
                if (discover.error != null) item(span = { GridItemSpan(maxLineSpan) }) { ErrorState(discover.error!!) { discover.refresh() } }
                else items(6) { Skeleton(height = 180.dp) }
            }
        } else {
            val shownEmpty = when (sel) {
                "Shows and movies" -> s.isEmpty()
                "Books" -> books.isEmpty()
                "Manga" -> manga.isEmpty()
                else -> s.isEmpty() && books.isEmpty() && manga.isEmpty()
            }
            val failure = when (sel) {
                "Shows and movies" -> failed["screen"]
                "Books" -> failed["books"]
                "Manga" -> failed["manga"]
                else -> failed.entries.firstOrNull()?.let { (k, why) -> "Couldn't search ${if (k == "screen") "shows and movies" else k}: $why" }
            }
            val ordered = if (sel == "All") order else listOf("screen", "books", "manga")
            ordered.forEach { k ->
                when (k) {
                    "screen" -> if ((sel == "All" || sel == "Shows and movies") && s.isNotEmpty()) {
                        if (sel == "All" && (books.isNotEmpty() || manga.isNotEmpty())) item(span = { GridItemSpan(maxLineSpan) }) { SectionHeader("Shows and movies", count = "${s.size}") }
                        items(s, key = { "s-${it.type}:${it.id}" }) { r -> Box(dim) { AddingPosterTile(r, null) } }
                    }
                    "books" -> if ((sel == "All" || sel == "Books") && books.isNotEmpty()) {
                        item(span = { GridItemSpan(maxLineSpan) }) { SectionHeader("Books", count = "${books.size}") }
                        items(books, key = { "b${it.hcId}" }) { r -> Box(dim) { AddableTile(r.cover, r.displayTitle, listOfNotNull(r.author, r.year?.toString()).joinToString(", "), r.communityRating, { nav.push(BookRoute(r.hcId, true)) }) { st, undo ->
                            quickAdd("books/add", bookAddBody(r, st), undo) } } }
                    }
                    else -> if ((sel == "All" || sel == "Manga") && manga.isNotEmpty()) {
                        item(span = { GridItemSpan(maxLineSpan) }) { SectionHeader("Manga", count = "${manga.size}") }
                        items(manga, key = { "m${it.id}" }) { r -> Box(dim) { AddableTile(r.cover, r.displayTitle, listOfNotNull(r.origin, r.year?.toString()).joinToString(", "), r.score, { nav.push(MangaRoute(r.id)) }) { st, undo ->
                            quickAdd("manga/add", body("id" to r.id, "state" to st.key), undo) } } }
                    }
                }
            }
            if (shownEmpty && loading) items(6) { Skeleton(height = 180.dp) }
            else if (failure != null) item(span = { GridItemSpan(maxLineSpan) }) { ErrorState(failure) { attempt++ } }
            else if (shownEmpty) item(span = { GridItemSpan(maxLineSpan) }) { EmptyState(Icons.Filled.Search, "Nothing found", "Try fewer words, or the original title.") }
        }
    }
    StatusBarScrim()
    }
}

private class SearchKept {
    val screen = mutableStateOf<List<SearchResult>?>(null)
    val books = mutableStateOf<List<BookSearchResult>>(emptyList())
    val manga = mutableStateOf<List<MangaSearchResult>>(emptyList())
    val order = mutableStateOf(listOf("screen", "books", "manga"))
    /** The query everything above fully answers. */
    var answered: String? = null
    // Answers per query, so backspacing is instant.
    val memoS = HashMap<String, List<SearchResult>>()
    val memoB = HashMap<String, List<BookSearchResult>>()
    val memoM = HashMap<String, List<MangaSearchResult>>()
}

/** A result tile with a quick-add: "Add to watchlist" for shows, Watchlist for films. */
@Composable
private fun AddingPosterTile(r: SearchResult, width: Dp? = MQ.tileWidth) {
    val session = LocalSession.current
    val snackbar = LocalSnackbar.current
    // Saved, so it's still ticked after scrolling away and back.
    var added by rememberSaveable(r.type, r.id) { mutableStateOf(r.alreadyHave) }
    PosterTile(r.copy(followed = if (added && r.isShow) true else r.followed, state = if (added && !r.isShow) r.state ?: "watchlist" else r.state), width) {
        Box(Modifier.align(Alignment.BottomStart).padding(6.dp).size(30.dp).clip(CircleShape).background(if (added) C.panelRaised else C.brassFill)
            .clickable(enabled = !added, role = Role.Button) {
                added = true
                session.scope.launch {
                    val sent = runCatching { session.client?.send("add", body("type" to r.type, "id" to r.id, "state" to if (r.isShow) null else "watchlist")) }
                    session.noteWatched()
                    sent.onSuccess { session.refreshListMembership() }.onFailure { added = false; session.handle(it); snackbar.say("Couldn't add it: ${it.friendly}") }
                }
            }, contentAlignment = Alignment.Center) {
            Icon(if (added) Icons.Filled.Check else Icons.Filled.Add, if (added) "On your watchlist" else "Add ${r.displayTitle} to your watchlist", tint = if (added) C.brass else C.brassOnFill, modifier = Modifier.size(17.dp))
        }
    }
}
