package dev.kadenthompson.marquee.features.you

import android.content.Context
import android.graphics.Bitmap
import android.graphics.ImageDecoder
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.CameraAlt
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Image
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.MoveToInbox
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.TheaterComedy
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.SnackbarResult
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.compositeOver
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil3.compose.AsyncImage
import dev.kadenthompson.marquee.design.Avatar
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.DarkMq
import dev.kadenthompson.marquee.design.ErrorState
import dev.kadenthompson.marquee.design.Facts
import dev.kadenthompson.marquee.design.FoldSpread
import dev.kadenthompson.marquee.design.Label
import dev.kadenthompson.marquee.design.LibraryFormat
import dev.kadenthompson.marquee.design.MQ
import dev.kadenthompson.marquee.design.MQTime
import dev.kadenthompson.marquee.design.MqColors
import dev.kadenthompson.marquee.design.Poster
import dev.kadenthompson.marquee.design.RailHeader
import dev.kadenthompson.marquee.design.ScreenScaffold
import dev.kadenthompson.marquee.design.SectionHeader
import dev.kadenthompson.marquee.design.Skeleton
import dev.kadenthompson.marquee.design.StaleFooter
import dev.kadenthompson.marquee.design.StatusBarScrim
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.artUrl
import dev.kadenthompson.marquee.design.grouped
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.design.named
import dev.kadenthompson.marquee.design.tappable
import dev.kadenthompson.marquee.features.common.NavRow
import dev.kadenthompson.marquee.features.common.OnArtBadge
import dev.kadenthompson.marquee.features.common.Rail
import dev.kadenthompson.marquee.features.reading.ChartBlock
import dev.kadenthompson.marquee.features.reading.StatTile
import dev.kadenthompson.marquee.features.reading.hourTicks
import dev.kadenthompson.marquee.features.requests.ErrorLine
import dev.kadenthompson.marquee.model.AdvancedStats
import dev.kadenthompson.marquee.model.BannerOptionsResponse
import dev.kadenthompson.marquee.model.Favorite
import dev.kadenthompson.marquee.model.ListCard
import dev.kadenthompson.marquee.model.ListVisibility
import dev.kadenthompson.marquee.model.MembersResponse
import dev.kadenthompson.marquee.model.Person
import dev.kadenthompson.marquee.model.ProfilePayload
import dev.kadenthompson.marquee.model.Stats
import dev.kadenthompson.marquee.model.WatchedItem
import dev.kadenthompson.marquee.model.WatchedPage
import dev.kadenthompson.marquee.nav.BookRequestsRoute
import dev.kadenthompson.marquee.nav.HistoryRoute
import dev.kadenthompson.marquee.nav.ListRoute
import dev.kadenthompson.marquee.nav.ListsRoute
import dev.kadenthompson.marquee.nav.LocalNav
import dev.kadenthompson.marquee.nav.MovieRoute
import dev.kadenthompson.marquee.nav.NotificationsRoute
import dev.kadenthompson.marquee.nav.ProfileRoute
import dev.kadenthompson.marquee.nav.RecapRoute
import dev.kadenthompson.marquee.nav.SettingsRoute
import dev.kadenthompson.marquee.nav.ShowRoute
import dev.kadenthompson.marquee.nav.WatchedRoute
import dev.kadenthompson.marquee.nav.push
import dev.kadenthompson.marquee.net.body
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.session.LocalSnackbar
import dev.kadenthompson.marquee.session.rememberRemote
import dev.kadenthompson.marquee.session.rememberRetained
import dev.kadenthompson.marquee.session.say
import java.io.ByteArrayOutputStream
import java.time.LocalDate
import java.time.format.TextStyle
import java.util.Locale
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

@Serializable data class UserListsResponse(val user: Person = Person(), val isMe: Boolean = false, val lists: List<ListCard> = emptyList())

/** You (username null) or a housemate: banner, favourites, recap, watched rails, lists, numbers. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun ProfileScreen(username: String?) {
    val session = LocalSession.current
    val nav = LocalNav.current
    val ctx = LocalContext.current
    val snackbar = LocalSnackbar.current
    val isMe = username == null || username.equals(session.me?.username, true)
    val who = if (isMe) "me" else username!!
    val base = if (isMe) "stats" else "profile/$username/stats"
    // Each part is cached and fetched on its own, so the page is there at once and a slow stat holds nothing else up.
    val profile = rememberRemote<ProfilePayload>("profile-$who", isMe) { it.get(if (isMe) "profile" else "profile/$username") }
    val stats = rememberRemote<Stats>("stats-$who", isMe) { it.get(base) }
    val advanced = rememberRemote<AdvancedStats>("stats-advanced-$who", isMe) { it.get(if (isMe) "stats/advanced" else "$base/advanced") }
    val shows = rememberRemote<WatchedPage>("watched-shows-$who", isMe) { it.get("watched/$who/shows", mapOf("limit" to "14")) }
    val films = rememberRemote<WatchedPage>("watched-films-$who", isMe) { it.get("watched/$who/movies", mapOf("limit" to "14")) }
    val lists = rememberRemote<UserListsResponse>("user-lists-$who", isMe) { it.get("user/${username ?: session.me?.username}/lists") }
    val members = rememberRemote<MembersResponse>("members", true) { it.get("members") }
    var banners by remember { mutableStateOf(false) }
    LaunchedEffect(isMe) { if (isMe) session.loadBookRequestConfig(force = true) }
    fun refresh() { listOf(profile, stats, advanced, shows, films, lists, members).forEach { it.refresh() } }

    val avatarPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) session.scope.launch {
            try {
                session.client?.upload("profile/avatar", avatarBytes(ctx, uri), "avatar.jpg", "image/jpeg")
                profile.refresh(); session.refreshMe()
            } catch (e: Exception) { session.handle(e); snackbar.say("Couldn't change your photo: ${e.friendly}") }
        }
    }
    fun unfavourite(f: Favorite) = session.scope.launch {
        val at = profile.value?.favorites?.indexOf(f)?.takeIf { it >= 0 } ?: return@launch
        fun putBack() = profile.mutate { p -> p.copy(favorites = (p.favorites - f).toMutableList().apply { add(at.coerceIn(0, size), f) }) }
        profile.mutate { p -> p.copy(favorites = p.favorites - f) }
        try { session.client?.sendDelete("favorites/${f.type}/${f.id}") }
        catch (e: Exception) { putBack(); session.handle(e); snackbar.say("Couldn't remove it: ${e.friendly}"); return@launch }
        if (snackbar.say("Removed ${f.displayTitle} from favorites", "Undo") == SnackbarResult.ActionPerformed) {
            putBack()
            try { session.client?.send("favorites", body("item_type" to f.type, "item_id" to f.id)) }
            catch (e: Exception) { profile.mutate { p -> p.copy(favorites = p.favorites - f) }; session.handle(e); snackbar.say("Couldn't put it back: ${e.friendly}") }
        }
    }

    val p = profile.value
    val content: @Composable (androidx.compose.foundation.layout.PaddingValues) -> Unit = { pad ->
        PullToRefreshBox(profile.refreshing, { refresh() }, Modifier.fillMaxSize()) {
            // Scrollable so pull-to-refresh works on it too.
            if (p == null && profile.error != null) Box(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(pad), contentAlignment = Alignment.Center) { ErrorState(profile.error ?: "") { refresh() } }
            else if (p == null) Column(Modifier.padding(pad), verticalArrangement = Arrangement.spacedBy(14.dp)) { Skeleton(height = 190.dp, radius = 0.dp); Skeleton(Modifier.padding(horizontal = MQ.gutter), 90.dp) }
            else FoldSpread(contentPadding = PaddingValues(top = pad.calculateTopPadding()), spacing = 24.dp, leading = {
                Identity(p, isMe, onSettings = { nav.push(SettingsRoute()) }, onAvatar = { avatarPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }, onBanner = { banners = true })
                if (p.favorites.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SectionHeader("Favorites", Modifier.padding(horizontal = MQ.gutter))
                    Rail { items(p.favorites, key = { it.uniqueId }) { f ->
                        Column(Modifier.width(96.dp).clip(RoundedCornerShape(8.dp)).combinedClickable(onClick = { nav.push(if (f.type == "show") ShowRoute(f.id) else MovieRoute(f.id)) },
                            onLongClick = if (isMe) ({ unfavourite(f) }) else null, onLongClickLabel = "Remove from favorites"),
                            verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            Poster(f.poster, Modifier.fillMaxWidth()); Text(f.displayTitle, style = T.tile, color = C.ink, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        }
                    } }
                }
                RecapTeaser(p, isMe) { y -> nav.push(RecapRoute(y, if (isMe) null else p.username)) }
                shows.value?.takeIf { it.items.isNotEmpty() }?.let { WatchedRail(it, "Shows watched") { nav.push(WatchedRoute(if (isMe) null else p.username, "shows")) } }
                films.value?.takeIf { it.items.isNotEmpty() }?.let { WatchedRail(it, "Movies watched") { nav.push(WatchedRoute(if (isMe) null else p.username, "movies")) } }
                val theirs = lists.value?.lists.orEmpty()
                if (theirs.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    RailHeader(if (isMe) "Lists" else "${p.person.shortName}'s lists", onMore = if (isMe) ({ nav.push(ListsRoute) }) else null)
                    Rail { items(theirs, key = { it.id }) { l -> ListTile(l) { nav.push(ListRoute(l.id)) } } }
                }
                if (isMe) Column(Modifier.padding(horizontal = MQ.gutter), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (theirs.isEmpty()) NavRow(Icons.Filled.Bookmark, "Lists") { nav.push(ListsRoute) }
                    NavRow(Icons.Filled.History, "History") { nav.push(HistoryRoute) }
                    NavRow(Icons.Filled.Notifications, "Notifications") { nav.push(NotificationsRoute) }
                    if (session.bookRequestConfig?.isEnabled == true) NavRow(Icons.Filled.MoveToInbox, "Book requests") { nav.push(BookRequestsRoute()) }
                }
                val others = members.value?.members.orEmpty().filter { !it.username.equals(p.username, true) }
                if (others.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SectionHeader("Household", Modifier.padding(horizontal = MQ.gutter))
                    Rail { items(others, key = { it.username ?: it.name }) { m ->
                        Column(Modifier.width(72.dp).clip(RoundedCornerShape(8.dp)).clickable { m.username?.let { nav.push(ProfileRoute(it)) } }, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            Avatar(m, 56.dp); Text(m.shortName, style = T.body(12f, 600), color = C.ink, maxLines = 1)
                        }
                    } }
                }
            }, trailing = {
                stats.value?.let { StatsSection(it, advanced.value) }
                StaleFooter(profile.stale && !profile.loading)
            })
        }
    }
    if (isMe) Box(Modifier.fillMaxSize()) {
        content(PaddingValues())
        StatusBarScrim()
    }
    else ScreenScaffold(p?.person?.name ?: username ?: "", { nav.popBackStack() }) { pad -> content(pad) }

    if (banners) BannerSheet(onDismiss = { banners = false }) { profile.refresh(); session.scope.launch { session.refreshMe() } }
}

/** The picked photo, upright and at most 1024 px across: the server turns away anything over 3 MB, which most photos are. */
private suspend fun avatarBytes(ctx: Context, uri: Uri): ByteArray = withContext(Dispatchers.IO) {
    val bmp = ImageDecoder.decodeBitmap(ImageDecoder.createSource(ctx.contentResolver, uri)) { d, info, _ ->
        d.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
        val over = maxOf(info.size.width, info.size.height) / 1024f
        if (over > 1) d.setTargetSize((info.size.width / over).toInt().coerceAtLeast(1), (info.size.height / over).toInt().coerceAtLeast(1))
    }
    ByteArrayOutputStream().also { bmp.compress(Bitmap.CompressFormat.JPEG, 88, it) }.toByteArray()
}

@Composable
private fun Identity(p: ProfilePayload, isMe: Boolean, onSettings: () -> Unit, onAvatar: () -> Unit, onBanner: () -> Unit) {
    val banner = artUrl(p.banner)
    Box(Modifier.fillMaxWidth()) {
        if (banner != null) Box(Modifier.fillMaxWidth().height(210.dp)) {
            AsyncImage(banner, null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
            Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0f to Color.Transparent, 0.5f to C.ground.copy(alpha = 0.3f), 1f to C.ground)))
        }
        if (isMe) Row(Modifier.align(Alignment.TopEnd).statusBarsPadding().padding(10.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            RoundIcon(Icons.Filled.Image, "Change banner", onBanner)
            RoundIcon(Icons.Filled.Settings, "Settings", onSettings)
        }
        Column(Modifier.then(if (banner != null) Modifier.padding(top = 150.dp) else if (isMe) Modifier.statusBarsPadding().padding(top = 44.dp) else Modifier.padding(top = 12.dp)).padding(horizontal = MQ.gutter), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Row(verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                Box(if (isMe) Modifier.named("Change photo").clickable(remember { MutableInteractionSource() }, indication = null, role = Role.Button, onClick = onAvatar) else Modifier) {
                    Avatar(p.person, 84.dp, Modifier.border(3.dp, C.ground, CircleShape))
                    if (isMe) Box(Modifier.align(Alignment.BottomEnd).size(26.dp).clip(CircleShape).background(C.brassFill), contentAlignment = Alignment.Center) { Icon(Icons.Filled.CameraAlt, null, tint = C.brassOnFill, modifier = Modifier.size(14.dp)) }
                }
                Column(Modifier.weight(1f).padding(bottom = 6.dp)) {
                    Text(p.person.name, style = T.title, color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Text("@${p.username}${p.memberSince?.let { ", since ${MQTime.monthLabel(it)}" } ?: ""}", style = T.caption, color = C.inkMuted)
                }
            }
            p.headline?.let { h ->
                Row {
                    listOf(h.episodes.grouped to "episodes", h.shows.grouped to "shows", h.movies.grouped to "movies", h.hours.grouped to "hours").forEach { (v, l) ->
                        Column(Modifier.weight(1f).semantics(mergeDescendants = true) {}) {
                            Text(v, style = T.body(19f, 800).copy(fontFeatureSettings = "tnum"), color = C.ink, maxLines = 1); Text(l, style = T.caption, color = C.inkMuted, maxLines = 1)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun RoundIcon(icon: ImageVector, label: String, onClick: () -> Unit) {
    Box(Modifier.size(40.dp).clip(CircleShape).background(Color.Black.copy(alpha = 0.45f)).clickable(role = Role.Button, onClick = onClick), contentAlignment = Alignment.Center) { Icon(icon, label, tint = Color.White) }
}

@Composable
private fun RecapTeaser(p: ProfilePayload, isMe: Boolean, open: (Int) -> Unit) {
    val year = p.recapYears.firstOrNull()
    val (title, detail, locked) = when {
        year != null -> Triple("${if (isMe) "Your" else p.person.shortName + "'s"} $year Year in Review", null, false)
        isMe && p.recapSoon == true -> Triple("Your ${p.recapYear ?: LocalDate.now().year} Year in Review",
            "Premieres ${MQTime.date(p.recapRelease)?.let { "${it.month.getDisplayName(TextStyle.FULL, Locale.getDefault())} ${it.dayOfMonth}" } ?: "in December"}", true)
        else -> return
    }
    Row(Modifier.padding(horizontal = MQ.gutter).fillMaxWidth().clip(RoundedCornerShape(16.dp))
        .background(Brush.linearGradient(listOf(DarkMq.velvet.copy(alpha = 0.55f).compositeOver(DarkMq.panel), DarkMq.panel))).border(1.dp, C.brassDim, RoundedCornerShape(16.dp))
        .tappable(year != null) { year?.let(open) }.padding(16.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, style = T.body(17f, 800), color = MqColors.inkOnArt)
            detail?.let { Text(it, style = T.caption, color = MqColors.inkSoftOnArt) }
        }
        Icon(if (locked) Icons.Filled.Lock else Icons.Filled.TheaterComedy, null, tint = MqColors.brassOnArt, modifier = Modifier.size(28.dp))
    }
}

@Composable
private fun WatchedRail(page: WatchedPage, title: String, onAll: () -> Unit) {
    val nav = LocalNav.current
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        RailHeader(title, count = page.total.grouped, onMore = onAll)
        Rail { items(page.items, key = { it.uniqueId }) { w -> WatchedTile(w, Modifier.width(MQ.watchedWidth)) { nav.push(if (w.type == "show") ShowRoute(w.id) else MovieRoute(w.id)) } } }
    }
}

@Composable
fun WatchedTile(w: WatchedItem, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Column(modifier.clip(RoundedCornerShape(8.dp)).clickable(onClick = onClick), verticalArrangement = Arrangement.spacedBy(5.dp)) {
        Box {
            Poster(w.poster, Modifier.fillMaxWidth())
            w.rating?.let { OnArtBadge("$it", Modifier.align(Alignment.TopEnd).padding(5.dp), icon = Icons.Filled.Star) }
            if (w.isFinishedSeries) OnArtBadge("Finished", Modifier.align(Alignment.BottomStart).padding(5.dp))
            else if (w.type == "show" && (w.aired ?: 0) > 0) OnArtBadge("${w.watched ?: 0} of ${w.aired}", Modifier.align(Alignment.BottomStart).padding(5.dp))
        }
        Text(w.displayTitle, style = T.tile, color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(listOfNotNull(w.year?.toString(), w.watchedAt?.let { MQTime.short(it) }).joinToString(", "), style = T.caption, color = C.inkMuted, maxLines = 1)
    }
}

@Composable
fun ListTile(l: ListCard, onClick: () -> Unit) {
    Column(Modifier.width(150.dp).clip(RoundedCornerShape(11.dp)).clickable(onClick = onClick), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Box(Modifier.fillMaxWidth().aspectRatio(1.25f).mqPanel()) {
            l.posters.take(3).forEachIndexed { i, url -> Poster(url, Modifier.width(62.dp).offset(x = (12 + i * 34).dp, y = (10 + (i % 2) * 6).dp), radius = 6.dp) }
            if (l.posters.isEmpty()) Icon(Icons.Filled.Bookmark, null, tint = C.brassDim, modifier = Modifier.align(Alignment.Center))
        }
        Text(l.name, style = T.tile, color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(listOfNotNull("${l.count} title${if (l.count == 1) "" else "s"}", l.visibility?.takeIf { it != "private" }?.let { ListVisibility.of(it).label.lowercase() }, l.owner).joinToString(", "), style = T.caption, color = C.inkMuted, maxLines = 1)
    }
}

@Composable
private fun BannerSheet(onDismiss: () -> Unit, onChanged: () -> Unit) {
    val session = LocalSession.current
    var opts by remember { mutableStateOf<BannerOptionsResponse?>(null) }
    var failure by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(Unit) {
        try { opts = session.client?.get<BannerOptionsResponse>("profile/banner/options") }
        catch (e: CancellationException) { throw e }
        catch (e: Exception) { failure = "Couldn't load your backdrops: ${e.friendly}" }
    }
    fun save(choice: JsonObject) = session.scope.launch {
        failure = null
        try { session.client?.send("profile/banner", choice); onDismiss() }
        catch (e: Exception) { failure = "Couldn't save: ${e.friendly}" }
        finally { onChanged() }
    }
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = C.ground) {
        Column(Modifier.navigationBarsPadding().padding(horizontal = MQ.gutter).padding(bottom = 16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Choose a banner", style = T.headline, color = C.ink)
            failure?.let { ErrorLine(it) }
            Column(Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                if (opts == null && failure == null) repeat(3) { Skeleton(height = 130.dp) }
                if (opts?.options?.isEmpty() == true) Text("Backdrops come from the shows you've watched.", style = T.sub, color = C.inkMuted)
                opts?.options?.forEach { o ->
                    Box(Modifier.fillMaxWidth().aspectRatio(16f / 6f).clip(RoundedCornerShape(11.dp)).clickable { save(body("url" to o.backdrop)) }) {
                        AsyncImage(o.backdrop, o.title, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                        Text(o.title, style = T.body(12f, 700), color = Color.White, modifier = Modifier.align(Alignment.BottomStart).background(Color.Black.copy(alpha = 0.5f)).padding(horizontal = 8.dp, vertical = 4.dp))
                    }
                }
                ChipButton("Remove banner", destructive = true) { save(body("clear" to true)) }
            }
        }
    }
}

// ================= Stats

/** This year and streaks, month by month, the hours you watch, top shows, genres, shelves, decades, ratings, and who made it all. */
@Composable
fun StatsSection(s: Stats, adv: AdvancedStats?) {
    Column(Modifier.padding(horizontal = MQ.gutter), verticalArrangement = Arrangement.spacedBy(18.dp)) {
        SectionHeader("Stats")
        listOfNotNull(
            s.thisYear?.let { it.episodes.grouped to "episodes this year" }, s.thisYear?.let { it.movies.grouped to "movies this year" },
            "${s.streak.current}" to "day streak, best ${s.streak.longest}", s.perDay?.let { LibraryFormat.one(it) to "episodes a day" },
        ).chunked(2).forEach { row ->
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { row.forEach { (v, l) -> StatTile(v, l, Modifier.weight(1f)) }; if (row.size == 1) Spacer(Modifier.weight(1f)) }
        }
        Facts(
            s.movieMinutes.takeIf { it > 0 }?.let { "${MQTime.duration(it)} of movies in all" },
            s.bigDay?.let { "Biggest day: ${it.count} episodes${it.top?.let { t -> " of $t" } ?: ""}, ${MQTime.medium(it.date)}" },
            s.firstWatch?.let { f -> "First logged: ${f.title ?: ""}${f.watchedAt?.let { ", ${MQTime.medium(it)}" } ?: ""}" },
        )
        if (s.monthly.isNotEmpty()) ChartBlock("Month by month", s.monthly.map { it.count.toFloat() }, ends = MQTime.monthKeyLabel(s.monthly.first().ym) to MQTime.monthKeyLabel(s.monthly.last().ym), unit = "episodes")
        s.heatmap?.filter { it.size >= 3 && it[0] in 0..6 && it[1] in 0..23 && it[2] > 0 }?.ifEmpty { null }?.let { hm -> Group("The watch clock") { WatchClock(hm) } }
        if (s.topShows.isNotEmpty()) Group("Most watched") {
            val nav = LocalNav.current
            val max = s.topShows.maxOf { it.eps }.coerceAtLeast(1)
            s.topShows.take(8).forEach { t ->
                Row(Modifier.clip(RoundedCornerShape(6.dp)).tappable(t.showId != null) { t.showId?.let { nav.push(ShowRoute(it)) } }, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Poster(t.poster, Modifier.width(30.dp), radius = 4.dp)
                    Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(t.title, style = T.body(13.5f, 600), color = C.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Box(Modifier.fillMaxWidth(t.eps.toFloat() / max).height(4.dp).clip(CircleShape).background(C.brass))
                    }
                    Text("${t.eps}", style = T.numeric, color = C.inkSoft)
                }
            }
        }
        HBars("Genres", s.genres.take(8).map { it.name to it.count })
        s.completion?.takeIf { it.total > 0 }?.let { c ->
            Group("Your shows") {
                val parts = listOf(Triple("finished", c.finished, C.chartViolet), Triple("caught up", c.upToDate, C.chartGreen), Triple("watching", c.inProgress, C.brass),
                    Triple("not started", c.notStarted, C.chartBlue), Triple("stopped", c.dropped, C.velvet)).filter { it.second > 0 }
                Row(Modifier.fillMaxWidth().height(14.dp).clip(CircleShape)) { parts.forEach { (_, n, col) -> Box(Modifier.weight(n.toFloat()).fillMaxSize().background(col)) } }
                FlowRow(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    parts.forEach { (label, n, col) ->
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) { Box(Modifier.size(7.dp).clip(CircleShape).background(col)); Text("$n $label", style = T.caption, color = C.inkSoft) }
                    }
                }
            }
        }
        HBars("Movies by decade", s.movieDecades.orEmpty().sortedBy { it.dec ?: 0 }.map { it.label to it.c })
        s.ratingHist?.takeIf { it.isNotEmpty() }?.let { h ->
            ChartBlock("Your ratings", (1..10).map { (h[it.toString()] ?: 0).toFloat() }, ticks = (1..10).map { "$it" }, centred = true, colorFor = { MqColors.rating(it + 1) })
        }
        if (adv != null && !adv.isEmpty) {
            SectionHeader("Deeper cuts")
            HBars("Networks", adv.networks.take(6).map { it.name to it.count })
            HBars("Studios", adv.studios.take(6).map { it.name to it.count })
            HBars("Countries", adv.countries.take(6).map { it.name to it.count })
            HBars("Actors", adv.actors.take(8).map { it.name to it.total })
            HBars("Directors", adv.directors.take(6).map { it.name to it.count })
        }
    }
}

@Composable
private fun Group(title: String, content: @Composable () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(9.dp)) { Label(title, color = C.ink); content() }
}

@Composable
private fun HBars(title: String, rows: List<Pair<String, Int>>) {
    if (rows.isEmpty()) return
    val max = rows.maxOf { it.second }.coerceAtLeast(1)
    Group(title) {
        rows.forEach { (name, n) ->
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(name, style = T.sub, color = C.inkSoft, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(0.36f))
                Box(Modifier.weight(0.52f).height(8.dp)) { Box(Modifier.fillMaxWidth(n.toFloat() / max).fillMaxSize().clip(CircleShape).background(C.brass)) }
                Text(n.grouped, style = T.numeric, color = C.ink, modifier = Modifier.weight(0.12f), textAlign = TextAlign.End, maxLines = 1)
            }
        }
    }
}

private val weekdays = listOf("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")

/** Weekday by hour, from the server's `[weekday, hour, count]` [cells]: brighter where you watch more. */
@Composable
private fun WatchClock(cells: List<List<Int>>) {
    val peak = cells.maxBy { it[2] }
    val counts = remember(cells) { cells.associate { (d, h, n) -> d * 24 + h to n } }
    val brass = C.brass; val empty = C.panelRaised
    val height = with(LocalDensity.current) { T.caption.fontSize.toDp() } * 1.5f * 7   // each row fits its letter at any text size
    Text("Busiest on ${weekdays[peak[0]]}s around ${(peak[1] + 11) % 12 + 1} ${if (peak[1] < 12) "AM" else "PM"}", style = T.caption, color = C.inkMuted)
    Row(Modifier.clearAndSetSemantics {}, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        Column(Modifier.height(height)) { weekdays.forEach { Box(Modifier.weight(1f), contentAlignment = Alignment.Center) { Text(it.take(1), style = T.caption, color = C.inkMuted) } } }
        Column(Modifier.weight(1f)) {
            Canvas(Modifier.fillMaxWidth().height(height)) {
                val cw = size.width / 24; val ch = size.height / 7
                for (d in 0..6) for (h in 0..23) {
                    val n = counts[d * 24 + h] ?: 0
                    drawRoundRect(if (n > 0) brass.copy(alpha = 0.15f + 0.85f * n / peak[2]) else empty, Offset(h * cw + 1, d * ch + 1), Size(cw - 2, ch - 2), CornerRadius(2f))
                }
            }
            Row { hourTicks.forEach { Text(it, style = T.caption, color = C.inkMuted, modifier = Modifier.weight(1f)) } }
        }
    }
}

/** Everything watched as a grid with year dividers. */
@Composable
fun WatchedGridScreen(username: String?, kind: String) {
    val session = LocalSession.current
    val nav = LocalNav.current
    // Kept while a title is open on top, so Back returns to the same place in a long list.
    val kept = rememberRetained("watched") { WatchedKept() }
    var items by kept.items
    var next by kept.next
    var total by kept.total
    var failure by remember { mutableStateOf<String?>(null) }
    val who = username ?: "me"
    // Only the skeleton row calls this. If it scrolls off the load is cancelled, and it asks again when it's back.
    suspend fun more() {
        val c = session.client ?: return
        try {
            val p = c.get<WatchedPage>("watched/$who/$kind", mapOf("offset" to next.toString(), "limit" to "60"))
            // Something watched since the last page shifts everything along by one, so a title can come twice.
            items = (items + p.items).distinctBy { it.uniqueId }; next = p.next; total = p.total
        } catch (e: Exception) {
            currentCoroutineContext().ensureActive()   // a cancelled load can still surface its own network error
            failure = e.friendly
        }
    }
    ScreenScaffold(if (kind == "shows") "Shows watched" else "Movies watched", { nav.popBackStack() }) { pad ->
        LazyVerticalGrid(GridCells.Adaptive(104.dp), Modifier.fillMaxSize(), contentPadding = PaddingValues(start = MQ.gutter, end = MQ.gutter, top = pad.calculateTopPadding() + 8.dp, bottom = 32.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
            total?.let { n -> item(span = { GridItemSpan(maxLineSpan) }) { Text("${n.grouped} in all", style = T.sub, color = C.inkMuted) } }
            items.groupBy { it.watchedAt?.take(4) ?: "No date" }.forEach { (year, group) ->
                item(span = { GridItemSpan(maxLineSpan) }, key = "y$year") { SectionHeader(year, count = "${group.size}") }
                items(group, key = { it.uniqueId }) { w -> WatchedTile(w) { nav.push(if (w.type == "show") ShowRoute(w.id) else MovieRoute(w.id)) } }
            }
            if (failure != null) item(span = { GridItemSpan(maxLineSpan) }) { ErrorState(failure ?: "") { failure = null } }
            else if (next != null) item(span = { GridItemSpan(maxLineSpan) }) { LaunchedEffect(next) { more() }; Skeleton(height = 40.dp) }
        }
    }
}

private class WatchedKept {
    val items = mutableStateOf<List<WatchedItem>>(emptyList())
    val next = mutableStateOf<Int?>(0)
    val total = mutableStateOf<Int?>(null)
}
