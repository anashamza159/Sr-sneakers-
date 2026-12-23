package app.facet.browser.browser

import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.facet.browser.data.AppSettings
import app.facet.browser.data.BrowserDatabase
import app.facet.browser.data.SavedTab
import app.facet.browser.data.SiteRules
import app.facet.browser.engine.Engine
import app.facet.browser.profile.DeviceClass
import app.facet.browser.profile.Profile
import org.mozilla.geckoview.GeckoResult
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.GeckoSession.PermissionDelegate.ContentPermission
import org.mozilla.geckoview.GeckoSessionSettings
import org.mozilla.geckoview.StorageController
import java.util.concurrent.ExecutorService

/** What the browser needs from the Android activity showing it. */
interface BrowserHost {
    fun requestAndroidPermissions(permissions: Array<String>, onResult: (Boolean) -> Unit)
    fun pickFiles(mimeTypes: Array<String>, multiple: Boolean, onResult: (List<Uri>) -> Unit)
    fun openExternally(intent: Intent): Boolean
    fun capturePage(onResult: (Bitmap?) -> Unit)
}

class Notice(val text: String, val action: String? = null, val onAction: () -> Unit = {})

/** Tabs, navigation and page events for the active profile. Main thread only. */
class BrowserController(
    private val engine: Engine,
    val profile: Profile,
    private val db: BrowserDatabase,
    val settings: AppSettings,
    private val downloads: Downloads,
    private val io: ExecutorService,
) {
    val tabs = mutableStateListOf<BrowserTab>()
    var selectedId by mutableStateOf(0L)
        private set
    val prompts = mutableStateListOf<PagePrompt>()
    var notice by mutableStateOf<Notice?>(null)

    /** Text being typed in the address bar, for suggestions. */
    var query by mutableStateOf("")
    val siteRules = mutableStateMapOf<String, SiteRules>()
    var host: BrowserHost? = null

    private var nextId = 1L
    private val main = Handler(Looper.getMainLooper())
    private val saveTask = Runnable { saveTabs() }
    private val desktopProfile = profile.config.identity != null && profile.config.deviceClass == DeviceClass.DESKTOP
    private val permissionHandler = PermissionHandler(this)
    private val promptHandler = PromptHandler(this)

    val selected: BrowserTab get() = tabs.firstOrNull { it.id == selectedId } ?: tabs.first()
    val canToggleDesktop get() = !desktopProfile

    init {
        siteRules.putAll(db.siteRules(profile.id))
        val saved = if (settings.restoreTabs) db.tabs(profile.id) else emptyList()
        saved.forEach { s ->
            val tab = BrowserTab(nextId++, isPrivate = false)
            tab.url = s.url
            tab.title = s.title
            tab.savedState = s.state
            tabs += tab
            if (s.selected) selectedId = tab.id
        }
        if (tabs.isEmpty()) newTab()
        if (tabs.none { it.id == selectedId }) selectedId = tabs.last().id
        openIfNeeded(selected)
    }

    // Tabs

    fun newTab(url: String = "", private: Boolean = false, opener: BrowserTab? = null, select: Boolean = true): BrowserTab {
        val tab = BrowserTab(nextId++, private, opener?.id)
        val index = opener?.let { tabs.indexOf(it) + 1 } ?: tabs.size
        tabs.add(index, tab)
        if (url.isNotEmpty()) load(tab, url)
        if (select || tabs.size == 1) select(tab)
        scheduleSave()
        return tab
    }

    fun select(tab: BrowserTab) {
        val previous = tabs.firstOrNull { it.id == selectedId }
        if (previous != null && previous !== tab) {
            if (previous.fullScreen) previous.session?.exitFullScreen()
            previous.session?.setActive(false)
        }
        selectedId = tab.id
        openIfNeeded(tab)
        tab.session?.setActive(true)
        scheduleSave()
    }

    fun close(tab: BrowserTab) {
        val index = tabs.indexOf(tab)
        if (index < 0) return
        val wasSelected = tab.id == selectedId
        tabs.remove(tab)
        tab.session?.close()
        tab.session = null
        if (tabs.isEmpty()) newTab()
        else if (wasSelected) {
            select(tabs.firstOrNull { it.id == tab.openerId } ?: tabs[index.coerceAtMost(tabs.lastIndex)])
        }
        scheduleSave()
    }

    fun closeAll(private: Boolean) = tabs.filter { it.isPrivate == private }.forEach(::close)

    private fun openIfNeeded(tab: BrowserTab) {
        if (tab.isHome || tab.session != null) return
        val session = createSession(tab)
        session.open(engine.runtime)
        tab.session = session
        val state = tab.savedState?.let(GeckoSession.SessionState::fromString)
        if (state != null && state.isNotEmpty()) session.restoreState(state) else session.loadUri(tab.url)
    }

    // Navigation

    fun submit(text: String) {
        if (text.isBlank()) return
        load(selected, UrlInput.resolve(text, settings.searchEngine))
    }

    fun load(tab: BrowserTab, url: String) {
        tab.url = url
        val session = tab.session ?: createSession(tab).also {
            it.open(engine.runtime)
            tab.session = it
            it.setActive(tab.id == selectedId)
        }
        session.loadUri(url)
    }

    fun reload() {
        val tab = selected
        val session = tab.session
        if (session == null) openIfNeeded(tab) else if (tab.loading) session.stop() else session.reload()
    }

    fun goHome(tab: BrowserTab = selected) {
        tab.session?.close()
        tab.session = null
        tab.savedState = null
        tab.url = ""
        tab.title = ""
        tab.loading = false
        tab.canGoBack = false
        tab.canGoForward = false
        tab.security = null
        tab.blockedCount = 0
        scheduleSave()
    }

    /** Returns false when there is nothing left to go back to and the app should close. */
    fun back(): Boolean {
        val tab = selected
        when {
            tab.fullScreen -> tab.session?.exitFullScreen()
            tab.canGoBack -> tab.session?.goBack()
            tab.openerId != null && tabs.any { it.id == tab.openerId } -> close(tab)
            !tab.isHome -> goHome(tab)
            else -> return false
        }
        return true
    }

    fun setDesktopSite(on: Boolean) {
        val tab = selected
        tab.desktopSite = on
        tab.session?.let { applyDesktopMode(it.settings, on); it.reload() }
    }

    // Site rules

    fun rulesFor(url: String) = siteRules[UrlInput.host(url)] ?: SiteRules()

    fun setRules(url: String, rules: SiteRules) {
        val host = UrlInput.host(url)
        if (host.isEmpty()) return
        siteRules[host] = rules
        io.execute { db.saveSiteRules(profile.id, host, rules) }
    }

    private fun javaScriptAllowed(url: String) =
        !UrlInput.isWeb(url) || (rulesFor(url).javaScript ?: settings.javaScript)

    fun setPermission(tab: BrowserTab, permission: ContentPermission, value: Int) {
        engine.runtime.storageController.setPermission(permission, value)
        refreshPermissions(tab)
    }

    fun refreshPermissions(tab: BrowserTab) {
        if (!UrlInput.isWeb(tab.url)) return
        engine.runtime.storageController.getPermissions(tab.url, tab.isPrivate)
            .accept { tab.permissions = it.orEmpty() }
    }

    fun clearSiteData(url: String, done: () -> Unit) {
        engine.runtime.storageController
            .clearDataFromHost(UrlInput.host(url), StorageController.ClearFlags.ALL)
            .accept({ done() }, { notice = Notice("This site's data could not be cleared") })
    }

    fun clearProfileData(flags: Long, done: () -> Unit) {
        engine.runtime.storageController.clearData(flags)
            .accept({ done() }, { notice = Notice("Data could not be cleared") })
    }

    // Prompts

    fun show(prompt: PagePrompt) { prompts += prompt }

    fun dismiss(prompt: PagePrompt) {
        if (prompts.remove(prompt)) prompt.cancel()
    }

    // Saving

    private fun scheduleSave() {
        main.removeCallbacks(saveTask)
        main.postDelayed(saveTask, 800)
    }

    /** Private tabs are never written to disk. */
    fun saveTabs(wait: Boolean = false) {
        main.removeCallbacks(saveTask)
        val snapshot = tabs.filter { !it.isPrivate }.map { SavedTab(it.url, it.title, it.savedState, it.id == selectedId) }
        val task = io.submit { db.saveTabs(profile.id, snapshot) }
        if (wait) task.get()
    }

    fun shutdown(done: () -> Unit) {
        saveTabs(wait = true)
        downloads.cancelAll()
        tabs.forEach { it.session?.close(); it.session = null }
        engine.shutdown(done)
    }

    // Sessions

    private fun applyDesktopMode(s: GeckoSessionSettings, on: Boolean) {
        // A desktop profile already has a desktop user agent; only the layout mode is needed.
        s.setViewportMode(
            if (on || desktopProfile) GeckoSessionSettings.VIEWPORT_MODE_DESKTOP else GeckoSessionSettings.VIEWPORT_MODE_MOBILE)
        s.setUserAgentMode(
            if (on && !desktopProfile) GeckoSessionSettings.USER_AGENT_MODE_DESKTOP else GeckoSessionSettings.USER_AGENT_MODE_MOBILE)
    }

    private fun createSession(tab: BrowserTab): GeckoSession {
        val session = GeckoSession(
            GeckoSessionSettings.Builder()
                .usePrivateMode(tab.isPrivate)
                .useTrackingProtection(true)
                .allowJavascript(javaScriptAllowed(tab.url))
                .suspendMediaWhenInactive(true)
                .build(),
        )
        applyDesktopMode(session.settings, tab.desktopSite)
        session.permissionDelegate = permissionHandler
        session.promptDelegate = promptHandler
        session.contentDelegate = content(tab)
        session.navigationDelegate = navigation(tab)
        session.progressDelegate = progress(tab)
        session.historyDelegate = history(tab)
        session.contentBlockingDelegate = object : org.mozilla.geckoview.ContentBlocking.Delegate {
            override fun onContentBlocked(s: GeckoSession, event: org.mozilla.geckoview.ContentBlocking.BlockEvent) {
                tab.blockedCount++
            }
        }
        return session
    }

    fun tabOf(session: GeckoSession) = tabs.firstOrNull { it.session === session }

    private fun navigation(tab: BrowserTab) = object : GeckoSession.NavigationDelegate {
        override fun onLocationChange(
            session: GeckoSession, url: String?, perms: List<ContentPermission>, hasUserGesture: Boolean,
        ) {
            if (url == null || url == "about:blank") return
            if (UrlInput.host(url) != UrlInput.host(tab.url)) tab.blockedCount = 0
            tab.url = url
            tab.permissions = perms
            scheduleSave()
        }

        override fun onCanGoBack(session: GeckoSession, canGoBack: Boolean) { tab.canGoBack = canGoBack }
        override fun onCanGoForward(session: GeckoSession, canGoForward: Boolean) { tab.canGoForward = canGoForward }

        override fun onLoadRequest(
            session: GeckoSession, request: GeckoSession.NavigationDelegate.LoadRequest,
        ): GeckoResult<org.mozilla.geckoview.AllowOrDeny>? {
            val scheme = request.uri.substringBefore(':').lowercase()
            if (scheme !in ENGINE_SCHEMES) {
                offerOtherApp(request.uri, scheme)
                return GeckoResult.deny()
            }
            if (request.target == GeckoSession.NavigationDelegate.TARGET_WINDOW_CURRENT) {
                val allowed = javaScriptAllowed(request.uri)
                if (session.settings.allowJavascript != allowed) session.settings.setAllowJavascript(allowed)
            }
            return GeckoResult.allow()
        }

        override fun onNewSession(session: GeckoSession, uri: String): GeckoResult<GeckoSession> {
            val child = BrowserTab(nextId++, tab.isPrivate, tab.id)
            child.url = uri
            child.desktopSite = tab.desktopSite
            val childSession = createSession(child)
            child.session = childSession
            tabs.add(tabs.indexOf(tab) + 1, child)
            // The engine opens the session itself after this returns.
            main.post { if (child in tabs) select(child) }
            return GeckoResult.fromValue(childSession)
        }

        override fun onLoadError(
            session: GeckoSession, uri: String?, error: org.mozilla.geckoview.WebRequestError,
        ): GeckoResult<String> = GeckoResult.fromValue(ErrorPages.uriFor(uri.orEmpty(), error))
    }

    private fun progress(tab: BrowserTab) = object : GeckoSession.ProgressDelegate {
        override fun onPageStart(session: GeckoSession, url: String) {
            tab.loading = true
            tab.progress = 5
            tab.security = null
        }
        override fun onPageStop(session: GeckoSession, success: Boolean) {
            tab.loading = false
            tab.progress = 100
        }
        override fun onProgressChange(session: GeckoSession, progress: Int) { tab.progress = progress }
        override fun onSecurityChange(
            session: GeckoSession, info: GeckoSession.ProgressDelegate.SecurityInformation,
        ) { tab.security = info }
        override fun onSessionStateChange(session: GeckoSession, state: GeckoSession.SessionState) {
            tab.savedState = state.toString()
            scheduleSave()
        }
    }

    private fun history(tab: BrowserTab) = object : GeckoSession.HistoryDelegate {
        override fun onVisited(session: GeckoSession, url: String, lastVisitedURL: String?, flags: Int): GeckoResult<Boolean> {
            val topLevel = flags and GeckoSession.HistoryDelegate.VISIT_TOP_LEVEL != 0
            val failed = flags and GeckoSession.HistoryDelegate.VISIT_UNRECOVERABLE_ERROR != 0
            if (!topLevel || failed || tab.isPrivate || !settings.saveHistory || !UrlInput.isWeb(url)) {
                return GeckoResult.fromValue(false)
            }
            tab.lastRecordedUrl = url
            val title = tab.title.ifBlank { url }
            io.execute { db.recordVisit(profile.id, title, url, System.currentTimeMillis()) }
            return GeckoResult.fromValue(true)
        }
    }

    private fun content(tab: BrowserTab) = object : GeckoSession.ContentDelegate {
        override fun onTitleChange(session: GeckoSession, title: String?) {
            tab.title = title.orEmpty()
            val url = tab.lastRecordedUrl
            if (!title.isNullOrBlank() && url.isNotEmpty() && url == tab.url) {
                io.execute { db.updateTitle(profile.id, url, title) }
            }
        }

        override fun onCloseRequest(session: GeckoSession) = close(tab)
        override fun onFullScreen(session: GeckoSession, fullScreen: Boolean) { tab.fullScreen = fullScreen }

        override fun onContextMenu(
            session: GeckoSession, screenX: Int, screenY: Int, element: GeckoSession.ContentDelegate.ContextElement,
        ) {
            val image = element.srcUri.takeIf { element.type == GeckoSession.ContentDelegate.ContextElement.TYPE_IMAGE }
            if (element.linkUri == null && image == null) return
            show(PagePrompt.LinkMenu(UrlInput.host(tab.url), element.linkUri, image,
                element.linkText ?: element.altText ?: element.title.orEmpty()))
        }

        override fun onExternalResponse(session: GeckoSession, response: org.mozilla.geckoview.WebResponse) {
            // A download link opened in a new tab leaves an empty tab behind.
            offerDownload(response, tab.isPrivate)
            if (tab.openerId != null && !tab.canGoBack && tab.title.isBlank()) main.post { close(tab) }
        }

        override fun onCrash(session: GeckoSession) = stopped(tab, "A page crashed and was closed")
        override fun onKill(session: GeckoSession) = stopped(tab, null)
    }

    /** Android may end a page's process to free memory. The tab stays and reopens when needed. */
    private fun stopped(tab: BrowserTab, message: String?) {
        tab.session = null
        tab.loading = false
        tab.fullScreen = false
        if (message != null) notice = Notice(message, "Reload") { select(tab) }
        else if (tab.id == selectedId) openIfNeeded(tab)
    }

    // Leaving the browser

    private fun offerOtherApp(uri: String, scheme: String) {
        val intent = runCatching {
            if (scheme == "intent") {
                Intent.parseUri(uri, Intent.URI_INTENT_SCHEME).apply { component = null; selector = null }
            } else {
                Intent(Intent.ACTION_VIEW, Uri.parse(uri))
            }
        }.getOrNull() ?: return
        // A page must not choose which app component runs or grant access to files.
        intent.addCategory(Intent.CATEGORY_BROWSABLE)
        intent.flags = Intent.FLAG_ACTIVITY_NEW_TASK
        show(PagePrompt.Message(
            UrlInput.host(selected.url), "Open another app?",
            "This page wants to open a \"$scheme\" link outside the browser. The other app does not use this profile's settings.",
            "Open", "Stay here",
        ) { ok ->
            if (ok == true && host?.openExternally(intent) != true) notice = Notice("No app can open this link")
        })
    }

    private fun offerDownload(response: org.mozilla.geckoview.WebResponse, private: Boolean) {
        val body = response.body
        if (body == null) {
            notice = Notice("The download could not start")
            return
        }
        val name = Downloads.fileName(response)
        val size = response.headers["Content-Length"]?.toLongOrNull() ?: response.headers["content-length"]?.toLongOrNull()
        show(PagePrompt.Message(
            UrlInput.host(response.uri), "Download file?",
            name + (size?.let { "\n" + Downloads.readableSize(it) } ?: "") +
                if (private) "\nThe file stays on this phone after you close private tabs." else "",
            "Download", "Cancel",
        ) { ok ->
            if (ok == true) {
                downloads.start(response, name, private)
                notice = Notice("Downloading $name")
            } else {
                io.execute { runCatching { body.close() } }
            }
        })
    }

    fun findInPage(text: String, backwards: Boolean, onResult: (Int, Int) -> Unit) {
        val flags = if (backwards) GeckoSession.FINDER_FIND_BACKWARDS else 0
        selected.session?.finder?.find(text, flags)?.accept { r -> if (r != null) onResult(r.current, r.total) }
    }

    fun stopFinding() { selected.session?.finder?.clear() }

    private companion object {
        val ENGINE_SCHEMES = setOf("http", "https", "about", "blob", "data", "resource", "view-source", "javascript", "moz-extension")
    }
}
