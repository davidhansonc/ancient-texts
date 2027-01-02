package app.anereader.platform

import android.app.Activity
import android.content.Context
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.LocalOverscrollConfiguration
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.MotionDurationScale
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalTextToolbar
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.window.DialogWindowProvider
import androidx.core.view.WindowCompat
import app.anereader.R
import app.anereader.data.AiAction
import app.anereader.ui.CitingClipboard
import app.anereader.ui.EInk
import app.anereader.ui.ReaderTextToolbar
import app.anereader.ui.SelectionHighlights

/** Bundled Noto Sans Cuneiform (SIL OFL), so cuneiform signs show on every phone. */
val CuneiformFontFamily: FontFamily = FontFamily(Font(R.font.noto_sans_cuneiform))

/** Bundled Noto Sans Avestan and Noto Sans Brahmi (SIL OFL), for the generated Avestan and Brahmi scripts. */
val AvestanFontFamily: FontFamily = FontFamily(Font(R.font.noto_sans_avestan))
val BrahmiFontFamily: FontFamily = FontFamily(Font(R.font.noto_sans_brahmi))

/** Bundled Gentium Plus (SIL OFL), for Greek. */
val GentiumFontFamily: FontFamily = FontFamily(
    Font(R.font.gentium_plus_regular, FontWeight.Normal, FontStyle.Normal),
    Font(R.font.gentium_plus_bold, FontWeight.Bold, FontStyle.Normal),
    Font(R.font.gentium_plus_italic, FontWeight.Normal, FontStyle.Italic),
    Font(R.font.gentium_plus_bold_italic, FontWeight.Bold, FontStyle.Italic),
)

/** The system's dark mode setting. */
@Composable
fun platformSystemDark(): Boolean = androidx.compose.foundation.isSystemInDarkTheme()

/** Material You colors from the wallpaper (Android 12+), else null for the app's own. */
@Composable
fun platformColorScheme(dark: Boolean): ColorScheme? {
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S) return null
    val c = LocalContext.current
    return if (dark) dynamicDarkColorScheme(c) else dynamicLightColorScheme(c)
}

/**
 * What a look needs of the window: status and navigation bar icons that show on it (the app's light or dark may differ
 * from the phone's), and with [eink] no stretch at the end of a list. See also [AppMotion].
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun PlatformLook(dark: Boolean, eink: Boolean, content: @Composable () -> Unit) {
    val view = LocalView.current
    val window = (LocalContext.current as? Activity)?.window
    if (window != null) SideEffect {
        WindowCompat.getInsetsController(window, view).run {
            isAppearanceLightStatusBars = !dark
            isAppearanceLightNavigationBars = !dark
        }
    }
    CompositionLocalProvider(
        LocalOverscrollConfiguration provides if (eink) null else LocalOverscrollConfiguration.current,
        content = content,
    )
}

/** A PNG or JPEG file as a picture. */
fun decodeImage(bytes: ByteArray): androidx.compose.ui.graphics.ImageBitmap? =
    android.graphics.BitmapFactory.decodeByteArray(bytes, 0, bytes.size)?.asImageBitmap()

/** In a dialog, for e-ink: the page behind isn't darkened, and the dialog doesn't fade in. */
@Composable
fun PlainDialogWindow() {
    val window = (LocalView.current.parent as? DialogWindowProvider)?.window ?: return
    SideEffect {
        window.setDimAmount(0f)
        window.setWindowAnimations(0)
    }
}

/** How long Compose's animations take: no time at all in e-ink mode, else as the phone is set ("Remove animations"). */
class AppMotion(private val context: Context) : MotionDurationScale {
    override val scaleFactor: Float
        get() = if (EInk.on) 0f else Settings.Global.getFloat(context.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f)
}

/** Returns a function that asks where to save a new file (named [suggestedName]) and passes it on. */
@Composable
fun rememberSaveFilePicker(suggestedName: String, onResult: (DocFile) -> Unit): () -> Unit {
    val context = LocalContext.current
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { u ->
        if (u != null) onResult(uriFile(context, u))
    }
    return { launcher.launch(suggestedName) }
}

/** Returns a function that asks for a file to open (JSON or text) and passes it on. */
@Composable
fun rememberOpenFilePicker(onResult: (DocFile) -> Unit): () -> Unit {
    val context = LocalContext.current
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { u ->
        if (u != null) onResult(uriFile(context, u))
    }
    return { launcher.launch(arrayOf("application/json", "text/plain", "*/*")) }
}

/**
 * The reader's text-selection menu: Lexicon / Highlight / Translate / Simplify / Parse / Define / Explain / Copy / Select all
 * (Android: the floating toolbar). Simplify is only there when the text on screen [hasGreek].
 */
@Composable
fun ReaderSelectionMenu(
    onAiAction: (AiAction, String) -> Unit,
    onReference: (String) -> Unit,
    hasGreek: () -> Boolean,
    highlights: SelectionHighlights? = null,
    content: @Composable () -> Unit,
) {
    val view = LocalView.current
    // The callbacks change with the reader's state; the toolbar calls the newest ones.
    val ai by rememberUpdatedState(onAiAction)
    val ref by rememberUpdatedState(onReference)
    val greek by rememberUpdatedState(hasGreek)
    val hl by rememberUpdatedState(highlights)
    val clipboard by rememberUpdatedState(LocalClipboardManager.current as? CitingClipboard)
    val toolbar = remember(view) {
        ReaderTextToolbar(view, clipboard = { clipboard }, onAiAction = { a, t -> ai(a, t) }, onReference = { ref(it) }, hasGreek = { greek() },
            highlights = { hl })
    }
    CompositionLocalProvider(LocalTextToolbar provides toolbar, content = content)
}
