package app.anereader.ui

import android.os.Build
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import app.anereader.R

/**
 * Android's serif font with its Noto fallbacks covers Hebrew, Syriac, Greek, Coptic,
 * cuneiform and transliteration diacritics.
 */
val TextFont: FontFamily = FontFamily.Serif

/** Bundled Noto Sans Cuneiform (SIL OFL), so cuneiform signs show on every phone. */
val CuneiformFont: FontFamily = FontFamily(Font(R.font.noto_sans_cuneiform))

/** The font for a version's text. */
fun fontFor(versionKey: String): FontFamily = if (versionKey == "cun") CuneiformFont else TextFont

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

@Composable
fun AneTheme(content: @Composable () -> Unit) {
    val dark = isSystemInDarkTheme()
    val colors = when {
        Build.VERSION.SDK_INT >= Build.VERSION_CODES.S ->
            if (dark) dynamicDarkColorScheme(LocalContext.current) else dynamicLightColorScheme(LocalContext.current)
        dark -> Dark
        else -> Light
    }
    MaterialTheme(colorScheme = colors, content = content)
}
