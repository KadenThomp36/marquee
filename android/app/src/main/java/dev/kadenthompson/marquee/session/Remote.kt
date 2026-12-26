package dev.kadenthompson.marquee.session

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewmodel.compose.viewModel
import dev.kadenthompson.marquee.net.MarqueeClient
import dev.kadenthompson.marquee.net.MarqueeJson
import dev.kadenthompson.marquee.net.friendly
import dev.kadenthompson.marquee.net.sha1Hex
import java.io.File
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.serialization.KSerializer
import kotlinx.serialization.serializer

/**
 * The last good copy of each screen, in memory and on disk — so back-navigation never
 * flashes a skeleton and a launch without the server shows yesterday's paper.
 * Cleared on unpair, along with everything else.
 */
object ScreenCache {
    private val memory = object : LinkedHashMap<String, Any>(64, 0.75f, true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<String, Any>?) = size > 80
    }
    private var dir: File? = null
    // One at a time and in order, so a clear on unpair can't be undone by a write queued before it.
    private val disk = CoroutineScope(SupervisorJob() + Dispatchers.IO.limitedParallelism(1))

    fun init(context: Context) { dir = File(context.cacheDir, "screens") }

    private fun file(key: String): File? = dir?.let { File(it, "${sha1Hex(key)}.json") }

    /** Read a screen's saved copy ahead of time, off the main thread, so the first frame doesn't wait for the disk. */
    fun <T> warm(key: String, s: KSerializer<T>) { disk.launch { get(key, s) } }

    @Suppress("UNCHECKED_CAST")
    fun <T> get(key: String, s: KSerializer<T>): T? {
        synchronized(memory) { memory[key]?.let { return it as T } }
        val f = file(key) ?: return null
        if (!f.exists()) return null
        return runCatching { MarqueeJson.decodeFromString(s, f.readText()) }.getOrNull()?.also {
            synchronized(memory) { memory.putIfAbsent(key, it as Any) }
        }
    }

    fun <T> put(key: String, value: T, s: KSerializer<T>, disk: Boolean) {
        synchronized(memory) { memory[key] = value as Any }
        if (disk) this.disk.launch {
            runCatching { file(key)?.apply { parentFile?.mkdirs() }?.writeText(MarqueeJson.encodeToString(s, value)) }
        }
    }

    fun clear() {
        synchronized(memory) { memory.clear() }
        disk.launch { dir?.listFiles()?.forEach { it.delete() } }
    }
}

/** One screen's worth of data, stale-while-revalidate. */
class Remote<T>(
    private val key: String,
    private val serializer: KSerializer<T>,
    private val session: Session,
    private val scope: CoroutineScope,
    private val disk: Boolean,
    private val fetch: suspend (MarqueeClient) -> T,
) {
    var value by mutableStateOf<T?>(ScreenCache.get(key, serializer))
        private set
    var error by mutableStateOf<String?>(null); private set
    var loading by mutableStateOf(false); private set
    /** What's on screen came from cache and the network hasn't answered yet. */
    var stale by mutableStateOf(value != null); private set
    var refreshing by mutableStateOf(false); private set

    private var newest = 0
    private var running = 0
    private var edits = 0

    /** Ask the server. When loads overlap the newest one wins, so a reload is never dropped for an older one. */
    suspend fun load() {
        val client = session.client ?: return
        val mine = ++newest
        running++; loading = true
        try {
            var before = edits
            var fresh = fetch(client)
            // Something was marked while this was in the air, so the answer may predate it.
            if (edits != before) { before = edits; fresh = fetch(client) }
            if (mine != newest) return
            error = null; stale = false
            if (edits != before) return
            if (fresh != value) value = fresh
            ScreenCache.put(key, fresh, serializer, disk)
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Throwable) {
            session.handle(e)
            if (mine == newest) { if (value == null) error = e.friendly else stale = true }
        } finally {
            running--; loading = running > 0
        }
    }

    fun refresh() = scope.launch { refreshing = true; try { load() } finally { refreshing = false } }

    /** Patch what's on screen without a refetch — after a punch, a rating, a list edit. */
    fun mutate(change: (T) -> T) {
        val cur = value ?: return
        val next = change(cur)
        edits++
        value = next
        ScreenCache.put(key, next, serializer, disk)
    }

    private var sending = 0
    private var agreed: T? = null

    /**
     * Show [change] now and [send] it. If that fails the page goes back to what the server last
     * agreed to, not to a guess, even with several quick taps on their way at once. Then it throws.
     */
    suspend fun <R> attempt(change: (T) -> T, send: suspend () -> R): R {
        if (sending++ == 0) agreed = value
        mutate(change)
        try {
            return send().also { agreed = agreed?.let(change) }
        } catch (e: Exception) {
            agreed?.let { last -> mutate { last } }
            throw e
        } finally { sending-- }
    }
}

@Composable
inline fun <reified T> rememberRemote(
    key: String,
    disk: Boolean = false,
    vararg reloadKeys: Any?,
    noinline fetch: suspend (MarqueeClient) -> T,
): Remote<T> {
    val session = LocalSession.current
    val scope = rememberCoroutineScope()
    val s = remember { serializer<T>() }
    val remote = remember(key) { Remote(key, s, session, scope, disk, fetch) }
    LaunchedEffect(remote, *reloadKeys) { remote.load() }
    return remote
}

/** Holds what [rememberRetained] keeps. Lives as long as its place in the back stack. */
class Retained : ViewModel() { val kept = HashMap<String, Any>() }

/**
 * Like `remember`, but still there when you come back from a page pushed on top: search
 * results, pages of history already scrolled through. Gone when the screen itself is.
 */
@Composable
inline fun <reified T : Any> rememberRetained(key: String, crossinline init: () -> T): T {
    val owner = viewModel<Retained>()
    return remember(key) { owner.kept.getOrPut(key) { init() } as T }
}
