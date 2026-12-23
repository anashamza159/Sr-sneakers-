package app.facet.browser.ui.screens

import android.content.Intent
import android.view.WindowManager
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.automirrored.rounded.ArrowForward
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.History
import androidx.compose.material.icons.rounded.KeyboardArrowDown
import androidx.compose.material.icons.rounded.KeyboardArrowUp
import androidx.compose.material.icons.rounded.Lock
import androidx.compose.material.icons.rounded.LockOpen
import androidx.compose.material.icons.rounded.Menu
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.SwapHoriz
import androidx.compose.material.icons.rounded.VisibilityOff
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.SnackbarResult
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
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
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import app.facet.browser.AppGraph
import app.facet.browser.browser.BrowserController
import app.facet.browser.browser.BrowserTab
import app.facet.browser.browser.UrlInput
import app.facet.browser.profile.DeviceClass
import app.facet.browser.profile.Profile
import app.facet.browser.ui.MainActivity
import app.facet.browser.ui.Navigator
import app.facet.browser.ui.Screen
import app.facet.browser.ui.components.ProfileBadge
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import org.mozilla.geckoview.GeckoView
import kotlin.math.floor

private enum class Sheet { MENU, PROFILES, SITE }

@Composable
fun BrowserScreen(
    graph: AppGraph, activity: MainActivity, profile: Profile, nav: Navigator, onSwitch: (Profile) -> Unit,
) {
    val browser = graph.browser
    val tab = browser.selected
    var editing by remember { mutableStateOf(false) }
    var finding by remember(tab.id) { mutableStateOf(false) }
    var sheet by remember { mutableStateOf<Sheet?>(null) }
    val snackbar = remember { SnackbarHostState() }

    BackHandler { if (!browser.back()) activity.moveTaskToBack(true) }
    BackHandler(enabled = finding) { finding = false; browser.stopFinding() }
    BackHandler(enabled = editing) { editing = false }

    LaunchedEffect(browser.notice) {
        val notice = browser.notice ?: return@LaunchedEffect
        val result = snackbar.showSnackbar(notice.text, notice.action,
            duration = if (notice.action == null) SnackbarDuration.Short else SnackbarDuration.Long)
        if (result == SnackbarResult.ActionPerformed) notice.onAction()
        if (browser.notice === notice) browser.notice = null
    }
    LaunchedEffect(tab.fullScreen) {
        val bars = WindowCompat.getInsetsController(activity.window, activity.window.decorView)
        bars.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        if (tab.fullScreen) bars.hide(WindowInsetsCompat.Type.systemBars()) else bars.show(WindowInsetsCompat.Type.systemBars())
    }
    LaunchedEffect(tab.isPrivate) {
        // Keep private pages out of screenshots and the recent apps preview.
        if (tab.isPrivate) activity.window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        else activity.window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }

    Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        Column(if (tab.fullScreen) Modifier.fillMaxSize() else Modifier.fillMaxSize().statusBarsPadding().imePadding()) {
            if (!tab.fullScreen) {
                TopBar(browser, tab, profile, editing, { editing = it }, { sheet = Sheet.PROFILES }, { sheet = Sheet.SITE })
                Box(Modifier.fillMaxWidth().height(2.dp)) {
                    if (tab.loading) LinearProgressIndicator({ tab.progress / 100f }, Modifier.fillMaxWidth().height(2.dp),
                        trackColor = Color.Transparent, drawStopIndicator = {})
                }
            }
            Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.TopCenter) {
                if (tab.isHome) StartPage(graph, profile, nav) { editing = true }
                else PageView(activity, tab, profile)
                if (editing) Suggestions(graph, tab) { editing = false }
                SnackbarHost(snackbar, Modifier.align(Alignment.BottomCenter))
            }
            if (finding) FindBar(browser) { finding = false; browser.stopFinding() }
            if (!tab.fullScreen) {
                AnimatedVisibility(!editing) {
                    BottomBar(browser, tab, profile, { sheet = Sheet.PROFILES }, {
                        activity.capturePage { bitmap ->
                            if (!tab.isPrivate) tab.thumbnail = bitmap
                            nav.open(Screen.Tabs)
                        }
                    }, { sheet = Sheet.MENU })
                }
            }
        }
    }

    val close = { sheet = null }
    when (sheet) {
        Sheet.MENU -> MenuSheet(graph, tab, nav, close,
            onFind = { finding = true },
            onSite = { sheet = Sheet.SITE },
            onShare = {
                activity.openExternally(Intent.createChooser(
                    Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, tab.url), null))
            })
        Sheet.PROFILES -> ProfileSheet(graph, nav, close) { close(); onSwitch(it) }
        Sheet.SITE -> SiteSheet(graph, tab, close)
        null -> Unit
    }
}

/** The narrowest layout the engine uses in desktop mode (browser.viewport.desktopWidth), in CSS pixels. */
private const val DESKTOP_LAYOUT_WIDTH = 980.0

/**
 * Shows the page. When the profile sets a screen size, the page area is limited to it: a window
 * wider or taller than its own screen would be an impossible combination. On a narrow device a
 * desktop page is zoomed out, which makes the window taller in CSS pixels, so its height is
 * limited further.
 */
@Composable
private fun PageView(activity: MainActivity, tab: BrowserTab, profile: Profile) = BoxWithConstraints(
    Modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter,
) {
    val session = tab.session ?: return@BoxWithConstraints
    val screen = profile.config.screen
    val limit = if (screen == null) Modifier else {
        val width = minOf(constraints.maxWidth, screen.physicalWidth)
        val zoomOut = if (profile.config.deviceClass != DeviceClass.DESKTOP) 1.0
            else maxOf(1.0, DESKTOP_LAYOUT_WIDTH * screen.pixelRatio / width)
        with(LocalDensity.current) {
            Modifier.widthIn(max = width.toDp()).heightIn(max = floor(screen.physicalHeight / zoomOut).toInt().toDp())
        }
    }
    AndroidView(
        factory = { context -> GeckoView(context).also { activity.geckoView = it } },
        modifier = limit.fillMaxSize(),
        update = { view ->
            activity.geckoView = view
            if (view.session !== session) {
                view.releaseSession()
                view.setSession(session)
                session.setActive(true)
            }
        },
        onRelease = { view ->
            view.releaseSession()
            if (activity.geckoView === view) activity.geckoView = null
        },
    )
}

@Composable
private fun TopBar(
    browser: BrowserController, tab: BrowserTab, profile: Profile,
    editing: Boolean, setEditing: (Boolean) -> Unit, onProfile: () -> Unit, onSite: () -> Unit,
) {
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        if (!editing) {
            Box(
                Modifier.size(44.dp).clip(CircleShape).clickable(onClickLabel = "Profiles", onClick = onProfile)
                    .semantics { contentDescription = "Current profile: ${profile.name}" },
                contentAlignment = Alignment.Center,
            ) { ProfileBadge(profile.icon, profile.color, 36.dp) }
        }
        Surface(
            Modifier.weight(1f).height(46.dp), shape = RoundedCornerShape(23.dp),
            color = MaterialTheme.colorScheme.surfaceContainerHigh,
        ) {
            if (editing) AddressField(browser, tab) { setEditing(false) }
            else Row(Modifier.fillMaxSize(), verticalAlignment = Alignment.CenterVertically) {
                if (!tab.isHome) SecurityButton(tab, onSite)
                Row(
                    Modifier.weight(1f).fillMaxSize().clickable(onClickLabel = "Edit address") { setEditing(true) }
                        .padding(start = if (tab.isHome) 16.dp else 2.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    if (tab.isPrivate) Icon(Icons.Rounded.VisibilityOff, "Private tab", Modifier.padding(end = 8.dp).size(18.dp))
                    Text(
                        if (tab.isHome) "Search or enter address" else UrlInput.display(tab.url),
                        maxLines = 1, overflow = TextOverflow.Ellipsis,
                        color = if (tab.isHome) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.onSurface,
                    )
                }
                if (!tab.isHome) IconButton(onClick = { browser.reload() }) {
                    if (tab.loading) Icon(Icons.Rounded.Close, "Stop loading") else Icon(Icons.Rounded.Refresh, "Reload")
                }
            }
        }
    }
}

@Composable
private fun SecurityButton(tab: BrowserTab, onClick: () -> Unit) {
    val secure = tab.security?.isSecure == true
    val internal = tab.url.startsWith("resource://android/")
    IconButton(onClick = onClick) {
        Icon(
            if (secure || internal) Icons.Rounded.Lock else Icons.Rounded.LockOpen,
            if (secure) "Secure connection. Site settings" else if (internal) "Built-in page" else "Not secure. Site settings",
            Modifier.size(18.dp),
            tint = if (secure || internal || tab.loading) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.error,
        )
    }
}

@Composable
private fun AddressField(browser: BrowserController, tab: BrowserTab, onDone: () -> Unit) {
    var value by remember { mutableStateOf(TextFieldValue(tab.url, TextRange(0, tab.url.length))) }
    val focus = remember { FocusRequester() }
    LaunchedEffect(Unit) { focus.requestFocus() }
    LaunchedEffect(value.text) { browser.query = if (value.text == tab.url) "" else value.text }
    Row(Modifier.fillMaxSize().padding(start = 16.dp), verticalAlignment = Alignment.CenterVertically) {
        Icon(Icons.Rounded.Search, null, Modifier.padding(end = 10.dp).size(20.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
        BasicTextField(
            value, { value = it }, Modifier.weight(1f).focusRequester(focus).semantics { contentDescription = "Address" },
            singleLine = true,
            textStyle = MaterialTheme.typography.bodyLarge.copy(color = MaterialTheme.colorScheme.onSurface),
            cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
            keyboardOptions = KeyboardOptions(autoCorrectEnabled = false, keyboardType = KeyboardType.Uri, imeAction = ImeAction.Go),
            keyboardActions = KeyboardActions(onGo = { onDone(); browser.submit(value.text) }),
        )
        IconButton(onClick = { if (value.text.isEmpty()) onDone() else value = TextFieldValue("") }) {
            Icon(Icons.Rounded.Close, "Clear")
        }
    }
}

@Composable
private fun Suggestions(graph: AppGraph, tab: BrowserTab, onDone: () -> Unit) {
    val browser = graph.browser
    val query = browser.query.trim()
    val matches by produceState(emptyList<Pair<String, String>>(), query) {
        value = withContext(Dispatchers.IO) {
            graph.db.history(browser.profile.id, query, limit = 12).map { it.title to it.url }
        }
    }
    LazyColumn(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        items(matches.size) { i ->
            val (title, url) = matches[i]
            Row(
                Modifier.fillMaxWidth().clickable { onDone(); browser.load(tab, url) }.padding(horizontal = 20.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(Icons.Rounded.History, null, Modifier.padding(end = 16.dp).size(20.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
                Column {
                    Text(title, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Text(url, maxLines = 1, overflow = TextOverflow.Ellipsis,
                        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        }
    }
}

@Composable
private fun BottomBar(
    browser: BrowserController, tab: BrowserTab, profile: Profile,
    onProfiles: () -> Unit, onTabs: () -> Unit, onMenu: () -> Unit,
) {
    Row(
        Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surfaceContainerLow).navigationBarsPadding()
            .padding(horizontal = 6.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        IconButton({ tab.session?.goBack() }, enabled = tab.canGoBack) { Icon(Icons.AutoMirrored.Rounded.ArrowBack, "Back") }
        IconButton({ tab.session?.goForward() }, enabled = tab.canGoForward) { Icon(Icons.AutoMirrored.Rounded.ArrowForward, "Forward") }
        Surface(
            onClick = onProfiles, shape = CircleShape, color = MaterialTheme.colorScheme.primary,
            modifier = Modifier.height(46.dp).widthIn(max = 170.dp),
        ) {
            Row(
                Modifier.padding(horizontal = 16.dp), verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Icon(Icons.Rounded.SwapHoriz, "Switch profile")
                Text(profile.name, maxLines = 1, overflow = TextOverflow.Ellipsis, fontWeight = FontWeight.SemiBold)
            }
        }
        IconButton(onTabs) {
            Box(
                Modifier.size(24.dp).border(2.dp, MaterialTheme.colorScheme.onSurface, RoundedCornerShape(7.dp))
                    .semantics { contentDescription = "Tabs, ${browser.tabs.size} open" },
                contentAlignment = Alignment.Center,
            ) {
                Text(if (browser.tabs.size > 99) "∞" else "${browser.tabs.size}",
                    style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold)
            }
        }
        IconButton(onMenu) { Icon(Icons.Rounded.Menu, "Menu") }
    }
}

@Composable
private fun FindBar(browser: BrowserController, onClose: () -> Unit) {
    var text by remember { mutableStateOf("") }
    var position by remember { mutableStateOf(0 to 0) }
    val focus = remember { FocusRequester() }
    fun find(backwards: Boolean) {
        if (text.isNotEmpty()) browser.findInPage(text, backwards) { current, total -> position = current to total }
    }
    LaunchedEffect(Unit) { focus.requestFocus() }
    LaunchedEffect(text) {
        position = 0 to 0
        if (text.isEmpty()) browser.stopFinding() else {
            // Searching on every letter interrupts the engine's count of matches.
            delay(300)
            find(false)
        }
    }
    Row(
        Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surfaceContainerHigh).padding(start = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        BasicTextField(
            text, { text = it }, Modifier.weight(1f).padding(vertical = 14.dp).focusRequester(focus)
                .semantics { contentDescription = "Find in page" },
            singleLine = true,
            textStyle = MaterialTheme.typography.bodyLarge.copy(color = MaterialTheme.colorScheme.onSurface),
            cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { find(false) }),
            decorationBox = { inner ->
                if (text.isEmpty()) Text("Find in page", color = MaterialTheme.colorScheme.onSurfaceVariant)
                inner()
            },
        )
        if (text.isNotEmpty()) Text("${position.first}/${position.second}", color = MaterialTheme.colorScheme.onSurfaceVariant)
        IconButton({ find(true) }) { Icon(Icons.Rounded.KeyboardArrowUp, "Previous match") }
        IconButton({ find(false) }) { Icon(Icons.Rounded.KeyboardArrowDown, "Next match") }
        IconButton(onClose) { Icon(Icons.Rounded.Close, "Close find") }
    }
}
