package dev.kadenthompson.marquee

import android.app.Application
import dev.kadenthompson.marquee.model.Dashboard
import dev.kadenthompson.marquee.model.DiscoverResponse
import dev.kadenthompson.marquee.session.ScreenCache
import dev.kadenthompson.marquee.session.Session

class MarqueeApp : Application() {
    lateinit var session: Session
        private set

    override fun onCreate() {
        super.onCreate()
        ScreenCache.init(this)
        ScreenCache.warm("dashboard", Dashboard.serializer())
        ScreenCache.warm("discover", DiscoverResponse.serializer())
        dev.kadenthompson.marquee.notify.Notifier.createChannels(this)
        session = Session(this)
        dev.kadenthompson.marquee.update.AppUpdater.schedule(this)
    }
}
