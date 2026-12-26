package dev.kadenthompson.marquee.features.show

import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.EditNote
import androidx.compose.material.icons.filled.PhotoLibrary
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.StopCircle
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SelectableDates
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.CastStrip
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.ChipRow
import dev.kadenthompson.marquee.design.DetailSection
import dev.kadenthompson.marquee.design.ErrorState
import dev.kadenthompson.marquee.design.ExpandableText
import dev.kadenthompson.marquee.design.Facts
import dev.kadenthompson.marquee.design.FoldSpread
import dev.kadenthompson.marquee.design.LoadingList
import dev.kadenthompson.marquee.design.MQ
import dev.kadenthompson.marquee.design.MQTime
import dev.kadenthompson.marquee.design.Poster
import dev.kadenthompson.marquee.design.PrimaryButton
import dev.kadenthompson.marquee.design.RatingChip
import dev.kadenthompson.marquee.design.ScreenScaffold
import dev.kadenthompson.marquee.design.StaleFooter
import dev.kadenthompson.marquee.design.StarRating
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.design.named
import dev.kadenthompson.marquee.design.rememberPastTitle
import dev.kadenthompson.marquee.features.common.ProgressBar
import dev.kadenthompson.marquee.features.detail.AddToListChip
import dev.kadenthompson.marquee.features.detail.AheadDialog
import dev.kadenthompson.marquee.features.detail.ArtworkGallery
import dev.kadenthompson.marquee.features.detail.BackdropWash
import dev.kadenthompson.marquee.features.detail.FavoriteChip
import dev.kadenthompson.marquee.features.detail.LinkChip
import dev.kadenthompson.marquee.features.detail.RatingsPanel
import dev.kadenthompson.marquee.features.detail.ReviewsSection
import dev.kadenthompson.marquee.features.detail.ShareChip
import dev.kadenthompson.marquee.features.detail.WhereToWatch
import dev.kadenthompson.marquee.features.detail.mqFieldColors
import dev.kadenthompson.marquee.features.requests.RequestButton
import dev.kadenthompson.marquee.features.requests.SeasonRequestPill
import dev.kadenthompson.marquee.features.requests.SeasonRequestSheet
import dev.kadenthompson.marquee.features.requests.rememberRequestTracker
import dev.kadenthompson.marquee.model.EpisodeRow
import dev.kadenthompson.marquee.model.MarkResponse
import dev.kadenthompson.marquee.model.RequestState
import dev.kadenthompson.marquee.model.SeasonBlock
import dev.kadenthompson.marquee.model.SeasonRequestState
import dev.kadenthompson.marquee.model.ShowDetail
import dev.kadenthompson.marquee.model.ShowRatings
import dev.kadenthompson.marquee.model.WatchProviders
import dev.kadenthompson.marquee.nav.EpisodeRoute
import dev.kadenthompson.marquee.nav.LocalNav
import dev.kadenthompson.marquee.nav.PersonRoute
import dev.kadenthompson.marquee.nav.closePage
import dev.kadenthompson.marquee.nav.push
import dev.kadenthompson.marquee.net.body
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.session.LocalSnackbar
import dev.kadenthompson.marquee.session.rememberRemote
import dev.kadenthompson.marquee.session.say
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import java.util.Locale
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonNull

@Composable
fun ShowScreen(showId: Int) {
    val session = LocalSession.current
    val nav = LocalNav.current
    // The app's scope: a mark still finishes, and Home still hears about it, if you go straight back.
    val scope = session.scope
    val snackbar = LocalSnackbar.current
    val scroll = rememberScrollState()
    val today = remember { MQTime.today() }
    val data = rememberRemote<ShowDetail>("show-$showId", true) { it.get("show/$showId") }
    var ratings by remember { mutableStateOf<ShowRatings?>(null) }
    var providers by remember { mutableStateOf<WatchProviders?>(null) }
    val requests = rememberRequestTracker("show", showId)
    val request = requests.status
    var openSeason by rememberSaveable { mutableStateOf<Int?>(null) }
    var seasonChosen by rememberSaveable { mutableStateOf(false) }
    var gallery by remember { mutableStateOf(false) }
    var requestSheet by remember { mutableStateOf(false) }
    var confirmRemove by remember { mutableStateOf(false) }
    var episodeEditor by remember { mutableStateOf(false) }
    var ahead by remember { mutableStateOf<Pair<EpisodeRow, Int>?>(null) }
    var dateFor by remember { mutableStateOf<EpisodeRow?>(null) }

    LaunchedEffect(showId) {
        val c = session.client ?: return@LaunchedEffect
        launch { ratings = runCatching { c.get<ShowRatings>("show/$showId/ratings") }.getOrNull() }
        launch { providers = runCatching { c.get<WatchProviders>("watch_providers/show/$showId") }.getOrNull() }
    }

    val d = remember(data.value) { data.value?.let { it.copy(seasons = it.seasons.filter { s -> s.episodes.isNotEmpty() }) } }
    val watchable = remember(d) { d?.seasons?.flatMap { it.episodes }?.filter { it.season > 0 && it.hasAired(today) }?.sortedWith(compareBy({ it.season }, { it.number })) ?: emptyList() }
    val anyWatched = remember(d) { d?.seasons?.any { b -> b.episodes.any { it.watched } } == true }
    val watchedCount = watchable.count { it.watched }
    val total = watchable.size
    val complete = total > 0 && watchedCount == total
    val nextEp = watchable.firstOrNull { !it.watched }
    LaunchedEffect(d != null) { if (d != null && !seasonChosen) { seasonChosen = true; openSeason = nextEp?.season ?: d.seasons.lastOrNull()?.season } }

    fun marked(sd: ShowDetail, season: Int, number: Int, watched: Boolean, through: Boolean) =
        sd.copy(seasons = sd.seasons.map { b -> b.copy(episodes = b.episodes.map { e ->
            val target = e.season == season && e.number == number
            val earlier = through && watched && e.season > 0 && e.hasAired(today) && (e.season < season || (e.season == season && e.number < number))
            if (target || earlier) e.copy(watched = watched, watchedAt = if (watched) e.watchedAt ?: MQTime.stamp() else null) else e
        }) })
    // Reload first: the message waits its turn on screen, and the page shouldn't wait with it.
    suspend fun failed(ex: Exception) { session.handle(ex); data.refresh(); snackbar.say("Couldn't save: ${ex.friendly}") }

    fun mark(e: EpisodeRow, watched: Boolean, through: Boolean = false) = scope.launch {
        val c = session.client ?: return@launch
        try {
            val r: MarkResponse = data.attempt({ marked(it, e.season, e.number, watched, through) }) {
                c.post("show/$showId/watch", body("season" to e.season, "number" to e.number,
                    "unwatch" to if (watched) null else true, "previous" to if (through) true else null))
            }
            session.enqueue(r.celebrate); session.noteWatched()
        } catch (ex: Exception) { failed(ex) }
    }

    fun tick(e: EpisodeRow, watched: Boolean) {
        if (watched && e.season > 0) {
            val behind = watchable.count { !it.watched && (it.season < e.season || (it.season == e.season && it.number < e.number)) }
            if (behind > 0) { ahead = e to behind; return }
        }
        mark(e, watched)
    }

    fun markSeason(season: Int, watched: Boolean) = scope.launch {
        val c = session.client ?: return@launch
        try {
            val r: MarkResponse = data.attempt({ sd -> sd.copy(seasons = sd.seasons.map { b -> if (b.season != season) b else b.copy(episodes = b.episodes.map { e ->
                if (watched && !e.hasAired(today)) e else e.copy(watched = watched, watchedAt = if (watched) e.watchedAt ?: MQTime.stamp() else null) }) }) }) {
                c.post("show/$showId/season/$season/watch", body("unwatch" to if (watched) null else true))
            }
            session.enqueue(r.celebrate); session.noteWatched()
        } catch (ex: Exception) { failed(ex) }
    }

    fun follow(vararg pairs: Pair<String, Any?>, after: () -> Unit = {}, change: (ShowDetail) -> ShowDetail) = scope.launch {
        val c = session.client ?: return@launch
        try { data.attempt(change) { c.send("show/$showId/follow", body(*pairs)) }; session.noteWatched(); after() } catch (ex: Exception) { failed(ex) }
    }

    ScreenScaffold(d?.displayTitle ?: "", { nav.popBackStack() }, refreshing = data.refreshing, onRefresh = { data.refresh() },
        titleShown = if (d == null) ({ true }) else rememberPastTitle(scroll)) { pad ->
        when {
            d != null -> Box(Modifier.fillMaxSize()) {
                BackdropWash(d.backdrop, scroll)
                FoldSpread(contentPadding = PaddingValues(top = pad.calculateTopPadding()), scroll = scroll, leading = {
                    Column(Modifier.padding(horizontal = MQ.gutter).padding(top = 12.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                        Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                            Box(Modifier.width(118.dp).clip(RoundedCornerShape(14.dp)).clickable(role = Role.Button) { gallery = true }) {
                                Poster(d.poster, Modifier.fillMaxWidth(), radius = 14.dp, contentDescription = "${d.displayTitle} poster. Opens the artwork gallery.")
                                Row(Modifier.align(Alignment.BottomCenter).fillMaxWidth().background(Color.Black.copy(alpha = 0.55f)).padding(vertical = 5.dp),
                                    horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically) {
                                    Icon(Icons.Filled.PhotoLibrary, null, tint = Color.White, modifier = Modifier.size(11.dp))
                                    Text(" Artwork", style = T.body(10.5f, 700), color = Color.White)
                                }
                            }
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                                Text(d.displayTitle, style = T.title, color = C.ink)
                                d.info?.tagline?.takeIf { it.isNotEmpty() }?.let { Text(it, style = T.caption.copy(fontStyle = FontStyle.Italic), color = C.inkMuted, maxLines = 2) }
                                val info = d.info
                                val sc = info?.seasonCount; val ec = info?.episodeCount
                                Facts(
                                    listOfNotNull(years(d), "Ended".takeIf { d.isEnded }, info?.contentRating?.takeIf { it.isNotEmpty() }).joinToString(", "),
                                    d.genreList.joinToString(", "),
                                    if (sc != null && ec != null) "$sc season${if (sc == 1) "" else "s"}, $ec episode${if (ec == 1) "" else "s"}" else null,
                                    (info?.networks.orEmpty() + listOfNotNull(info?.origin?.takeIf { it.isNotEmpty() }?.let { Locale("", it).displayCountry })).joinToString(", "),
                                    info?.createdBy?.takeIf { it.isNotEmpty() }?.let { "Created by ${it.joinToString(", ")}" },
                                )
                                RatingChip(info?.imdb, info?.vote)
                                if (d.isFollowed) StarRating(d.rating) { v ->
                                    follow("rating" to (v ?: JsonNull)) { it.copy(rating = v) }
                                }
                            }
                        }
                        if (total > 0) Column(Modifier.widthIn(max = 360.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            ProgressBar(watchedCount.toFloat() / total, height = 9.dp,
                                tint = if (d.isArchived) "stopped" else if (complete && d.isEnded) "complete" else "brass")
                            Text(if (complete) "All $total watched" else "$watchedCount of $total watched", style = T.body(12.5f, 600), color = C.inkSoft)
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.Top) {
                            WatchlistControl(d, anyWatched,
                                onFollow = { follow(after = { data.refresh() }) { it.copy(followed = true) } },
                                onResume = { follow("archived" to false) { it.copy(archived = false) } },
                                onUnlist = { follow("unfollow" to true, "if_unwatched" to true) { it.copy(followed = false, archived = false) } },
                                onStop = { follow("archived" to true) { it.copy(archived = true) } })
                            if (session.requestConfig?.enabled == true) request?.let { RequestButton(it) { requestSheet = true } }
                        }
                        ChipRow {
                            FavoriteChip("show", showId)
                            AddToListChip("show", showId, d.displayTitle)
                            ShareChip("show/$showId")
                            if (session.me?.isAdmin == true) ChipButton("Add episodes", Icons.Filled.EditNote) { episodeEditor = true }
                            d.info?.imdbId?.takeIf { it.isNotEmpty() }?.let { LinkChip("IMDb", "https://www.imdb.com/title/$it/") }
                            // With nothing watched, the watchlist chip above already takes it off.
                            if (d.isFollowed && (anyWatched || d.isArchived)) ChipButton("Remove", Icons.Filled.Delete, destructive = true) { confirmRemove = true }
                        }
                    }
                    d.info?.overview?.takeIf { it.isNotEmpty() }?.let { Box(Modifier.padding(horizontal = MQ.gutter)) { ExpandableText(it) } }
                    if (watchedCount > 0 && nextEp != null) NextUpCard(nextEp, d.info?.seasonPosters?.get(nextEp.season.toString()) ?: d.poster,
                        onOpen = { nav.push(EpisodeRoute(showId, nextEp.season, nextEp.number)) }) { tick(nextEp, true) }
                    WhereToWatch(providers, request?.state == RequestState.AVAILABLE)
                    d.info?.cast?.takeIf { it.isNotEmpty() }?.let { DetailSection("Cast") { CastStrip(it) { id -> nav.push(PersonRoute(id)) } } }
                }, trailing = {
                    ratings?.takeIf { it.episodes.size >= 4 }?.let { RatingsPanel(it) }
                    Column(Modifier.padding(horizontal = MQ.gutter), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        d.seasons.forEach { b ->
                            SeasonBlockView(b, d.info?.seasonName(b.season) ?: "Season ${b.season}", openSeason == b.season,
                                request?.seasons?.firstOrNull { it.number == b.season }, today,
                                onToggle = { openSeason = if (openSeason == b.season) null else b.season },
                                onMarkAll = { markSeason(b.season, it) },
                                onTick = { e -> tick(e, !e.watched) },
                                onOpen = { e -> nav.push(EpisodeRoute(showId, e.season, e.number)) },
                                onLongPress = { e -> if (e.watched) dateFor = e })
                        }
                    }
                    ReviewsSection("show", showId.toLong(), complete)
                    StaleFooter(data.stale && !data.loading)
                })
            }
            data.error != null -> Box(Modifier.padding(pad)) { ErrorState(data.error!!) { data.refresh() } }
            else -> Box(Modifier.padding(pad)) { LoadingList() }
        }
    }

    if (gallery) ArtworkGallery("show", showId, d?.displayTitle ?: "", onDismiss = { gallery = false })
    if (requestSheet) request?.let { st ->
        SeasonRequestSheet(showId, st, onDismiss = { requestSheet = false }) { requests.refreshAfterChange() }
    }
    if (confirmRemove) AlertDialog(onDismissRequest = { confirmRemove = false }, containerColor = C.panelRaised,
        title = { Text("Remove ${d?.displayTitle}?", style = T.headline, color = C.ink) },
        text = { Text("This removes the show from your shows and deletes every episode you've marked watched.", style = T.body, color = C.inkSoft) },
        confirmButton = { TextButton({ confirmRemove = false; val page = nav.currentBackStackEntry; follow("unfollow" to true, after = { nav.closePage(page) }) { it } }) { Text("Remove and delete watch history", color = C.velvet) } },
        dismissButton = { TextButton({ confirmRemove = false }) { Text("Cancel", color = C.brass) } })
    ahead?.let { (e, behind) ->
        AheadDialog(behind, onDismiss = { ahead = null }, onAll = { mark(e, true, through = true) }, onJustThis = { mark(e, true) })
    }
    dateFor?.let { e ->
        val initial = MQTime.date(e.watchedAt)?.atStartOfDay()?.toInstant(ZoneOffset.UTC)?.toEpochMilli()
        val state = rememberDatePickerState(initialSelectedDateMillis = initial, selectableDates = UpToToday)
        DatePickerDialog(onDismissRequest = { dateFor = null }, confirmButton = {
            TextButton({
                val ms = state.selectedDateMillis
                dateFor = null
                if (ms != null) {
                    val day = Instant.ofEpochMilli(ms).atZone(ZoneOffset.UTC).toLocalDate()
                    val time = e.watchedAt?.takeIf { it.length >= 19 }?.substring(10, 19) ?: "T20:00:00"
                    val stamp = "$day$time"
                    scope.launch {
                        try {
                            data.attempt({ sd -> sd.copy(seasons = sd.seasons.map { b -> b.copy(episodes = b.episodes.map { x -> if (x.key == e.key) x.copy(watchedAt = stamp) else x }) }) }) {
                                session.client?.send("show/$showId/watch", body("season" to e.season, "number" to e.number, "set_date" to stamp))
                            }
                        }
                        catch (ex: Exception) { failed(ex) }
                    }
                }
            }) { Text("Save", color = C.brass) }
        }, dismissButton = { TextButton({ dateFor = null }) { Text("Cancel", color = C.inkSoft) } }) { DatePicker(state, title = { Text("  ${e.code} watched on", style = T.headline, color = C.ink) }) }
    }
    if (episodeEditor) CustomEpisodesSheet(showId, d?.seasons?.lastOrNull()?.season ?: 1, onDismiss = { episodeEditor = false }) { data.refresh() }
}

/** "2021–", "2014–2019". */
private fun years(d: ShowDetail): String? {
    val first = d.info?.firstAir?.take(4)?.takeIf { it.isNotEmpty() } ?: return d.year?.toString()
    val last = d.info.lastAir?.take(4)
    return if (d.status == "Returning Series") "$first–" else if (last.isNullOrEmpty() || last == first) first else "$first–$last"
}

/** You can't have watched it tomorrow. */
private object UpToToday : SelectableDates {
    override fun isSelectableDate(utcTimeMillis: Long) = !Instant.ofEpochMilli(utcTimeMillis).atZone(ZoneOffset.UTC).toLocalDate().isAfter(LocalDate.now())
    override fun isSelectableYear(year: Int) = year <= LocalDate.now().year
}

/** Add to watchlist → On your watchlist → Watching ▾ (Stop lives in the menu) → Resume watching. */
@Composable
private fun WatchlistControl(d: ShowDetail, anyWatched: Boolean, onFollow: () -> Unit, onResume: () -> Unit, onUnlist: () -> Unit, onStop: () -> Unit) {
    when {
        !d.isFollowed -> PrimaryButton("Add to watchlist", onFollow, icon = Icons.Filled.Add, fill = false)
        d.isArchived -> PrimaryButton("Resume watching", onResume, icon = Icons.Filled.PlayArrow, fill = false)
        // Tapping this takes the show off, history and all, so it's only offered while there's none.
        !anyWatched -> ChipButton("On your watchlist", Icons.Filled.Check, on = true, onClick = onUnlist)
        else -> Box {
            var menu by remember { mutableStateOf(false) }
            ChipButton("Watching", Icons.Filled.ArrowDropDown, on = true) { menu = true }
            DropdownMenu(menu, { menu = false }, containerColor = C.panelRaised) {
                DropdownMenuItem({ Text("Stop watching", color = C.velvet) }, { menu = false; onStop() }, leadingIcon = { Icon(Icons.Filled.StopCircle, null, tint = C.velvet) })
            }
        }
    }
}

@Composable
private fun NextUpCard(e: EpisodeRow, art: String?, onOpen: () -> Unit, onMark: () -> Unit) {
    val haptic = LocalHapticFeedback.current
    DetailSection("Up next") {
        Row(Modifier.padding(horizontal = MQ.gutter).fillMaxWidth().mqPanel(16.dp).clickable(onClick = onOpen).padding(12.dp),
            verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            if (e.still != null) dev.kadenthompson.marquee.design.Still(e.still, Modifier.width(110.dp)) else Poster(art, Modifier.width(48.dp), radius = 7.dp)
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(e.code, style = T.label, color = C.brass)
                Text(e.displayTitle, style = T.body(14.5f, 700), color = C.ink, maxLines = 2, overflow = TextOverflow.Ellipsis)
                listOfNotNull(e.runtime?.let { "$it min" }, e.airDate?.let { MQTime.medium(it) }).joinToString(", ").takeIf { it.isNotEmpty() }?.let { Text(it, style = T.caption, color = C.inkMuted) }
            }
            Box(Modifier.size(42.dp).clip(CircleShape).background(C.brassFill).clickable(role = Role.Button) { haptic.performHapticFeedback(HapticFeedbackType.Confirm); onMark() }, contentAlignment = Alignment.Center) {
                Icon(Icons.Filled.Check, "Mark ${e.code} watched", tint = C.brassOnFill)
            }
        }
    }
}

@Composable
private fun SeasonBlockView(
    b: SeasonBlock, name: String, open: Boolean, req: SeasonRequestState?, today: String,
    onToggle: () -> Unit, onMarkAll: (Boolean) -> Unit, onTick: (EpisodeRow) -> Unit, onOpen: (EpisodeRow) -> Unit, onLongPress: (EpisodeRow) -> Unit,
) {
    val rot by animateFloatAsState(if (open) 90f else 0f, label = "r")
    Column(Modifier.fillMaxWidth().mqPanel().animateContentSize()) {
        Column(Modifier.fillMaxWidth().semantics { stateDescription = if (open) "Open" else "Closed" }.clickable(role = Role.Button, onClick = onToggle).padding(horizontal = 14.dp, vertical = 13.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(11.dp)) {
                Icon(Icons.Filled.ChevronRight, null, tint = C.inkMuted, modifier = Modifier.size(16.dp).rotate(rot))
                Text(name, style = T.body(14.5f, 700), color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
                Text("${b.watchedCount} of ${b.episodes.size}", style = T.caption.copy(fontFeatureSettings = "tnum"), color = C.inkMuted)
                // Counted on what's aired: with a season still running, "Mark all" would have nothing left to do.
                val canMark = b.episodes.any { !it.watched && it.hasAired(today) }
                if (canMark || b.watchedCount > 0) Text(if (canMark) "Mark all" else "Unmark all", style = T.body(12f, 600), color = C.brass,
                    modifier = Modifier.clip(CircleShape).background(C.brassSoft).named("${if (canMark) "Mark" else "Unmark"} all of $name").clickable(role = Role.Button) { onMarkAll(canMark) }.padding(horizontal = 12.dp, vertical = 6.dp))
            }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                ProgressBar(if (b.episodes.isNotEmpty()) b.watchedCount.toFloat() / b.episodes.size else 0f, Modifier.weight(1f))
                if (req != null && req.state != RequestState.NONE) SeasonRequestPill(req)
            }
        }
        if (open) {
            HorizontalDivider(color = C.hairline)
            b.episodes.forEachIndexed { i, e ->
                val future = !e.hasAired(today)
                Row(
                    Modifier.fillMaxWidth().alpha(if (future) 0.45f else 1f)
                        .combinedClickable(onClick = { onOpen(e) }, onLongClick = { onLongPress(e) }, onLongClickLabel = if (e.watched) "Change when you watched it" else null)
                        .padding(horizontal = 12.dp, vertical = 9.dp),
                    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Text("${e.number}", style = T.numeric, color = if (e.watched) C.brass else C.inkMuted, modifier = Modifier.width(28.dp), textAlign = androidx.compose.ui.text.style.TextAlign.End)
                    Column(Modifier.weight(1f)) {
                        Text(e.displayTitle, style = T.body(14f), color = if (e.watched) C.inkMuted else C.ink, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        if (e.watched && e.watchedAt != null) Text("Watched ${MQTime.medium(e.watchedAt)}", style = T.caption, color = C.inkMuted)
                    }
                    e.airDate?.takeIf { it.isNotEmpty() }?.let { Text(MQTime.short(it), style = T.body(11.5f), color = C.inkMuted, maxLines = 1) }
                    TickButton(e.watched, "Mark ${e.code} ${if (e.watched) "unwatched" else "watched"}") { onTick(e) }
                }
                if (i < b.episodes.lastIndex) HorizontalDivider(Modifier.padding(start = 46.dp), color = C.hairline.copy(alpha = 0.6f))
            }
        }
    }
}

@Composable
fun TickButton(on: Boolean, label: String, onClick: () -> Unit) {
    val haptic = LocalHapticFeedback.current
    Box(
        Modifier.size(32.dp).clip(CircleShape).background(if (on) C.brassFill else C.panelRaised)
            .toggleable(on, role = Role.Checkbox) { haptic.performHapticFeedback(if (on) HapticFeedbackType.ToggleOff else HapticFeedbackType.ToggleOn); onClick() },
        contentAlignment = Alignment.Center,
    ) { Icon(Icons.Filled.Check, label, tint = if (on) C.brassOnFill else C.hairlineBold, modifier = Modifier.size(18.dp)) }
}

/** Admin: add placeholder episodes TMDB doesn't have. */
@Composable
private fun CustomEpisodesSheet(showId: Int, defaultSeason: Int, onDismiss: () -> Unit, onDone: () -> Unit) {
    val session = LocalSession.current
    val scope = session.scope
    var season by remember { mutableStateOf(defaultSeason.toString()) }
    var count by remember { mutableStateOf("1") }
    var titles by remember { mutableStateOf("") }
    var air by remember { mutableStateOf(LocalDate.now().toString()) }
    var error by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding().imePadding().verticalScroll(rememberScrollState()).padding(horizontal = MQ.gutter, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Add episodes", style = T.headline, color = C.ink)
            Text("For episodes missing from the listing.", style = T.caption, color = C.inkMuted)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(season, { season = it.filter(Char::isDigit) }, Modifier.weight(1f), label = { Text("Season") }, singleLine = true, colors = mqFieldColors())
                OutlinedTextField(count, { count = it.filter(Char::isDigit) }, Modifier.weight(1f), label = { Text("How many") }, singleLine = true, colors = mqFieldColors())
            }
            OutlinedTextField(titles, { titles = it }, Modifier.fillMaxWidth(), label = { Text("Titles, one per line (optional)") }, colors = mqFieldColors())
            OutlinedTextField(air, { air = it }, Modifier.fillMaxWidth(), label = { Text("Air date (YYYY-MM-DD)") }, singleLine = true, colors = mqFieldColors())
            error?.let { Text(it, style = T.caption, color = C.velvet) }
            val seasonNumber = season.toIntOrNull()
            // 0 tells the server to add one episode per title.
            val howMany = count.toIntOrNull() ?: 0
            PrimaryButton("Add episodes", {
                if (runCatching { LocalDate.parse(air.trim()) }.isFailure) error = "Write the date like ${LocalDate.now()}."
                else scope.launch {
                    busy = true
                    try {
                        session.client?.send("show/$showId/episodes/custom", body("season" to seasonNumber, "count" to howMany, "titles" to titles, "air_date" to air.trim()))
                        onDone(); onDismiss()
                    } catch (e: Exception) { error = e.friendly } finally { busy = false }
                }
            }, enabled = seasonNumber != null && (howMany > 0 || titles.isNotBlank()), busy = busy)
            Spacer(Modifier.height(8.dp))
        }
    }
}
