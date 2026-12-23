package app.facet.browser.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.DeleteSweep
import androidx.compose.material.icons.rounded.Home
import androidx.compose.material.icons.rounded.Public
import androidx.compose.material.icons.rounded.VisibilityOff
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.PrimaryTabRow
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import app.facet.browser.browser.BrowserController
import app.facet.browser.browser.BrowserTab
import app.facet.browser.ui.Navigator
import app.facet.browser.ui.components.Confirm
import app.facet.browser.ui.components.Empty

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TabsScreen(browser: BrowserController, nav: Navigator) {
    var private by remember { mutableStateOf(browser.selected.isPrivate) }
    var confirm by remember { mutableStateOf(false) }
    val shown = browser.tabs.filter { it.isPrivate == private }
    Scaffold(
        topBar = {
            Column {
                TopAppBar(
                    title = { Text("Tabs", fontWeight = FontWeight.SemiBold) },
                    navigationIcon = { IconButton({ nav.back() }) { Icon(Icons.AutoMirrored.Rounded.ArrowBack, "Back") } },
                    actions = {
                        if (shown.isNotEmpty()) IconButton({ confirm = true }) { Icon(Icons.Rounded.DeleteSweep, "Close all") }
                    },
                )
                PrimaryTabRow(if (private) 1 else 0, containerColor = MaterialTheme.colorScheme.background) {
                    Tab(!private, { private = false }, text = { Text("Regular (${browser.tabs.count { !it.isPrivate }})") })
                    Tab(private, { private = true }, text = { Text("Private (${browser.tabs.count { it.isPrivate }})") })
                }
            }
        },
        floatingActionButton = {
            FloatingActionButton({ browser.newTab(private = private); nav.home() }) {
                Icon(Icons.Rounded.Add, if (private) "New private tab" else "New tab")
            }
        },
    ) { inner ->
        if (shown.isEmpty()) Box(Modifier.padding(inner)) {
            Empty(if (private) Icons.Rounded.VisibilityOff else Icons.Rounded.Public, "No tabs here",
                if (private) "Private tabs leave no history on this phone. They do not hide you from websites or your network." else "Open a tab with the plus button.")
        }
        LazyVerticalGrid(
            GridCells.Adaptive(150.dp), Modifier.padding(inner).fillMaxSize(),
            contentPadding = PaddingValues(start = 14.dp, end = 14.dp, top = 14.dp, bottom = 96.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            items(shown, key = { it.id }) { tab ->
                TabCard(tab, tab.id == browser.selectedId, { browser.select(tab); nav.home() }, { browser.close(tab) })
            }
        }
    }
    if (confirm) Confirm(
        if (private) "Close all private tabs?" else "Close all regular tabs?", "${shown.size} tabs will close.", "Close all", true,
        { confirm = false }) { browser.closeAll(private) }
}

@Composable
private fun TabCard(tab: BrowserTab, selected: Boolean, onOpen: () -> Unit, onClose: () -> Unit) {
    Surface(
        onClick = onOpen, shape = MaterialTheme.shapes.medium, color = MaterialTheme.colorScheme.surfaceContainerHigh,
        border = if (selected) BorderStroke(2.dp, MaterialTheme.colorScheme.primary) else null,
    ) {
        Column {
            Row(Modifier.fillMaxWidth().padding(start = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(tab.label, Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis, style = MaterialTheme.typography.labelLarge)
                IconButton(onClose) { Icon(Icons.Rounded.Close, "Close ${tab.label}", Modifier.size(18.dp)) }
            }
            Box(Modifier.fillMaxWidth().aspectRatio(0.82f), contentAlignment = Alignment.Center) {
                val image = tab.thumbnail
                if (image != null && !tab.isHome) {
                    Image(remember(image) { image.asImageBitmap() }, null, Modifier.fillMaxSize(),
                        contentScale = ContentScale.Crop, alignment = Alignment.TopCenter)
                } else {
                    Icon(if (tab.isPrivate) Icons.Rounded.VisibilityOff else if (tab.isHome) Icons.Rounded.Home else Icons.Rounded.Public,
                        null, Modifier.size(34.dp), tint = MaterialTheme.colorScheme.outline)
                }
            }
        }
    }
}
