package app.facet.browser.ui.screens

import android.text.format.DateUtils
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.MoreVert
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import app.facet.browser.AppGraph
import app.facet.browser.browser.Downloads
import app.facet.browser.browser.Notice
import app.facet.browser.profile.Profile
import app.facet.browser.profile.ProfileManager
import app.facet.browser.profile.ProfileTemplates
import app.facet.browser.ui.Navigator
import app.facet.browser.ui.Screen
import app.facet.browser.ui.components.Confirm
import app.facet.browser.ui.components.Page
import app.facet.browser.ui.components.ProfileBadge
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

fun relativeTime(time: Long): String =
    if (time == 0L) "never"
    else DateUtils.getRelativeTimeSpanString(time, System.currentTimeMillis(), DateUtils.MINUTE_IN_MILLIS).toString()

@Composable
fun ProfilesScreen(graph: AppGraph, nav: Navigator, onSwitch: (Profile) -> Unit) {
    var renaming by remember { mutableStateOf<Profile?>(null) }
    var deleting by remember { mutableStateOf<Profile?>(null) }
    var resetting by remember { mutableStateOf<Profile?>(null) }
    val manager = graph.profiles

    Page(
        "Profiles", { nav.back() },
        floating = {
            ExtendedFloatingActionButton(onClick = { nav.open(Screen.EditProfile(null)) }) {
                Icon(Icons.Rounded.Add, null)
                Text("New profile", Modifier.padding(start = 12.dp))
            }
        },
    ) {
        items(manager.profiles, key = { it.id }) { p ->
            ProfileCard(graph, p, p.id == manager.active.id,
                onSwitch = { onSwitch(p) },
                onEdit = { nav.open(Screen.EditProfile(p.id)) },
                onRename = { renaming = p },
                onDuplicate = { manager.duplicate(p.id) },
                onReset = { resetting = p },
                onDelete = { deleting = p })
        }
    }

    renaming?.let { p ->
        var name by remember { mutableStateOf(p.name) }
        AlertDialog(
            onDismissRequest = { renaming = null },
            title = { Text("Rename profile") },
            text = { OutlinedTextField(name, { name = it.take(40) }, singleLine = true, label = { Text("Name") }) },
            confirmButton = {
                TextButton({ manager.update(p.copy(name = ProfileManager.cleanName(name))); renaming = null }, enabled = name.isNotBlank()) { Text("Save") }
            },
            dismissButton = { TextButton({ renaming = null }) { Text("Cancel") } },
        )
    }
    deleting?.let { p ->
        Confirm("Delete ${p.name}?", "This erases its settings, cookies, website data, bookmarks, history and tabs. Downloaded files stay. It cannot be undone.",
            "Delete", true, { deleting = null }) { manager.delete(p.id) }
    }
    resetting?.let { p ->
        val active = p.id == manager.active.id
        Confirm("Reset ${p.name}?",
            "Its configuration returns to this device's real values with protections on. Website data stays." +
                if (active) " The browser restarts to apply this." else "",
            "Reset", true, { resetting = null }) {
            if (manager.update(p.copy(config = ProfileTemplates.default))) graph.restart("Applying changes")
            else graph.browser.notice = Notice("${p.name} was reset")
        }
    }
}

@Composable
private fun ProfileCard(
    graph: AppGraph, p: Profile, active: Boolean,
    onSwitch: () -> Unit, onEdit: () -> Unit, onRename: () -> Unit, onDuplicate: () -> Unit, onReset: () -> Unit, onDelete: () -> Unit,
) {
    val size by produceState<Long?>(null, p.id) { value = withContext(Dispatchers.IO) { graph.storage.sizeBytes(p.id) } }
    var menu by remember { mutableStateOf(false) }
    Surface(shape = MaterialTheme.shapes.large, color = MaterialTheme.colorScheme.surfaceContainer) {
        Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                ProfileBadge(p.icon, p.color, 48.dp)
                Column(Modifier.weight(1f).padding(horizontal = 14.dp)) {
                    Text(p.name, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Surface(
                        shape = CircleShape,
                        color = if (active) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surfaceContainerHighest,
                    ) {
                        Text(if (active) "Active" else "Inactive", Modifier.padding(horizontal = 10.dp, vertical = 2.dp), style = MaterialTheme.typography.labelSmall)
                    }
                }
                Box {
                    IconButton({ menu = true }) { Icon(Icons.Rounded.MoreVert, "More actions for ${p.name}") }
                    DropdownMenu(menu, { menu = false }) {
                        @Composable
                        fun Entry(label: String, enabled: Boolean = true, action: () -> Unit) =
                            DropdownMenuItem({ Text(label) }, { menu = false; action() }, enabled = enabled)
                        Entry("Rename", action = onRename)
                        Entry("Duplicate", action = onDuplicate)
                        Entry("Reset to default", action = onReset)
                        Entry(if (active) "Delete (switch first)" else "Delete", enabled = !active, action = onDelete)
                    }
                }
            }
            Text(p.config.summary(), style = MaterialTheme.typography.bodyMedium)
            Text(
                "Created ${relativeTime(p.createdAt)} · Last used ${relativeTime(p.lastUsedAt)}" + (size?.let { " · ${Downloads.readableSize(it)}" } ?: ""),
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                FilledTonalButton(onEdit, Modifier.weight(1f)) { Text("Edit") }
                if (!active) Button(onSwitch, Modifier.weight(1f)) { Text("Switch") }
            }
        }
    }
}
