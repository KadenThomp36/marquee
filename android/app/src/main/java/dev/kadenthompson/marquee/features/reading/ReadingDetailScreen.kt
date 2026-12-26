package dev.kadenthompson.marquee.features.reading

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ShowChart
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.AutoStories
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.MoreHoriz
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material.icons.filled.SwapHoriz
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.onClick
import androidx.compose.ui.semantics.role
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.kadenthompson.marquee.design.Avatar
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.ChipRow
import dev.kadenthompson.marquee.design.ErrorState
import dev.kadenthompson.marquee.design.ExpandableText
import dev.kadenthompson.marquee.design.Facts
import dev.kadenthompson.marquee.design.FoldSpread
import dev.kadenthompson.marquee.design.Label
import dev.kadenthompson.marquee.design.LoadingList
import dev.kadenthompson.marquee.design.MQ
import dev.kadenthompson.marquee.design.MQTime
import dev.kadenthompson.marquee.design.Poster
import dev.kadenthompson.marquee.design.PrimaryButton
import dev.kadenthompson.marquee.design.Score
import dev.kadenthompson.marquee.design.ScreenScaffold
import dev.kadenthompson.marquee.design.SectionHeader
import dev.kadenthompson.marquee.design.Segmented
import dev.kadenthompson.marquee.design.StarRating
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.design.rememberPastTitle
import dev.kadenthompson.marquee.features.common.ProgressBar
import dev.kadenthompson.marquee.features.detail.BackdropWash
import dev.kadenthompson.marquee.features.detail.LinkChip
import dev.kadenthompson.marquee.features.detail.ReviewsSection
import dev.kadenthompson.marquee.features.detail.mqFieldColors
import dev.kadenthompson.marquee.features.requests.ErrorLine
import dev.kadenthompson.marquee.features.requests.SheetTitle
import dev.kadenthompson.marquee.model.ActiveSession
import dev.kadenthompson.marquee.model.ActiveSessionsResponse
import dev.kadenthompson.marquee.model.BookMatchesResponse
import dev.kadenthompson.marquee.model.BookSearchResult
import dev.kadenthompson.marquee.model.ProgressMode
import dev.kadenthompson.marquee.model.ReadingDetail
import dev.kadenthompson.marquee.model.ReadingKind
import dev.kadenthompson.marquee.model.ReadingSession
import dev.kadenthompson.marquee.model.ReadingState
import dev.kadenthompson.marquee.model.ReadingStateRow
import dev.kadenthompson.marquee.model.RecentFolio
import dev.kadenthompson.marquee.model.SeriesPosition
import dev.kadenthompson.marquee.model.StoryEndResponse
import dev.kadenthompson.marquee.model.storyEndSource
import dev.kadenthompson.marquee.nav.BookBrowseRoute
import dev.kadenthompson.marquee.nav.BookStatsRoute
import dev.kadenthompson.marquee.nav.LocalNav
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
import kotlin.math.roundToInt
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.withLock
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject

/** A book or manga: shelf state, progress, sessions, the log, household, reviews. */
@Composable
fun ReadingDetailScreen(kindKey: String, itemId: Int, preview: Boolean) {
    val session = LocalSession.current
    val nav = LocalNav.current
    val scope = session.scope
    val scroll = rememberScrollState()
    val snackbar = LocalSnackbar.current
    val kind = ReadingKind.of(kindKey)
    val path = if (preview) "book/hc/$itemId" else "${kind.path}/$itemId"
    val data = rememberRemote<ReadingDetail>("rd-$path") { it.get(path) }
    var live by remember { mutableStateOf<ActiveSession?>(null) }
    var target by remember { mutableStateOf<ProgressTarget?>(null) }
    var editing by remember { mutableStateOf<ReadingSession?>(null) }
    var matches by remember { mutableStateOf(false) }
    var confirmFinish by remember { mutableStateOf(false) }
    var confirmRemove by remember { mutableStateOf(false) }
    var datePick by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    var editEnd by remember { mutableStateOf(false) }

    val d = data.value
    val item = d?.item
    val st = d?.state
    // The finish line: where a book's story ends (short of its printed pages when there's back
    // matter); `printed` is the length as printed, for the chip and for editing sittings.
    val total = if (kind == ReadingKind.BOOK) item?.end else item?.chapters
    val printed = if (kind == ReadingKind.BOOK) item?.pages else item?.chapters
    val mode = st?.mode ?: if (kind == ReadingKind.MANGA) ProgressMode.CHAPTERS else ProgressMode.PAGES
    val id = item?.id

    suspend fun loadLive() {
        if (d?.tracked != true || id == null) { live = null; return }
        runCatching { session.client?.get<ActiveSessionsResponse>("reading/active") }.getOrNull()?.let { r -> live = r.sessions.firstOrNull { it.kind == kind.path && it.itemId == id } }
    }
    LaunchedEffect(d?.tracked, id) { loadLive() }

    fun reload() = scope.launch { data.load(); loadLive(); session.noteReading() }
    val waiting = remember { intArrayOf(0) }
    /** Shows the change at once and sends it. The server's own version is only read back after the last of a run of taps. */
    fun save(b: JsonObject, change: (ReadingStateRow) -> ReadingStateRow = { it }) = scope.launch {
        val i = id ?: return@launch
        waiting[0]++
        val failure = runCatching {
            data.attempt({ it.copy(state = it.state?.let(change)) }) { session.progressWrites.withLock { session.client?.send("${kind.path}/$i/state", b) } }
        }.exceptionOrNull()
        if (--waiting[0] == 0) reload()
        if (failure != null) { session.handle(failure); snackbar.say("Couldn't save: ${failure.friendly}") }
    }
    fun setState(s: ReadingState) = if (s == ReadingState.FINISHED && total != null) save(body("state" to s.key, "progress" to total)) { it.copy(state = s.key, progress = total) }
        else save(body("state" to s.key)) { it.copy(state = s.key) }
    fun requestState(s: ReadingState) {
        if (s == st?.readingState) return
        if (s == ReadingState.FINISHED && total != null && (st?.progress ?: 0) < total) { confirmFinish = true; return }
        setState(s)
    }
    fun openProgress() {
        val it = item ?: return; val i = it.id ?: return
        val titles = if (kind == ReadingKind.BOOK && !it.toc.isNullOrEmpty()) it.toc.mapIndexed { n, t -> n + 1 to t }.toMap()
        else it.chlist?.associate { c -> c.number to c.displayTitle } ?: emptyMap()
        target = ProgressTarget(kind, i, it.displayTitle, st?.progress ?: 0, it.pages, it.chapters, st?.mode, live, titles, storyEnd = it.storyEnd)
    }
    fun step(delta: Int) {
        val cur = data.value?.state?.progress ?: 0   // not `st`, which is a frame behind on quick taps
        val next = when {
            mode == ProgressMode.PCT -> (cur + delta * maxOf(1, (total ?: 100) / 100))
            mode == ProgressMode.CHAPTERS && kind == ReadingKind.BOOK && item?.pages != null && (item.chapters ?: 0) > 0 -> {
                val pages = item.pages; val ch = item.chapters!!
                val nc = maxOf(0, (cur.toDouble() / pages * ch).roundToInt() + delta)
                minOf(pages, (minOf(ch, nc).toDouble() / ch * pages).roundToInt())
            }
            else -> cur + delta
        }.coerceIn(0, total ?: Int.MAX_VALUE)
        if (next != cur) save(body("progress" to next)) { it.copy(progress = next) }
    }
    fun add(s: ReadingState) = scope.launch {
        val it = item ?: return@launch
        val c = session.client ?: return@launch
        runCatching {
            if (kind == ReadingKind.MANGA) c.send("manga/add", body("id" to it.id, "state" to s.key))
            else if (it.hcId != null) c.send("books/add", bookAddBody(BookSearchResult(it.hcId, it.title, it.author, it.year, it.pages, it.cover, it.series, it.seriesPos, it.communityRating, null, it.genres, it.desc, it.slug), s))
            // older Open Library books that never matched on Hardcover are known by their olid
            else c.send("books/add", body("olid" to it.olid, "title" to it.title, "author" to it.author, "state" to s.key))
        }.onFailure { session.handle(it); snackbar.say("Couldn't add it: ${it.friendly}") }
        reload()
    }

    ScreenScaffold(item?.displayTitle ?: if (kind == ReadingKind.BOOK) "Book" else "Manga", { nav.popBackStack() }, refreshing = data.refreshing, onRefresh = { data.refresh(); scope.launch { loadLive() } },
        titleShown = if (item == null) ({ true }) else rememberPastTitle(scroll)) { pad ->
        when {
            d != null && item != null -> Box(Modifier.fillMaxSize()) {
                BackdropWash(item.cover, scroll, alpha = 0.22f)
                FoldSpread(contentPadding = PaddingValues(top = pad.calculateTopPadding()), spacing = 20.dp, scroll = scroll, leading = {
                    Column(Modifier.padding(horizontal = MQ.gutter).padding(top = 12.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
                        // hero
                        Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                            Poster(item.cover, Modifier.width(116.dp), radius = 12.dp)
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                                Text(item.displayTitle, style = T.title, color = C.ink)
                                if (kind == ReadingKind.BOOK && !item.author.isNullOrEmpty()) FlowRow {
                                    val names = item.author.split(",").map { it.trim() }.filter { it.isNotEmpty() }
                                    names.forEachIndexed { i, n ->
                                        Text(n + if (i < names.lastIndex) ", " else "", style = T.body(14f, 600), color = C.brass,
                                            modifier = Modifier.clickable(role = Role.Button) { nav.push(BookBrowseRoute("author", n)) })
                                    }
                                }
                                if (kind == ReadingKind.BOOK && !item.series.isNullOrEmpty()) Row(
                                    Modifier.clip(RoundedCornerShape(8.dp)).background(C.brassSoft).clickable(role = Role.Button) { nav.push(BookBrowseRoute("series", item.series)) }.padding(horizontal = 9.dp, vertical = 5.dp),
                                    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                                    Text(item.series, style = T.body(12f, 700), color = C.brass, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f, fill = false))
                                    SeriesPosition.label(item.seriesPos)?.let { Text(it, style = T.body(12f, 800), color = C.brassBright) }
                                }
                                Facts(
                                    listOfNotNull(item.origin?.takeIf { kind == ReadingKind.MANGA }?.replaceFirstChar { it.uppercase() }, item.year?.toString(), item.status?.takeIf { kind == ReadingKind.MANGA }).joinToString(", "),
                                    listOfNotNull(printed?.let { "$it ${kind.unit}" }, item.volumes?.let { "$it volumes" }).joinToString(", "),
                                    item.genreList.take(3).joinToString(", "),
                                )
                                (item.communityRating ?: item.score)?.let { Score(it) }
                                if (kind == ReadingKind.BOOK && id != null && !preview) BookRequestControl(id, item.displayTitle, item.cover)
                            }
                        }
                        if (d.tracked) {
                            // shelf
                            val current = st?.readingState
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                val opts = ReadingState.primary + listOfNotNull(current?.takeIf { it in ReadingState.secondary })
                                Segmented(opts.map { it.label }, opts.indexOf(current ?: ReadingState.WANT).coerceAtLeast(0), Modifier.weight(1f)) { requestState(opts[it]) }
                                Box {
                                    var menu by remember { mutableStateOf(false) }
                                    Box(Modifier.size(40.dp).mqPanel(9.dp).clickable(role = Role.Button) { menu = true }, contentAlignment = Alignment.Center) { Icon(Icons.Filled.MoreHoriz, "More shelves", tint = C.inkSoft) }
                                    DropdownMenu(menu, { menu = false }, containerColor = C.panelRaised) {
                                        ReadingState.secondary.forEach { o -> DropdownMenuItem({ Text(o.label) }, { menu = false; requestState(o) }, trailingIcon = { if (o == current) Icon(Icons.Filled.Check, null, tint = C.brass) }) }
                                    }
                                }
                            }
                            if (current == ReadingState.PAUSED) ChipButton("Resume reading", Icons.Filled.PlayArrow, on = true) { requestState(ReadingState.READING) }
                            // progress
                            if (current != ReadingState.WANT) Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                val frac = if ((total ?: 0) > 0) minOf(1f, (st?.progress ?: 0).toFloat() / total!!) else 0f
                                ProgressBar(frac, height = 8.dp)
                                val modes = if (kind == ReadingKind.BOOK) listOfNotNull(ProgressMode.PAGES, ProgressMode.PCT.takeIf { item.pages != null }, ProgressMode.CHAPTERS.takeIf { item.chapters != null && item.pages != null })
                                    else if (total != null) listOf(ProgressMode.CHAPTERS, ProgressMode.PCT) else listOf(ProgressMode.CHAPTERS)
                                if (modes.size > 1) Segmented(modes.map { when (it) { ProgressMode.PCT -> "%"; ProgressMode.CHAPTERS -> "Chapters"; else -> "Pages" } }, modes.indexOf(mode).coerceAtLeast(0)) { val m = modes[it]; save(body("mode" to m)) { row -> row.copy(mode = m) } }
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                    val p = st?.progress ?: 0
                                    val pct = "${(frac * 100).toInt()}%"
                                    val (shown, of) = when {
                                        mode == ProgressMode.PCT && (total ?: 0) > 0 -> pct to "$p of $total ${kind.unit}"
                                        mode == ProgressMode.CHAPTERS && kind == ReadingKind.BOOK && (item.pages ?: 0) > 0 && item.chapters != null ->
                                            "${minOf(item.chapters, (p.toDouble() / item.pages!! * item.chapters).roundToInt())}" to "of ${item.chapters} chapters, $pct"
                                        total == null -> "$p" to kind.unit
                                        else -> "$p" to "of $total ${kind.unit}, $pct"
                                    }
                                    Row(Modifier.weight(1f).clip(RoundedCornerShape(8.dp)).clickable(onClickLabel = "Set your progress", role = Role.Button) { openProgress() }.clearAndSetSemantics { contentDescription = "Progress: $shown $of"; role = Role.Button; onClick("Set your progress") { openProgress(); true } }, horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                                        Text(shown, style = T.body(24f, 700).copy(fontFeatureSettings = "tnum"), color = C.ink, modifier = Modifier.alignByBaseline())
                                        Text(of, style = T.sub, color = C.inkSoft, modifier = Modifier.alignByBaseline())
                                    }
                                    Box(Modifier.size(38.dp).clip(CircleShape).background(C.panelRaised).clickable(role = Role.Button) { step(-1) }, contentAlignment = Alignment.Center) { Icon(Icons.Filled.Remove, "Back one", tint = C.inkSoft) }
                                    Box(Modifier.size(38.dp).clip(CircleShape).background(C.panelRaised).clickable(role = Role.Button) { step(1) }, contentAlignment = Alignment.Center) { Icon(Icons.Filled.Add, "Forward one", tint = C.brass) }
                                }
                                // Folio finds where the story ends in the epub; this is for paper books, or when it got it wrong.
                                if (kind == ReadingKind.BOOK && (item.pages ?: 0) > 0) Row(
                                    Modifier.clickable(role = Role.Button) { editEnd = true }.padding(vertical = 4.dp),
                                    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Text(if (item.storyEnd != null) "Story ends on page ${item.storyEnd}, ${storyEndSource(item.storyEndBy)}" else "Set where the story ends", style = T.sub, color = C.inkMuted)
                                    Icon(Icons.Filled.Edit, "Edit", tint = C.inkMuted, modifier = Modifier.size(14.dp))
                                }
                            }
                            // session
                            val l = live
                            if (l != null) LiveStrip(l) { openProgress() }
                            else PrimaryButton("Start a reading session", {
                                scope.launch {
                                    busy = true
                                    val started = runCatching { session.client?.send("${kind.path}/$id/session/start") }
                                    busy = false; reload()
                                    started.onFailure { session.handle(it); snackbar.say("Couldn't start it: ${it.friendly}") }
                                }
                            }, icon = Icons.Filled.PlayArrow, busy = busy)
                            if (l == null) d.recentFolio?.let { FolioSyncedLine(it) }
                            if (kind == ReadingKind.BOOK && id != null) d.reading?.takeIf { it.minutes > 0 || d.sessions.isNotEmpty() }?.let { r ->
                                Row(Modifier.fillMaxWidth().mqPanel().clickable(role = Role.Button) { nav.push(BookStatsRoute(id)) }.padding(14.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                                    Icon(Icons.AutoMirrored.Filled.ShowChart, null, tint = C.brass)
                                    Column(Modifier.weight(1f)) {
                                        Text("Reading stats", style = T.body(15f, 700), color = C.ink)
                                        Text((if (r.minutes > 0) "${statDuration(r.minutes)} over ${r.sessions} sitting${if (r.sessions == 1) "" else "s"}" else "Pace, calendar and every sitting") +
                                            (r.folio?.takeIf { it > 0 }?.let { ", $it from Folio" } ?: ""), style = T.caption, color = C.inkSoft)
                                    }
                                    Icon(Icons.Filled.ChevronRight, null, tint = C.inkMuted)
                                }
                            }
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Label("My rating", Modifier.weight(1f))
                                StarRating(st?.rating) { v -> save(body("rating" to (v ?: JsonNull))) { it.copy(ratingValue = v?.toDouble()) } }
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                                DateField("Started", st?.startedAt) { datePick = "started_at" }
                                if (current == ReadingState.FINISHED) DateField("Finished", st?.finishedAt) { datePick = "finished_at" }
                            }
                        } else Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            PrimaryButton("Start reading", { add(ReadingState.READING) })
                            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                ChipButton("Want to read", modifier = Modifier.weight(1f)) { add(ReadingState.WANT) }
                                ChipButton("I've read this", modifier = Modifier.weight(1f)) { add(ReadingState.FINISHED) }
                            }
                        }
                    }
                }, trailing = {
                    Column(Modifier.padding(horizontal = MQ.gutter), verticalArrangement = Arrangement.spacedBy(20.dp)) {
                        if (kind == ReadingKind.MANGA && d.tracked && (item.chapters ?: 0) > 0) ChapterList(item.chapters!!, item.chlist?.associate { it.number to it.displayTitle } ?: emptyMap(), st?.progress ?: 0) { n -> save(body("progress" to n)) { it.copy(progress = n) } }
                        item.desc?.takeIf { it.isNotEmpty() }?.let { Column(verticalArrangement = Arrangement.spacedBy(8.dp)) { SectionHeader("About"); ExpandableText(it, 5) } }
                        if (d.sessions.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            SectionHeader("Reading log")
                            Column(Modifier.fillMaxWidth().mqPanel()) {
                                d.sessions.forEachIndexed { i, e ->
                                    Row(Modifier.fillMaxWidth().clickable { editing = e }.padding(horizontal = 12.dp, vertical = 11.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                        Text(MQTime.medium(e.date), style = T.sub, color = C.ink, modifier = Modifier.weight(1f))
                                        Text(logLine(e, total), style = T.caption.copy(fontFeatureSettings = "tnum"), color = C.inkSoft)
                                        if (e.isTimed && e.source != null && e.source != "marquee") e.sourceLabel?.let {
                                            Text(it, style = T.caption, color = if (e.isFolio) C.chartAqua else C.inkMuted)
                                        }
                                    }
                                    if (i < d.sessions.lastIndex) HorizontalDivider(color = C.hairline)
                                }
                            }
                        }
                        if (d.household.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            SectionHeader("Around the house")
                            FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                d.household.forEach { m ->
                                    Row(Modifier.mqPanel().padding(horizontal = 9.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                        Avatar(m.person, 20.dp); Text(m.person.name, style = T.body(12.5f, 700), color = C.ink)
                                        Text(m.stateLabel, style = T.caption, color = C.inkMuted); m.rating?.let { Score(it.toDouble()) }
                                    }
                                }
                            }
                        }
                        ChipRow {
                            if (kind == ReadingKind.BOOK && d.tracked) ChipButton("Wrong book?", Icons.Filled.SwapHoriz) { matches = true }
                            if (kind == ReadingKind.BOOK) (item.slug ?: item.hcId?.toString())?.let { LinkChip("Hardcover", "https://hardcover.app/books/$it") }
                            if (kind == ReadingKind.MANGA && item.id != null) LinkChip("AniList", "https://anilist.co/manga/${item.id}")
                            if (d.tracked) ChipButton("Remove", Icons.Filled.Delete, destructive = true) { confirmRemove = true }
                        }
                    }
                    if (d.tracked && id != null) ReviewsSection(kind.path, id.toLong(), st?.readingState == ReadingState.FINISHED, done = "finished")
                })
            }
            data.error != null -> Box(Modifier.padding(pad)) { ErrorState(data.error!!) { data.refresh() } }
            else -> Box(Modifier.padding(pad)) { LoadingList(3) }
        }
    }

    target?.let { t -> ReadingProgressSheet(t, onDismiss = { target = null }) { reload() } }
    editing?.let { e -> SessionEditorSheet(e, printed, onDismiss = { editing = null }) { reload() } }
    if (editEnd && id != null && item?.pages != null) StoryEndDialog(id, item.pages, item.storyEnd, item.storyEndBy == "you",
        onDismiss = { editEnd = false }) { editEnd = false; reload() }
    if (matches && id != null) RematchSheet(id, onDismiss = { matches = false }) { reload() }
    if (confirmFinish) AlertDialog(onDismissRequest = { confirmFinish = false }, containerColor = C.panelRaised,
        title = { Text("Mark ${item?.displayTitle ?: "this"} finished?", style = T.headline, color = C.ink) },
        text = { Text("This moves your progress to the end and dates the finish today.", style = T.body, color = C.inkSoft) },
        confirmButton = { TextButton({ confirmFinish = false; setState(ReadingState.FINISHED) }) { Text("Mark finished", color = C.brass) } },
        dismissButton = { TextButton({ confirmFinish = false; openProgress() }) { Text("Update progress instead", color = C.inkSoft) } })
    if (confirmRemove) AlertDialog(onDismissRequest = { confirmRemove = false }, containerColor = C.panelRaised,
        title = { Text("Remove ${item?.displayTitle ?: "this"} from your shelf?", style = T.headline, color = C.ink) },
        text = { Text("Your progress, dates and rating go with it${if (live != null) ", and the running session is dropped" else ""}.", style = T.body, color = C.inkSoft) },
        confirmButton = { TextButton({
            confirmRemove = false
            val page = nav.currentBackStackEntry
            scope.launch {
                val removed = runCatching { session.client?.send("${kind.path}/$id/state", body("state" to "none")) }
                session.noteReading()   // even if the screen closed meanwhile: the server may have removed it
                removed.onSuccess { nav.closePage(page) }.onFailure { session.handle(it); snackbar.say("Couldn't remove it: ${it.friendly}") }
            }
        }) { Text("Remove", color = C.velvet) } },
        dismissButton = { TextButton({ confirmRemove = false }) { Text("Cancel", color = C.brass) } })
    datePick?.let { key ->
        val initial = MQTime.date(if (key == "started_at") st?.startedAt else st?.finishedAt)?.atStartOfDay()?.toInstant(ZoneOffset.UTC)?.toEpochMilli() ?: System.currentTimeMillis()
        val ps = rememberDatePickerState(initialSelectedDateMillis = initial)
        DatePickerDialog(onDismissRequest = { datePick = null }, confirmButton = {
            TextButton({ datePick = null; ps.selectedDateMillis?.let { save(body(key to Instant.ofEpochMilli(it).atZone(ZoneOffset.UTC).toLocalDate().toString())) } }) { Text("Save", color = C.brass) }
        }, dismissButton = { TextButton({ datePick = null }) { Text("Cancel", color = C.inkSoft) } }) { DatePicker(ps) }
    }
}

/**
 * Where a book's story ends, before the acknowledgments / notes / index: progress, forecasts and
 * pages read count to it. `POST /api/book/{id}/end`; a finish already on the old end moves with it.
 */
@Composable
private fun StoryEndDialog(id: Int, pages: Int, current: Int?, mine: Boolean, onDismiss: () -> Unit, onSaved: () -> Unit) {
    val session = LocalSession.current
    val scope = session.scope
    var text by remember { mutableStateOf(current?.toString() ?: "") }
    var failure by remember { mutableStateOf<String?>(null) }
    fun send(page: Any) = scope.launch {
        try { session.client?.post<StoryEndResponse>("book/$id/end", body("end_page" to page)); session.noteReading(); onSaved() }
        catch (e: Exception) { failure = e.friendly }
    }
    val n = text.toIntOrNull()
    AlertDialog(onDismissRequest = onDismiss, containerColor = C.panelRaised,
        title = { Text("Where the story ends", style = T.headline, color = C.ink) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("Before any notes, index or preview of the next book. Your progress and finish date count to this page, not page $pages.", style = T.body, color = C.inkSoft)
                OutlinedTextField(text, { text = it.filter(Char::isDigit).take(5) }, singleLine = true, colors = mqFieldColors(),
                    label = { Text("Last page of the story") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                failure?.let { Text(it, style = T.caption, color = C.velvet) }
            }
        },
        confirmButton = { TextButton({ if (n != null && n in 1..pages) send(n) else failure = "Pick a page between 1 and $pages" }) { Text("Save", color = C.brass) } },
        dismissButton = {
            if (mine) TextButton({ send(JsonNull) }) { Text("Clear", color = C.inkSoft) }
            else TextButton(onDismiss) { Text("Cancel", color = C.inkSoft) }
        })
}

fun statDuration(minutes: Int): String = if (minutes < 60) "$minutes min" else "${minutes / 60} h${if (minutes % 60 > 0) " ${minutes % 60} min" else ""}"

private fun logLine(e: ReadingSession, total: Int?): String {
    val parts = mutableListOf<String>()
    if (e.isTimed) parts += "${e.minutes} min"
    if (total == null && e.endFraction != null) { parts += "${((e.startFraction ?: 0.0) * 100).roundToInt()}% to ${(e.endFraction * 100).roundToInt()}%"; return parts.joinToString(", ") }
    parts += if (e.from == e.to) "at ${e.to}" else "${e.from} to ${e.to}"
    return parts.joinToString(", ")
}

@Composable
private fun DateField(label: String, value: String?, onPick: () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Label(label)
        Row(Modifier.mqPanel(9.dp).clickable(role = Role.Button, onClick = onPick).padding(horizontal = 10.dp, vertical = 7.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            Icon(Icons.Filled.CalendarMonth, null, tint = C.brass, modifier = Modifier.size(15.dp))
            Text(value?.let { MQTime.medium(it) } ?: "Add date", style = T.sub, color = if (value != null) C.ink else C.brass)
        }
    }
}

/** "Read on Boox Palma 2 hours ago: 40 min, 14 pages, up to Chapter 19". */
@Composable
fun FolioSyncedLine(r: RecentFolio) {
    val details = listOfNotNull(statDuration(r.minutes), r.pages?.takeIf { it > 0 }?.let { "$it page${if (it == 1) "" else "s"}" }, r.chapter?.let { "up to $it" })
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(11.dp)).background(C.chartAqua.copy(alpha = 0.1f)).padding(horizontal = 12.dp, vertical = 10.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Icon(Icons.Filled.AutoStories, null, tint = C.chartAqua, modifier = Modifier.size(16.dp))
        Text("Read on ${r.device} ${MQTime.relative(r.endedAt)}: ${details.joinToString(", ")}", style = T.sub, color = C.inkSoft)
    }
}

@Composable
private fun ChapterList(count: Int, titles: Map<Int, String>, current: Int, onSet: (Int) -> Unit) {
    var expanded by remember { mutableStateOf(false) }
    val shown = remember(count, current, expanded) {
        if (expanded) (count downTo 1).toList() else (maxOf(1, current - 2)..minOf(count, current + 5)).toList().ifEmpty { (maxOf(1, count - 7)..count).toList() }
    }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            SectionHeader("Chapters", Modifier.weight(1f))
            if (count > 8) Text(if (expanded) "Show fewer" else "Show all $count", style = T.body(12f, 700), color = C.brass, modifier = Modifier.clickable(role = Role.Button) { expanded = !expanded }.padding(vertical = 4.dp))
        }
        // Lazy: a long series runs past a thousand chapters.
        LazyColumn(Modifier.fillMaxWidth().mqPanel().heightIn(max = if (expanded) 420.dp else 600.dp)) {
            itemsIndexed(shown, key = { _, n -> n }) { i, n ->
                val read = n <= current
                Row(Modifier.fillMaxWidth().clickable(onClickLabel = "Set progress to chapter $n") { onSet(n) }.padding(horizontal = 12.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("$n", style = T.numeric, color = if (read) C.brass else C.inkMuted, modifier = Modifier.widthIn(min = 34.dp))
                    Text(titles[n] ?: "Chapter $n", style = T.body(14f), color = if (read) C.inkMuted else C.ink, modifier = Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis)
                    if (read) Icon(Icons.Filled.Check, "Read", tint = C.brass, modifier = Modifier.size(16.dp))
                }
                if (i < shown.lastIndex) HorizontalDivider(color = C.hairline)
            }
        }
    }
}

/** Fix a sitting: date, minutes, where it started and ended, or delete it. */
@Composable
fun SessionEditorSheet(e: ReadingSession, total: Int?, onDismiss: () -> Unit, onSaved: () -> Unit) {
    val session = LocalSession.current
    var busy by remember { mutableStateOf(false) }
    var date by remember { mutableStateOf(e.date.take(10)) }
    var minutes by remember { mutableStateOf(e.minutes.toString()) }
    var from by remember { mutableStateOf(e.from.toString()) }
    var to by remember { mutableStateOf(e.to.toString()) }
    var error by remember { mutableStateOf<String?>(null) }
    var confirmDelete by remember { mutableStateOf(false) }
    fun send(b: JsonObject) = session.scope.launch {
        busy = true; error = null
        try { session.client?.send("reading/session/${e.id}", b); onSaved(); onDismiss() } catch (ex: Exception) { error = ex.friendly } finally { busy = false }
    }
    val numbers = KeyboardOptions(keyboardType = KeyboardType.Number)
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding().imePadding().verticalScroll(rememberScrollState()).padding(horizontal = MQ.gutter).padding(bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Edit sitting", style = T.headline, color = C.ink)
            if (e.isFolio) Text("From ${e.sourceLabel ?: "Folio"}${e.idleMinutes?.takeIf { it > 0 }?.let { ", $it idle min left out" } ?: ""}", style = T.caption, color = C.chartAqua)
            OutlinedTextField(date, { date = it }, Modifier.fillMaxWidth(), label = { Text("Date (YYYY-MM-DD)") }, singleLine = true, colors = mqFieldColors())
            OutlinedTextField(minutes, { minutes = it.filter(Char::isDigit) }, Modifier.fillMaxWidth(), label = { Text("Minutes") }, singleLine = true, keyboardOptions = numbers, colors = mqFieldColors())
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(from, { from = it.filter(Char::isDigit) }, Modifier.weight(1f), label = { Text("From") }, singleLine = true, keyboardOptions = numbers, colors = mqFieldColors())
                OutlinedTextField(to, { to = it.filter(Char::isDigit) }, Modifier.weight(1f), label = { Text("To${total?.let { " (of $it)" } ?: ""}") }, singleLine = true, keyboardOptions = numbers, colors = mqFieldColors())
            }
            error?.let { Text(it, style = T.caption, color = C.velvet) }
            PrimaryButton("Save", { if (runCatching { LocalDate.parse(date.trim()) }.isFailure) error = "Write the date like ${LocalDate.now()}." else send(body("date" to date.trim(), "minutes" to minutes.toIntOrNull(), "from" to from.toIntOrNull(), "to" to to.toIntOrNull())) }, busy = busy)
            ChipButton("Delete sitting", Icons.Filled.Delete, modifier = Modifier.align(Alignment.CenterHorizontally), destructive = true, enabled = !busy) { confirmDelete = true }
        }
    }
    if (confirmDelete) AlertDialog(onDismissRequest = { confirmDelete = false }, containerColor = C.panelRaised,
        title = { Text("Delete this sitting?", style = T.headline, color = C.ink) },
        confirmButton = { TextButton({ confirmDelete = false; send(body("delete" to true)) }) { Text("Delete", color = C.velvet) } },
        dismissButton = { TextButton({ confirmDelete = false }) { Text("Cancel", color = C.brass) } })
}

/** "Wrong book?" — other Hardcover editions, the current one marked. */
@Composable
private fun RematchSheet(bookId: Int, onDismiss: () -> Unit, onDone: () -> Unit) {
    val session = LocalSession.current
    var busy by remember { mutableStateOf(false) }
    var m by remember { mutableStateOf<BookMatchesResponse?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(Unit) { runCatching { session.client!!.get<BookMatchesResponse>("book/$bookId/matches") }.onSuccess { m = it }.onFailure { error = it.friendly } }
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding()) {
            SheetTitle("Wrong book?", onClose = onDismiss)
            error?.let { Box(Modifier.padding(horizontal = MQ.gutter).padding(bottom = 10.dp)) { ErrorLine(it) } }
            Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = MQ.gutter).padding(bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                val r = m
                if (r?.results?.isNotEmpty() == true) Text("Pick the right edition from Hardcover. Your progress and sittings stay.", style = T.caption, color = C.inkMuted)
                if (r == null) { if (error == null) LoadingList(2) } else if (r.results.isEmpty()) Text(if (r.unavailable == true) "Hardcover didn’t answer. Try again in a moment." else "No other editions found.", style = T.sub, color = C.inkMuted)
                else r.results.forEach { b ->
                    val cur = b.hcId == r.current
                    Row(Modifier.fillMaxWidth().mqPanel().clickable(enabled = !cur && !busy) {
                        session.scope.launch {
                            busy = true; error = null
                            // reload even when the sheet was closed mid-request: the server may have switched it
                            try { session.client?.send("book/$bookId/rematch", body("hc_id" to b.hcId)); onDismiss() }
                            catch (e: Exception) { error = e.friendly } finally { busy = false; onDone() }
                        }
                    }.padding(10.dp), horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                        Poster(b.cover, Modifier.width(42.dp), radius = 6.dp)
                        Column(Modifier.weight(1f)) {
                            Text(b.displayTitle, style = T.body(14f, 700), color = C.ink, maxLines = 2)
                            Text(listOfNotNull(b.author, b.year?.toString(), b.pages?.let { "$it pages" }).joinToString(", "), style = T.caption, color = C.inkMuted)
                        }
                        if (cur) Text("Current", style = T.label, color = C.brass)
                    }
                }
            }
        }
    }
}
