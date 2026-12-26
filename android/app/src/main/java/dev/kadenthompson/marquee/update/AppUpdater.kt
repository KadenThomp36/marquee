package dev.kadenthompson.marquee.update

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import android.util.Log
import androidx.core.content.IntentCompat
import androidx.core.content.edit
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.ProcessLifecycleOwner
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import dev.kadenthompson.marquee.BuildConfig
import dev.kadenthompson.marquee.MainActivity
import dev.kadenthompson.marquee.net.Http
import dev.kadenthompson.marquee.net.MarqueeClient
import dev.kadenthompson.marquee.notify.Background
import dev.kadenthompson.marquee.notify.Notifier
import java.io.File
import java.io.IOException
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import okhttp3.Request

/** What `/api/android/latest` says about the newest APK the server holds. */
@Serializable
data class AndroidRelease(
    val versionCode: Int = 0,
    val versionName: String? = null,
    val size: Long? = null,
    val sha256: String? = null,
    val notes: String? = null,
    val url: String? = null,
)

/**
 * The sideloaded app updates itself from the server it's paired with. The server
 * holds one signed APK (`android/publish.sh` puts it there). We download it, check its
 * SHA-256, and hand it to PackageInstaller.
 *
 * The first update asks the user to allow installs from Marquee and confirm, because
 * the browser was the installer of record. After that Marquee is the installer of
 * record, so on Android 12+ updates install silently (`USER_ACTION_NOT_REQUIRED`).
 * Debug builds never update: they're a different package.
 */
object AppUpdater {
    val enabled get() = !BuildConfig.DEBUG

    sealed interface State {
        data object Idle : State
        data object Checking : State
        data object UpToDate : State
        data class Available(val release: AndroidRelease) : State
        data class Downloading(val release: AndroidRelease) : State
        data class Installing(val release: AndroidRelease) : State
        data class Failed(val message: String) : State
    }

    private val _state = MutableStateFlow<State>(State.Idle)
    val state: StateFlow<State> = _state
    private val lock = Mutex()
    private const val TAG = "MarqueeUpdate"
    private const val NOTIFY_ID = 7_001

    private fun prefs(c: Context) = c.applicationContext.getSharedPreferences("update", Context.MODE_PRIVATE)

    private val inForeground get() = ProcessLifecycleOwner.get().lifecycle.currentState.isAtLeast(Lifecycle.State.STARTED)

    /** The newer release, if the server has one; null when up to date. Throws when the server can't be asked. */
    suspend fun check(client: MarqueeClient): AndroidRelease? =
        client.get<AndroidRelease>("android/latest")
            .takeIf { it.versionCode > BuildConfig.VERSION_CODE && !it.sha256.isNullOrBlank() }

    /** Settings › Check for updates: report only. */
    suspend fun refresh(context: Context) {
        // A download already under way has more to say than another check would.
        if (!enabled || lock.isLocked) return
        val client = Background.client(context) ?: return
        _state.value = State.Checking
        _state.value = try {
            check(client)?.let { State.Available(it) } ?: State.UpToDate
        } catch (e: CancellationException) {
            _state.value = State.Idle
            throw e
        } catch (e: Exception) {
            Log.w(TAG, "check failed", e)
            State.Failed("Couldn't check for updates.")
        }
    }

    /**
     * Download and install now. `interactive` is true when the user asked (Settings, or
     * the "update ready" notification): a confirmation prompt opens straight away.
     */
    suspend fun update(context: Context, interactive: Boolean): Boolean = lock.withLock {
        if (!enabled) return false
        val ctx = context.applicationContext
        val client = Background.client(ctx) ?: return false
        if (interactive) _state.value = State.Checking
        val newer = try { check(client) } catch (e: CancellationException) {
            if (interactive) _state.value = State.Idle
            throw e
        } catch (e: Exception) {
            Log.w(TAG, "check failed", e)
            if (interactive) _state.value = State.Failed("Couldn't check for updates.")
            return false
        }
        val release = newer ?: run { if (interactive) _state.value = State.UpToDate; return false }
        // Replacing the app kills it. Don't do that to someone mid-scroll unless they asked.
        if (!interactive && inForeground) { _state.value = State.Available(release); return false }
        _state.value = State.Downloading(release)
        val apk = try { download(ctx, client, release) } catch (e: CancellationException) {
            _state.value = State.Idle
            throw e
        } catch (e: Exception) {
            Log.w(TAG, "download failed", e)
            _state.value = State.Failed("The download didn't finish. Try again on a better connection.")
            return false
        }
        _state.value = State.Installing(release)
        prefs(ctx).edit { putBoolean("interactive", interactive); putString("pending_name", release.versionName) }
        return try { install(ctx, apk); true } catch (e: Exception) {
            Log.w(TAG, "install failed", e)
            _state.value = State.Failed("Android wouldn't start the install.")
            false
        }
    }

    private suspend fun download(ctx: Context, client: MarqueeClient, r: AndroidRelease): File = withContext(Dispatchers.IO) {
        val dir = File(ctx.cacheDir, "updates").apply { mkdirs() }
        val target = File(dir, "marquee-${r.versionCode}.apk")
        dir.listFiles()?.filter { it != target }?.forEach { it.delete() }
        if (target.exists() && sha256(target).equals(r.sha256, true)) return@withContext target
        val part = File(dir, "${target.name}.part")
        val req = Request.Builder()
            .url("${client.server.baseUrl}${r.url ?: "/api/android/marquee.apk"}")
            .header("Authorization", "Bearer ${client.server.token}")
            .build()
        Http.client.newBuilder().callTimeout(10, TimeUnit.MINUTES).readTimeout(60, TimeUnit.SECONDS).build()
            .newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) throw IOException("HTTP ${resp.code}")
                part.outputStream().use { out -> resp.body.byteStream().copyTo(out) }
            }
        val got = sha256(part)
        if (!got.equals(r.sha256, true)) { part.delete(); throw IOException("checksum mismatch") }
        part.renameTo(target)
        target
    }

    private fun sha256(f: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        f.inputStream().use { input ->
            val buf = ByteArray(64 * 1024)
            while (true) { val n = input.read(buf); if (n < 0) break; md.update(buf, 0, n) }
        }
        return md.digest().joinToString("") { "%02x".format(it) }
    }

    private fun install(ctx: Context, apk: File) {
        val installer = ctx.packageManager.packageInstaller
        // Drop any half-finished session of ours from an earlier try.
        installer.mySessions.forEach { runCatching { installer.abandonSession(it.sessionId) } }
        val params = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL).apply {
            setAppPackageName(ctx.packageName)
            setSize(apk.length())
            if (Build.VERSION.SDK_INT >= 31) setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED)
        }
        val id = installer.createSession(params)
        installer.openSession(id).use { s ->
            s.openWrite("marquee.apk", 0, apk.length()).use { out ->
                apk.inputStream().use { it.copyTo(out) }
                s.fsync(out)
            }
            val status = PendingIntent.getBroadcast(ctx, id, Intent(ctx, InstallReceiver::class.java),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE)
            s.commit(status.intentSender)
        }
    }

    internal fun onStatus(ctx: Context, intent: Intent) {
        val status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)
        val name = prefs(ctx).getString("pending_name", null)
        when (status) {
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                val confirm = IntentCompat.getParcelableExtra(intent, Intent.EXTRA_INTENT, Intent::class.java)
                if (confirm != null && (inForeground || prefs(ctx).getBoolean("interactive", false))) {
                    runCatching { ctx.startActivity(confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
                        .onFailure { notifyReady(ctx, name) }
                } else notifyReady(ctx, name)
                _state.value = State.Idle
            }
            PackageInstaller.STATUS_SUCCESS -> _state.value = State.UpToDate
            PackageInstaller.STATUS_FAILURE_ABORTED -> _state.value = State.Idle  // they tapped Cancel
            else -> {
                Log.w(TAG, "install status $status: ${intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE)}")
                _state.value = State.Failed(
                    if (status == PackageInstaller.STATUS_FAILURE_CONFLICT || status == PackageInstaller.STATUS_FAILURE_INCOMPATIBLE)
                        "This update is signed differently from the app you have. Uninstall Marquee and download it again from Settings on the web."
                    else "The update didn't install."
                )
            }
        }
    }

    /** Background update that needs a tap: one notification per version. */
    private fun notifyReady(ctx: Context, name: String?) {
        val p = prefs(ctx)
        if (p.getString("notified", null) == name) return
        p.edit { putString("notified", name) }
        Notifier.showIntent(ctx, NOTIFY_ID, "Marquee ${name ?: ""} is ready".replace("  ", " "),
            "Tap to install the update.", Intent(ctx, MainActivity::class.java).setAction(Intent.ACTION_VIEW).setData(Uri.parse(UPDATE_LINK)))
    }

    const val UPDATE_LINK = "marquee://update"

    fun schedule(context: Context) {
        if (!enabled) return
        val req = PeriodicWorkRequestBuilder<UpdateWorker>(6, TimeUnit.HOURS)
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.UNMETERED).setRequiresBatteryNotLow(true).build())
            .build()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork("marquee-update", ExistingPeriodicWorkPolicy.KEEP, req)
    }
}

class InstallReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) = AppUpdater.onStatus(context.applicationContext, intent)
}

/** Every six hours on Wi-Fi: fetch a newer build and install it while the app isn't on screen. */
class UpdateWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        runCatching { AppUpdater.update(applicationContext, interactive = false) }
        return Result.success()
    }
}
