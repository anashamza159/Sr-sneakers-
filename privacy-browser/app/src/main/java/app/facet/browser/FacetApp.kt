package app.facet.browser

import android.app.Application
import android.content.Context
import android.content.res.Configuration
import app.facet.browser.browser.BrowserController
import app.facet.browser.browser.Downloads
import app.facet.browser.browser.Notice
import app.facet.browser.data.AppSettings
import app.facet.browser.data.BrowserDatabase
import app.facet.browser.engine.Engine
import app.facet.browser.engine.ProfileCheck
import app.facet.browser.engine.ProfileStorage
import app.facet.browser.engine.RestartActivity
import app.facet.browser.profile.DeviceFacts
import app.facet.browser.profile.ProfileManager
import java.util.TimeZone
import java.util.concurrent.Executors

/**
 * Android also creates this class in the engine's child processes and in the restart process, so
 * nothing is set up here. [graph] is only touched by [app.facet.browser.ui.MainActivity].
 */
class FacetApp : Application() {
    private var created: AppGraph? = null
    val graph: AppGraph get() = created ?: AppGraph(this).also { created = it }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        // Android resets the process locale list here.
        created?.let {
            it.engine.applyProfileLocales()
            it.engine.runtime.configurationChanged(newConfig)
        }
    }
}

/** Every long-lived object of the browser process, wired in start-up order. */
class AppGraph(private val context: Context) {
    val settings = AppSettings(context)
    val db = BrowserDatabase(context)
    val storage = ProfileStorage(context)
    val io = Executors.newSingleThreadExecutor()

    val profiles = ProfileManager(
        db, storage,
        DeviceFacts(
            engineMajor = Engine.MAJOR_VERSION,
            realCpuCount = Runtime.getRuntime().availableProcessors(),
            knownTimezones = TimeZone.getAvailableIDs().toSet(),
            zonesForCountry = { country ->
                runCatching { android.icu.util.TimeZone.getAvailableIDs(country).toSet() }.getOrDefault(emptySet())
            },
        ),
    )

    val engine: Engine = run {
        val dir = profiles.prepareActiveStorage()
        db.failInterruptedDownloads()
        Engine(context, profiles.active, dir, settings)
    }
    val downloads = Downloads(context, db, profiles.active.id)
    val browser = BrowserController(engine, profiles.active, db, settings, downloads, io)

    private var autoplayBlocked = settings.blockAutoplay
    private var restarting = false

    init {
        settings.onChange = {
            engine.applySettings()
            if (settings.blockAutoplay != autoplayBlocked) {
                autoplayBlocked = settings.blockAutoplay
                engine.forgetAutoplayDecisions()
            }
        }
        downloads.onFinished = { name, ok ->
            browser.notice = Notice(if (ok) "$name downloaded" else "$name could not be downloaded")
        }
    }

    /** Records the switch, then replaces the process so the new profile gets a fresh engine. */
    fun switchProfile(id: String, clearWebsiteData: Boolean) {
        profiles.activate(id, clearWebsiteData)
        restart("Opening ${profiles.byId(id)?.name}")
    }

    /** Opens the built-in page that compares the running profile with what the engine reports. */
    fun openProfileCheck() {
        val url = ProfileCheck.url(profiles.active.config, Engine.MAJOR_VERSION, Runtime.getRuntime().availableProcessors())
        browser.load(browser.selected, url)
    }

    fun restart(message: String) {
        if (restarting) return
        restarting = true
        // First, because the engine ends this process by itself when it has shut down.
        RestartActivity.start(context, message)
        browser.shutdown()
    }
}
