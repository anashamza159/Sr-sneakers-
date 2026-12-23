package app.facet.browser.browser

import app.facet.browser.data.SearchEngine
import java.net.URI
import java.net.URLEncoder

object UrlInput {
    private val hostLike = Regex("""^[\p{L}\p{N}]([\p{L}\p{N}-]*[\p{L}\p{N}])?(\.[\p{L}\p{N}]([\p{L}\p{N}-]*[\p{L}\p{N}])?)+\.?(:\d{1,5})?([/?#].*)?$""")
    private val localLike = Regex("""^(localhost|\d{1,3}(\.\d{1,3}){3}|\[[0-9a-fA-F:]+])(:\d{1,5})?([/?#].*)?$""")

    /** Turns address bar text into an address: a URL, a site name, or a search. */
    fun resolve(text: String, engine: SearchEngine): String {
        val input = text.trim()
        val lower = input.lowercase()
        return when {
            lower.startsWith("http://") || lower.startsWith("https://") -> input
            localLike.matches(input) -> "http://$input"
            hostLike.matches(input) -> "https://$input"
            // Includes javascript:, data: and file: text, which must never run from the address bar.
            else -> engine.template.replace("%s", URLEncoder.encode(input, "UTF-8"))
        }
    }

    fun isWeb(url: String) = url.startsWith("https://", true) || url.startsWith("http://", true)

    fun host(url: String): String =
        runCatching { URI(url).host }.getOrNull()?.lowercase()
            ?: url.substringAfter("://", "").substringBefore('/').substringBefore('?').substringBefore('#')
                .substringAfterLast('@').substringBefore(':').lowercase()

    fun display(url: String): String = if (url.startsWith("resource://android/")) "Built-in page" else host(url).removePrefix("www.").ifEmpty { url }
}
