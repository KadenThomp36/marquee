package dev.kadenthompson.marquee.features.you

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
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.DoneAll
import androidx.compose.material.icons.filled.Group
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.NotificationsNone
import androidx.compose.material.icons.filled.Public
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.kadenthompson.marquee.design.Avatar
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.EmptyState
import dev.kadenthompson.marquee.design.ErrorState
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
import dev.kadenthompson.marquee.design.Skeleton
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.features.common.OnArtBadge
import dev.kadenthompson.marquee.features.common.ProgressBar
import dev.kadenthompson.marquee.features.detail.mqFieldColors
import dev.kadenthompson.marquee.features.requests.ErrorLine
import dev.kadenthompson.marquee.model.AppNotification
import dev.kadenthompson.marquee.model.CreatedList
import dev.kadenthompson.marquee.model.ListDetail
import dev.kadenthompson.marquee.model.ListItem
import dev.kadenthompson.marquee.model.ListVisibility
import dev.kadenthompson.marquee.model.ListsResponse
import dev.kadenthompson.marquee.model.MembersResponse
import dev.kadenthompson.marquee.model.MovieHistoryItem
import dev.kadenthompson.marquee.model.MovieHistoryPage
import dev.kadenthompson.marquee.model.NotificationsResponse
import dev.kadenthompson.marquee.model.Person
import dev.kadenthompson.marquee.model.TVHistoryGroup
import dev.kadenthompson.marquee.model.TVHistoryPage
import dev.kadenthompson.marquee.nav.EpisodeRoute
import dev.kadenthompson.marquee.nav.LibraryHome
import dev.kadenthompson.marquee.nav.ListRoute
import dev.kadenthompson.marquee.nav.LocalNav
import dev.kadenthompson.marquee.nav.MovieRoute
import dev.kadenthompson.marquee.nav.Navigator
import dev.kadenthompson.marquee.nav.NextHome
import dev.kadenthompson.marquee.nav.SearchHome
import dev.kadenthompson.marquee.nav.ShowRoute
import dev.kadenthompson.marquee.nav.UpcomingHome
import dev.kadenthompson.marquee.nav.YouHome
import dev.kadenthompson.marquee.nav.closePage
import dev.kadenthompson.marquee.nav.push
import dev.kadenthompson.marquee.net.MarqueeClient
import dev.kadenthompson.marquee.net.body
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.session.LocalSnackbar
import dev.kadenthompson.marquee.session.rememberRemote
import dev.kadenthompson.marquee.session.rememberRetained
import dev.kadenthompson.marquee.session.say
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch

private fun visIcon(v: ListVisibility) = when (v) { ListVisibility.PRIVATE -> Icons.Filled.Lock; ListVisibility.PUBLIC -> Icons.Filled.Public; ListVisibility.COLLAB -> Icons.Filled.Group }

/** Your lists and the collab lists shared with you; New list. */
@Composable
fun ListsScreen() {
    val session = LocalSession.current
    val nav = LocalNav.current
    val data = rememberRemote<ListsResponse>("lists") { it.get("lists") }
    var creating by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var failure by remember { mutableStateOf<String?>(null) }
    ScreenScaffold("Lists", { nav.popBackStack() }, actions = { IconButton({ failure = null; creating = true }) { Icon(Icons.Filled.Add, "New list", tint = C.brass) } }, refreshing = data.refreshing, onRefresh = { data.refresh() }) { pad ->
        val v = data.value
        LazyVerticalGrid(GridCells.Adaptive(150.dp), Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 32.dp),
            horizontalArrangement = Arrangement.spacedBy(14.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
            if (v == null) { if (data.error != null) item(span = { GridItemSpan(maxLineSpan) }) { ErrorState(data.error!!) { data.refresh() } } else items(4) { Skeleton(height = 160.dp) } }
            else {
                items(v.lists, key = { "l${it.id}" }) { l -> ListTile(l) { nav.push(ListRoute(l.id)) } }
                v.shared?.takeIf { it.isNotEmpty() }?.let { sh ->
                    item(span = { GridItemSpan(maxLineSpan) }) { SectionHeader("Shared with the house", count = "${sh.size}") }
                    items(sh, key = { "s${it.id}" }) { l -> ListTile(l) { nav.push(ListRoute(l.id)) } }
                }
            }
        }
    }
    if (creating) NewListSheet(busy, failure, onDismiss = { creating = false }) { name, vis ->
        session.scope.launch {
            val c = session.client ?: return@launch
            val page = nav.currentBackStackEntry
            busy = true; failure = null
            try {
                val made: CreatedList = c.post("lists", body("name" to name, "visibility" to vis.key))
                creating = false
                data.refresh(); if (nav.currentBackStackEntry == page) nav.push(ListRoute(made.id))
            } catch (e: Exception) { failure = e.friendly } finally { busy = false }
        }
    }
}

@Composable
private fun NewListSheet(busy: Boolean, failure: String?, onDismiss: () -> Unit, onCreate: (String, ListVisibility) -> Unit) {
    var name by rememberSaveable { mutableStateOf("") }
    var vis by remember { mutableStateOf(ListVisibility.PRIVATE) }
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding().imePadding().padding(horizontal = MQ.gutter).padding(bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Text("New list", style = T.headline, color = C.ink)
            OutlinedTextField(name, { name = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Name") }, colors = mqFieldColors())
            Segmented(ListVisibility.entries.map { it.label }, vis.ordinal) { vis = ListVisibility.entries[it] }
            Text(vis.explanation, style = T.caption, color = C.inkMuted)
            failure?.let { ErrorLine(it) }
            PrimaryButton("Create list", { onCreate(name.trim(), vis) }, enabled = name.isNotBlank(), busy = busy)
        }
    }
}

/** A list: its titles with progress, visibility and audience for the owner, remove for editors. */
@Composable
fun ListScreen(listId: Int) {
    val session = LocalSession.current
    val nav = LocalNav.current
    val scope = session.scope
    val snackbar = LocalSnackbar.current
    val data = rememberRemote<ListDetail>("list-$listId") { it.get("list/$listId") }
    var settings by remember { mutableStateOf(false) }
    var confirmDelete by remember { mutableStateOf(false) }
    val l = data.value

    fun without(item: ListItem) = data.value?.items.orEmpty().filterNot { it.uniqueId == item.uniqueId }
    fun remove(item: ListItem) = scope.launch {
        val at = data.value?.items.orEmpty().indexOfFirst { it.uniqueId == item.uniqueId }
        if (at < 0) return@launch
        data.mutate { it.copy(items = without(item)) }
        try {
            session.client?.send("list/$listId/item", body("item_type" to item.type, "item_id" to item.id, "remove" to true))
            session.refreshListMembership()
        } catch (e: Exception) {
            session.handle(e)
            data.mutate { d -> d.copy(items = without(item).toMutableList().apply { add(minOf(at, size), item) }) }
            snackbar.say("Couldn't save: ${e.friendly}")
        }
    }
    fun delete() = scope.launch {
        val page = nav.currentBackStackEntry
        try {
            session.client?.sendDelete("list/$listId")
            session.refreshListMembership(); nav.closePage(page)
        } catch (e: Exception) { session.handle(e); snackbar.say("Couldn't delete the list: ${e.friendly}") }
    }

    ScreenScaffold(l?.name ?: "List", { nav.popBackStack() }, actions = {
        if (l?.isOwner == true) IconButton({ settings = true }) { Icon(Icons.Filled.Tune, "List settings", tint = C.inkSoft) }
    }, refreshing = data.refreshing, onRefresh = { data.refresh() }) { pad ->
        when {
            l != null -> LazyVerticalGrid(GridCells.Adaptive(104.dp), Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 32.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                item(span = { GridItemSpan(maxLineSpan) }) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        val vis = ListVisibility.of(l.visibility)
                        Icon(visIcon(vis), null, tint = C.brass, modifier = Modifier.size(16.dp))
                        Text("${vis.label}, ${l.items.size} title${if (l.items.size == 1) "" else "s"}${if (!l.isOwner) ", by ${l.owner.name}" else ""}", style = T.sub, color = C.inkSoft)
                    }
                }
                if (l.items.isEmpty()) item(span = { GridItemSpan(maxLineSpan) }) { EmptyState(Icons.Filled.Bookmark, "Nothing on this list yet", "Add titles from any show or movie page.") }
                items(l.items, key = { it.uniqueId }) { it ->
                    Column(Modifier.clickable { nav.push(if (it.isShow) ShowRoute(it.id) else MovieRoute(it.id)) }, verticalArrangement = Arrangement.spacedBy(5.dp)) {
                        Box {
                            Poster(it.poster, Modifier.fillMaxWidth())
                            if (l.editable) Box(Modifier.align(Alignment.TopEnd).padding(4.dp).size(28.dp).clip(CircleShape).background(C.ground.copy(alpha = 0.7f)).clickable(role = Role.Button) { remove(it) }, contentAlignment = Alignment.Center) { Icon(Icons.Filled.Close, "Remove ${it.displayTitle} from the list", tint = C.ink, modifier = Modifier.size(16.dp)) }
                            if (it.isComplete) OnArtBadge("Finished", Modifier.align(Alignment.BottomStart).padding(5.dp))
                        }
                        Text(it.displayTitle, style = T.tile, color = C.ink, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        if (it.isShow && (it.total ?: 0) > 0) ProgressBar(it.progress, height = 4.dp) else Text(it.year?.toString() ?: "", style = T.caption, color = C.inkMuted)
                    }
                }
            }
            data.error != null -> Box(Modifier.padding(pad)) { ErrorState(data.error!!) { data.refresh() } }
            else -> Box(Modifier.padding(pad)) { LoadingList(3) }
        }
    }
    if (settings && l != null) ListSettingsSheet(l, onDismiss = { settings = false }, onSaved = { data.refresh() }, onDelete = { settings = false; confirmDelete = true })
    if (confirmDelete) AlertDialog(onDismissRequest = { confirmDelete = false }, containerColor = C.panelRaised,
        title = { Text("Delete ${l?.name}?", style = T.headline, color = C.ink) }, text = { Text("The shows and movies on it stay in your library.", style = T.body, color = C.inkSoft) },
        confirmButton = { TextButton({ confirmDelete = false; delete() }) { Text("Delete", color = C.velvet) } },
        dismissButton = { TextButton({ confirmDelete = false }) { Text("Cancel", color = C.brass) } })
}

@Composable
private fun ListSettingsSheet(l: ListDetail, onDismiss: () -> Unit, onSaved: () -> Unit, onDelete: () -> Unit) {
    val session = LocalSession.current
    var vis by remember { mutableStateOf(ListVisibility.of(l.visibility)) }
    var shared by remember { mutableStateOf(l.sharedWith?.toSet() ?: emptySet()) }
    var members by remember { mutableStateOf<List<Person>>(emptyList()) }
    var busy by remember { mutableStateOf(false) }
    var failure by remember { mutableStateOf<String?>(null) }
    fun save() = session.scope.launch {
        busy = true; failure = null
        try {
            session.client?.send("list/${l.id}/visibility", body("visibility" to vis.key, "shared_with" to if (vis == ListVisibility.COLLAB) shared.toList() else null))
            onDismiss()
        } catch (e: Exception) { failure = e.friendly }
        finally { busy = false; onSaved() }
    }
    LaunchedEffect(Unit) { members = runCatching { session.client?.get<MembersResponse>("members")?.members }.getOrNull()?.filter { it.isMe != true } ?: emptyList() }
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding().verticalScroll(rememberScrollState()).padding(horizontal = MQ.gutter).padding(bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Text("Who can see ${l.name}", style = T.headline, color = C.ink)
            Segmented(ListVisibility.entries.map { it.label }, vis.ordinal) { vis = ListVisibility.entries[it] }
            Text(vis.explanation, style = T.caption, color = C.inkMuted)
            if (vis == ListVisibility.COLLAB && members.isNotEmpty()) {
                Label(if (shared.isEmpty()) "Shared with everyone in the household" else "Shared with")
                members.forEach { m -> val id = m.id ?: return@forEach
                    Row(Modifier.fillMaxWidth().heightIn(min = 44.dp).toggleable(id in shared, role = Role.Checkbox) { shared = if (id in shared) shared - id else shared + id }, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Checkbox(id in shared, null, colors = CheckboxDefaults.colors(checkedColor = C.brassFill, checkmarkColor = C.brassOnFill))
                        Avatar(m, 26.dp); Text(m.name, style = T.body, color = C.ink)
                    }
                }
            }
            failure?.let { ErrorLine(it) }
            PrimaryButton("Save", { save() }, busy = busy)
            if (l.isDefault != true) ChipButton("Delete list", Icons.Filled.Delete, Modifier.align(Alignment.CenterHorizontally), destructive = true, onClick = onDelete)
        }
    }
}

// ================= History

/** The timeline, newest first: TV runs grouped by day, films on their own tab, endless scroll. */
@Composable
fun HistoryScreen() {
    val session = LocalSession.current
    val nav = LocalNav.current
    var tab by rememberSaveable { mutableIntStateOf(0) }
    // Kept while a title is open on top, so Back returns to the same place and not to today.
    val kept = rememberRetained("history") { HistoryKept() }
    var tv by kept.tv
    var films by kept.films
    var tvCursor by kept.tvCursor
    var filmCursor by kept.filmCursor
    var failure by remember { mutableStateOf<String?>(null) }
    // Only the skeleton row calls these. If it goes (scrolled off, other tab) the load is cancelled, and it asks again when it's back.
    suspend fun page(load: suspend (MarqueeClient) -> Unit) {
        val c = session.client ?: return
        try { load(c) } catch (e: Exception) {
            currentCoroutineContext().ensureActive()   // a cancelled load can still surface its own network error
            failure = e.friendly
        }
    }
    suspend fun moreTv() = page { c ->
        val p = c.get<TVHistoryPage>("history", mapOf("type" to "tv", "cursor" to tvCursor?.ifEmpty { null }))
        tv = tv + p.items; tvCursor = p.cursor?.takeIf { it.isNotEmpty() && p.items.isNotEmpty() }
    }
    suspend fun moreFilms() = page { c ->
        val p = c.get<MovieHistoryPage>("history", mapOf("type" to "movie", "cursor" to filmCursor?.ifEmpty { null }))
        films = films + p.items; filmCursor = p.cursor?.takeIf { it.isNotEmpty() && p.items.isNotEmpty() }
    }
    ScreenScaffold("History", { nav.popBackStack() }) { pad ->
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 32.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item { Segmented(listOf("TV", "Movies"), tab) { tab = it; failure = null } }
            if (tab == 0) {
                var lastMonth = ""; var lastDay = ""
                tv.forEachIndexed { i, g ->
                    val month = g.day.take(7)
                    if (month != lastMonth) { lastMonth = month; item(key = "m$month") { Text(MQTime.monthLabel(g.day), style = T.rail, color = C.ink, modifier = Modifier.padding(top = 10.dp).semantics { heading() }) } }
                    if (g.day != lastDay) { lastDay = g.day; item(key = "d${g.day}") { Label(MQTime.dayLabel(g.day)) } }
                    // A day of 600+ episodes spans pages, so the same day and show can come twice.
                    item(key = "$i:${g.key}") {
                        val eps = g.episodes
                        val range = when { eps.isEmpty() -> ""; eps.size == 1 -> "S${eps[0].season} E${eps[0].number}${eps[0].title?.let { " $it" } ?: ""}"
                            else -> { val f = eps.minWith(compareBy({ it.season }, { it.number })); val l = eps.maxWith(compareBy({ it.season }, { it.number })); "${eps.size} episodes, S${f.season} E${f.number} to ${if (l.season != f.season) "S${l.season} " else ""}E${l.number}" } }
                        Row(Modifier.fillMaxWidth().mqPanel().clickable {
                            if (eps.size == 1) nav.push(EpisodeRoute(g.showId, eps[0].season, eps[0].number)) else nav.push(ShowRoute(g.showId))
                        }.padding(10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            Poster(g.poster, Modifier.width(40.dp), radius = 6.dp)
                            Column(Modifier.weight(1f)) {
                                Text(g.title ?: "", style = T.body(14.5f, 700), color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(range, style = T.caption, color = C.brassBright, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            }
                            Text(MQTime.clock(g.minutes), style = T.caption, color = C.inkMuted)
                        }
                    }
                }
                if (failure != null) item { ErrorState(failure ?: "") { failure = null } }
                else if (tvCursor != null) item { LaunchedEffect(tvCursor) { moreTv() }; Skeleton(height = 60.dp) }
                else if (tv.isEmpty()) item { EmptyState(Icons.Filled.DoneAll, "Nothing watched yet", "Episodes you mark watched are listed here by day.") }
            } else {
                var lastMonth = ""
                films.forEachIndexed { i, f ->
                    val month = f.watchedAt.take(7)
                    if (month != lastMonth) { lastMonth = month; item(key = "fm$month") { Text(MQTime.monthLabel(f.watchedAt), style = T.rail, color = C.ink, modifier = Modifier.padding(top = 10.dp).semantics { heading() }) } }
                    item(key = "$i:${f.id}") {
                        Row(Modifier.fillMaxWidth().mqPanel().clickable { nav.push(MovieRoute(f.id)) }.padding(10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            Poster(f.poster, Modifier.width(40.dp), radius = 6.dp)
                            Column(Modifier.weight(1f)) {
                                Text(f.title ?: "", style = T.body(14.5f, 700), color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                Text(listOfNotNull(f.year?.toString(), MQTime.dayLabel(f.watchedAt), f.runtime?.let { MQTime.clock(it) }).joinToString(", "), style = T.caption, color = C.inkSoft)
                            }
                            f.rating?.let { Score(it.toDouble()) }
                        }
                    }
                }
                if (failure != null) item { ErrorState(failure ?: "") { failure = null } }
                else if (filmCursor != null) item { LaunchedEffect(filmCursor) { moreFilms() }; Skeleton(height = 60.dp) }
                else if (films.isEmpty()) item { EmptyState(Icons.Filled.DoneAll, "No movies watched yet", "Movies you mark watched are listed here by day.") }
            }
        }
    }
}

private class HistoryKept {
    val tv = mutableStateOf<List<TVHistoryGroup>>(emptyList())
    val films = mutableStateOf<List<MovieHistoryItem>>(emptyList())
    val tvCursor = mutableStateOf<String?>("")
    val filmCursor = mutableStateOf<String?>("")
}

// ================= Notifications

/** The in-app inbox. Tapping one marks it read and follows its link. Preferences live in Settings. */
@Composable
fun NotificationsScreen() {
    val session = LocalSession.current
    val nav = LocalNav.current
    val scope = session.scope
    val data = rememberRemote<NotificationsResponse>("notifications") { it.get("notifications") }
    ScreenScaffold("Notifications", { nav.popBackStack() }, actions = {
        if ((data.value?.unread ?: 0) > 0) TextButton({
            data.mutate { it.copy(unread = 0, items = it.items.map { n -> n.copy(read = true) }) }
            scope.launch { runCatching { session.client?.send("notifications/read") } }
        }) { Text("Mark all read", color = C.brass, style = T.sub) }
    }, refreshing = data.refreshing, onRefresh = { data.refresh() }) { pad ->
        val v = data.value
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 32.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (v == null) { if (data.error != null) item { ErrorState(data.error!!) { data.refresh() } } else items(5) { Skeleton(height = 64.dp) } }
            else if (v.items.isEmpty()) item { EmptyState(Icons.Filled.NotificationsNone, "No notifications", "Premieres, new episodes and household reviews show up here.") }
            else items(v.items, key = { it.id }) { n -> NotificationRow(n) {
                if (n.read != true) { data.mutate { it.copy(unread = maxOf(0, it.unread - 1), items = it.items.map { x -> if (x.id == n.id) x.copy(read = true) else x }) }
                    scope.launch { runCatching { session.client?.send("notifications/read", body("id" to n.id)) } } }
                n.link?.let { Navigator.route(it) }?.let { r ->
                    // A tab is switched to; a page opens on top, so Back comes back here.
                    if (r == NextHome || r == UpcomingHome || r == YouHome || r is LibraryHome || r is SearchHome) Navigator.open(r) else nav.push(r)
                }
            } }
        }
    }
}

@Composable
private fun NotificationRow(n: AppNotification, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().mqPanel().clickable(onClick = onClick).padding(13.dp), horizontalArrangement = Arrangement.spacedBy(11.dp)) {
        Box(Modifier.padding(top = 6.dp).size(8.dp).clip(CircleShape).background(if (n.read == true) Color.Transparent else C.velvet).semantics { if (n.read != true) contentDescription = "Unread" })
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(n.title, style = T.body(14.5f, if (n.read == true) 500 else 700), color = C.ink)
            n.body?.takeIf { it.isNotEmpty() }?.let { Text(it, style = T.caption, color = C.inkSoft, maxLines = 3, overflow = TextOverflow.Ellipsis) }
            Text(MQTime.relative(n.createdAt), style = T.caption, color = C.inkMuted)
        }
    }
}
