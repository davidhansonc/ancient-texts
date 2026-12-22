package app.anereader.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import app.anereader.platform.CuneiformFontFamily
import app.anereader.platform.Platform
import app.anereader.platform.platformSystemDark
import app.anereader.platform.platformColorScheme

/**
 * The system serif font with its fallbacks (Android: Noto; macOS: the system fonts) covers Hebrew, Syriac, Greek, Coptic,
 * cuneiform and transliteration diacritics.
 */
val TextFont: FontFamily = FontFamily.Serif

/** Bundled Noto Sans Cuneiform (SIL OFL), so cuneiform signs show everywhere. */
val CuneiformFont: FontFamily = CuneiformFontFamily

/** The font for a version's text. */
fun fontFor(versionKey: String): FontFamily = when (versionKey) {
    "cun" -> CuneiformFont
    "avs" -> app.anereader.platform.AvestanFontFamily
    "pi.brah" -> app.anereader.platform.BrahmiFontFamily
    else -> TextFont
}

private val Light = lightColorScheme(
    primary = Color(0xFF8A4B2A),
    secondary = Color(0xFF5E5A4F),
    tertiary = Color(0xFF2F5A7A),
    background = Color(0xFFFBF7F0),
    surface = Color(0xFFFBF7F0),
)
private val Dark = darkColorScheme(
    primary = Color(0xFFE6B48F),
    secondary = Color(0xFFD3C8B4),
    tertiary = Color(0xFF9EC3E0),
)

/** Light or dark: "system" (follow the phone's or Mac's setting), "light" or "dark", chosen in Settings. */
object ThemeMode {
    private val prefs by lazy { Platform.prefs("ui") }
    var mode by mutableStateOf("system")
        private set
    private var loaded = false

    fun load() {
        if (!loaded) { mode = prefs.getString("theme", "system") ?: "system"; loaded = true }
    }

    fun set(m: String) {
        mode = m
        prefs.putString("theme", m)
    }
}

@Composable
fun AneTheme(content: @Composable () -> Unit) {
    ThemeMode.load()
    val system = platformSystemDark()
    val dark = when (ThemeMode.mode) {
        "light" -> false
        "dark" -> true
        else -> system
    }
    val colors = platformColorScheme(dark) ?: if (dark) Dark else Light
    MaterialTheme(colorScheme = colors, content = content)
}
