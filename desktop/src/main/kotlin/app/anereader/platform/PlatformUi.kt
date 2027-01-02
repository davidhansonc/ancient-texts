package app.anereader.platform

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.ContextMenuDataProvider
import androidx.compose.foundation.ContextMenuItem
import androidx.compose.foundation.ContextMenuState
import androidx.compose.foundation.text.LocalTextContextMenu
import androidx.compose.foundation.text.TextContextMenu
import androidx.compose.material3.ColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.toComposeImageBitmap
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.platform.Font
import app.anereader.data.AiAction
import app.anereader.ui.SelectionHighlights
import androidx.compose.ui.platform.LocalFocusManager
import java.awt.FileDialog
import java.awt.Frame
import java.io.File

/** Bundled Noto Sans Cuneiform (SIL OFL), so cuneiform signs show on every Mac. */
val CuneiformFontFamily: FontFamily = FontFamily(Font(resource = "noto_sans_cuneiform.ttf"))

/** Bundled Noto Sans Avestan and Noto Sans Brahmi (SIL OFL), for the generated Avestan and Brahmi scripts. */
val AvestanFontFamily: FontFamily = FontFamily(Font(resource = "noto_sans_avestan.ttf"))
val BrahmiFontFamily: FontFamily = FontFamily(Font(resource = "noto_sans_brahmi.ttf"))

/** Bundled Gentium Plus (SIL OFL), for Greek. */
val GentiumFontFamily: FontFamily = FontFamily(
    Font(resource = "gentium_plus_regular.ttf", weight = FontWeight.Normal, style = FontStyle.Normal),
    Font(resource = "gentium_plus_bold.ttf", weight = FontWeight.Bold, style = FontStyle.Normal),
    Font(resource = "gentium_plus_italic.ttf", weight = FontWeight.Normal, style = FontStyle.Italic),
    Font(resource = "gentium_plus_bold_italic.ttf", weight = FontWeight.Bold, style = FontStyle.Italic),
)

/** The app's own colors (no wallpaper colors on desktop). */
@Composable
fun platformColorScheme(dark: Boolean): ColorScheme? = null

/** What a look needs of the window: nothing on desktop. */
@Suppress("UNUSED_PARAMETER")
@Composable
fun PlatformLook(dark: Boolean, eink: Boolean, content: @Composable () -> Unit) = content()

/** A PNG or JPEG file as a picture. */
fun decodeImage(bytes: ByteArray): androidx.compose.ui.graphics.ImageBitmap? =
    org.jetbrains.skia.Image.makeFromEncoded(bytes).toComposeImageBitmap()

/** In a dialog, for e-ink: nothing on desktop (see the Android one). */
@Composable
fun PlainDialogWindow() = Unit

/**
 * The Mac's dark mode, followed while the app runs (also "Auto" switching at sunset): read from the global
 * AppleInterfaceStyle default ("Dark", or missing in light mode) every few seconds. Compose's isSystemInDarkTheme
 * did not follow it in the packaged app. Elsewhere Compose's own answer.
 */
@Composable
fun platformSystemDark(): Boolean {
    val fallback = androidx.compose.foundation.isSystemInDarkTheme()
    if (!isMac) return fallback
    var dark by androidx.compose.runtime.remember { androidx.compose.runtime.mutableStateOf(macDark() ?: fallback) }
    androidx.compose.runtime.LaunchedEffect(Unit) {
        while (true) {
            kotlinx.coroutines.delay(2000)
            kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) { macDark() }?.let { dark = it }
        }
    }
    return dark
}

private fun macDark(): Boolean? = runCatching {
    val p = ProcessBuilder("/usr/bin/defaults", "read", "-g", "AppleInterfaceStyle").redirectErrorStream(true).start()
    val out = p.inputStream.bufferedReader().readText()
    p.waitFor()
    out.trim().equals("Dark", ignoreCase = true)
}.getOrNull()

/** Returns a function that shows the Save dialog (with [suggestedName]) and passes the chosen file on. */
@Composable
fun rememberSaveFilePicker(suggestedName: String, onResult: (DocFile) -> Unit): () -> Unit {
    val callback by rememberUpdatedState(onResult)
    return remember(suggestedName) {
        {
            val d = FileDialog(null as Frame?, "Save", FileDialog.SAVE)
            d.directory = File(System.getProperty("user.home"), "Documents").takeIf { it.isDirectory }?.path
            d.file = suggestedName
            d.isVisible = true
            val name = d.file
            if (name != null) {
                val f = File(d.directory, if (name.contains('.')) name else "$name.json")
                callback(pathFile(f))
            }
        }
    }
}

/** Returns a function that shows the Open dialog and passes the chosen file on. */
@Composable
fun rememberOpenFilePicker(onResult: (DocFile) -> Unit): () -> Unit {
    val callback by rememberUpdatedState(onResult)
    return remember {
        {
            val d = FileDialog(null as Frame?, "Open", FileDialog.LOAD)
            d.directory = File(System.getProperty("user.home"), "Documents").takeIf { it.isDirectory }?.path
            d.isVisible = true
            val name = d.file
            if (name != null) callback(pathFile(File(d.directory, name)))
        }
    }
}

/**
 * The reader's text-selection menu. On desktop it is the right-click (Control-click) menu of the
 * selected text: Lexicon / Highlight / Translate / Simplify (for Greek) / Parse / Define / Explain, then the usual
 * Copy and Select All. The menu knows the selected text here, so it does not need [hasGreek].
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun ReaderSelectionMenu(
    onAiAction: (AiAction, String) -> Unit,
    onReference: (String) -> Unit,
    hasGreek: () -> Boolean,
    highlights: SelectionHighlights? = null,
    content: @Composable () -> Unit,
) {
    val ai by rememberUpdatedState(onAiAction)
    val ref by rememberUpdatedState(onReference)
    val hl by rememberUpdatedState(highlights)
    val focus = LocalFocusManager.current
    val default = LocalTextContextMenu.current
    val menu = remember(default) {
        object : TextContextMenu {
            @Composable
            override fun Area(textManager: TextContextMenu.TextManager, state: ContextMenuState, content: @Composable () -> Unit) {
                // Compose makes the items once for each provider and keeps them, so a menu opened on another selection
                // would still have the old one's text: every opening gets a provider of its own.
                val manager by rememberUpdatedState(textManager)
                val items = remember(state.status) { {
                    val selected = manager.selectedText
                    val text = selected.text.replace(Regex("\\s+"), " ").trim()
                    if (text.isEmpty()) emptyList()
                    else listOf(ContextMenuItem("Lexicon") { ref(text) }) +
                        hl?.let { h ->
                            // Without the focus the selection goes away, so that the color shows.
                            listOf(ContextMenuItem("Highlight") { h.add(selected); focus.clearFocus() }) +
                                listOfNotNull(h.touching(selected)?.let { x -> ContextMenuItem("Edit highlight") { h.edit(x); focus.clearFocus() } })
                        }.orEmpty() +
                        AiAction.entries.filter { it.suits(text) }.map { a -> ContextMenuItem(a.label) { ai(a, text) } }
                } }
                ContextMenuDataProvider(items) {
                    default.Area(textManager, state, content)
                }
            }
        }
    }
    CompositionLocalProvider(LocalTextContextMenu provides menu, content = content)
}
