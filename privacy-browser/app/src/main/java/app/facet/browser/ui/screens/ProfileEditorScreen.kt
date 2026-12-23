package app.facet.browser.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.Error
import androidx.compose.material.icons.rounded.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import app.facet.browser.AppGraph
import app.facet.browser.browser.Notice
import app.facet.browser.engine.Engine
import app.facet.browser.profile.CanvasMode
import app.facet.browser.profile.Identity
import app.facet.browser.profile.Issue
import app.facet.browser.profile.LocationPolicy
import app.facet.browser.profile.ProfileManager
import app.facet.browser.profile.ProfileTemplates
import app.facet.browser.profile.ScreenSpec
import app.facet.browser.profile.Severity
import app.facet.browser.profile.WebGlMode
import app.facet.browser.profile.WebRtcPolicy
import app.facet.browser.ui.Navigator
import app.facet.browser.ui.Screen
import app.facet.browser.ui.components.ChoiceItem
import app.facet.browser.ui.components.Confirm
import app.facet.browser.ui.components.Group
import app.facet.browser.ui.components.Page
import app.facet.browser.ui.components.ProfileBadge
import app.facet.browser.ui.components.RowItem
import app.facet.browser.ui.components.ToggleItem
import app.facet.browser.ui.profileIcon
import java.util.Locale

@Composable
fun IssueList(issues: List<Issue>) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    issues.sortedBy { it.severity }.forEach { issue ->
        val error = issue.severity == Severity.ERROR
        Row {
            Icon(if (error) Icons.Rounded.Error else Icons.Rounded.Warning, if (error) "Error" else "Warning",
                Modifier.padding(end = 10.dp, top = 2.dp).size(18.dp),
                tint = if (error) MaterialTheme.colorScheme.error else Color(0xFFE0A030))
            Text("${issue.field}: ${issue.message}", style = MaterialTheme.typography.bodyMedium)
        }
    }
}

/** Common languages in the order a real browser would send them. */
private val LANGUAGES = listOf("en-US", "en-GB", "fr-FR", "de-DE", "es-ES", "es-MX", "it-IT", "pt-BR", "pt-PT", "nl-NL",
    "pl-PL", "tr-TR", "ar-MA", "ar-SA", "ru-RU", "uk-UA", "ja-JP", "ko-KR", "zh-CN", "zh-TW", "hi-IN", "id-ID", "sv-SE")

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ProfileEditorScreen(graph: AppGraph, profileId: String?, nav: Navigator) {
    val manager = graph.profiles
    val original = remember { profileId?.let(manager::byId) }
    var name by remember { mutableStateOf(original?.name ?: "") }
    var icon by remember { mutableStateOf(original?.icon ?: ProfileManager.ICONS[manager.profiles.size % ProfileManager.ICONS.size]) }
    var color by remember { mutableStateOf(original?.color ?: ProfileManager.COLORS[manager.profiles.size % ProfileManager.COLORS.size]) }
    var config by remember { mutableStateOf(original?.config ?: ProfileTemplates.default) }
    var picker by remember { mutableStateOf<String?>(null) }
    var confirmRestart by remember { mutableStateOf(false) }
    var fieldKey by remember { mutableStateOf(0) }
    val report = remember(config) { manager.validate(config) }

    fun save() {
        val clean = ProfileManager.cleanName(name)
        if (original == null) {
            val created = manager.create(clean, icon, color, config)
            graph.browser.notice = Notice("${created.name} created")
            nav.back()
        } else {
            val restart = manager.update(original.copy(name = clean, icon = icon, color = color, config = config))
            nav.back()
            if (restart) graph.restart("Applying changes")
        }
    }

    Page(
        if (original == null) "New profile" else "Edit profile", { nav.back() },
        actions = {
            TextButton(
                {
                    val restarts = original != null && original.id == manager.active.id && original.config != config
                    if (restarts) confirmRestart = true else save()
                },
                enabled = report.isValid && name.isNotBlank(),
            ) { Text(if (original == null) "Create" else "Save", fontWeight = FontWeight.SemiBold) }
        },
    ) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                ProfileBadge(icon, color, 56.dp)
                OutlinedTextField(name, { name = it.take(40) }, Modifier.weight(1f), singleLine = true, label = { Text("Profile name") })
            }
        }
        item {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    ProfileManager.ICONS.forEach { i ->
                        Box(
                            Modifier.size(44.dp).clip(CircleShape)
                                .background(if (i == icon) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceContainerHigh)
                                .clickable { icon = i }.semantics { contentDescription = "Icon $i" },
                            contentAlignment = Alignment.Center,
                        ) { Icon(profileIcon(i), null, Modifier.size(22.dp)) }
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    ProfileManager.COLORS.forEachIndexed { n, c ->
                        Box(Modifier.size(38.dp).clip(CircleShape).background(Color(c))
                            .border(3.dp, if (c == color) MaterialTheme.colorScheme.onSurface else Color.Transparent, CircleShape)
                            .clickable { color = c }.semantics { contentDescription = "Colour ${n + 1}" })
                    }
                }
            }
        }
        item {
            Surface(shape = MaterialTheme.shapes.large, color = MaterialTheme.colorScheme.surfaceContainer) {
                Column(Modifier.fillMaxWidth().padding(16.dp)) {
                    if (report.issues.isEmpty()) Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Rounded.CheckCircle, null, Modifier.padding(end = 10.dp), tint = MaterialTheme.colorScheme.primary)
                        Text("All settings fit together")
                    } else IssueList(report.issues)
                }
            }
        }
        item {
            Group("Configuration") {
                val template = ProfileTemplates.byId(config.templateId)
                RowItem("Template", template?.let { "${it.name}. ${it.description}" } ?: "Custom", onClick = { picker = "template" })
                RowItem("Languages", config.languages.joinToString(", ").ifEmpty { "Same as this device" }, onClick = { picker = "language" })
                RowItem("Time zone", config.timezone ?: "Same as this device", onClick = { picker = "timezone" })
            }
        }
        config.identity?.let { identity ->
            item {
                Group("Browser identity") {
                    Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        fun change(i: Identity) { config = config.copy(identity = i) }
                        Field("User agent", identity.userAgent, "{version} follows the engine, now ${Engine.MAJOR_VERSION}.0") { change(identity.copy(userAgent = it)) }
                        Field("Platform", identity.platform) { change(identity.copy(platform = it)) }
                        Field("OS", identity.oscpu) { change(identity.copy(oscpu = it)) }
                        Field("App version", identity.appVersion) { change(identity.copy(appVersion = it)) }
                    }
                }
            }
        }
        config.screen?.let { screen ->
            item {
                Group("Screen") {
                    Row(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        fun change(s: ScreenSpec) { config = config.copy(screen = s) }
                        androidx.compose.runtime.key(fieldKey) {
                            NumberField("Width", screen.width.toString(), Modifier.weight(1f)) { change(screen.copy(width = it.toIntOrNull() ?: 0)) }
                            NumberField("Height", screen.height.toString(), Modifier.weight(1f)) { change(screen.copy(height = it.toIntOrNull() ?: 0)) }
                            NumberField("Pixel ratio", screen.pixelRatio.toString(), Modifier.weight(1f)) { change(screen.copy(pixelRatio = it.toDoubleOrNull() ?: 0.0)) }
                        }
                    }
                }
            }
        }
        item {
            Group("Hardware") {
                ChoiceItem("Processor count", listOf(null, 1, 2, 4, 6, 8, 10, 12, 16), config.hardwareConcurrency,
                    { it?.toString() ?: "Same as this device (${manager.facts.realCpuCount})" }) { config = config.copy(hardwareConcurrency = it) }
                ChoiceItem("WebGL", WebGlMode.entries, config.webGlMode, { it.label }, { it.detail }) { config = config.copy(webGlMode = it) }
                if (config.webGlMode == WebGlMode.OVERRIDE) {
                    Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Field("WebGL vendor", config.webGlVendor) { config = config.copy(webGlVendor = it) }
                        Field("WebGL renderer", config.webGlRenderer) { config = config.copy(webGlRenderer = it) }
                    }
                }
                ToggleItem("Motion sensors", "Let pages read movement and rotation", config.motionSensors) { config = config.copy(motionSensors = it) }
                RowItem("Device memory", "Not supported. This engine never tells pages how much memory you have")
            }
        }
        item {
            Group("Protection") {
                ChoiceItem("Canvas", CanvasMode.entries, config.canvasMode, { it.label }, { it.detail }) { config = config.copy(canvasMode = it) }
                ChoiceItem("WebRTC", WebRtcPolicy.entries, config.webRtcPolicy, { it.label }, { it.detail }) { config = config.copy(webRtcPolicy = it) }
                ChoiceItem("Location", LocationPolicy.entries, config.locationPolicy, { it.label }, { it.detail }) { config = config.copy(locationPolicy = it) }
                RowItem("What can and cannot be changed", onClick = { nav.open(Screen.Limits) })
            }
        }
    }

    when (picker) {
        "template" -> ListPicker("Template", ProfileTemplates.all, { it.name }, { it.description }, { picker = null }) { t ->
            // A template replaces the device description. Language, time zone and protections are the user's own choices.
            config = t.config.copy(
                languages = config.languages, timezone = config.timezone, canvasMode = config.canvasMode,
                webRtcPolicy = config.webRtcPolicy, locationPolicy = config.locationPolicy)
            fieldKey++
            if (name.isBlank()) name = if (t.id == ProfileTemplates.DEVICE) "" else t.name
        }
        "language" -> ListPicker("Languages", listOf("") + LANGUAGES,
            { if (it.isEmpty()) "Same as this device" else Locale.forLanguageTag(it).getDisplayName(Locale.ENGLISH) },
            { it.ifEmpty { null } }, { picker = null }) { tag ->
            val base = tag.substringBefore('-')
            config = config.copy(languages = when {
                tag.isEmpty() -> emptyList()
                base == "en" -> listOf(tag, "en")
                else -> listOf(tag, base, "en-US", "en")
            })
        }
        "timezone" -> ListPicker("Time zone", listOf("") + manager.facts.knownTimezones.filter { '/' in it && !it.startsWith("Etc/") && !it.startsWith("SystemV") }.sorted(),
            { it.ifEmpty { "Same as this device" } }, { null }, { picker = null }) { config = config.copy(timezone = it.ifEmpty { null }) }
    }
    if (confirmRestart) Confirm("Apply changes now?",
        "${original?.name} is active. The browser restarts so every page uses the new configuration. Some websites may recognise this as a different browser. Private tabs and running downloads will close.",
        "Save and restart", onDismiss = { confirmRestart = false }) { save() }
}

@Composable
private fun Field(label: String, value: String, hint: String? = null, onChange: (String) -> Unit) = OutlinedTextField(
    value, onChange, Modifier.fillMaxWidth(), label = { Text(label) }, supportingText = hint?.let { { Text(it) } })

/** Keeps the raw text, so a half-typed number is not replaced while typing. */
@Composable
private fun NumberField(label: String, initial: String, modifier: Modifier, onChange: (String) -> Unit) {
    var text by remember { mutableStateOf(initial) }
    OutlinedTextField(text, { text = it.take(6); onChange(text) }, modifier, label = { Text(label) }, singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
}

@Composable
private fun <T> ListPicker(
    title: String, options: List<T>, label: (T) -> String, detail: (T) -> String?, onClose: () -> Unit, onPick: (T) -> Unit,
) {
    var filter by remember { mutableStateOf("") }
    val shown = remember(filter) {
        val wanted = filter.trim().replace('_', ' ')
        options.filter { wanted.isEmpty() || label(it).replace('_', ' ').contains(wanted, true) || detail(it)?.contains(wanted, true) == true }
    }
    AlertDialog(
        onDismissRequest = onClose,
        title = { Text(title) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (options.size > 12) OutlinedTextField(filter, { filter = it }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Search") })
                LazyColumn(Modifier.heightIn(max = 420.dp)) {
                    items(shown) { option ->
                        Column(Modifier.fillMaxWidth().clip(MaterialTheme.shapes.small).clickable { onClose(); onPick(option) }.padding(vertical = 12.dp, horizontal = 8.dp)) {
                            Text(label(option), style = MaterialTheme.typography.bodyLarge)
                            detail(option)?.let { Text(it, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClose) { Text("Close") } },
    )
}
