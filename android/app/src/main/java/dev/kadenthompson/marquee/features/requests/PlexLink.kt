package dev.kadenthompson.marquee.features.requests

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.LiveTv
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.listSaver
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.unit.dp
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.design.mqPanel
import dev.kadenthompson.marquee.model.OverseerrAccount
import dev.kadenthompson.marquee.model.PlexPin
import dev.kadenthompson.marquee.model.PlexPinPoll
import dev.kadenthompson.marquee.net.ApiError
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.session.LocalSession
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

private val PinSaver = listSaver<PlexPin?, Any>({ pin -> pin?.let { listOf(it.id, it.code, it.url) } ?: emptyList() }, { if (it.isEmpty()) null else PlexPin(it[0] as Long, it[1] as String, it[2] as String) })

/**
 * Links Plex: opens Plex with a code, then waits for the server to say it went through.
 * The code is saved, since the way there leads out of the app. [idle] shows while nothing
 * is under way and gets the function that starts it.
 */
@Composable
fun PlexLinkControls(onLinked: suspend () -> Unit, idle: @Composable (start: () -> Unit) -> Unit = { start -> ChipButton("Link Plex", Icons.Filled.LiveTv, on = true, onClick = start) }) {
    val session = LocalSession.current
    val uri = LocalUriHandler.current
    var pin by rememberSaveable(stateSaver = PinSaver) { mutableStateOf<PlexPin?>(null) }
    var failure by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(pin?.id) {
        val p = pin ?: return@LaunchedEffect
        repeat(200) {
            delay(3000)
            val poll = runCatching { session.client?.get<PlexPinPoll>("plex/pin/${p.id}") }
            if (poll.getOrNull()?.linked == true) {
                // In the app's scope: what it reloads can take these controls away, and this effect with them.
                session.scope.launch { onLinked() }.join()
                pin = null; return@LaunchedEffect
            }
            // 410: Plex dropped the code. Anything else may pass, so keep asking.
            (poll.exceptionOrNull() as? ApiError.Http)?.takeIf { it.status == 410 }?.let { failure = it.friendly; pin = null; return@LaunchedEffect }
        }
        pin = null; failure = "Plex didn’t confirm it in time. Try again."
    }
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        pin?.let { p ->
            Text("Approve it in Plex with code ${p.code}", style = T.sub, color = C.inkSoft)
            ChipButton("Open Plex again") { runCatching { uri.openUri(p.url) } }
        } ?: idle {
            failure = null
            session.scope.launch {
                try { session.client?.post<PlexPin>("plex/pin")?.let { pin = it; runCatching { uri.openUri(it.url) } } }
                catch (e: Exception) { session.handle(e); failure = "Couldn’t reach Plex: ${e.friendly}" }
            }
        }
        failure?.let { ErrorLine(it) }
    }
}

/** In place of the request form for someone the server would refuse: why, and what they can do about it. */
@Composable
fun RequestBlocked(account: OverseerrAccount) {
    val session = LocalSession.current
    var asking by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxWidth().mqPanel(16.dp).padding(15.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(if (account.canLink) "Link Plex to request" else "You can’t request yet", style = T.headline, color = C.ink)
        Text(if (account.canLink) "Requests are sent from your Plex account." else account.reason ?: "Overseerr doesn’t know your Plex account.", style = T.sub, color = C.inkSoft)
        if (account.canLink) PlexLinkControls(onLinked = { session.loadRequestAccount() })
        else if (account.problem == OverseerrAccount.UNAVAILABLE) ChipButton("Try again", enabled = !asking) { session.scope.launch { asking = true; session.loadRequestAccount(); asking = false } }
    }
}
