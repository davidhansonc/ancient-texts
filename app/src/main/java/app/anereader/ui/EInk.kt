package app.anereader.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.IndicationNodeFactory
import androidx.compose.foundation.LocalIndication
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.interaction.InteractionSource
import androidx.compose.foundation.interaction.PressInteraction
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.text.selection.LocalTextSelectionColors
import androidx.compose.foundation.text.selection.TextSelectionColors
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AlertDialogDefaults
import androidx.compose.material3.BottomSheetDefaults
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.LocalRippleConfiguration
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.SliderColors
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.SwitchColors
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.lightColorScheme
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.drawscope.ContentDrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.node.DelegatableNode
import androidx.compose.ui.node.DrawModifierNode
import androidx.compose.ui.node.invalidateDraw
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import app.anereader.platform.Platform
import app.anereader.platform.PlainDialogWindow
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/**
 * E-ink mode (Settings): plain black on white for a black and white e-ink screen. The same rules as Ministry Player's:
 * black outlines instead of shades and shadows, dark grey buttons with white words, solid grey highlights, no animations.
 */
object EInk {
    private val prefs by lazy { Platform.prefs("ui") }
    private var state by mutableStateOf<Boolean?>(null)

    val on: Boolean get() = state ?: prefs.getString("eink", null).equals("on").also { state = it }

    fun set(v: Boolean) {
        state = v
        prefs.putString("eink", if (v) "on" else "off")
    }

    /** Highlights, and the empty part of a slider or progress bar. */
    val Highlight = Color(0xFFB0B0B0)
    /** Text that is meant to stand back, still readable. */
    val Pale = Color(0xFF777777)
    /** Selected text: Compose can't turn its letters white, so a darker grey than the highlights. */
    internal val Selection = Color(0xFF909090)
    private val Second = Color(0xFF444444)
    /** Filled buttons and whatever is chosen, with white words: large areas of black are too heavy. */
    val Fill = Color(0xFF444444)

    internal val Colors = lightColorScheme(
        primary = Color.Black, onPrimary = Color.White,
        primaryContainer = Color.White, onPrimaryContainer = Color.Black, inversePrimary = Color.White,
        secondary = Second, onSecondary = Color.White,
        secondaryContainer = Highlight, onSecondaryContainer = Color.Black,
        tertiary = Color.Black, onTertiary = Color.White,
        tertiaryContainer = Color.White, onTertiaryContainer = Color.Black,
        background = Color.White, onBackground = Color.Black,
        surface = Color.White, onSurface = Color.Black,
        surfaceVariant = Color.White, onSurfaceVariant = Second,
        surfaceTint = Color.White, inverseSurface = Color.Black, inverseOnSurface = Color.White,
        error = Color.Black, onError = Color.White, errorContainer = Color.White, onErrorContainer = Color.Black,
        outline = Color.Black, outlineVariant = Color(0xFF777777), scrim = Color.Black,
        surfaceBright = Color.White, surfaceDim = Color.White,
        surfaceContainer = Color.White, surfaceContainerHigh = Color.White, surfaceContainerHighest = Color.White,
        surfaceContainerLow = Color.White, surfaceContainerLowest = Color.White,
    )
}

/** Inside the theme: flat press marks instead of ripples, and grey text selection. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun EInkDefaults(content: @Composable () -> Unit) {
    val on = EInk.on
    // The same call either way: a branch would start the screens over (back to Home) when the setting is switched.
    CompositionLocalProvider(
        LocalRippleConfiguration provides if (on) null else LocalRippleConfiguration.current,
        LocalIndication provides if (on) FlatPress else LocalIndication.current,
        LocalTextSelectionColors provides
            if (on) TextSelectionColors(handleColor = Color.Black, backgroundColor = EInk.Selection) else LocalTextSelectionColors.current,
        content = content,
    )
}

/** Grey over what is being pressed, at once and without spreading. */
private object FlatPress : IndicationNodeFactory {
    override fun create(interactionSource: InteractionSource): DelegatableNode = PressNode(interactionSource)
    override fun equals(other: Any?) = other === this
    override fun hashCode() = 1

    private class PressNode(private val source: InteractionSource) : Modifier.Node(), DrawModifierNode {
        private var pressed = false

        override fun onAttach() {
            coroutineScope.launch {
                source.interactions.collect {
                    if (it !is PressInteraction) return@collect
                    pressed = it is PressInteraction.Press
                    invalidateDraw()
                }
            }
        }

        override fun ContentDrawScope.draw() {
            drawContent()
            if (pressed) drawRect(Color(0x4F000000))   // over white: #B0B0B0
        }
    }
}

/** A black outline in e-ink mode, where a shade sets the thing off otherwise. */
@Composable
fun Modifier.einkBorder(shape: Shape, width: Dp = 1.dp): Modifier = if (EInk.on) border(width, Color.Black, shape) else this

/** The outline of an outlined card. */
@Composable
fun cardBorder(): BorderStroke = if (EInk.on) BorderStroke(1.dp, Color.Black) else CardDefaults.outlinedCardBorder()

/** The color of a strip or bubble that has [normal] behind it; with e-ink it is white and needs an [einkBorder]. */
@Composable
fun panelColor(normal: Color): Color = if (EInk.on) Color.White else normal

/** The filled button. */
@Composable
fun MainButton(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable RowScope.() -> Unit) =
    Button(
        onClick = onClick, modifier = modifier, enabled = enabled,
        colors = if (EInk.on) ButtonDefaults.buttonColors(containerColor = EInk.Fill) else ButtonDefaults.buttonColors(),
        content = content,
    )

@Composable
fun switchColors(): SwitchColors =
    if (EInk.on) SwitchDefaults.colors(checkedTrackColor = EInk.Fill) else SwitchDefaults.colors()

@Composable
fun sliderColors(): SliderColors =
    if (EInk.on) SliderDefaults.colors(thumbColor = EInk.Fill, activeTrackColor = EInk.Fill, inactiveTickColor = EInk.Fill)
    else SliderDefaults.colors()

/** A choice among a few. */
@Composable
fun ChoiceChip(selected: Boolean, onClick: () -> Unit, label: String) {
    if (EInk.on) FilterChip(
        selected = selected, onClick = onClick, label = { Text(label) },
        colors = FilterChipDefaults.filterChipColors(selectedContainerColor = EInk.Fill, selectedLabelColor = Color.White, labelColor = Color.Black),
        border = BorderStroke(1.dp, Color.Black),
    )
    else FilterChip(selected = selected, onClick = onClick, label = { Text(label) })
}

/** A tab. A [compact] one is smaller and without the usual side padding, so that five fit side by side on a phone. */
@Composable
fun AppTab(selected: Boolean, onClick: () -> Unit, label: String, compact: Boolean = false) {
    val invert = EInk.on && selected
    val color = if (invert) Color.White else LocalContentColor.current
    val back = if (invert) Modifier.background(EInk.Fill) else Modifier
    if (compact) Tab(selected = selected, onClick = onClick, selectedContentColor = color, modifier = back.height(48.dp)) {
        Text(label, style = MaterialTheme.typography.labelMedium, maxLines = 1, softWrap = false)
    }
    else Tab(selected = selected, onClick = onClick, text = { Text(label) }, selectedContentColor = color, modifier = back)
}

/** Waiting, for a moment. With e-ink a word, and only when it takes longer, since a turning circle would smear. */
@Composable
fun Waiting(modifier: Modifier = Modifier) {
    if (EInk.on) LateText("Loading…", modifier) else CircularProgressIndicator(modifier)
}

/** Work going on, of unknown length. */
@Composable
fun WorkingBar(modifier: Modifier = Modifier) {
    if (EInk.on) LateText("Working…", modifier) else LinearProgressIndicator(modifier)
}

@Composable
private fun LateText(text: String, modifier: Modifier) {
    var show by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { delay(400); show = true }
    Text(if (show) text else "", modifier, style = MaterialTheme.typography.labelMedium, maxLines = 1, softWrap = false)
}

/** A sheet from the bottom, opening to its full height. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppSheet(onDismiss: () -> Unit, content: @Composable ColumnScope.() -> Unit) {
    val state = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    if (!EInk.on) return ModalBottomSheet(onDismissRequest = onDismiss, sheetState = state, content = content)
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = state, scrimColor = Color.Transparent, dragHandle = null) {
        Column(
            Modifier.fillMaxWidth().drawBehind {
                // The sheet cuts off the outer half of the line, and the part that runs on below it.
                drawRoundRect(Color.Black, size = Size(size.width, size.height + 200.dp.toPx()), cornerRadius = CornerRadius(28.dp.toPx()),
                    style = Stroke(6.dp.toPx()))
            },
        ) {
            BottomSheetDefaults.DragHandle(Modifier.align(Alignment.CenterHorizontally), color = Color.Black)
            content()
        }
    }
}

@Composable
fun AppDialog(
    onDismissRequest: () -> Unit,
    confirmButton: @Composable () -> Unit,
    dismissButton: (@Composable () -> Unit)? = null,
    title: (@Composable () -> Unit)? = null,
    text: (@Composable () -> Unit)? = null,
) = AlertDialog(
    onDismissRequest = onDismissRequest,
    confirmButton = {
        if (EInk.on) PlainDialogWindow()
        confirmButton()
    },
    modifier = Modifier.einkBorder(AlertDialogDefaults.shape, 3.dp),
    dismissButton = dismissButton,
    title = title,
    text = text,
)

@Composable
fun AppMenu(expanded: Boolean, onDismissRequest: () -> Unit, content: @Composable ColumnScope.() -> Unit) {
    if (EInk.on) DropdownMenu(expanded, onDismissRequest, shadowElevation = 0.dp, border = BorderStroke(2.dp, Color.Black), content = content)
    else DropdownMenu(expanded, onDismissRequest, content = content)
}
