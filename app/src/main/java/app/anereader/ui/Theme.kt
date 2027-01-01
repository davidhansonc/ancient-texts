package app.anereader.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.font.FontFamily
import app.anereader.data.Version
import app.anereader.platform.CuneiformFontFamily
import app.anereader.platform.GentiumFontFamily
import app.anereader.platform.Platform
import app.anereader.platform.PlatformLook
import app.anereader.platform.platformSystemDark
import app.anereader.platform.platformColorScheme

/**
 * The system serif font with its fallbacks (Android: Noto; macOS: the system fonts) covers Hebrew, Syriac, Coptic,
 * cuneiform and transliteration diacritics. Greek is in [GreekFont].
 */
val TextFont: FontFamily = FontFamily.Serif

/** Bundled Noto Sans Cuneiform (SIL OFL), so cuneiform signs show everywhere. */
val CuneiformFont: FontFamily = CuneiformFontFamily

/** Bundled Gentium Plus (SIL OFL), for all Greek. */
val GreekFont: FontFamily = GentiumFontFamily

/** The font for a version's text. */
fun fontFor(v: Version): FontFamily = when (v.key) {
    "cun" -> CuneiformFont
    "avs" -> app.anereader.platform.AvestanFontFamily
    "pi.brah" -> app.anereader.platform.BrahmiFontFamily
    else -> if (v.language == "grc") GreekFont else TextFont
}

/** The font for a text field: Gentium once there is Greek in it. */
fun fontFor(text: String): FontFamily = if (text.any(::isGreekLetter)) GreekFont else TextFont

/** Greek and Greek Extended, without the Coptic letters in the Greek block, which Gentium lacks. */
private fun isGreekLetter(c: Char) = c in '\u0370'..'\u03E1' || c in '\u03F0'..'\u03FF' || c in '\u1F00'..'\u1FFF'

/** [text] with its Greek in Gentium, whatever the font of the rest (a Greek word in an English sentence or a lexicon entry). */
fun withGreekFont(text: String): AnnotatedString = withGreekFont(AnnotatedString(text))

fun withGreekFont(text: AnnotatedString): AnnotatedString {
    val s = text.text
    if (s.none(::isGreekLetter)) return text
    return AnnotatedString.Builder(text).apply {
        var i = 0
        while (i < s.length) {
            if (!isGreekLetter(s[i])) { i++; continue }
            // A run goes on over combining accents, and over the spaces and punctuation between Greek words.
            var end = i + 1
            var j = end
            while (j < s.length) {
                val c = s[j++]
                if (isGreekLetter(c) || c in '\u0300'..'\u036F' || c in ELISION) end = j
                else if (!c.isWhitespace() && c !in BETWEEN) break
            }
            addStyle(SpanStyle(fontFamily = GreekFont), i, end)
            i = end
        }
    }.toAnnotatedString()
}

private const val ELISION = "\u2019\u02BC"
private const val BETWEEN = ",.;:\u00B7-\u2013\u2014"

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
    val eink = EInk.on
    val colors = if (eink) EInk.Colors else platformColorScheme(dark) ?: if (dark) Dark else Light
    MaterialTheme(colorScheme = colors) {
        PlatformLook(dark = dark && !eink, eink = eink) { EInkDefaults(content) }
    }
}
