package dev.kadenthompson.marquee.features.you

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoStories
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.ChipRow
import dev.kadenthompson.marquee.design.ErrorState
import dev.kadenthompson.marquee.design.Label
import dev.kadenthompson.marquee.design.MQ
import dev.kadenthompson.marquee.design.MQTime
import dev.kadenthompson.marquee.design.Poster
import dev.kadenthompson.marquee.design.ScreenScaffold
import dev.kadenthompson.marquee.design.Skeleton
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.grouped
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.design.named
import dev.kadenthompson.marquee.features.library.FilterField
import dev.kadenthompson.marquee.features.reading.statDuration
import dev.kadenthompson.marquee.features.requests.SheetTitle
import dev.kadenthompson.marquee.model.BookSearchResponse
import dev.kadenthompson.marquee.model.BookSearchResult
import dev.kadenthompson.marquee.model.FolioDevice
import dev.kadenthompson.marquee.model.FolioIntegration
import dev.kadenthompson.marquee.model.FolioWaiting
import dev.kadenthompson.marquee.model.PairCode
import dev.kadenthompson.marquee.model.ReadingShelves
import dev.kadenthompson.marquee.nav.LocalNav
import dev.kadenthompson.marquee.net.body
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.session.LocalSnackbar
import dev.kadenthompson.marquee.session.say
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonObject

/** Settings › Folio: switch it on, auto capture, paired readers, Pair a reader, and books waiting for a match. */
@Composable
fun FolioScreen() {
    val session = LocalSession.current
    val nav = LocalNav.current
    val snackbar = LocalSnackbar.current
    var state by remember { mutableStateOf<FolioIntegration?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var code by remember { mutableStateOf<PairCode?>(null) }
    var unpairing by remember { mutableStateOf<FolioDevice?>(null) }
    var ignoring by remember { mutableStateOf<FolioWaiting?>(null) }
    var matching by remember { mutableStateOf<FolioWaiting?>(null) }
    suspend fun load() { runCatching { session.client!!.get<FolioIntegration>("integrations/folio") }.onSuccess { state = it; error = null }.onFailure { currentCoroutineContext().ensureActive(); error = it.friendly } }
    fun attempt(request: suspend () -> Unit) = session.scope.launch {
        try { request() } catch (e: Exception) { session.handle(e); snackbar.say("Couldn't do that: ${e.friendly}") }
    }
    fun change(b: JsonObject) = attempt { state = session.client?.post<FolioIntegration>("integrations/folio", b) ?: state }
    fun waitingAction(path: String, b: JsonObject) = attempt { state = session.client?.post<FolioIntegration>("integrations/folio/waiting/$path", b) ?: state }
    LaunchedEffect(Unit) { load() }
    LaunchedEffect(code) {
        // The reader appears the moment Folio registers.
        val before = state?.devices?.size ?: 0
        while (code != null) { delay(3000); load(); if ((state?.devices?.size ?: 0) > before) code = null }
    }
    ScreenScaffold("Folio", { nav.popBackStack() }) { pad ->
        val s = state
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 40.dp), verticalArrangement = Arrangement.spacedBy(22.dp)) {
            if (s == null) item { error?.let { ErrorState(it) { session.scope.launch { load() } } } ?: Skeleton(height = 120.dp) }
            else {
                item {
                    SettingsGroup(null, "What you read in Folio is logged on the matching book.") {
                        ToggleRow("Send reading from Folio", null, s.enabled) { change(body("enabled" to it)) }
                        if (s.enabled) ToggleRow("Record sittings automatically", null, s.autoCapture) { change(body("auto_capture" to it)) }
                        s.imported?.takeIf { it > 0 }?.let { Text("${it.grouped} sitting${if (it == 1) "" else "s"} synced", style = T.caption, color = C.inkMuted) }
                    }
                }
                if (s.enabled) item {
                    SettingsGroup("Readers") {
                        if (s.devices.isEmpty()) Text("Readers you pair are listed here.", style = T.sub, color = C.inkMuted)
                        s.devices.forEachIndexed { i, d ->
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                Icon(Icons.Filled.AutoStories, null, tint = C.chartAqua, modifier = Modifier.size(18.dp))
                                Column(Modifier.weight(1f)) {
                                    Text(d.displayName, style = T.body(14.5f, 600), color = C.ink)
                                    if (d.signedIn == false) Text("Signed out. Pair it again to keep syncing.", style = T.caption, color = C.brass)
                                    Text(listOfNotNull(d.lastSyncAt?.let { "Synced ${MQTime.relative(it)}" } ?: "Never synced", "${d.sessionsSynced} sitting${if (d.sessionsSynced == 1) "" else "s"}", d.appVersion?.let { "version $it" }).joinToString(", "), style = T.caption, color = C.inkMuted)
                                }
                                Text("Unpair", style = T.body(12f, 700), color = C.velvet, modifier = Modifier.named("Unpair ${d.displayName}").clickable(role = Role.Button) { unpairing = d })
                            }
                            if (i < s.devices.lastIndex) HorizontalDivider(color = C.hairline)
                        }
                        ChipButton("Pair a reader", on = true) { attempt { code = session.client?.post<PairCode>("pair/start") } }
                    }
                }
                s.waiting?.takeIf { it.isNotEmpty() }?.let { w ->
                    item {
                        SettingsGroup("Waiting for a book", "Folio sent these for files Marquee couldn't match to a book.") {
                            w.forEachIndexed { i, x ->
                                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Text(x.title, style = T.body(14.5f, 700), color = C.ink)
                                    Text(x.byline, style = T.caption, color = C.inkSoft)
                                    Text(listOfNotNull("${x.sittings} sitting${if (x.sittings == 1) "" else "s"}", statDuration(x.minutes), x.why, x.nextAttemptAt?.let { "checks again ${MQTime.relative(it)}" }).joinToString(", "), style = T.caption, color = C.inkMuted)
                                    ChipRow {
                                        ChipButton("Match", modifier = Modifier.named("Match ${x.title}"), on = true) { matching = x }
                                        ChipButton("Look now", modifier = Modifier.named("Look now for ${x.title}")) { waitingAction("retry", body("key" to x.key)) }
                                        ChipButton("Ignore", modifier = Modifier.named("Ignore ${x.title}"), destructive = true) { ignoring = x }
                                    }
                                }
                                if (i < w.lastIndex) HorizontalDivider(color = C.hairline)
                            }
                        }
                    }
                }
            }
        }
    }
    code?.let { PairCodeSheet(it, "Pair a reader", "Enter this code in Folio's setup.") { code = null } }
    unpairing?.let { d ->
        AlertDialog(onDismissRequest = { unpairing = null }, containerColor = C.panelRaised,
            title = { Text("Unpair ${d.displayName}?", style = T.headline, color = C.ink) }, text = { Text("It stops syncing. What it has already logged stays.", style = T.body, color = C.inkSoft) },
            confirmButton = { TextButton({ unpairing = null; attempt { session.client?.sendDelete("integrations/folio/devices/${d.id}"); load() } }) { Text("Unpair", color = C.velvet) } },
            dismissButton = { TextButton({ unpairing = null }) { Text("Cancel", color = C.brass) } })
    }
    ignoring?.let { x ->
        AlertDialog(onDismissRequest = { ignoring = null }, containerColor = C.panelRaised,
            title = { Text("Ignore ${x.title}?", style = T.headline, color = C.ink) },
            text = { Text("${if (x.sittings == 1) "Its sitting is" else "Its ${x.sittings} sittings are"} deleted, and nothing more from this file is logged.", style = T.body, color = C.inkSoft) },
            confirmButton = { TextButton({ ignoring = null; waitingAction("ignore", body("key" to x.key)) }) { Text("Ignore and delete", color = C.velvet) } },
            dismissButton = { TextButton({ ignoring = null }) { Text("Cancel", color = C.brass) } })
    }
    matching?.let { w -> FolioMatchSheet(w, onDismiss = { matching = null }) { b -> matching = null; waitingAction("match", b) } }
}

/** Your own shelf first (works while Hardcover is down), then Hardcover's search. */
@Composable
private fun FolioMatchSheet(w: FolioWaiting, onDismiss: () -> Unit, onPick: (JsonObject) -> Unit) {
    val session = LocalSession.current
    var q by remember { mutableStateOf(w.title) }
    var shelf by remember { mutableStateOf<List<dev.kadenthompson.marquee.model.ReadingItem>>(emptyList()) }
    var results by remember { mutableStateOf<List<BookSearchResult>>(emptyList()) }
    var down by remember { mutableStateOf(false) }
    var searched by remember { mutableStateOf("") }
    LaunchedEffect(Unit) { shelf = runCatching { session.client?.get<ReadingShelves>("reading")?.books?.all }.getOrNull() ?: emptyList() }
    LaunchedEffect(q) {
        val query = q.trim()
        if (query.length < 3) { results = emptyList(); searched = ""; return@LaunchedEffect }
        delay(450)
        down = false
        try {
            val r = session.client?.get<BookSearchResponse>("books/search", mapOf("q" to query))
            results = r?.results ?: emptyList(); down = r?.unavailable == true
        } catch (_: Exception) {
            ensureActive()   // a newer query replaced this one; its results stand
            results = emptyList(); down = true
        }
        searched = query
    }
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding().imePadding()) {
            SheetTitle("Match “${w.title}”", onClose = onDismiss)
            Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = MQ.gutter).padding(bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                FilterField(q, { q = it }, "Search", icon = Icons.Filled.Search)
                val mine = shelf.filter { q.isBlank() || it.displayTitle.contains(q.trim(), true) || (it.author?.contains(q.trim(), true) ?: false) }.take(8)
                if (mine.isNotEmpty()) { Label("On your shelf"); mine.forEach { b -> PickRow(b.cover, b.displayTitle, b.author) { onPick(body("key" to w.key, "book_id" to b.id)) } } }
                if (!down && mine.isEmpty() && results.isEmpty() && searched == q.trim()) Text("No books found. Try fewer words.", style = T.sub, color = C.inkMuted)
                if (down) Text("Couldn’t search Hardcover. Try again in a moment.", style = T.sub, color = C.inkMuted)
                if (results.isNotEmpty()) { Label("Hardcover"); results.forEach { r -> PickRow(r.cover, r.displayTitle, listOfNotNull(r.author, r.year?.toString()).joinToString(", ")) {
                    onPick(body("key" to w.key, "hc_id" to r.hcId, "title" to r.title, "author" to r.author, "pages" to r.pages, "cover" to r.cover, "slug" to r.slug)) } } }
            }
        }
    }
}

@Composable
private fun PickRow(cover: String?, title: String, sub: String?, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().mqPanel().clickable(onClick = onClick).padding(10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Poster(cover, Modifier.width(38.dp), radius = 5.dp)
        Column(Modifier.weight(1f)) { Text(title, style = T.body(14f, 700), color = C.ink, maxLines = 2); sub?.let { Text(it, style = T.caption, color = C.inkMuted, maxLines = 1) } }
    }
}
