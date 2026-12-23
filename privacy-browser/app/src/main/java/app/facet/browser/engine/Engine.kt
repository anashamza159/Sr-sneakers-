package app.facet.browser.engine

import android.content.Context
import android.os.Handler
import android.os.LocaleList
import android.os.Looper
import app.facet.browser.data.AppSettings
import app.facet.browser.data.CookiePolicy
import app.facet.browser.data.HttpsMode
import app.facet.browser.data.SecureDns
import app.facet.browser.data.ThemeMode
import app.facet.browser.data.TrackingLevel
import app.facet.browser.profile.Profile
import org.mozilla.geckoview.BuildConfig as GeckoBuild
import org.mozilla.geckoview.ContentBlocking
import org.mozilla.geckoview.GeckoRuntime
import org.mozilla.geckoview.GeckoRuntimeSettings
import org.mozilla.geckoview.GeckoSession.PermissionDelegate.ContentPermission
import org.mozilla.geckoview.GeckoSession.PermissionDelegate
import java.io.File

/**
 * Owns the one engine instance of this process. A process serves one profile only; switching
 * profile replaces the process (see [RestartActivity]).
 */
class Engine(
    private val context: Context,
    private val profile: Profile,
    private val dataDir: File,
    private val settings: AppSettings,
) {
    val runtime: GeckoRuntime

    init {
        val config = profile.config
        applyProfileLocales()

        val startupFile = File(context.noBackupFilesDir, "engine-start.yaml")
        startupFile.writeText(EngineConfig.from(config, MAJOR_VERSION).toYaml())

        val builder = GeckoRuntimeSettings.Builder()
            .arguments(arrayOf("-profile", dataDir.absolutePath))
            .configFilePath(startupFile.absolutePath)
            .aboutConfigEnabled(false)
            .contentBlocking(ContentBlocking.Settings.Builder().build())
        if (config.languages.isNotEmpty()) builder.locales(config.languages.toTypedArray())
        config.screen?.let {
            builder.displayDensityOverride(it.pixelRatio.toFloat())
            builder.screenSizeOverride(it.physicalWidth, it.physicalHeight)
        }
        runtime = GeckoRuntime.create(context, builder.build())
        applySettings()
    }

    /**
     * Gecko appends the app's locale list to Accept-Language. Setting that list to the profile's
     * languages keeps the phone's own languages from leaking into requests.
     */
    fun applyProfileLocales() {
        val languages = profile.config.languages
        if (languages.isNotEmpty()) LocaleList.setDefault(LocaleList.forLanguageTags(languages.joinToString(",")))
    }

    fun applySettings() {
        val s = runtime.settings
        s.contentBlocking.apply {
            setCookieBehavior(cookieBehavior(settings.cookiePolicy))
            setCookieBehaviorPrivateMode(cookieBehavior(settings.cookiePolicy))
            val level = settings.trackingLevel
            setAntiTracking(
                when (level) {
                    TrackingLevel.OFF -> ContentBlocking.AntiTracking.NONE
                    TrackingLevel.STANDARD ->
                        ContentBlocking.AntiTracking.AD or ContentBlocking.AntiTracking.ANALYTIC or
                            ContentBlocking.AntiTracking.SOCIAL
                    TrackingLevel.STRICT -> ContentBlocking.AntiTracking.STRICT
                },
            )
            setEnhancedTrackingProtectionLevel(
                when (level) {
                    TrackingLevel.OFF -> ContentBlocking.EtpLevel.NONE
                    TrackingLevel.STANDARD -> ContentBlocking.EtpLevel.DEFAULT
                    TrackingLevel.STRICT -> ContentBlocking.EtpLevel.STRICT
                },
            )
            setStrictSocialTrackingProtection(level == TrackingLevel.STRICT)
            setQueryParameterStrippingEnabled(settings.stripTrackingParameters)
            setQueryParameterStrippingPrivateBrowsingEnabled(settings.stripTrackingParameters)
            setSafeBrowsing(
                if (settings.safeBrowsing) ContentBlocking.SafeBrowsing.DEFAULT else ContentBlocking.SafeBrowsing.NONE,
            )
        }
        s.setGlobalPrivacyControl(settings.globalPrivacyControl)
        s.setAllowInsecureConnections(
            when (settings.httpsMode) {
                HttpsMode.ALWAYS -> GeckoRuntimeSettings.HTTPS_ONLY
                HttpsMode.PRIVATE_ONLY -> GeckoRuntimeSettings.HTTPS_ONLY_PRIVATE
                HttpsMode.OFF -> GeckoRuntimeSettings.ALLOW_ALL
            },
        )
        when (settings.secureDns) {
            SecureDns.SYSTEM -> s.setTrustedRecursiveResolverMode(GeckoRuntimeSettings.TRR_MODE_DISABLED)
            SecureDns.CLOUDFLARE -> useResolver("https://mozilla.cloudflare-dns.com/dns-query")
            SecureDns.QUAD9 -> useResolver("https://dns.quad9.net/dns-query")
        }
        s.setLnaEnabled(settings.blockLocalNetwork)
        s.setLnaBlocking(settings.blockLocalNetwork)
        s.setForceUserScalableEnabled(settings.forceZoom)
        s.setRemoteDebuggingEnabled(settings.remoteDebugging)
        s.setPreferredColorScheme(
            when (settings.theme) {
                ThemeMode.SYSTEM -> GeckoRuntimeSettings.COLOR_SCHEME_SYSTEM
                ThemeMode.DARK -> GeckoRuntimeSettings.COLOR_SCHEME_DARK
                ThemeMode.LIGHT -> GeckoRuntimeSettings.COLOR_SCHEME_LIGHT
            },
        )
    }

    private fun useResolver(uri: String) {
        runtime.settings.setTrustedRecursiveResolverUri(uri)
        runtime.settings.setTrustedRecursiveResolverMode(GeckoRuntimeSettings.TRR_MODE_FIRST)
    }

    /** The engine remembers its answer per site, so a changed autoplay setting must reset them. */
    fun forgetAutoplayDecisions() {
        runtime.storageController.allPermissions.accept { list ->
            list.orEmpty().filter {
                it.permission == PermissionDelegate.PERMISSION_AUTOPLAY_AUDIBLE ||
                    it.permission == PermissionDelegate.PERMISSION_AUTOPLAY_INAUDIBLE
            }.forEach { runtime.storageController.setPermission(it, ContentPermission.VALUE_PROMPT) }
        }
    }

    /** Stops the engine so cookies and storage reach the disk, then calls [done] exactly once. */
    fun shutdown(done: () -> Unit) {
        val main = Handler(Looper.getMainLooper())
        var finished = false
        val finish = Runnable {
            if (!finished) {
                finished = true
                done()
            }
        }
        runtime.delegate = GeckoRuntime.Delegate { main.post(finish) }
        runtime.shutdown()
        main.postDelayed(finish, SHUTDOWN_LIMIT_MS)
    }

    private fun cookieBehavior(policy: CookiePolicy) = when (policy) {
        CookiePolicy.ISOLATE -> ContentBlocking.CookieBehavior.ACCEPT_FIRST_PARTY_AND_ISOLATE_OTHERS
        CookiePolicy.BLOCK_THIRD_PARTY -> ContentBlocking.CookieBehavior.ACCEPT_FIRST_PARTY
        CookiePolicy.BLOCK_TRACKERS -> ContentBlocking.CookieBehavior.ACCEPT_NON_TRACKERS
        CookiePolicy.ALLOW_ALL -> ContentBlocking.CookieBehavior.ACCEPT_ALL
    }

    companion object {
        private const val SHUTDOWN_LIMIT_MS = 6_000L
        val VERSION: String = GeckoBuild.MOZILLA_VERSION
        val MAJOR_VERSION: Int = VERSION.substringBefore('.').toInt()
    }
}
