package dev.kadenthompson.marquee

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.platform.LocalConfiguration
import dev.kadenthompson.marquee.design.MarqueeTheme
import dev.kadenthompson.marquee.design.darkBarIcons
import dev.kadenthompson.marquee.design.darkScenes
import dev.kadenthompson.marquee.nav.Navigator
import dev.kadenthompson.marquee.notify.RefreshWorker
import dev.kadenthompson.marquee.session.LocalSession
import dev.kadenthompson.marquee.update.AppUpdater
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val session = (application as MarqueeApp).session
        val clear = android.graphics.Color.TRANSPARENT
        enableEdgeToEdge(SystemBarStyle.dark(clear), SystemBarStyle.dark(clear))
        // Only when freshly started: Android hands a recreated activity its old intent, and following
        // that again would put the link's page back on top of wherever you'd got to since.
        if (savedInstanceState == null) handle(intent)
        setContent {
            // The status and navigation bar icons follow the app's appearance, which can differ from the phone's.
            val dark = when (session.prefs.appearance) { "light" -> false; "dark" -> true; else -> isSystemInDarkTheme() } || darkScenes > 0
            val turned = LocalConfiguration.current   // a rotation puts the icons back to the phone's own setting
            LaunchedEffect(dark, turned) { darkBarIcons(window, !dark) }
            CompositionLocalProvider(LocalSession provides session) {
                MarqueeTheme(session.prefs.appearance) { RootView() }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handle(intent)
    }

    private fun handle(intent: Intent?) {
        val uri = intent?.data ?: return
        // Debug builds: run the background refresh (widgets + inbox check) now, for testing.
        if (BuildConfig.DEBUG && uri.toString() == "marquee://debug/refresh") {
            RefreshWorker.now(this, widgetsOnly = false); return
        }
        if (uri.toString() == AppUpdater.UPDATE_LINK) {
            (application as MarqueeApp).session.scope.launch { AppUpdater.update(applicationContext, interactive = true) }; return
        }
        Navigator.route(uri)?.let(Navigator::open)
    }
}
