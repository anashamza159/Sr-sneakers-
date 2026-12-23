package app.facet.browser.ui.components

import android.content.ClipData
import android.content.ClipboardManager
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Checkbox
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import app.facet.browser.AppGraph
import app.facet.browser.browser.BrowserController
import app.facet.browser.browser.Notice
import app.facet.browser.browser.PagePrompt
import app.facet.browser.browser.UrlInput
import app.facet.browser.profile.InvalidProfileException
import app.facet.browser.profile.Profile
import app.facet.browser.ui.screens.IssueList

const val SWITCH_WARNING =
    "Switching your browser profile will change your browser privacy configuration. Some websites may " +
        "recognize this as a different browser environment. Do you want to continue?"

/** Every switch goes through this dialog. Nothing changes until Continue is pressed. */
@Composable
fun SwitchProfileDialog(graph: AppGraph, target: Profile, onClose: () -> Unit) {
    val report = remember(target) { graph.profiles.validate(target.config) }
    var clear by remember { mutableStateOf(false) }
    var failure by remember { mutableStateOf<String?>(null) }

    AlertDialog(
        onDismissRequest = onClose,
        icon = { ProfileBadge(target.icon, target.color) },
        title = { Text("Switch to ${target.name}?") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (!report.isValid) {
                    Text("This profile has settings that contradict each other. Edit it before switching.")
                    IssueList(report.issues)
                } else {
                    Text(SWITCH_WARNING)
                    RadioLine("Keep website data", "Stay signed in to sites in ${target.name}", !clear) { clear = false }
                    RadioLine(
                        "Clear website data",
                        "Erase cookies, storage, site permissions and open tabs in ${target.name}. Its bookmarks and history stay, and other profiles are not touched",
                        clear,
                    ) { clear = true }
                    if (graph.downloads.isActive) {
                        Text("Downloads in progress will be cancelled.", color = MaterialTheme.colorScheme.error)
                    }
                    if (graph.browser.tabs.any { it.isPrivate && !it.isHome }) {
                        Text("Your private tabs will close.", color = MaterialTheme.colorScheme.error)
                    }
                }
                failure?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            }
        },
        confirmButton = {
            if (report.isValid) TextButton(onClick = {
                try {
                    graph.switchProfile(target.id, clear)
                    onClose()
                } catch (e: InvalidProfileException) {
                    failure = e.message
                } catch (e: IllegalStateException) {
                    failure = e.message
                }
            }) { Text("Continue") }
        },
        dismissButton = { TextButton(onClick = onClose) { Text("Cancel") } },
    )
}

/** Shows the oldest unanswered prompt. */
@Composable
fun PromptDialogs(browser: BrowserController) {
    val prompt = browser.prompts.firstOrNull() ?: return
    val close = { browser.dismiss(prompt) }
    fun finish(answer: () -> Unit) {
        browser.prompts.remove(prompt)
        answer()
    }
    key(prompt) {
        when (prompt) {
            is PagePrompt.Message -> AlertDialog(
                onDismissRequest = close,
                title = { Text(prompt.title) },
                text = { Text(prompt.text, Modifier.verticalScroll(rememberScrollState())) },
                confirmButton = { TextButton({ finish { prompt.onResult(true) } }) { Text(prompt.positive) } },
                dismissButton = prompt.negative?.let { { TextButton({ finish { prompt.onResult(false) } }) { Text(it) } } },
            )
            is PagePrompt.Text -> {
                var value by remember { mutableStateOf(prompt.initial) }
                InputDialog(prompt.title, close, { finish { prompt.onResult(value) } }) {
                    if (prompt.text.isNotEmpty()) Text(prompt.text)
                    OutlinedTextField(value, { value = it }, Modifier.fillMaxWidth())
                }
            }
            is PagePrompt.Login -> {
                var user by remember { mutableStateOf(prompt.username) }
                var password by remember { mutableStateOf("") }
                InputDialog("Sign in to ${prompt.source}", close, { finish { prompt.onResult(user to password) } }) {
                    if (prompt.text.isNotEmpty()) Text(prompt.text)
                    if (!prompt.passwordOnly) {
                        OutlinedTextField(user, { user = it }, Modifier.fillMaxWidth(), label = { Text("User name") }, singleLine = true)
                    }
                    OutlinedTextField(
                        password, { password = it }, Modifier.fillMaxWidth(), label = { Text("Password") }, singleLine = true,
                        visualTransformation = PasswordVisualTransformation(),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    )
                }
            }
            is PagePrompt.Choice -> ChoiceDialog(prompt, close) { ids -> finish { prompt.onResult(ids) } }
            is PagePrompt.Color -> ColorDialog(prompt, close) { finish { prompt.onResult(it) } }
            is PagePrompt.DateTime -> {
                var value by remember { mutableStateOf(prompt.initial) }
                val ok = value.isEmpty() || prompt.kind.pattern.matches(value)
                InputDialog(prompt.kind.label, close, { finish { prompt.onResult(value) } }, enabled = ok) {
                    OutlinedTextField(
                        value, { value = it.trim() }, Modifier.fillMaxWidth(), singleLine = true, isError = !ok,
                        placeholder = { Text(prompt.kind.example) },
                        supportingText = { Text("Format: ${prompt.kind.example}. Leave empty to clear.") },
                    )
                }
            }
            is PagePrompt.LinkMenu -> LinkMenu(browser, prompt, close)
        }
    }
}

@Composable
private fun InputDialog(
    title: String, onClose: () -> Unit, onOk: () -> Unit, enabled: Boolean = true, content: @Composable () -> Unit,
) = AlertDialog(
    onDismissRequest = onClose,
    title = { Text(title) },
    text = { Column(verticalArrangement = Arrangement.spacedBy(12.dp)) { content() } },
    confirmButton = { TextButton(onOk, enabled = enabled) { Text("OK") } },
    dismissButton = { TextButton(onClose) { Text("Cancel") } },
)

@Composable
private fun ChoiceDialog(prompt: PagePrompt.Choice, onClose: () -> Unit, onResult: (List<String>) -> Unit) {
    val chosen = remember { mutableStateListOf<String>().apply { addAll(prompt.options.filter { it.selected }.map { it.id }) } }
    AlertDialog(
        onDismissRequest = onClose,
        title = { Text(prompt.title) },
        text = {
            LazyColumn(Modifier.heightIn(max = 420.dp)) {
                items(prompt.options.size) { i ->
                    val option = prompt.options[i]
                    when {
                        option.header -> Text(option.label, Modifier.padding(vertical = 8.dp),
                            style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                        !option.enabled -> Text(option.label, Modifier.padding(12.dp), color = MaterialTheme.colorScheme.outline)
                        prompt.multiple -> Row(
                            Modifier.fillMaxWidth().clickable { if (!chosen.remove(option.id)) chosen += option.id }.padding(8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Checkbox(option.id in chosen, null, Modifier.padding(end = 12.dp))
                            Text(option.label)
                        }
                        else -> RadioLine(option.label, null, option.selected) { onResult(listOf(option.id)) }
                    }
                }
            }
        },
        confirmButton = { if (prompt.multiple) TextButton({ onResult(chosen.toList()) }) { Text("OK") } },
        dismissButton = { TextButton(onClose) { Text("Cancel") } },
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ColorDialog(prompt: PagePrompt.Color, onClose: () -> Unit, onResult: (String) -> Unit) {
    var value by remember { mutableStateOf(prompt.initial) }
    val valid = Regex("#[0-9a-fA-F]{6}").matches(value)
    InputDialog("Choose a colour", onClose, { onResult(value.lowercase()) }, enabled = valid) {
        FlowRow(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            listOf("#000000", "#ffffff", "#808080", "#d32f2f", "#f57c00", "#fbc02d", "#388e3c", "#0097a7", "#1976d2", "#7b1fa2", "#c2185b", "#5d4037")
                .forEach { hex ->
                    Box(Modifier.size(40.dp).clip(CircleShape)
                        .background(Color(hex.drop(1).toLong(16) or 0xFF000000)).clickable(onClickLabel = hex) { value = hex })
                }
        }
        OutlinedTextField(value, { value = it.trim() }, singleLine = true, isError = !valid, label = { Text("Hex value") })
    }
}

@Composable
private fun LinkMenu(browser: BrowserController, prompt: PagePrompt.LinkMenu, onClose: () -> Unit) {
    val context = LocalContext.current
    val tab = browser.selected
    fun copy(text: String) {
        context.getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Link", text))
        browser.notice = Notice("Copied")
    }
    @Composable
    fun Line(label: String, action: () -> Unit) = Text(
        label, Modifier.fillMaxWidth().clip(MaterialTheme.shapes.small).clickable { onClose(); action() }.padding(vertical = 14.dp, horizontal = 8.dp),
    )
    AlertDialog(
        onDismissRequest = onClose,
        title = {
            Text(prompt.link ?: prompt.image.orEmpty(), maxLines = 2, overflow = TextOverflow.Ellipsis,
                style = MaterialTheme.typography.titleSmall)
        },
        text = {
            Column {
                prompt.link?.takeIf(UrlInput::isWeb)?.let { link ->
                    Line("Open in new tab") { browser.newTab(link, tab.isPrivate, tab, select = false); browser.notice = Notice("Tab opened") }
                    Line("Open in private tab") { browser.newTab(link, private = true, opener = tab) }
                }
                prompt.link?.let { Line("Copy link") { copy(it) } }
                prompt.image?.takeIf(UrlInput::isWeb)?.let { image ->
                    Line("Open image in new tab") { browser.newTab(image, tab.isPrivate, tab) }
                    Line("Copy image address") { copy(image) }
                }
            }
        },
        confirmButton = { TextButton(onClose) { Text("Close") } },
    )
}
