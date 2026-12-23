package app.facet.browser.browser

import android.graphics.Bitmap
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.GeckoSession.PermissionDelegate.ContentPermission
import org.mozilla.geckoview.GeckoSession.ProgressDelegate.SecurityInformation

/** A tab with an empty [url] shows the start page and has no engine session. */
class BrowserTab(val id: Long, val isPrivate: Boolean, val openerId: Long? = null) {
    var session by mutableStateOf<GeckoSession?>(null)
    var url by mutableStateOf("")
    var title by mutableStateOf("")
    var progress by mutableIntStateOf(0)
    var loading by mutableStateOf(false)
    var canGoBack by mutableStateOf(false)
    var canGoForward by mutableStateOf(false)
    var security by mutableStateOf<SecurityInformation?>(null)
    var blockedCount by mutableIntStateOf(0)
    var desktopSite by mutableStateOf(false)
    var fullScreen by mutableStateOf(false)
    var thumbnail by mutableStateOf<Bitmap?>(null)
    var permissions by mutableStateOf<List<ContentPermission>>(emptyList())

    /** Saved engine state (scroll, form text, back list) for a tab that is not open yet. */
    var savedState: String? = null
    var lastRecordedUrl: String = ""

    val isHome get() = url.isEmpty()
    val label get() = title.ifBlank { if (isHome) "New tab" else UrlInput.display(url) }
}
