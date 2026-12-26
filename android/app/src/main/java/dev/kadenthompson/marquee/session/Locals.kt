package dev.kadenthompson.marquee.session

import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.SnackbarResult
import androidx.compose.runtime.staticCompositionLocalOf

val LocalSession = staticCompositionLocalOf<Session> { error("No Session in scope") }
val LocalSnackbar = staticCompositionLocalOf { SnackbarHostState() }

/** Shows a message now, in place of the one on screen: a run of quick marks shouldn't queue up ten seconds of them. */
suspend fun SnackbarHostState.say(message: String, action: String? = null): SnackbarResult {
    currentSnackbarData?.dismiss()
    return showSnackbar(message, action, duration = SnackbarDuration.Short)
}
