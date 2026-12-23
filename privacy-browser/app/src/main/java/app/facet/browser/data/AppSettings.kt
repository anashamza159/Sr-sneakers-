package app.facet.browser.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.content.edit
import kotlin.properties.ReadWriteProperty
import kotlin.reflect.KProperty

enum class ThemeMode(val label: String) { SYSTEM("System"), DARK("Dark"), LIGHT("Light") }

enum class SearchEngine(val label: String, val template: String) {
    DUCKDUCKGO("DuckDuckGo", "https://duckduckgo.com/?q=%s"),
    BRAVE("Brave Search", "https://search.brave.com/search?q=%s"),
    STARTPAGE("Startpage", "https://www.startpage.com/sp/search?query=%s"),
    GOOGLE("Google", "https://www.google.com/search?q=%s"),
    BING("Bing", "https://www.bing.com/search?q=%s"),
}

enum class CookiePolicy(val label: String, val detail: String) {
    ISOLATE("Isolate cross-site cookies", "Each site gets its own separate jar. Recommended"),
    BLOCK_THIRD_PARTY("Block all third-party cookies", "Strictest. Some sign-ins and embeds break"),
    BLOCK_TRACKERS("Block tracker cookies only", "Other third-party cookies are allowed"),
    ALLOW_ALL("Allow all cookies", "No protection"),
}

enum class TrackingLevel(val label: String, val detail: String) {
    OFF("Off", "Trackers are not blocked"),
    STANDARD("Standard", "Blocks ads, analytics and social trackers"),
    STRICT("Strict", "Also blocks fingerprinters, cryptominers and tracking content. Some sites may break"),
}

enum class HttpsMode(val label: String, val detail: String) {
    ALWAYS("Always", "Asks before opening a site without encryption"),
    PRIVATE_ONLY("Private tabs only", "Regular tabs may use unencrypted sites"),
    OFF("Off", "Unencrypted sites open normally"),
}

enum class SecureDns(val label: String, val detail: String) {
    SYSTEM("System or VPN", "Uses the DNS server your phone or VPN provides. Recommended with a VPN"),
    CLOUDFLARE("Cloudflare", "Encrypted. Falls back to system DNS if it is unreachable"),
    QUAD9("Quad9", "Encrypted, blocks known malicious sites. Falls back to system DNS"),
}

/** App-wide settings. Values are stored at once and observed by the interface. */
class AppSettings(context: Context) {
    private val store = context.getSharedPreferences("settings", Context.MODE_PRIVATE)
    var onChange: (() -> Unit)? = null

    var theme by enumSetting("theme", ThemeMode.DARK)
    var searchEngine by enumSetting("search", SearchEngine.DUCKDUCKGO)
    var restoreTabs by boolSetting("restore_tabs", true)
    var saveHistory by boolSetting("save_history", true)

    var cookiePolicy by enumSetting("cookies", CookiePolicy.ISOLATE)
    var trackingLevel by enumSetting("tracking", TrackingLevel.STANDARD)
    var globalPrivacyControl by boolSetting("gpc", true)
    var stripTrackingParameters by boolSetting("strip_params", true)
    var safeBrowsing by boolSetting("safe_browsing", true)

    var httpsMode by enumSetting("https", HttpsMode.ALWAYS)
    var secureDns by enumSetting("dns", SecureDns.SYSTEM)
    var blockLocalNetwork by boolSetting("block_lan", true)

    var javaScript by boolSetting("javascript", true)
    var blockPopups by boolSetting("block_popups", true)
    var blockAutoplay by boolSetting("block_autoplay", true)
    var allowCamera by boolSetting("allow_camera", true)
    var allowMicrophone by boolSetting("allow_microphone", true)

    var forceZoom by boolSetting("force_zoom", true)
    var remoteDebugging by boolSetting("remote_debugging", false)

    private fun boolSetting(key: String, default: Boolean) =
        Setting(store.getBoolean(key, default)) { putBoolean(key, it) }

    private inline fun <reified T : Enum<T>> enumSetting(key: String, default: T): Setting<T> {
        val stored = store.getString(key, null)
        return Setting(enumValues<T>().firstOrNull { it.name == stored } ?: default) { putString(key, it.name) }
    }

    private inner class Setting<T>(initial: T, private val write: SharedPreferences.Editor.(T) -> Unit) :
        ReadWriteProperty<AppSettings, T> {
        private var state by mutableStateOf(initial)
        override fun getValue(thisRef: AppSettings, property: KProperty<*>) = state
        override fun setValue(thisRef: AppSettings, property: KProperty<*>, value: T) {
            if (state == value) return
            state = value
            store.edit { write(value) }
            onChange?.invoke()
        }
    }
}
