package app.facet.browser.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Block
import androidx.compose.material.icons.rounded.Cookie
import androidx.compose.material.icons.rounded.DarkMode
import androidx.compose.material.icons.rounded.DeleteForever
import androidx.compose.material.icons.rounded.Dns
import androidx.compose.material.icons.rounded.Fingerprint
import androidx.compose.material.icons.rounded.History
import androidx.compose.material.icons.rounded.Info
import androidx.compose.material.icons.rounded.Lan
import androidx.compose.material.icons.rounded.LinkOff
import androidx.compose.material.icons.rounded.LocationOn
import androidx.compose.material.icons.rounded.Lock
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.OpenInBrowser
import androidx.compose.material.icons.rounded.OpenInNewOff
import androidx.compose.material.icons.rounded.PhotoCamera
import androidx.compose.material.icons.rounded.PlayDisabled
import androidx.compose.material.icons.rounded.PrivacyTip
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Shield
import androidx.compose.material.icons.rounded.Storage
import androidx.compose.material.icons.rounded.Tab
import androidx.compose.material.icons.rounded.Terminal
import androidx.compose.material.icons.rounded.Usb
import androidx.compose.material.icons.rounded.VideoCall
import androidx.compose.material.icons.rounded.VpnKey
import androidx.compose.material.icons.rounded.ZoomIn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import app.facet.browser.AppGraph
import app.facet.browser.BuildConfig
import app.facet.browser.browser.Downloads
import app.facet.browser.browser.Notice
import app.facet.browser.data.CookiePolicy
import app.facet.browser.data.HttpsMode
import app.facet.browser.data.SearchEngine
import app.facet.browser.data.SecureDns
import app.facet.browser.data.ThemeMode
import app.facet.browser.data.TrackingLevel
import app.facet.browser.engine.Engine
import app.facet.browser.profile.PropertySupport
import app.facet.browser.profile.SupportCategory
import app.facet.browser.ui.MainActivity
import app.facet.browser.ui.Navigator
import app.facet.browser.ui.Screen
import app.facet.browser.ui.components.ChoiceItem
import app.facet.browser.ui.components.Confirm
import app.facet.browser.ui.components.Group
import app.facet.browser.ui.components.Page
import app.facet.browser.ui.components.RowItem
import app.facet.browser.ui.components.ToggleItem
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.mozilla.geckoview.StorageController.ClearFlags

private class ClearTask(val title: String, val text: String, val run: (done: () -> Unit) -> Unit)

@Composable
fun SettingsScreen(graph: AppGraph, activity: MainActivity, nav: Navigator) {
    val s = graph.settings
    val browser = graph.browser
    val profile = graph.profiles.byId(graph.profiles.active.id) ?: graph.profiles.active
    val editProfile = { nav.open(Screen.EditProfile(profile.id)) }
    var clearing by remember { mutableStateOf<ClearTask?>(null) }
    var refresh by remember { mutableIntStateOf(0) }
    val size by produceState<Long?>(null, refresh) { value = withContext(Dispatchers.IO) { graph.storage.sizeBytes(profile.id) } }

    Page("Settings", { nav.back() }) {
        item {
            Group("General") {
                ChoiceItem("Theme", ThemeMode.entries, s.theme, { it.label }, icon = Icons.Rounded.DarkMode) { s.theme = it }
                ChoiceItem("Search engine", SearchEngine.entries, s.searchEngine, { it.label }, icon = Icons.Rounded.Search) { s.searchEngine = it }
                ToggleItem("Reopen tabs on start", "Private tabs are never reopened", s.restoreTabs, Icons.Rounded.Tab) { s.restoreTabs = it }
                RowItem("Set as default browser", "Open links from other apps in the active profile", Icons.Rounded.OpenInBrowser,
                    onClick = { activity.openDefaultBrowserSettings() })
            }
        }
        item {
            Group("Privacy") {
                ChoiceItem("Tracking protection", TrackingLevel.entries, s.trackingLevel, { it.label }, { it.detail }, Icons.Rounded.Shield) { s.trackingLevel = it }
                ChoiceItem("Cookies", CookiePolicy.entries, s.cookiePolicy, { it.label }, { it.detail }, Icons.Rounded.Cookie) { s.cookiePolicy = it }
                ToggleItem("Remove tracking parameters", "Strips known tags such as fbclid from links", s.stripTrackingParameters, Icons.Rounded.LinkOff) { s.stripTrackingParameters = it }
                ToggleItem("Global Privacy Control", "Tells sites not to sell or share your data. Some may ignore it", s.globalPrivacyControl, Icons.Rounded.PrivacyTip) { s.globalPrivacyControl = it }
                ToggleItem("Dangerous site warnings", "Checks addresses against Google's Safe Browsing lists", s.safeBrowsing, Icons.Rounded.Block) { s.safeBrowsing = it }
                ToggleItem("Save history", null, s.saveHistory, Icons.Rounded.History) { s.saveHistory = it }
            }
        }
        item {
            Group("Fingerprint configuration") {
                RowItem("${profile.name} profile", profile.config.summary(), Icons.Rounded.Fingerprint, onClick = editProfile)
                RowItem("Check what pages see", "Compares this profile with what the engine really reports", Icons.Rounded.Info,
                    onClick = { graph.openProfileCheck(); nav.home() })
                RowItem("What can and cannot be changed", icon = Icons.Rounded.Info, onClick = { nav.open(Screen.Limits) })
            }
        }
        item {
            Group("Network protection") {
                RowItem("WebRTC", profile.config.webRtcPolicy.let { "${it.label}. ${it.detail}" }, Icons.Rounded.VideoCall, onClick = editProfile)
                ChoiceItem("HTTPS only", HttpsMode.entries, s.httpsMode, { it.label }, { it.detail }, Icons.Rounded.Lock) { s.httpsMode = it }
                ChoiceItem("DNS", SecureDns.entries, s.secureDns, { it.label }, { it.detail }, Icons.Rounded.Dns) { s.secureDns = it }
                ToggleItem("Guard local network", "Sites must ask before reaching your router, printers or other apps", s.blockLocalNetwork, Icons.Rounded.Lan) { s.blockLocalNetwork = it }
                RowItem("VPN and IP address",
                    "Your VPN app decides your IP address. Profiles only change what the browser tells pages. Changing the language, time zone or location access here never changes your IP, and a VPN does not change them for you.",
                    Icons.Rounded.VpnKey)
            }
        }
        item {
            Group("Website permissions") {
                RowItem("Location", profile.config.locationPolicy.let { "${it.label}. ${it.detail}" }, Icons.Rounded.LocationOn, onClick = editProfile)
                ToggleItem("Camera", "Sites may ask to use it", s.allowCamera, Icons.Rounded.PhotoCamera) { s.allowCamera = it }
                ToggleItem("Microphone", "Sites may ask to use it", s.allowMicrophone, Icons.Rounded.Mic) { s.allowMicrophone = it }
                ToggleItem("Block pop-ups", null, s.blockPopups, Icons.Rounded.OpenInNewOff) { s.blockPopups = it }
                ToggleItem("Block autoplay with sound", null, s.blockAutoplay, Icons.Rounded.PlayDisabled) { s.blockAutoplay = it }
                ToggleItem("JavaScript", "When off, many sites do not work. You can allow single sites from the lock icon", s.javaScript, Icons.Rounded.Terminal) { s.javaScript = it }
            }
        }
        item {
            Group("Storage management") {
                RowItem("Website data in ${profile.name}", size?.let(Downloads::readableSize) ?: "Measuring…", Icons.Rounded.Storage)
                RowItem("Clear cache", "Frees space. You stay signed in", Icons.Rounded.DeleteForever, onClick = {
                    clearing = ClearTask("Clear cache?", "Images and files saved for speed in ${profile.name} are removed.") { done ->
                        browser.clearProfileData(ClearFlags.ALL_CACHES, done)
                    }
                })
                RowItem("Clear cookies and site data", "Signs you out everywhere in this profile", Icons.Rounded.DeleteForever, onClick = {
                    clearing = ClearTask("Clear cookies and site data?", "Removes cookies, storage, service workers and site permissions in ${profile.name}. Other profiles are not touched.") { done ->
                        browser.clearProfileData(ClearFlags.ALL, done)
                    }
                })
                RowItem("Clear history", "Browsing history in this profile", Icons.Rounded.DeleteForever, onClick = {
                    clearing = ClearTask("Clear history?", "All browsing history in ${profile.name} is removed.") { done ->
                        graph.io.execute { graph.db.clearHistory(profile.id); activity.runOnUiThread(done) }
                    }
                })
            }
        }
        item {
            Group("Advanced settings") {
                ToggleItem("Always allow zoom", "Even where a site forbids it", s.forceZoom, Icons.Rounded.ZoomIn) { s.forceZoom = it }
                ToggleItem("USB debugging of pages", "Lets a connected computer inspect pages. Keep off when not in use", s.remoteDebugging, Icons.Rounded.Usb) { s.remoteDebugging = it }
            }
        }
        item {
            Group("About") {
                RowItem("Facet Browser", "Version ${BuildConfig.VERSION_NAME}")
                RowItem("Engine", "Mozilla GeckoView ${Engine.VERSION}, under the Mozilla Public License 2.0. This app is not made or endorsed by Mozilla.")
                RowItem("What this app is for", "Keeping separate browsing environments and testing sites. It reduces tracking but does not make you anonymous, and sites can still recognise you.")
            }
        }
    }
    clearing?.let { task ->
        Confirm(task.title, task.text, "Clear", true, { clearing = null }) {
            task.run { refresh++; browser.notice = Notice("Cleared") }
        }
    }
}

@Composable
fun LimitsScreen(nav: Navigator) = Page("What can be changed", { nav.back() }) {
    items(SupportCategory.entries) { category ->
        Group(category.label) {
            Column(Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp, top = 10.dp)) {
                Text(category.detail, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            PropertySupport.all.filter { it.category == category }.forEach { RowItem(it.name, it.detail) }
        }
    }
}
