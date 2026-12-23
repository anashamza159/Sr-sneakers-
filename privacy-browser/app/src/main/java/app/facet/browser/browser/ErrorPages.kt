package app.facet.browser.browser

import android.net.Uri
import org.mozilla.geckoview.WebRequestError as E

object ErrorPages {
    fun uriFor(url: String, error: E): String {
        val kind = when (error.code) {
            E.ERROR_HTTPS_ONLY -> "https"
            E.ERROR_SECURITY_BAD_CERT -> "cert"
            E.ERROR_BAD_HSTS_CERT, E.ERROR_SECURITY_SSL -> "secure"
            E.ERROR_UNKNOWN_HOST -> "host"
            E.ERROR_OFFLINE -> "offline"
            E.ERROR_NET_TIMEOUT -> "timeout"
            E.ERROR_CONNECTION_REFUSED, E.ERROR_NET_RESET, E.ERROR_NET_INTERRUPT -> "refused"
            E.ERROR_REDIRECT_LOOP -> "loop"
            E.ERROR_LOCAL_NETWORK_ACCESS_DENIED -> "local"
            E.ERROR_CONTENT_CRASHED -> "crash"
            else -> if (error.category == E.ERROR_CATEGORY_SAFEBROWSING) "unsafe" else "other"
        }
        return "resource://android/assets/error.html?kind=$kind&host=" + Uri.encode(UrlInput.host(url))
    }
}
