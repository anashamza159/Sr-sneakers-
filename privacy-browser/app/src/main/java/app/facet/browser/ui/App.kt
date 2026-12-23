package app.facet.browser.ui

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.core.view.WindowCompat
import app.facet.browser.AppGraph
import app.facet.browser.profile.Profile
import app.facet.browser.ui.components.PromptDialogs
import app.facet.browser.ui.components.SwitchProfileDialog
import app.facet.browser.ui.screens.BookmarksScreen
import app.facet.browser.ui.screens.BrowserScreen
import app.facet.browser.ui.screens.DownloadsScreen
import app.facet.browser.ui.screens.HistoryScreen
import app.facet.browser.ui.screens.LimitsScreen
import app.facet.browser.ui.screens.ProfileEditorScreen
import app.facet.browser.ui.screens.ProfilesScreen
import app.facet.browser.ui.screens.SettingsScreen
import app.facet.browser.ui.screens.TabsScreen

sealed interface Screen {
    data object Browser : Screen
    data object Tabs : Screen
    data object Profiles : Screen
    /** [profileId] is null when creating a new profile. */
    data class EditProfile(val profileId: String?) : Screen
    data object Settings : Screen
    data object Bookmarks : Screen
    data object History : Screen
    data object Downloads : Screen
    data object Limits : Screen
}

class Navigator {
    val stack = mutableStateListOf<Screen>(Screen.Browser)
    val current get() = stack.last()
    fun open(screen: Screen) { if (current != screen) stack += screen }
    fun back() { if (stack.size > 1) stack.removeAt(stack.lastIndex) }
    fun home() { while (stack.size > 1) stack.removeAt(stack.lastIndex) }
}

@Composable
fun App(graph: AppGraph, activity: MainActivity) {
    val nav = remember { Navigator() }
    var switchTo by remember { mutableStateOf<Profile?>(null) }
    val active = graph.profiles.byId(graph.profiles.active.id) ?: graph.profiles.active
    val dark = isDark(graph.settings.theme)

    LaunchedEffect(dark) {
        WindowCompat.getInsetsController(activity.window, activity.window.decorView).apply {
            isAppearanceLightStatusBars = !dark
            isAppearanceLightNavigationBars = !dark
        }
    }

    FacetTheme(graph.settings.theme, Color(active.color)) {
        BackHandler(enabled = nav.current != Screen.Browser) { nav.back() }
        AnimatedContent(
            nav.current,
            transitionSpec = {
                val forward = nav.stack.contains(initialState)
                val direction = if (forward) 1 else -1
                (slideInHorizontally(tween(220)) { direction * it / 8 } + fadeIn(tween(180))) togetherWith
                    (slideOutHorizontally(tween(220)) { -direction * it / 8 } + fadeOut(tween(120)))
            },
            label = "screen",
        ) { screen ->
            Box(Modifier.fillMaxSize()) {
                when (screen) {
                    Screen.Browser -> BrowserScreen(graph, activity, active, nav) { switchTo = it }
                    Screen.Tabs -> TabsScreen(graph.browser, nav)
                    Screen.Profiles -> ProfilesScreen(graph, nav) { switchTo = it }
                    is Screen.EditProfile -> ProfileEditorScreen(graph, screen.profileId, nav)
                    Screen.Settings -> SettingsScreen(graph, activity, nav)
                    Screen.Bookmarks -> BookmarksScreen(graph, nav)
                    Screen.History -> HistoryScreen(graph, nav)
                    Screen.Downloads -> DownloadsScreen(graph, activity, nav)
                    Screen.Limits -> LimitsScreen(nav)
                }
            }
        }
        switchTo?.let { target -> SwitchProfileDialog(graph, target) { switchTo = null } }
        PromptDialogs(graph.browser)
    }
}
