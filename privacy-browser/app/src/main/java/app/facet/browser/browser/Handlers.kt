package app.facet.browser.browser

import android.Manifest
import app.facet.browser.profile.LocationPolicy
import org.mozilla.geckoview.AllowOrDeny
import org.mozilla.geckoview.Autocomplete
import org.mozilla.geckoview.GeckoResult
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.GeckoSession.PermissionDelegate
import org.mozilla.geckoview.GeckoSession.PermissionDelegate.ContentPermission
import org.mozilla.geckoview.GeckoSession.PromptDelegate
import org.mozilla.geckoview.GeckoSession.PromptDelegate.PromptResponse
import app.facet.browser.browser.PagePrompt.DateTime.Kind

/** Decides site permissions. The engine stores each answer in the profile's own directory. */
internal class PermissionHandler(private val browser: BrowserController) : PermissionDelegate {

    override fun onAndroidPermissionsRequest(
        session: GeckoSession, permissions: Array<String>?, callback: PermissionDelegate.Callback,
    ) {
        val host = browser.host
        if (permissions.isNullOrEmpty() || host == null) return callback.reject()
        // Approximate location is a valid answer, so either location permission is enough.
        host.requestAndroidPermissions(permissions) { granted -> if (granted) callback.grant() else callback.reject() }
    }

    override fun onContentPermissionRequest(session: GeckoSession, perm: ContentPermission): GeckoResult<Int> {
        val site = UrlInput.host(perm.uri)
        fun fixed(value: Int) = GeckoResult.fromValue(value)
        val question = when (perm.permission) {
            PermissionDelegate.PERMISSION_GEOLOCATION -> {
                if (browser.profile.config.locationPolicy == LocationPolicy.BLOCK) return fixed(ContentPermission.VALUE_DENY)
                "know this device's real location? A VPN does not hide it."
            }
            PermissionDelegate.PERMISSION_PERSISTENT_STORAGE -> "keep its data on this device permanently?"
            PermissionDelegate.PERMISSION_MEDIA_KEY_SYSTEM_ACCESS -> "play protected (DRM) media?"
            PermissionDelegate.PERMISSION_STORAGE_ACCESS ->
                "let ${UrlInput.host(perm.thirdPartyOrigin.orEmpty()).ifEmpty { "another site" }} use its cookies here? It could then follow you across both sites."
            PermissionDelegate.PERMISSION_LOCAL_DEVICE_ACCESS -> "connect to other apps on this device?"
            PermissionDelegate.PERMISSION_LOCAL_NETWORK_ACCESS -> "connect to devices on your local network?"
            PermissionDelegate.PERMISSION_AUTOPLAY_INAUDIBLE -> return fixed(ContentPermission.VALUE_ALLOW)
            PermissionDelegate.PERMISSION_AUTOPLAY_AUDIBLE -> return fixed(
                if (browser.settings.blockAutoplay) ContentPermission.VALUE_DENY else ContentPermission.VALUE_ALLOW)
            // Web notifications and XR are not implemented, so sites are told no.
            else -> return fixed(ContentPermission.VALUE_DENY)
        }
        val result = GeckoResult<Int>()
        browser.show(PagePrompt.Message(site, "Allow $site to", question, "Allow", "Block") { allow ->
            result.complete(when (allow) {
                true -> ContentPermission.VALUE_ALLOW
                false -> ContentPermission.VALUE_DENY
                null -> ContentPermission.VALUE_PROMPT
            })
            browser.tabOf(session)?.let(browser::refreshPermissions)
        })
        return result
    }

    override fun onMediaPermissionRequest(
        session: GeckoSession, uri: String,
        video: Array<PermissionDelegate.MediaSource>?, audio: Array<PermissionDelegate.MediaSource>?,
        callback: PermissionDelegate.MediaCallback,
    ) {
        val settings = browser.settings
        val camera = video?.firstOrNull()?.takeIf { settings.allowCamera }
        val microphone = audio?.firstOrNull()?.takeIf { settings.allowMicrophone }
        val host = browser.host
        // Refuse the whole request when any part of it is switched off, as pages expect.
        if ((video != null && camera == null) || (audio != null && microphone == null) || host == null) {
            return callback.reject()
        }
        val what = listOfNotNull("camera".takeIf { camera != null }, "microphone".takeIf { microphone != null })
        val site = UrlInput.host(uri)
        browser.show(PagePrompt.Message(
            site, "Allow $site to", "use your ${what.joinToString(" and ")}? This applies until the page closes.",
            "Allow", "Block",
        ) { allow ->
            if (allow != true) return@Message callback.reject()
            val needed = listOfNotNull(
                Manifest.permission.CAMERA.takeIf { camera != null },
                Manifest.permission.RECORD_AUDIO.takeIf { microphone != null },
            )
            host.requestAndroidPermissions(needed.toTypedArray()) { granted ->
                if (granted) callback.grant(camera, microphone) else callback.reject()
            }
        })
    }
}

/** Turns engine prompts into [PagePrompt]s and sends the answers back. */
internal class PromptHandler(private val browser: BrowserController) : PromptDelegate {

    /**
     * Shows a prompt and completes [result] once. If the page closes it first (for example by
     * navigating away), it is removed from the screen without an answer.
     */
    private fun <P : PromptDelegate.BasePrompt> ask(
        prompt: P, build: (answer: (PromptResponse) -> Unit) -> PagePrompt,
    ): GeckoResult<PromptResponse> {
        val result = GeckoResult<PromptResponse>()
        var answered = false
        val page = build { response ->
            if (!answered) {
                answered = true
                result.complete(response)
            }
        }
        prompt.delegate = object : PromptDelegate.PromptInstanceDelegate {
            override fun onPromptDismiss(p: PromptDelegate.BasePrompt) {
                answered = true
                browser.prompts.remove(page)
            }
        }
        browser.show(page)
        return result
    }

    private fun site(session: GeckoSession) = UrlInput.host(browser.tabOf(session)?.url.orEmpty())

    override fun onAlertPrompt(session: GeckoSession, prompt: PromptDelegate.AlertPrompt) = ask(prompt) { answer ->
        PagePrompt.Message(site(session), "${site(session)} says", prompt.message.orEmpty(), "OK", null) { answer(prompt.dismiss()) }
    }

    override fun onButtonPrompt(session: GeckoSession, prompt: PromptDelegate.ButtonPrompt) = ask(prompt) { answer ->
        PagePrompt.Message(site(session), "${site(session)} asks", prompt.message.orEmpty(), "OK", "Cancel") {
            answer(when (it) {
                true -> prompt.confirm(PromptDelegate.ButtonPrompt.Type.POSITIVE)
                false -> prompt.confirm(PromptDelegate.ButtonPrompt.Type.NEGATIVE)
                null -> prompt.dismiss()
            })
        }
    }

    override fun onTextPrompt(session: GeckoSession, prompt: PromptDelegate.TextPrompt) = ask(prompt) { answer ->
        PagePrompt.Text(site(session), "${site(session)} asks", prompt.message.orEmpty(), prompt.defaultValue.orEmpty()) {
            answer(if (it == null) prompt.dismiss() else prompt.confirm(it))
        }
    }

    override fun onAuthPrompt(session: GeckoSession, prompt: PromptDelegate.AuthPrompt) = ask(prompt) { answer ->
        val o = prompt.authOptions
        val passwordOnly = o.flags and PromptDelegate.AuthPrompt.AuthOptions.Flags.ONLY_PASSWORD != 0
        val site = UrlInput.host(o.uri.orEmpty()).ifEmpty { site(session) }
        PagePrompt.Login(site, prompt.message.orEmpty(), o.username.orEmpty(), passwordOnly) {
            answer(when {
                it == null -> prompt.dismiss()
                passwordOnly -> prompt.confirm(it.second)
                else -> prompt.confirm(it.first, it.second)
            })
        }
    }

    override fun onBeforeUnloadPrompt(session: GeckoSession, prompt: PromptDelegate.BeforeUnloadPrompt) = ask(prompt) { answer ->
        PagePrompt.Message(site(session), "Leave this page?", "Changes you made may not be saved.", "Leave", "Stay") {
            answer(prompt.confirm(if (it == true) AllowOrDeny.ALLOW else AllowOrDeny.DENY))
        }
    }

    override fun onRepostConfirmPrompt(session: GeckoSession, prompt: PromptDelegate.RepostConfirmPrompt) = ask(prompt) { answer ->
        PagePrompt.Message(site(session), "Send the form again?", "Reloading repeats what you submitted, such as a payment or a post.", "Send again", "Cancel") {
            answer(prompt.confirm(if (it == true) AllowOrDeny.ALLOW else AllowOrDeny.DENY))
        }
    }

    override fun onPopupPrompt(session: GeckoSession, prompt: PromptDelegate.PopupPrompt): GeckoResult<PromptResponse> {
        val tab = browser.tabOf(session)
        val url = tab?.url.orEmpty()
        val allowed = browser.rulesFor(url).popups ?: !browser.settings.blockPopups
        if (!allowed) {
            browser.notice = Notice("Pop-up blocked", "Always allow here") {
                browser.setRules(url, browser.rulesFor(url).copy(popups = true))
                prompt.targetUri?.let { browser.newTab(it, tab?.isPrivate == true, tab) }
            }
        }
        return GeckoResult.fromValue(prompt.confirm(if (allowed) AllowOrDeny.ALLOW else AllowOrDeny.DENY))
    }

    override fun onChoicePrompt(session: GeckoSession, prompt: PromptDelegate.ChoicePrompt) = ask(prompt) { answer ->
        val options = mutableListOf<PagePrompt.Choice.Option>()
        fun add(choices: Array<PromptDelegate.ChoicePrompt.Choice>) {
            for (c in choices) {
                if (c.separator) continue
                val children = c.items
                options += PagePrompt.Choice.Option(c.id, c.label, c.selected, !c.disabled, children != null)
                children?.let { add(it) }
            }
        }
        add(prompt.choices)
        val multiple = prompt.type == PromptDelegate.ChoicePrompt.Type.MULTIPLE
        PagePrompt.Choice(site(session), prompt.title?.takeIf { it.isNotBlank() } ?: "Choose", multiple, options) {
            answer(when {
                it == null -> prompt.dismiss()
                multiple -> prompt.confirm(it.toTypedArray())
                it.isEmpty() -> prompt.dismiss()
                else -> prompt.confirm(it.first())
            })
        }
    }

    override fun onColorPrompt(session: GeckoSession, prompt: PromptDelegate.ColorPrompt) = ask(prompt) { answer ->
        PagePrompt.Color(site(session), prompt.defaultValue ?: "#000000") {
            answer(if (it == null) prompt.dismiss() else prompt.confirm(it))
        }
    }

    override fun onDateTimePrompt(session: GeckoSession, prompt: PromptDelegate.DateTimePrompt) = ask(prompt) { answer ->
        val kind = when (prompt.type) {
            PromptDelegate.DateTimePrompt.Type.MONTH -> Kind.MONTH
            PromptDelegate.DateTimePrompt.Type.WEEK -> Kind.WEEK
            PromptDelegate.DateTimePrompt.Type.TIME -> Kind.TIME
            PromptDelegate.DateTimePrompt.Type.DATETIME_LOCAL -> Kind.LOCAL
            else -> Kind.DATE
        }
        PagePrompt.DateTime(site(session), kind, prompt.defaultValue.orEmpty()) {
            answer(if (it == null) prompt.dismiss() else prompt.confirm(it))
        }
    }

    override fun onFilePrompt(session: GeckoSession, prompt: PromptDelegate.FilePrompt): GeckoResult<PromptResponse> {
        val host = browser.host ?: return GeckoResult.fromValue(prompt.dismiss())
        val result = GeckoResult<PromptResponse>()
        val multiple = prompt.type == PromptDelegate.FilePrompt.Type.MULTIPLE
        val types = prompt.mimeTypes?.filter { '/' in it }?.toTypedArray()?.takeIf { it.isNotEmpty() } ?: arrayOf("*/*")
        host.pickFiles(types, multiple) { uris ->
            result.complete(when {
                uris.isEmpty() -> prompt.dismiss()
                multiple -> prompt.confirm(host as android.content.Context, uris.toTypedArray())
                else -> prompt.confirm(host as android.content.Context, uris.first())
            })
        }
        return result
    }

    override fun onSharePrompt(session: GeckoSession, prompt: PromptDelegate.SharePrompt): GeckoResult<PromptResponse> {
        val text = listOfNotNull(prompt.text, prompt.uri).joinToString("\n")
        val send = android.content.Intent(android.content.Intent.ACTION_SEND).setType("text/plain")
            .putExtra(android.content.Intent.EXTRA_TEXT, text)
        val ok = browser.host?.openExternally(android.content.Intent.createChooser(send, null)) == true
        return GeckoResult.fromValue(prompt.confirm(
            if (ok) PromptDelegate.SharePrompt.Result.SUCCESS else PromptDelegate.SharePrompt.Result.FAILURE))
    }

    // This browser has no password or card store, so it never offers to save any.
    override fun onLoginSave(session: GeckoSession, prompt: PromptDelegate.AutocompleteRequest<Autocomplete.LoginSaveOption>) =
        GeckoResult.fromValue(prompt.dismiss())
}
