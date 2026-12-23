package app.facet.browser.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.Bookmark
import androidx.compose.material.icons.rounded.BookmarkBorder
import androidx.compose.material.icons.rounded.Check
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Computer
import androidx.compose.material.icons.rounded.DeleteSweep
import androidx.compose.material.icons.rounded.Download
import androidx.compose.material.icons.rounded.Fingerprint
import androidx.compose.material.icons.rounded.FindInPage
import androidx.compose.material.icons.rounded.History
import androidx.compose.material.icons.rounded.Home
import androidx.compose.material.icons.rounded.ManageAccounts
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Settings
import androidx.compose.material.icons.rounded.Share
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.material.icons.rounded.VisibilityOff
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.facet.browser.AppGraph
import app.facet.browser.browser.BrowserTab
import app.facet.browser.browser.Notice
import app.facet.browser.browser.UrlInput
import app.facet.browser.data.Bookmark
import app.facet.browser.profile.Profile
import app.facet.browser.ui.Navigator
import app.facet.browser.ui.Screen
import app.facet.browser.ui.components.ChoiceItem
import app.facet.browser.ui.components.Confirm
import app.facet.browser.ui.components.Group
import app.facet.browser.ui.components.ProfileBadge
import app.facet.browser.ui.components.RowItem
import app.facet.browser.ui.components.ToggleItem
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.mozilla.geckoview.GeckoSession.PermissionDelegate
import org.mozilla.geckoview.GeckoSession.PermissionDelegate.ContentPermission

@Composable
fun StartPage(graph: AppGraph, profile: Profile, nav: Navigator, onSearch: () -> Unit) {
    val bookmarks by produceState(emptyList<Bookmark>()) {
        value = withContext(Dispatchers.IO) { graph.db.bookmarks(profile.id) }
    }
    val private = graph.browser.selected.isPrivate
    LazyColumn(
        Modifier.widthIn(max = 640.dp).fillMaxSize(),
        contentPadding = androidx.compose.foundation.layout.PaddingValues(20.dp),
        verticalArrangement = Arrangement.spacedBy(18.dp),
    ) {
        item {
            Column(
                Modifier.fillMaxWidth().padding(top = 28.dp, bottom = 6.dp),
                horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                ProfileBadge(profile.icon, profile.color, 76.dp)
                Text(if (private) "Private tab" else profile.name, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold)
                Text(
                    if (private) "History and website data from private tabs disappear when you close them. This tab still uses the ${profile.name} configuration."
                    else profile.config.summary(),
                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center,
                )
            }
        }
        item {
            Surface(onClick = onSearch, shape = RoundedCornerShape(27.dp), color = MaterialTheme.colorScheme.surfaceContainerHigh) {
                Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Rounded.Search, null, Modifier.padding(end = 12.dp), tint = MaterialTheme.colorScheme.primary)
                    Text("Search or enter address", color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Tile(Icons.Rounded.Download, "Downloads", Modifier.weight(1f)) { nav.open(Screen.Downloads) }
                Tile(Icons.Rounded.Fingerprint, "Check profile", Modifier.weight(1f)) { graph.openProfileCheck() }
                Tile(Icons.Rounded.Settings, "Settings", Modifier.weight(1f)) { nav.open(Screen.Settings) }
            }
        }
        if (bookmarks.isNotEmpty()) item {
            Group("Bookmarks") {
                bookmarks.take(6).forEach { b ->
                    RowItem(b.title, UrlInput.display(b.url), Icons.Rounded.Bookmark, onClick = { graph.browser.submit(b.url) })
                }
            }
        }
    }
}

@Composable
private fun Tile(icon: ImageVector, label: String, modifier: Modifier = Modifier, active: Boolean = false, onClick: () -> Unit) {
    Surface(
        onClick = onClick, modifier = modifier.heightIn(min = 84.dp), shape = MaterialTheme.shapes.medium,
        color = if (active) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceContainerHigh,
    ) {
        Column(
            Modifier.padding(horizontal = 4.dp, vertical = 12.dp), horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterVertically),
        ) {
            Icon(icon, null, tint = MaterialTheme.colorScheme.primary)
            Text(label, style = MaterialTheme.typography.labelMedium.copy(letterSpacing = 0.sp), textAlign = TextAlign.Center, maxLines = 2)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Sheet(onClose: () -> Unit, content: @Composable () -> Unit) = ModalBottomSheet(
    onDismissRequest = onClose, sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
    containerColor = MaterialTheme.colorScheme.surfaceContainerLow,
) { content() }

@Composable
fun MenuSheet(
    graph: AppGraph, tab: BrowserTab, nav: Navigator, onClose: () -> Unit,
    onFind: () -> Unit, onSite: () -> Unit, onShare: () -> Unit,
) = Sheet(onClose) {
    val browser = graph.browser
    val web = UrlInput.isWeb(tab.url)
    var bookmarked by remember { mutableStateOf<Boolean?>(null) }
    LaunchedEffect(tab.url) {
        bookmarked = withContext(Dispatchers.IO) { graph.db.bookmarks(browser.profile.id).any { it.url == tab.url } }
    }
    fun go(screen: Screen) { onClose(); nav.open(screen) }

    Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 20.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Tile(Icons.Rounded.Settings, "Settings", Modifier.weight(1f)) { go(Screen.Settings) }
            Tile(Icons.Rounded.Download, "Downloads", Modifier.weight(1f)) { go(Screen.Downloads) }
            Tile(Icons.Rounded.Bookmark, "Bookmarks", Modifier.weight(1f)) { go(Screen.Bookmarks) }
            Tile(Icons.Rounded.History, "History", Modifier.weight(1f)) { go(Screen.History) }
        }
        Group {
            RowItem("New tab", icon = Icons.Rounded.Add, onClick = { onClose(); browser.newTab() })
            RowItem("New private tab", icon = Icons.Rounded.VisibilityOff, onClick = { onClose(); browser.newTab(private = true) })
            RowItem("Manage profiles", icon = Icons.Rounded.ManageAccounts, onClick = { go(Screen.Profiles) })
        }
        if (web) Group {
            val saved = bookmarked == true
            RowItem(if (saved) "Remove bookmark" else "Bookmark this page",
                icon = if (saved) Icons.Rounded.Bookmark else Icons.Rounded.BookmarkBorder, onClick = {
                    onClose()
                    val (id, title, url) = Triple(browser.profile.id, tab.label, tab.url)
                    graph.io.execute {
                        if (saved) graph.db.removeBookmark(id, url)
                        else graph.db.addBookmark(id, title, url, System.currentTimeMillis())
                    }
                    browser.notice = Notice(if (saved) "Bookmark removed" else "Bookmark added")
                })
            RowItem("Share", icon = Icons.Rounded.Share, onClick = { onClose(); onShare() })
            RowItem("Find in page", icon = Icons.Rounded.FindInPage, onClick = { onClose(); onFind() })
            if (browser.canToggleDesktop) {
                ToggleItem("Desktop site", null, tab.desktopSite, Icons.Rounded.Computer) { onClose(); browser.setDesktopSite(it) }
            }
            RowItem("Site settings", icon = Icons.Rounded.Tune, onClick = onSite)
        }
        if (!tab.isHome) Group {
            RowItem("Start page", icon = Icons.Rounded.Home, onClick = { onClose(); browser.goHome() })
        }
    }
}

@Composable
fun ProfileSheet(graph: AppGraph, nav: Navigator, onClose: () -> Unit, onPick: (Profile) -> Unit) = Sheet(onClose) {
    val activeId = graph.profiles.active.id
    LazyColumn(contentPadding = androidx.compose.foundation.layout.PaddingValues(start = 16.dp, end = 16.dp, bottom = 20.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { Text("Switch profile", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold) }
        items(graph.profiles.profiles, key = { it.id }) { p ->
            val active = p.id == activeId
            Surface(
                onClick = { if (active) onClose() else onPick(p) }, shape = MaterialTheme.shapes.large,
                color = if (active) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceContainerHigh,
            ) {
                Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    ProfileBadge(p.icon, p.color)
                    Column(Modifier.weight(1f).padding(horizontal = 14.dp)) {
                        Text(p.name, style = MaterialTheme.typography.titleMedium, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(p.config.summary(), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if (active) Icon(Icons.Rounded.Check, "Active")
                }
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton({ onClose(); nav.open(Screen.EditProfile(null)) }) { Text("New profile") }
                TextButton({ onClose(); nav.open(Screen.Profiles) }) { Text("Manage profiles") }
            }
        }
    }
}

private enum class Answer(val label: String, val value: Int) {
    ASK("Ask", ContentPermission.VALUE_PROMPT), ALLOW("Allowed", ContentPermission.VALUE_ALLOW), BLOCK("Blocked", ContentPermission.VALUE_DENY)
}

private enum class Rule(val label: String, val value: Boolean?) {
    DEFAULT("Use global setting", null), ALLOW("Allowed", true), BLOCK("Blocked", false)
}

private fun permissionName(type: Int): String? = when (type) {
    PermissionDelegate.PERMISSION_GEOLOCATION -> "Location"
    PermissionDelegate.PERMISSION_PERSISTENT_STORAGE -> "Permanent storage"
    PermissionDelegate.PERMISSION_AUTOPLAY_AUDIBLE -> "Autoplay with sound"
    PermissionDelegate.PERMISSION_MEDIA_KEY_SYSTEM_ACCESS -> "Protected media"
    PermissionDelegate.PERMISSION_STORAGE_ACCESS -> "Cross-site cookies"
    PermissionDelegate.PERMISSION_LOCAL_DEVICE_ACCESS -> "Apps on this device"
    PermissionDelegate.PERMISSION_LOCAL_NETWORK_ACCESS -> "Local network"
    else -> null
}

@Composable
fun SiteSheet(graph: AppGraph, tab: BrowserTab, onClose: () -> Unit) = Sheet(onClose) {
    val browser = graph.browser
    val site = UrlInput.host(tab.url)
    var confirmClear by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { browser.refreshPermissions(tab) }

    Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 24.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(site.ifEmpty { "Built-in page" }, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
        val info = tab.security
        Text(
            when {
                !UrlInput.isWeb(tab.url) -> "This page is part of the app."
                info?.isException == true -> "The certificate was accepted by you, not verified."
                info?.isSecure == true -> "Connection is encrypted" +
                    (info.certificate?.issuerX500Principal?.name?.let { n ->
                        Regex("(?:^|,)O=([^,]+)").find(n)?.groupValues?.get(1)?.let { ". Verified by ${it.trim('"')}" }
                    } ?: "")
                else -> "Connection is not encrypted. Others on the network can read this page."
            },
            style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        if (UrlInput.isWeb(tab.url)) {
            val tracking = tab.permissions.firstOrNull { it.permission == PermissionDelegate.PERMISSION_TRACKING }
            val rules = browser.rulesFor(tab.url)
            Group("Protection") {
                if (tracking != null) {
                    ToggleItem("Block trackers here", "${tab.blockedCount} blocked on this page",
                        tracking.value != ContentPermission.VALUE_ALLOW) { on ->
                        browser.setPermission(tab, tracking, if (on) ContentPermission.VALUE_DENY else ContentPermission.VALUE_ALLOW)
                        tab.blockedCount = 0
                        tab.session?.reload()
                    }
                }
                ChoiceItem("JavaScript", Rule.entries, Rule.entries.first { it.value == rules.javaScript }, { it.label }) {
                    browser.setRules(tab.url, rules.copy(javaScript = it.value))
                    tab.session?.reload()
                }
                ChoiceItem("Pop-ups", Rule.entries, Rule.entries.first { it.value == rules.popups }, { it.label }) {
                    browser.setRules(tab.url, rules.copy(popups = it.value))
                }
            }
            val shown = tab.permissions.filter { permissionName(it.permission) != null }
            if (shown.isNotEmpty()) Group("Permissions") {
                shown.forEach { p ->
                    ChoiceItem(permissionName(p.permission)!!, Answer.entries,
                        Answer.entries.firstOrNull { it.value == p.value } ?: Answer.ASK, { it.label }) {
                        browser.setPermission(tab, p, it.value)
                    }
                }
            }
            Group("Data") {
                RowItem("Clear this site's data", "Cookies, storage, cache and permissions for $site in this profile",
                    Icons.Rounded.DeleteSweep, onClick = { confirmClear = true })
            }
        }
    }
    if (confirmClear) Confirm("Clear data for $site?", "You will be signed out of this site in this profile.", "Clear", true,
        { confirmClear = false }) {
        browser.clearSiteData(tab.url) {
            browser.notice = Notice("Site data cleared")
            tab.session?.reload()
        }
        onClose()
    }
}
