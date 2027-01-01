package app.anereader.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.withLink
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.anereader.data.AiAction
import app.anereader.data.AlignedRow
import app.anereader.data.Note
import app.anereader.data.Version
import app.anereader.platform.ReaderSelectionMenu

/** The footnotes of the main text: by the id of the passage whose end carries the mark. */
internal class NoteLayer(val notes: Map<Long, List<Note>>, val onMark: (AlignedRow, List<Note>) -> Unit)

internal val LocalNoteLayer = compositionLocalOf<NoteLayer?> { null }

/** The footnotes a tapped mark opens, and the passage it stands at. */
internal class OpenNotes(val row: AlignedRow, val place: String, val notes: List<Note>)

/**
 * The passages that carry [notes]' marks. A note belongs to a whole section, which a long text may have in pieces
 * ("10.2", "10.2 (2)"): the mark comes after the last piece that the version [versionId] has.
 */
internal fun placeNotes(notes: List<Note>, rows: List<AlignedRow>, versionId: Long): Map<Long, List<Note>> {
    if (notes.isEmpty()) return emptyMap()
    val last = HashMap<String, Long>()
    rows.forEach { r -> r.cells[versionId]?.let { last[r.ref.substringBefore(" (")] = it.id } }
    return notes.mapNotNull { n -> last[n.ref]?.let { it to n } }.groupBy({ it.first }, { it.second })
}

/** The mark of a footnote, after the text it belongs to: "[Gr]", or "[n]" for a note of the author's. */
internal fun AnnotatedString.Builder.appendNoteMark(row: AlignedRow, notes: List<Note>, size: Float, color: Color, onMark: (AlignedRow, List<Note>) -> Unit) {
    withLink(LinkAnnotation.Clickable("note:${row.ref}") { onMark(row, notes) }) {
        withStyle(SpanStyle(fontSize = (size * 0.5f).sp, color = color, baselineShift = BaselineShift.Superscript, fontFamily = FontFamily.Default)) {
            append(CopyMarks.noteMark(notes.first().languageName))
        }
    }
}

/** An original beside the text says where it is from; a note of the author's own has only its number in the book ([Note.source]). */
private val Note.heading get() = if (language != "en") "$languageName · from $source" else if (source.isBlank()) "Footnote" else "Footnote $source"
private val Note.credit get() = if (language != "en") "$languageName: $source" else heading.lowercase()

/** The footnotes of a passage. Words can be tapped and text selected as in the reader; [popup] is the reader's word popup. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun NotesSheet(
    open: OpenNotes,
    size: Float,
    onAiAction: (AiAction, String) -> Unit,
    onReference: (String) -> Unit,
    onDismiss: () -> Unit,
    popup: @Composable () -> Unit,
) {
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)) {
        Column(
            Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(open.place, style = MaterialTheme.typography.titleMedium)
            open.notes.forEach { n ->
                Column {
                    Text(n.heading, style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                    val clipboard = LocalClipboardManager.current
                    val citing = remember(clipboard, open, n) { CitingClipboard(clipboard) { "${open.place} (${n.credit})" } }
                    CompositionLocalProvider(LocalClipboardManager provides citing) {
                        ReaderSelectionMenu(onAiAction = onAiAction, onReference = onReference, hasGreek = { AiAction.Simplify.suits(n.text) }) {
                            SelectionContainer { NoteText(open.row, n, size) }
                        }
                    }
                }
            }
        }
        popup()
    }
}

@Composable
private fun NoteText(row: AlignedRow, n: Note, size: Float) {
    val text = markedPassage(withGreekFont(n.text), "note")
    var layout by remember { mutableStateOf<TextLayoutResult?>(null) }
    val version = remember(n) { Version(0, n.language, n.languageName, n.language, "original", false, null, n.source) }
    Text(
        text,
        onTextLayout = { layout = it },
        fontFamily = TextFont,
        fontSize = size.sp,
        lineHeight = (size * 1.5f).sp,
        modifier = Modifier.fillMaxWidth().padding(top = 4.dp)
            .wordTap(text, version, { off -> row to sentenceAt(n.text, off) }) { layout },
    )
}

/** The sentence of [text] around [offset]: a whole footnote is too much for a flashcard. */
internal fun sentenceAt(text: String, offset: Int): String {
    val at = offset.coerceIn(0, text.length)
    val start = text.substring(0, at).indexOfLast { it in SENTENCE_STOPS } + 1
    val end = text.indexOfAny(SENTENCE_STOPS, at).let { if (it < 0) text.length else it + 1 }
    return text.substring(start, end).trim()
}

private val SENTENCE_STOPS = charArrayOf('.', '\u00B7', '\u0387', ';', '\u037E', '…')
