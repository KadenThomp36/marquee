package dev.kadenthompson.marquee.update

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import dev.kadenthompson.marquee.BuildConfig
import dev.kadenthompson.marquee.design.C
import dev.kadenthompson.marquee.design.ChipButton
import dev.kadenthompson.marquee.design.T
import dev.kadenthompson.marquee.features.you.SettingsGroup
import dev.kadenthompson.marquee.features.you.ValueRow
import kotlinx.coroutines.launch

/** Once per launch, when the server has a newer build: offer it. "Later" waits for the next launch. */
@Composable
fun UpdatePrompt() {
    if (!AppUpdater.enabled) return
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val state by AppUpdater.state.collectAsState()
    var dismissed by rememberSaveable { mutableStateOf(false) }
    LaunchedEffect(Unit) { AppUpdater.refresh(ctx) }
    val r = (state as? AppUpdater.State.Available)?.release ?: return
    if (dismissed) return
    AlertDialog(onDismissRequest = { dismissed = true }, containerColor = C.panelRaised,
        title = { Text("Marquee ${r.versionName ?: ""} is here", style = T.headline, color = C.ink) },
        text = { Text(r.notes?.takeIf { it.isNotBlank() } ?: "A new version of the app is ready to install.", style = T.body, color = C.inkSoft) },
        confirmButton = { TextButton({ dismissed = true; scope.launch { AppUpdater.update(ctx, interactive = true) } }) { Text("Update", color = C.brass) } },
        dismissButton = { TextButton({ dismissed = true }) { Text("Later", color = C.inkMuted) } })
}

/** Settings › App updates: the version you're on, and a button that checks or installs. */
@Composable
fun AppUpdatesGroup() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val state by AppUpdater.state.collectAsState()
    if (!AppUpdater.enabled) {
        SettingsGroup("App updates") { ValueRow("Version", BuildConfig.VERSION_NAME, "Debug builds don't update themselves.") }
        return
    }
    val (detail, busy) = when (val s = state) {
        AppUpdater.State.Idle -> null to false
        AppUpdater.State.Checking -> "Checking…" to true
        AppUpdater.State.UpToDate -> "You're on the latest version." to false
        is AppUpdater.State.Available -> "Version ${s.release.versionName} is ready." to false
        is AppUpdater.State.Downloading -> "Downloading ${s.release.versionName}…" to true
        is AppUpdater.State.Installing -> "Installing ${s.release.versionName}…" to true
        is AppUpdater.State.Failed -> s.message to false
    }
    SettingsGroup("App updates", "Marquee updates itself from your server, on Wi-Fi, while you're not using it. The first update asks you to allow installs from Marquee.") {
        ValueRow("Version", BuildConfig.VERSION_NAME, detail)
        if (state is AppUpdater.State.Available) ChipButton("Update now", Icons.Filled.SystemUpdate, on = true, enabled = !busy) { scope.launch { AppUpdater.update(ctx, interactive = true) } }
        else ChipButton("Check for updates", enabled = !busy) { scope.launch { AppUpdater.refresh(ctx) } }
    }
}
