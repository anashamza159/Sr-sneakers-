package app.facet.browser.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Code
import androidx.compose.material.icons.rounded.Favorite
import androidx.compose.material.icons.rounded.Flight
import androidx.compose.material.icons.rounded.Person
import androidx.compose.material.icons.rounded.School
import androidx.compose.material.icons.rounded.Security
import androidx.compose.material.icons.rounded.ShoppingBag
import androidx.compose.material.icons.rounded.SportsEsports
import androidx.compose.material.icons.rounded.Star
import androidx.compose.material.icons.rounded.Work
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import app.facet.browser.data.ThemeMode

/** The active profile's colour is the accent everywhere, so it is always clear which one is on. */
@Composable
fun FacetTheme(mode: ThemeMode, profileColor: Color, content: @Composable () -> Unit) {
    val dark = isDark(mode)
    val scheme = if (dark) {
        darkColorScheme(
            primary = profileColor, onPrimary = Color(0xFF101414),
            primaryContainer = lerp(Color(0xFF1C2222), profileColor, 0.22f), onPrimaryContainer = Color(0xFFF1F5F4),
            secondary = profileColor, onSecondary = Color(0xFF101414),
            secondaryContainer = lerp(Color(0xFF1C2222), profileColor, 0.22f), onSecondaryContainer = Color(0xFFF1F5F4),
            background = Color(0xFF101414), onBackground = Color(0xFFE9EEEC),
            surface = Color(0xFF101414), onSurface = Color(0xFFE9EEEC),
            surfaceVariant = Color(0xFF242B2B), onSurfaceVariant = Color(0xFFA9B4B1),
            surfaceContainerLowest = Color(0xFF0B0E0E), surfaceContainerLow = Color(0xFF161B1B),
            surfaceContainer = Color(0xFF1A2020), surfaceContainerHigh = Color(0xFF202727),
            surfaceContainerHighest = Color(0xFF283030),
            outline = Color(0xFF6F7B78), outlineVariant = Color(0xFF2E3736),
            error = Color(0xFFFF9C8F), onError = Color(0xFF3B0A04),
        )
    } else {
        val accent = lerp(profileColor, Color.Black, 0.55f)
        lightColorScheme(
            primary = accent, onPrimary = Color.White,
            primaryContainer = lerp(Color.White, profileColor, 0.40f), onPrimaryContainer = Color(0xFF121716),
            secondary = accent, onSecondary = Color.White,
            secondaryContainer = lerp(Color.White, profileColor, 0.40f), onSecondaryContainer = Color(0xFF121716),
            background = Color(0xFFF5F7F6), onBackground = Color(0xFF171C1B),
            surface = Color(0xFFF5F7F6), onSurface = Color(0xFF171C1B),
            surfaceVariant = Color(0xFFE3E8E6), onSurfaceVariant = Color(0xFF4C5654),
            surfaceContainerLowest = Color.White, surfaceContainerLow = Color(0xFFFCFDFD),
            surfaceContainer = Color(0xFFEDF1EF), surfaceContainerHigh = Color(0xFFE6EBE9),
            surfaceContainerHighest = Color(0xFFDEE4E2),
            outline = Color(0xFF75807D), outlineVariant = Color(0xFFCDD5D2),
            error = Color(0xFFB3261E), onError = Color.White,
        )
    }
    MaterialTheme(
        colorScheme = scheme,
        shapes = Shapes(
            extraSmall = RoundedCornerShape(8.dp), small = RoundedCornerShape(12.dp),
            medium = RoundedCornerShape(18.dp), large = RoundedCornerShape(22.dp),
            extraLarge = RoundedCornerShape(28.dp),
        ),
    ) {
        CompositionLocalProvider(LocalContentColor provides scheme.onBackground, content = content)
    }
}

@Composable
fun isDark(mode: ThemeMode) = when (mode) {
    ThemeMode.SYSTEM -> isSystemInDarkTheme()
    ThemeMode.DARK -> true
    ThemeMode.LIGHT -> false
}

fun profileIcon(name: String): ImageVector = when (name) {
    "work" -> Icons.Rounded.Work
    "shopping" -> Icons.Rounded.ShoppingBag
    "school" -> Icons.Rounded.School
    "travel" -> Icons.Rounded.Flight
    "game" -> Icons.Rounded.SportsEsports
    "code" -> Icons.Rounded.Code
    "heart" -> Icons.Rounded.Favorite
    "star" -> Icons.Rounded.Star
    "shield" -> Icons.Rounded.Security
    else -> Icons.Rounded.Person
}
