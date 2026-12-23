package app.facet.browser.browser

/** Something a page or the browser needs an answer to. Each answer callback runs at most once. */
sealed class PagePrompt(val source: String) {
    /** What happens when the prompt is closed without an answer. */
    abstract fun cancel()

    class Message(
        source: String, val title: String, val text: String,
        val positive: String, val negative: String?,
        val onResult: (Boolean?) -> Unit,
    ) : PagePrompt(source) {
        override fun cancel() = onResult(null)
    }

    class Text(
        source: String, val title: String, val text: String, val initial: String,
        val onResult: (String?) -> Unit,
    ) : PagePrompt(source) {
        override fun cancel() = onResult(null)
    }

    class Login(
        source: String, val text: String, val username: String, val passwordOnly: Boolean,
        val onResult: (Pair<String, String>?) -> Unit,
    ) : PagePrompt(source) {
        override fun cancel() = onResult(null)
    }

    class Choice(
        source: String, val title: String, val multiple: Boolean, val options: List<Option>,
        val onResult: (List<String>?) -> Unit,
    ) : PagePrompt(source) {
        class Option(val id: String, val label: String, val selected: Boolean, val enabled: Boolean, val header: Boolean)
        override fun cancel() = onResult(null)
    }

    class Color(source: String, val initial: String, val onResult: (String?) -> Unit) : PagePrompt(source) {
        override fun cancel() = onResult(null)
    }

    class DateTime(source: String, val kind: Kind, val initial: String, val onResult: (String?) -> Unit) :
        PagePrompt(source) {
        enum class Kind(val label: String, val example: String, val pattern: Regex) {
            DATE("Date", "2026-04-30", Regex("""\d{4}-\d{2}-\d{2}""")),
            MONTH("Month", "2026-04", Regex("""\d{4}-\d{2}""")),
            WEEK("Week", "2026-W18", Regex("""\d{4}-W\d{2}""")),
            TIME("Time", "14:30", Regex("""\d{2}:\d{2}""")),
            LOCAL("Date and time", "2026-04-30T14:30", Regex("""\d{4}-\d{2}-\d{2}T\d{2}:\d{2}""")),
        }
        override fun cancel() = onResult(null)
    }

    class LinkMenu(source: String, val link: String?, val image: String?, val title: String) : PagePrompt(source) {
        override fun cancel() = Unit
    }
}
