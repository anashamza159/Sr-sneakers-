package app.facet.browser.ui.screens

import android.content.Intent
import android.net.Uri
import android.os.Handler
import android.os.Looper
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Bookmark
import androidx.compose.material.icons.rounded.BookmarkBorder
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Delete
import androidx.compose.material.icons.rounded.DeleteSweep
import androidx.compose.material.icons.rounded.Download
import androidx.compose.material.icons.rounded.Edit
import androidx.compose.material.icons.rounded.History
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import app.facet.browser.AppGraph
import app.facet.browser.browser.Downloads
import app.facet.browser.browser.Notice
import app.facet.browser.browser.UrlInput
import app.facet.browser.data.Bookmark
import app.facet.browser.data.DownloadEntry
import app.facet.browser.data.DownloadStatus
import app.facet.browser.data.HistoryEntry
import app.facet.browser.ui.MainActivity
import app.facet.browser.ui.Navigator
import app.facet.browser.ui.components.Confirm
import app.facet.browser.ui.components.Empty
import app.facet.browser.ui.components.Group
import app.facet.browser.ui.components.Page
import app.facet.browser.ui.components.RowItem
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Runs a change on the database thread, then reloads the list on the main thread. */
private fun AppGraph.change(refresh: () -> Unit, block: () -> Unit) = io.execute {
    block()
    Handler(Looper.getMainLooper()).post(refresh)
}

@Composable
fun BookmarksScreen(graph: AppGraph, nav: Navigator) {
    val id = graph.browser.profile.id
    var version by remember { mutableIntStateOf(0) }
    var editing by remember { mutableStateOf<Bookmark?>(null) }
    val list by produceState<List<Bookmark>?>(null, version) { value = withContext(Dispatchers.IO) { graph.db.bookmarks(id) } }
    Page("Bookmarks", { nav.back() }) {
        val all = list ?: return@Page
        if (all.isEmpty()) item { Empty(Icons.Rounded.BookmarkBorder, "No bookmarks yet", "Open a page, then choose Bookmark this page in the menu.") }
        items(all, key = { it.id }) { b ->
            Group {
                RowItem(b.title, UrlInput.display(b.url), Icons.Rounded.Bookmark, onClick = { graph.browser.submit(b.url); nav.home() }) {
                    Row {
                        IconButton({ editing = b }) { Icon(Icons.Rounded.Edit, "Rename ${b.title}") }
                        IconButton({ graph.change({ version++ }) { graph.db.removeBookmark(id, b.url) } }) {
                            Icon(Icons.Rounded.Delete, "Delete ${b.title}")
                        }
                    }
                }
            }
        }
    }
    editing?.let { b ->
        var title by remember { mutableStateOf(b.title) }
        AlertDialog(
            onDismissRequest = { editing = null },
            title = { Text("Rename bookmark") },
            text = { OutlinedTextField(title, { title = it }, singleLine = true) },
            confirmButton = {
                TextButton({
                    editing = null
                    graph.change({ version++ }) { graph.db.renameBookmark(b.id, title.trim()) }
                }, enabled = title.isNotBlank()) { Text("Save") }
            },
            dismissButton = { TextButton({ editing = null }) { Text("Cancel") } },
        )
    }
}

@Composable
fun HistoryScreen(graph: AppGraph, nav: Navigator) {
    val id = graph.browser.profile.id
    var version by remember { mutableIntStateOf(0) }
    var filter by remember { mutableStateOf("") }
    var confirm by remember { mutableStateOf(false) }
    val list by produceState<List<HistoryEntry>?>(null, version, filter) {
        value = withContext(Dispatchers.IO) { graph.db.history(id, filter.trim()) }
    }
    Page(
        "History", { nav.back() },
        actions = { if (!list.isNullOrEmpty()) IconButton({ confirm = true }) { Icon(Icons.Rounded.DeleteSweep, "Clear history") } },
        header = {
            OutlinedTextField(filter, { filter = it }, Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp),
                singleLine = true, label = { Text("Search history") })
        },
    ) {
        val all = list ?: return@Page
        if (all.isEmpty()) item {
            Empty(Icons.Rounded.History, if (filter.isBlank()) "No history yet" else "Nothing found",
                if (filter.isBlank()) "Pages you visit in this profile appear here." else "Try a shorter word.")
        }
        items(all, key = { it.id }) { h ->
            Group {
                RowItem(h.title, "${UrlInput.display(h.url)} · ${relativeTime(h.visitedAt)}", onClick = { graph.browser.submit(h.url); nav.home() }) {
                    IconButton({ graph.change({ version++ }) { graph.db.removeHistory(h.id) } }) {
                        Icon(Icons.Rounded.Close, "Remove ${h.title}")
                    }
                }
            }
        }
    }
    if (confirm) Confirm("Clear history?", "All browsing history in ${graph.browser.profile.name} is removed.", "Clear", true, { confirm = false }) {
        graph.change({ version++ }) { graph.db.clearHistory(id) }
    }
}

@Composable
fun DownloadsScreen(graph: AppGraph, activity: MainActivity, nav: Navigator) {
    val running = graph.downloads.progress
    var version by remember { mutableIntStateOf(0) }
    var removing by remember { mutableStateOf<DownloadEntry?>(null) }
    val list by produceState<List<DownloadEntry>?>(null, version, running.size) {
        value = withContext(Dispatchers.IO) { graph.db.downloads(graph.browser.profile.id) }
    }
    Page("Downloads", { nav.back() }) {
        val all = list ?: return@Page
        if (all.isEmpty()) item { Empty(Icons.Rounded.Download, "No downloads yet", "Files you download in this profile appear here.") }
        items(all, key = { it.id }) { d ->
            val received = running[d.id]
            val state = when {
                received != null -> "${Downloads.readableSize(received)} so far"
                d.status == DownloadStatus.DONE -> "${Downloads.readableSize(d.size)} · ${relativeTime(d.createdAt)}"
                d.status == DownloadStatus.CANCELLED -> "Cancelled"
                d.status == DownloadStatus.RUNNING -> "Finishing"
                else -> "Failed. Open the page again to retry"
            }
            val open: (() -> Unit)? = d.fileUri?.takeIf { d.status == DownloadStatus.DONE }?.let { uri ->
                {
                    val intent = Intent(Intent.ACTION_VIEW).setDataAndType(Uri.parse(uri), d.mime).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    if (!activity.openExternally(intent)) {
                        graph.browser.notice = Notice("No app can open this file")
                        nav.home()
                    }
                }
            }
            Group {
                RowItem(d.name, state, Icons.Rounded.Download, onClick = open) {
                    if (received != null) IconButton({ graph.downloads.cancel(d.id) }) { Icon(Icons.Rounded.Close, "Cancel ${d.name}") }
                    else IconButton({ removing = d }) { Icon(Icons.Rounded.Delete, "Remove ${d.name}") }
                }
            }
        }
    }
    removing?.let { d ->
        val hasFile = d.fileUri != null
        Confirm(if (hasFile) "Delete ${d.name}?" else "Remove from list?", if (hasFile) "The file is deleted from this phone." else d.name,
            if (hasFile) "Delete" else "Remove", hasFile, { removing = null }) {
            graph.change({ version++ }) {
                d.fileUri?.let(graph.downloads::deleteFile)
                graph.db.removeDownload(d.id)
            }
        }
    }
}
