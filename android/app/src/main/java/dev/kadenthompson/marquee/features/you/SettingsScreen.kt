package dev.kadenthompson.marquee.features.you

import androidx.activity.compose.PredictiveBackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.SeekableTransitionState
import androidx.compose.animation.core.animate
import androidx.compose.animation.core.rememberTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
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
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.AutoStories
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.Devices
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
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.ChipRow
import dev.kadenthompson.marquee.design.FilterPill
import dev.kadenthompson.marquee.design.FoldGutter
import dev.kadenthompson.marquee.design.Label
import dev.kadenthompson.marquee.design.MQ
import dev.kadenthompson.marquee.design.MQTime
import dev.kadenthompson.marquee.design.ScreenScaffold
import dev.kadenthompson.marquee.design.Segmented
import dev.kadenthompson.marquee.design.Skeleton
import dev.kadenthompson.marquee.design.SplitBox
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.grouped
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.design.named
import dev.kadenthompson.marquee.features.requests.PlexLinkControls
import dev.kadenthompson.marquee.model.DeviceSessions
import dev.kadenthompson.marquee.model.FeaturesResponse
import dev.kadenthompson.marquee.model.FolioIntegration
import dev.kadenthompson.marquee.model.IMDbStatus
import dev.kadenthompson.marquee.model.NotificationPref
import dev.kadenthompson.marquee.model.NotificationPrefsResponse
import dev.kadenthompson.marquee.model.OverseerrAccount
import dev.kadenthompson.marquee.model.PairCode
import dev.kadenthompson.marquee.model.PlexStatus
import dev.kadenthompson.marquee.nav.FolioRoute
import dev.kadenthompson.marquee.nav.LocalNav
import dev.kadenthompson.marquee.nav.push
import dev.kadenthompson.marquee.net.body
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.notify.Notifier
import dev.kadenthompson.marquee.notify.NotifyPrefs
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.session.LocalSnackbar
import dev.kadenthompson.marquee.session.Remote
import dev.kadenthompson.marquee.session.rememberRemote
import dev.kadenthompson.marquee.session.say
import dev.kadenthompson.marquee.update.AppUpdater
import dev.kadenthompson.marquee.update.AppUpdatesGroup
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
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

/** The screens Settings opens. [key] is what `marquee://settings/<key>` uses. */
enum class SettingsSection(val key: String, val title: String) {
    ACCOUNT("account", "Account and devices"),
    PREFERENCES("preferences", "Appearance and preferences"),
    NOTIFICATIONS("notifications", "Notifications"),
    CONNECTIONS("connections", "Connections"),
    REQUESTS("requests", "Requests"),
    APP("app", "App"),
    ADMIN("admin", "Admin");

    companion object { fun of(key: String?) = entries.firstOrNull { it.key == key } }
}

/** What the sections show, fetched once for the list and all of them. */
private class SettingsData(
    val plex: Remote<PlexStatus>, val folio: Remote<FolioIntegration>?, val imdb: Remote<IMDbStatus>,
    val prefs: Remote<NotificationPrefsResponse>, val devices: Remote<DeviceSessions>,
)

/**
 * Settings: a short list that opens a screen for each section. Opened out, a foldable shows
 * the list beside the section. It's one destination, so folding, unfolding and coming back
 * after the app was cleared from memory all keep the section you were in.
 */
@Composable
fun SettingsScreen(section: String?) {
    val session = LocalSession.current
    val nav = LocalNav.current
    val data = SettingsData(
        rememberRemote("settings-plex") { it.get("plex/status") },
        if (session.tracksBooks) rememberRemote("settings-folio") { it.get("integrations/folio") } else null,
        rememberRemote("settings-imdb") { it.get("imdb/status") },
        rememberRemote("settings-prefs") { it.get("notifications/prefs") },
        rememberRemote("settings-devices") { it.get("sessions") },
    )
    LaunchedEffect(session.requestConfig) { session.loadRequestConfig(); session.loadRequestAccount() }
    var asked by rememberSaveable { mutableStateOf(SettingsSection.of(section)) }
    val sections = SettingsSection.entries.filter {
        when (it) {
            // A link straight to Requests stays put while the server says whether it takes any.
            SettingsSection.REQUESTS -> session.requestConfig?.enabled ?: (asked == it)
            SettingsSection.ADMIN -> session.me?.isAdmin == true
            else -> true
        }
    }
    val open = asked?.takeIf { it in sections }
    val listState = rememberLazyListState()

    SplitBox(Modifier, ratio = 0.42f) { split ->
        if (split != null) {
            val shown = open ?: sections.first()
            ScreenScaffold("Settings", { nav.popBackStack() }) { pad ->
                Row(Modifier.fillMaxSize()) {
                    Box(Modifier.width(split.first).fillMaxHeight()) { SectionList(sections, data, listState, pad, shown) { asked = it } }
                    FoldGutter(Modifier.width(split.second).fillMaxHeight())
                    Box(Modifier.weight(1f).fillMaxHeight()) { key(shown) { SectionPage(shown, data, pad) } }
                }
            }
        } else {
            val back = remember { SeekableTransitionState(open) }
            val scope = rememberCoroutineScope()
            PredictiveBackHandler(open != null) { progress ->
                var at = 0f
                try {
                    progress.collect { at = it.progress; back.seekTo(at, null) }
                    asked = null
                } catch (e: CancellationException) {
                    // Let go without going back: slide the section back into place.
                    scope.launch { animate(at, 0f) { v, _ -> launch { if (v > 0f) back.seekTo(v) else back.snapTo(back.currentState) } } }
                    throw e
                }
            }
            LaunchedEffect(open) { back.animateTo(open) }
            rememberTransition(back, label = "settings").AnimatedContent(transitionSpec = {
                if (targetState != null) (fadeIn(tween(220)) + slideInHorizontally(tween(260)) { it / 12 }) togetherWith fadeOut(tween(180))
                else fadeIn(tween(220)) togetherWith (fadeOut(tween(180)) + slideOutHorizontally(tween(240)) { it / 12 })
            }) { s ->
                if (s == null) ScreenScaffold("Settings", { nav.popBackStack() }) { pad -> SectionList(sections, data, listState, pad, null) { asked = it } }
                else ScreenScaffold(s.title, { asked = null }) { pad -> SectionPage(s, data, pad) }
            }
        }
    }
}

/** Every section, with a line under one only when something in it needs you. */
@Composable
private fun SectionList(sections: List<SettingsSection>, data: SettingsData, state: LazyListState, pad: PaddingValues, selected: SettingsSection?, onOpen: (SettingsSection) -> Unit) {
    val session = LocalSession.current
    val ctx = LocalContext.current
    fun blocked() = NotifyPrefs.mode(ctx) != NotifyPrefs.OFF && !Notifier.permitted(ctx)
    var notificationsBlocked by remember { mutableStateOf(blocked()) }
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { notificationsBlocked = blocked() }
    val update by AppUpdater.state.collectAsState()
    fun attention(s: SettingsSection): String? = when (s) {
        SettingsSection.NOTIFICATIONS -> "Blocked in system settings".takeIf { notificationsBlocked }
        SettingsSection.CONNECTIONS -> data.folio?.value?.takeIf { it.enabled }?.devices?.firstOrNull { it.signedIn == false }?.let { "${it.displayName} is signed out" }
        // Only a link that doesn't work. Not linking Plex is a choice, and Overseerr being down passes.
        SettingsSection.REQUESTS -> "Your Plex account isn’t in Overseerr".takeIf { session.requestAccount?.problem == OverseerrAccount.NOT_IN_OVERSEERR }
        SettingsSection.APP -> (update as? AppUpdater.State.Available)?.let { "Version ${it.release.versionName} is ready" }
        else -> null
    }
    LazyColumn(Modifier.fillMaxSize(), state, contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 40.dp)) {
        item {
            Column(Modifier.fillMaxWidth().mqPanel(16.dp)) {
                sections.forEachIndexed { i, s ->
                    Row(Modifier.fillMaxWidth().background(if (s == selected) C.brassSoft else Color.Transparent)
                        .then(if (selected == null) Modifier.clickable(role = Role.Button) { onOpen(s) } else Modifier.selectable(s == selected, role = Role.Tab) { onOpen(s) })
                        .heightIn(min = 56.dp).padding(horizontal = 16.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Column(Modifier.weight(1f)) {
                            Text(s.title, style = T.body(15f, 600), color = if (s == selected) C.brass else C.ink)
                            attention(s)?.let { Text(it, style = T.caption, color = C.brass) }
                        }
                        if (selected == null) Icon(Icons.Filled.ChevronRight, null, tint = C.inkMuted)
                    }
                    if (i < sections.lastIndex) HorizontalDivider(color = C.hairline)
                }
            }
        }
    }
}

@Composable
private fun SectionPage(s: SettingsSection, data: SettingsData, pad: PaddingValues) {
    val session = LocalSession.current
    val admin = session.me?.isAdmin == true
    val groups: LazyListScope.() -> Unit = {
        when (s) {
            SettingsSection.ACCOUNT -> { item { ThisDeviceGroup() }; item { DevicesGroup(data.devices) } }
            SettingsSection.PREFERENCES -> { item { AppearanceGroup() }; item { ReadingGroup() } }
            SettingsSection.NOTIFICATIONS -> { item { DeviceNotificationsGroup() }; item { NotificationTypesGroup(data.prefs) } }
            SettingsSection.CONNECTIONS -> {
                item { PlexGroup(data.plex) }
                data.folio?.let { item { FolioGroup(it) } }
                if (!admin) item { ImdbGroup(data.imdb, canSync = false) }
            }
            SettingsSection.REQUESTS -> item { RequestsGroup(data.plex) }
            SettingsSection.APP -> {
                item { AppUpdatesGroup() }
                item { HomeScreenGroup() }
                item { Text("Marquee only talks to your server and the image hosts it uses. No analytics or crash reporting.", style = T.caption, color = C.inkMuted) }
            }
            SettingsSection.ADMIN -> item { ImdbGroup(data.imdb, canSync = true) }
        }
    }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 40.dp), verticalArrangement = Arrangement.spacedBy(22.dp), content = groups)
}

/** Runs a change in the app's scope and says so if it fails. */
@Composable
private fun rememberAttempt(): (suspend () -> Unit) -> Unit {
    val session = LocalSession.current
    val snackbar = LocalSnackbar.current
    return remember(session, snackbar) {
        { change -> session.scope.launch { try { change() } catch (e: Exception) { session.handle(e); snackbar.say("Couldn't do that: ${e.friendly}") } } }
    }
}

/** In place of a group's rows until its data is here. */
@Composable
private fun NotLoaded(data: Remote<*>, what: String) {
    if (data.error == null) Skeleton(height = 44.dp)
    else {
        Text("Couldn't load $what.", style = T.sub, color = C.inkMuted)
        ChipButton("Try again", enabled = !data.loading) { data.refresh() }
    }
}

@Composable
private fun ThisDeviceGroup() {
    val session = LocalSession.current
    var confirm by rememberSaveable { mutableStateOf(false) }
    SettingsGroup("This device") {
        ValueRow("Server", session.server?.baseUrl?.toHttpUrlOrNull()?.host)
        ValueRow("Signed in as", session.me?.name)
        ChipButton("Unpair", Icons.AutoMirrored.Filled.Logout, destructive = true) { confirm = true }
    }
    if (confirm) AlertDialog(onDismissRequest = { confirm = false }, containerColor = C.panelRaised,
        title = { Text("Unpair this device?", style = T.headline, color = C.ink) }, text = { Text("This signs you out and forgets the server. You can pair again any time.", style = T.body, color = C.inkSoft) },
        confirmButton = { TextButton({ confirm = false; session.scope.launch { session.unpair() } }) { Text("Unpair", color = C.velvet) } },
        dismissButton = { TextButton({ confirm = false }) { Text("Cancel", color = C.brass) } })
}

@Composable
private fun DevicesGroup(data: Remote<DeviceSessions>) {
    val session = LocalSession.current
    val attempt = rememberAttempt()
    var confirmOthers by rememberSaveable { mutableStateOf(false) }
    var all by rememberSaveable { mutableStateOf(false) }
    var pairCode by remember { mutableStateOf<PairCode?>(null) }
    val d = data.value
    SettingsGroup("Devices", d?.hidden?.takeIf { it > 0 }?.let { "$it older session${if (it == 1) "" else "s"} not shown" }) {
        if (d == null) NotLoaded(data, "your devices")
        else {
            val shown = if (all || d.sessions.size <= 6) d.sessions else d.sessions.take(5)
            shown.forEachIndexed { i, s ->
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Icon(Icons.Filled.Devices, null, tint = if (s.current) C.brass else C.inkMuted, modifier = Modifier.size(18.dp))
                    Column(Modifier.weight(1f)) {
                        Text(s.deviceName, style = T.body(14f, 600), color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(if (s.current) "This device" else "Last seen ${MQTime.relative(s.lastSeen ?: s.createdAt)}", style = T.caption, color = C.inkMuted)
                    }
                    if (!s.current) Text("Sign out", style = T.body(12f, 700), color = C.velvet,
                        modifier = Modifier.named("Sign out ${s.deviceName}, last seen ${MQTime.relative(s.lastSeen ?: s.createdAt)}").clickable(role = Role.Button) {
                            attempt { data.attempt({ now -> now.copy(sessions = now.sessions.filterNot { it.id == s.id }, total = now.total?.minus(1)) }) { session.client?.sendDelete("sessions/${s.id}") } }
                        }.padding(vertical = 8.dp))
                }
                if (i < shown.lastIndex) HorizontalDivider(color = C.hairline)
            }
            if (shown.size < d.sessions.size) ChipButton("Show all ${d.sessions.size}") { all = true }
        }
        ChipRow {
            ChipButton("Pair a new device", on = true) { attempt { pairCode = session.client?.post<PairCode>("pair/start") } }
            if ((d?.sessions?.size ?: 0) > 1) ChipButton("Sign out every other device", destructive = true) { confirmOthers = true }
        }
    }
    if (confirmOthers) AlertDialog(onDismissRequest = { confirmOthers = false }, containerColor = C.panelRaised,
        title = { Text("Sign out every other device?", style = T.headline, color = C.ink) },
        confirmButton = { TextButton({ confirmOthers = false; attempt { session.client?.sendDelete("sessions/others"); data.load() } }) { Text("Sign them out", color = C.velvet) } },
        dismissButton = { TextButton({ confirmOthers = false }) { Text("Cancel", color = C.brass) } })
    pairCode?.let { PairCodeSheet(it, "Pair a new device", "On the new device, choose “Use a pairing code” and type this within five minutes.") { pairCode = null; data.refresh() } }
}

@Composable
private fun AppearanceGroup() {
    val prefs = LocalSession.current.prefs
    val opts = listOf("dark", "system", "light")
    SettingsGroup("Appearance") {
        Segmented(listOf("Dark", "System", "Light"), opts.indexOf(prefs.appearance).coerceAtLeast(0)) { prefs.chooseAppearance(opts[it]) }
    }
}

@Composable
private fun ReadingGroup() {
    val session = LocalSession.current
    val attempt = rememberAttempt()
    fun set(key: String, on: Boolean) = attempt {
        session.client?.post<FeaturesResponse>("profile/features", body(key to if (on) 1 else 0))?.let { session.setFeatures(it.features) }
    }
    SettingsGroup("Reading", "Adds Reading to Library and Home, for you only.") {
        ToggleRow("Books", null, session.tracksBooks) { set("books", it) }
        ToggleRow("Manga", "Manhwa and manhua too", session.tracksManga) { set("manga", it) }
    }
}

@Composable
private fun NotificationTypesGroup(data: Remote<NotificationPrefsResponse>) {
    val session = LocalSession.current
    val attempt = rememberAttempt()
    fun set(p: NotificationPref, enabled: Boolean, value: String?) = attempt {
        data.attempt({ now -> now.copy(prefs = now.prefs.map { if (it.type == p.type) it.copy(enabled = enabled, value = value) else it }) }) {
            session.client?.send("notifications/prefs", body("type" to p.type, "enabled" to enabled, "value" to value))
        }
    }
    SettingsGroup("Notification types", "For the inbox and every device.") {
        val ps = data.value?.prefs
        if (ps == null) NotLoaded(data, "these")
        ps?.forEachIndexed { i, p ->
            ToggleRow(p.label, p.help, p.enabled == true) { set(p, it, p.value) }
            if (p.hasDays == true && p.enabled == true) FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("0" to "Same day", "1" to "1 day", "3" to "3 days", "7" to "A week").forEach { (k, l) ->
                    val sel = k in p.leadDays
                    FilterPill(l, sel) { val next = if (sel) p.leadDays - k else p.leadDays + k; set(p, true, next.sortedBy { it.toInt() }.joinToString(",")) }
                }
            }
            if (i < ps.lastIndex) HorizontalDivider(color = C.hairline)
        }
    }
}

@Composable
private fun PlexGroup(data: Remote<PlexStatus>) {
    val session = LocalSession.current
    val attempt = rememberAttempt()
    val p = data.value
    val linked: suspend () -> Unit = { data.load(); session.loadRequestAccount() }
    SettingsGroup("Plex", "What you watch on Plex is marked automatically.") {
        if (p == null) NotLoaded(data, "your Plex account")
        else if (p.isLinked) {
            ValueRow("Linked to ${p.plexUsername}", null, p.lastEvent?.let { "Last sync ${MQTime.medium(it)}" })
            PlexLinkControls(linked) { start ->
                ChipRow {
                    ChipButton("Re-link", onClick = start)
                    ChipButton("Unlink", destructive = true) { attempt { data.attempt({ it.copy(plexUsername = null) }) { session.client?.send("plex/unlink") }; session.loadRequestAccount() } }
                }
            }
        } else PlexLinkControls(linked)
    }
}

@Composable
private fun FolioGroup(data: Remote<FolioIntegration>) {
    val nav = LocalNav.current
    val out = data.value?.takeIf { it.enabled }?.devices?.firstOrNull { it.signedIn == false }
    SettingsGroup(null) {
        Row(Modifier.fillMaxWidth().clickable(role = Role.Button) { nav.push(FolioRoute) }, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Icon(Icons.Filled.AutoStories, null, tint = C.chartAqua)
            Column(Modifier.weight(1f)) {
                Text("Folio", style = T.body(15f, 600), color = C.ink)
                Text(if (out != null) "${out.displayName} is signed out" else "Sync reading from your e-reader", style = T.caption, color = if (out != null) C.brass else C.inkMuted)
            }
            Icon(Icons.Filled.ChevronRight, null, tint = C.inkMuted)
        }
    }
}

@Composable
private fun RequestsGroup(plex: Remote<PlexStatus>) {
    val session = LocalSession.current
    val o = session.requestAccount
    var asking by remember { mutableStateOf(false) }
    SettingsGroup(null, "Shows and movies are requested from your Plex account.") {
        ValueRow("Overseerr", when { o == null -> "Status unknown"; o.linked == true -> "Linked"; else -> "Not linked" }, o?.account ?: o?.reason)
        if (o?.canLink == true) PlexLinkControls(onLinked = { plex.load(); session.loadRequestAccount() })
        else if (o == null || o.problem == OverseerrAccount.UNAVAILABLE) ChipButton("Try again", enabled = !asking) { session.scope.launch { asking = true; session.loadRequestAccount(); asking = false } }
    }
}

@Composable
private fun ImdbGroup(data: Remote<IMDbStatus>, canSync: Boolean) {
    val session = LocalSession.current
    val attempt = rememberAttempt()
    val i = data.value
    SettingsGroup("IMDb ratings") {
        if (i == null) NotLoaded(data, "the ratings")
        else {
            ValueRow("Episodes rated", "${(i.episodesRated ?: 0).grouped} of ${(i.episodes ?: 0).grouped}")
            ValueRow("Last sync", if (i.running) "Syncing…" else i.last?.let { MQTime.relative(it) } ?: "Never")
            if (canSync) ChipButton("Sync now", enabled = !i.running) { attempt { data.attempt({ it.copy(running = true) }) { session.client?.send("imdb/sync") } } }
        }
    }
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
