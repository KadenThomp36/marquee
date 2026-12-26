package dev.kadenthompson.marquee.features.you

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.AutoStories
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.Devices
import androidx.compose.material.icons.filled.LiveTv
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.ChipRow
import dev.kadenthompson.marquee.design.ErrorState
import dev.kadenthompson.marquee.design.FilterPill
import dev.kadenthompson.marquee.design.Label
import dev.kadenthompson.marquee.design.MQ
import dev.kadenthompson.marquee.design.MQTime
import dev.kadenthompson.marquee.design.Poster
import dev.kadenthompson.marquee.design.ScreenScaffold
import dev.kadenthompson.marquee.design.Segmented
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
import dev.kadenthompson.marquee.model.DeviceSessions
import dev.kadenthompson.marquee.model.FeaturesResponse
import dev.kadenthompson.marquee.model.FolioDevice
import dev.kadenthompson.marquee.model.FolioIntegration
import dev.kadenthompson.marquee.model.FolioWaiting
import dev.kadenthompson.marquee.model.IMDbStatus
import dev.kadenthompson.marquee.model.NotificationPref
import dev.kadenthompson.marquee.model.NotificationPrefsResponse
import dev.kadenthompson.marquee.model.OverseerrAccount
import dev.kadenthompson.marquee.model.PairCode
import dev.kadenthompson.marquee.model.PlexPin
import dev.kadenthompson.marquee.model.PlexPinPoll
import dev.kadenthompson.marquee.model.PlexStatus
import dev.kadenthompson.marquee.model.ReadingShelves
import dev.kadenthompson.marquee.nav.FolioRoute
import dev.kadenthompson.marquee.nav.LocalNav
import dev.kadenthompson.marquee.nav.push
import dev.kadenthompson.marquee.net.body
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.session.LocalSnackbar
import dev.kadenthompson.marquee.session.say
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonObject
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull

@Composable
fun SettingsGroup(title: String?, footer: String? = null, content: @Composable ColumnScope.() -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        title?.let { Label(it) }
        Column(Modifier.fillMaxWidth().mqPanel(16.dp).padding(14.dp), verticalArrangement = Arrangement.spacedBy(12.dp), content = content)
        footer?.let { Text(it, style = T.caption, color = C.inkMuted) }
    }
}

@Composable
fun ToggleRow(title: String, detail: String? = null, on: Boolean, onChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth().heightIn(min = 48.dp).toggleable(on, role = Role.Switch, onValueChange = onChange), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Column(Modifier.weight(1f)) { Text(title, style = T.body(15f, 600), color = C.ink); detail?.let { Text(it, style = T.caption, color = C.inkMuted) } }
        Switch(on, null, colors = SwitchDefaults.colors(checkedTrackColor = C.brassFill, checkedThumbColor = C.brassOnFill, uncheckedTrackColor = C.panelRaised, uncheckedBorderColor = C.hairlineBold, uncheckedThumbColor = C.inkMuted))
    }
}

@Composable
fun ValueRow(title: String, value: String?, detail: String? = null) {
    Row(Modifier.semantics(mergeDescendants = true) {}, verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) { Text(title, style = T.body(15f, 600), color = C.ink); detail?.let { Text(it, style = T.caption, color = C.inkMuted) } }
        value?.let { Text(it, style = T.sub, color = C.inkSoft) }
    }
}

/** Settings: this device, Plex, requests, IMDb, notifications, tracking extras, Folio, appearance. */
@Composable
fun SettingsScreen() {
    val session = LocalSession.current
    val nav = LocalNav.current
    val scope = session.scope
    val uri = LocalUriHandler.current
    var plex by remember { mutableStateOf<PlexStatus?>(null) }
    var overseerr by remember { mutableStateOf<OverseerrAccount?>(null) }
    var imdb by remember { mutableStateOf<IMDbStatus?>(null) }
    var prefs by remember { mutableStateOf<List<NotificationPref>?>(null) }
    var devices by remember { mutableStateOf<DeviceSessions?>(null) }
    var devicesFailed by remember { mutableStateOf(false) }
    var pin by remember { mutableStateOf<PlexPin?>(null) }
    var confirmUnpair by remember { mutableStateOf(false) }
    var confirmOthers by remember { mutableStateOf(false) }
    var pairCode by remember { mutableStateOf<PairCode?>(null) }
    val snackbar = LocalSnackbar.current

    fun attempt(undo: () -> Unit = {}, request: suspend () -> Unit) = scope.launch {
        try { request() }
        catch (e: Exception) { undo(); session.handle(e); snackbar.say("Couldn't do that: ${e.friendly}") }
    }
    suspend fun load() {
        val c = session.client ?: return
        coroutineScope {
            launch { plex = runCatching { c.get<PlexStatus>("plex/status") }.getOrNull() }
            launch { overseerr = runCatching { c.get<OverseerrAccount>("overseerr/me") }.getOrNull() }
            launch { imdb = runCatching { c.get<IMDbStatus>("imdb/status") }.getOrNull() }
            launch { prefs = runCatching { c.get<NotificationPrefsResponse>("notifications/prefs").prefs }.getOrNull() }
            launch {
                devicesFailed = false
                runCatching { c.get<DeviceSessions>("sessions") }.onSuccess { devices = it }.onFailure { currentCoroutineContext().ensureActive(); devicesFailed = true }
            }
        }
    }
    LaunchedEffect(Unit) { load() }
    LaunchedEffect(pin) {
        val p = pin ?: return@LaunchedEffect
        repeat(60) {
            delay(3000)
            val poll = runCatching { session.client?.get<PlexPinPoll>("plex/pin/${p.id}") }.getOrNull()
            if (poll?.linked == true) { pin = null; plex = runCatching { session.client?.get<PlexStatus>("plex/status") }.getOrNull(); return@LaunchedEffect }
        }
        pin = null
    }
    fun setPref(p: NotificationPref, enabled: Boolean, value: String?) {
        fun put(to: NotificationPref) { prefs = prefs?.map { if (it.type == p.type) to else it } }
        put(p.copy(enabled = enabled, value = value))
        attempt(undo = { put(p) }) { session.client?.send("notifications/prefs", body("type" to p.type, "enabled" to enabled, "value" to value)) }
    }
    fun startPlexLink() = attempt { pin = session.client?.post<PlexPin>("plex/pin"); pin?.let { runCatching { uri.openUri(it.url) } } }
    fun setFeature(key: String, on: Boolean) = attempt {
        session.client?.post<FeaturesResponse>("profile/features", body(key to if (on) 1 else 0))?.let { session.setFeatures(it.features) }
    }

    ScreenScaffold("Settings", { nav.popBackStack() }) { pad ->
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 40.dp), verticalArrangement = Arrangement.spacedBy(22.dp)) {
            item {
                SettingsGroup("This device") {
                    ValueRow("Server", session.server?.baseUrl?.toHttpUrlOrNull()?.host)
                    ValueRow("Signed in as", session.me?.name)
                    ChipButton("Unpair", Icons.AutoMirrored.Filled.Logout, destructive = true) { confirmUnpair = true }
                }
            }
            item {
                SettingsGroup("Devices", devices?.hidden?.takeIf { it > 0 }?.let { "$it older session${if (it == 1) "" else "s"} not shown" }) {
                    val d = devices
                    if (d == null) { if (devicesFailed) Text("Couldn't load your devices.", style = T.sub, color = C.inkMuted) else Skeleton(height = 44.dp) }
                    else d.sessions.forEachIndexed { i, s ->
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            Icon(Icons.Filled.Devices, null, tint = if (s.current) C.brass else C.inkMuted, modifier = Modifier.size(18.dp))
                            Column(Modifier.weight(1f)) {
                                Text(s.deviceName, style = T.body(14f, 600), color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(if (s.current) "This device" else "Last seen ${MQTime.relative(s.lastSeen ?: s.createdAt)}", style = T.caption, color = C.inkMuted)
                            }
                            if (!s.current) Text("Sign out", style = T.body(12f, 700), color = C.velvet, modifier = Modifier.named("Sign out ${s.deviceName}, last seen ${MQTime.relative(s.lastSeen ?: s.createdAt)}").clickable(role = Role.Button) {
                                devices = d.copy(sessions = d.sessions.filterNot { it.id == s.id })
                                attempt(undo = { devices = devices?.let { now -> now.copy(sessions = d.sessions.filter { it.id == s.id || it in now.sessions }) } }) {
                                    session.client?.sendDelete("sessions/${s.id}")
                                }
                            })
                        }
                        if (i < d.sessions.lastIndex) HorizontalDivider(color = C.hairline)
                    }
                    ChipRow {
                        ChipButton("Pair a new device", on = true) { attempt { pairCode = session.client?.post<PairCode>("pair/start") } }
                        if ((devices?.sessions?.size ?: 0) > 1) ChipButton("Sign out every other device", destructive = true) { confirmOthers = true }
                    }
                }
            }
            item { DeviceNotificationsGroup() }
            prefs?.takeIf { it.isNotEmpty() }?.let { ps ->
                item {
                    SettingsGroup("Notification types", "For the inbox and every device.") {
                        ps.forEachIndexed { i, p ->
                            ToggleRow(p.label, p.help, p.enabled == true) { setPref(p, it, p.value) }
                            if (p.hasDays == true && p.enabled == true) FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf("0" to "Same day", "1" to "1 day", "3" to "3 days", "7" to "A week").forEach { (k, l) ->
                                    val sel = k in p.leadDays
                                    FilterPill(l, sel) { val next = if (sel) p.leadDays - k else p.leadDays + k; setPref(p, true, next.sortedBy { it.toInt() }.joinToString(",")) }
                                }
                            }
                            if (i < ps.lastIndex) HorizontalDivider(color = C.hairline)
                        }
                    }
                }
            }
            item { HomeScreenGroup() }
            item {
                SettingsGroup("Appearance") {
                    val opts = listOf("dark", "system", "light")
                    Segmented(listOf("Dark", "System", "Light"), opts.indexOf(session.prefs.appearance).coerceAtLeast(0)) { session.prefs.chooseAppearance(opts[it]) }
                }
            }
            item {
                val f = session.me?.features
                SettingsGroup("Reading", "Adds Reading to Library and Home, for you only.") {
                    ToggleRow("Books", null, f?.tracksBooks == true) { setFeature("books", it) }
                    ToggleRow("Manga", "Manhwa and manhua too", f?.tracksManga == true) { setFeature("manga", it) }
                    if (f?.tracksBooks == true) Row(Modifier.fillMaxWidth().clickable(role = Role.Button) { nav.push(FolioRoute) }, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Icon(Icons.Filled.AutoStories, null, tint = C.chartAqua)
                        Column(Modifier.weight(1f)) { Text("Folio", style = T.body(15f, 600), color = C.ink); Text("Sync reading from your e-reader", style = T.caption, color = C.inkMuted) }
                        Icon(Icons.Filled.ChevronRight, null, tint = C.inkMuted)
                    }
                }
            }
            item {
                SettingsGroup("Plex", "What you watch on Plex is marked automatically.") {
                    val p = plex
                    val waiting = pin
                    if (p?.isLinked == true) {
                        ValueRow("Linked to ${p.plexUsername}", null, p.lastEvent?.let { "Last sync ${MQTime.medium(it)}" })
                        ChipRow { ChipButton("Re-link") { startPlexLink() }
                            ChipButton("Unlink", destructive = true) { attempt { session.client?.send("plex/unlink"); plex = p.copy(plexUsername = null) } } }
                    } else if (waiting != null) {
                        Text("Approve it in Plex with code ${waiting.code}", style = T.sub, color = C.inkSoft)
                        ChipButton("Open Plex again") { runCatching { uri.openUri(waiting.url) } }
                    } else ChipButton("Link Plex", Icons.Filled.LiveTv, on = true) { startPlexLink() }
                }
            }
            overseerr?.takeIf { it.enabled }?.let { o ->
                item { SettingsGroup("Requests") { ValueRow("Overseerr", if (o.linked == true) "Linked" else "Not linked", o.account ?: o.reason) } }
            }
            imdb?.let { i ->
                item {
                    SettingsGroup("IMDb ratings") {
                        ValueRow("Episodes rated", "${(i.episodesRated ?: 0).grouped} of ${(i.episodes ?: 0).grouped}")
                        ValueRow("Last sync", if (i.running) "Syncing…" else i.last?.let { MQTime.relative(it) } ?: "Never")
                        if (session.me?.isAdmin == true) ChipButton("Sync now", enabled = !i.running) { attempt { session.client?.send("imdb/sync"); imdb = i.copy(running = true) } }
                    }
                }
            }
            item { dev.kadenthompson.marquee.update.AppUpdatesGroup() }
            item {
                Text("Marquee only talks to your server and the image hosts it uses. No analytics or crash reporting.", style = T.caption, color = C.inkMuted)
            }
        }
    }
    if (confirmUnpair) AlertDialog(onDismissRequest = { confirmUnpair = false }, containerColor = C.panelRaised,
        title = { Text("Unpair this device?", style = T.headline, color = C.ink) }, text = { Text("This signs you out and forgets the server. You can pair again any time.", style = T.body, color = C.inkSoft) },
        confirmButton = { TextButton({ confirmUnpair = false; scope.launch { session.unpair() } }) { Text("Unpair", color = C.velvet) } },
        dismissButton = { TextButton({ confirmUnpair = false }) { Text("Cancel", color = C.brass) } })
    if (confirmOthers) AlertDialog(onDismissRequest = { confirmOthers = false }, containerColor = C.panelRaised,
        title = { Text("Sign out every other device?", style = T.headline, color = C.ink) },
        confirmButton = { TextButton({ confirmOthers = false; attempt { session.client?.sendDelete("sessions/others"); load() } }) { Text("Sign them out", color = C.velvet) } },
        dismissButton = { TextButton({ confirmOthers = false }) { Text("Cancel", color = C.brass) } })
    pairCode?.let { PairCodeSheet(it, "Pair a new device", "On the new device, choose “Use a pairing code” and type this within five minutes.") { pairCode = null } }
}

@Composable
fun PairCodeSheet(code: PairCode, title: String, help: String, onDismiss: () -> Unit) {
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding().padding(horizontal = MQ.gutter).padding(bottom = 28.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(16.dp)) {
            Text(title, style = T.headline, color = C.ink)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                code.code.forEach { ch -> Box(Modifier.width(44.dp).clip(RoundedCornerShape(11.dp)).background(C.panel).border(1.dp, C.brassDim, RoundedCornerShape(11.dp)).padding(vertical = 12.dp), contentAlignment = Alignment.Center) { Text("$ch", style = T.wordmark(28f), color = C.brass) } }
            }
            Text(help, style = T.sub, color = C.inkSoft, textAlign = androidx.compose.ui.text.style.TextAlign.Center)
        }
    }
}

// ================= Folio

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
                        ToggleRow("Sync reading from Folio", null, s.enabled) { change(body("enabled" to it)) }
                        if (s.enabled) ToggleRow("Record reading automatically", null, s.autoCapture) { change(body("auto_capture" to it)) }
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
                if (down) Text("Couldn’t search Hardcover. Try again in a bit.", style = T.sub, color = C.inkMuted)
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
