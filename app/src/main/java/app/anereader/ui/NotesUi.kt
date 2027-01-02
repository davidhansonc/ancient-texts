package app.anereader.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.DisableSelection
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withLink
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.anereader.data.AiAction
import app.anereader.data.AlignedRow
import app.anereader.data.Note
import app.anereader.data.Version
import app.anereader.platform.ReaderSelectionMenu
import kotlinx.coroutines.flow.collectLatest

/** The footnotes of the main text: by the id of the passage whose end carries the mark. */
internal class NoteLayer(val notes: Map<Long, List<Note>>, val onMark: (AlignedRow, List<Note>) -> Unit)

internal val LocalNoteLayer = compositionLocalOf<NoteLayer?> { null }

/** The footnotes a tapped mark opens, and the passage it stands at. */
internal class OpenNotes(val row: AlignedRow, val place: String, val notes: List<Note>)

/**
 * The passages that carry [notes]' marks when [version] is the main text. A note stands at the passage its ref names.
 * Where the version has that section only in pieces ("10.2", "10.2 (2)"), the mark comes after the last of them.
 * Manuscript readings are of a text in one language: another original or ancient version does not show them.
 */
internal fun placeNotes(notes: List<Note>, rows: List<AlignedRow>, version: Version): Map<Long, List<Note>> {
    val mine = notes.filter { !it.isReadings || it.textLanguage == version.language || version.isEnglish }
    if (mine.isEmpty()) return emptyMap()
    val exact = HashMap<String, Long>()
    val last = HashMap<String, Long>()
    rows.forEach { r ->
        r.cells[version.id]?.let {
            exact[r.ref] = it.id
            last[r.ref.substringBefore(" (")] = it.id
        }
    }
    // "10.2" also names the first of several pieces: a note to the whole section comes after the last.
    return mine.mapNotNull { n -> (if (" (" in n.ref) exact[n.ref] ?: last[n.ref.substringBefore(" (")] else last[n.ref])?.let { it to n } }
        .groupBy({ it.first }, { it.second })
}

/** The mark of a footnote, after the text it belongs to: "[Gr]", "[n]" for a footnote of the book itself, "[v]" where manuscript readings come first. */
internal fun AnnotatedString.Builder.appendNoteMark(row: AlignedRow, notes: List<Note>, size: Float, color: Color, onMark: (AlignedRow, List<Note>) -> Unit) {
    withLink(LinkAnnotation.Clickable("note:${row.ref}") { onMark(row, notes) }) {
        withStyle(SpanStyle(fontSize = (size * 0.5f).sp, color = color, baselineShift = BaselineShift.Superscript, fontFamily = FontFamily.Default)) {
            append(notes.first().let { if (it.isReadings) CopyMarks.READINGS_MARK else CopyMarks.noteMark(if (it.fromElsewhere) it.languageName else "English") })
        }
    }
}

/** A number or a sign for a source: a footnote of the edition itself, which need not be in English. */
private val Note.fromElsewhere get() = language != "en" && !source.matches(Regex("(?:\\d{1,3}|[*†‡])?"))

/** An original beside the text says where it is from; a note of the author's own has only its number in the book ([Note.source]). */
private val Note.heading get() = if (isReadings) "Manuscript readings · $source" else if (fromElsewhere) "$languageName · from $source" else if (source.isBlank()) "Footnote" else "Footnote $source"
private val Note.credit get() = if (isReadings) "manuscript readings: $source" else if (fromElsewhere) "$languageName: $source" else heading.lowercase()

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
    AppSheet(onDismiss) {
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
                            SelectionContainer {
                                // A line each, so that every reading and every language runs in its own direction.
                                Column { n.text.split('\n').forEach { NoteText(open.row, n, it, size) } }
                            }
                        }
                    }
                }
            }
        }
        popup()
    }
}

@Composable
private fun NoteText(row: AlignedRow, n: Note, line: String, size: Float, mark: String = "note", inPane: Boolean = false) {
    val text = remember(n, line, mark) { markedPassage(withGreekFont(if (n.isReadings) boldLemma(line) else AnnotatedString(line)), mark) }
    var layout by remember { mutableStateOf<TextLayoutResult?>(null) }
    val version = remember(n) { Version(0, n.textLanguage, n.languageName, n.textLanguage, "original", false, null, n.source) }
    Text(
        text,
        onTextLayout = { layout = it },
        fontFamily = TextFont,
        fontSize = size.sp,
        lineHeight = (size * 1.5f).sp,
        style = LocalTextStyle.current.copy(textDirection = TextDirection.ContentOrLtr),
        modifier = Modifier.fillMaxWidth().padding(top = 4.dp)
            .wordTap(text, version, { off -> row to sentenceAt(line, off) }, n.takeIf { inPane }) { layout },
    )
}

/**
 * The footnotes of the chapters loaded, one after another for the split screen. Every line is an item of its own, since a
 * section can have hundreds of readings.
 */
internal class NoteList private constructor(val items: List<Item>, private val spans: java.util.IdentityHashMap<AlignedRow, IntRange>) {
    /** A passage of the text with the [notes] whose mark it carries; [id] is the main version's passage. */
    class Passage(val row: AlignedRow, val id: Long, val book: Long, val notes: List<Note>, val place: (Note) -> String)

    /** A line of [note], or ([line] null) the heading above it. */
    class Item(val key: String, val passage: Passage, val note: Note, val line: String?)

    /** Where the footnotes of [row] begin; for a passage without any, those that come next. */
    fun startOf(row: AlignedRow): Int? = spans[row]?.first

    /** The place in the list (item, and part of it) that goes with being [part] of the way through [rows]. */
    fun placeOf(rows: List<AlignedRow>, part: Float): Float? {
        val from = spans[rows.first()]?.first ?: return null
        val end = (spans[rows.last()]?.last ?: return null) + 1
        return from + part * (end - from)
    }

    companion object {
        fun of(passages: List<Passage>): NoteList {
            val items = ArrayList<Item>()
            val spans = java.util.IdentityHashMap<AlignedRow, IntRange>()
            passages.forEach { p ->
                val from = items.size
                p.notes.forEachIndexed { i, n ->
                    items.add(Item("${p.id}:$i", p, n, null))
                    n.text.split('\n').forEachIndexed { k, l -> items.add(Item("${p.id}:$i:$k", p, n, l)) }
                }
                spans[p.row] = from until items.size
            }
            return NoteList(items, spans)
        }
    }
}

/**
 * Keeps the footnotes beside the text at the passages on screen ([top]: those at its top, and how far through them it is).
 * The text leads: the footnotes can be scrolled by themselves, until the text moves again, and go to those of [goTo] when asked.
 */
@Composable
internal fun NotesFollow(state: LazyListState, list: NoteList, goTo: AlignedRow?, onWent: () -> Unit, top: () -> Pair<List<AlignedRow>, Float>?) {
    val topNow by rememberUpdatedState(top)
    // Where the text was when the footnotes last followed it: a list made anew (a chapter added, a bookmark) doesn't move them.
    val last = remember(state) { arrayOfNulls<Any>(1) }
    LaunchedEffect(state, list, goTo) {
        if (list.items.isEmpty()) return@LaunchedEffect
        fun key(rows: List<AlignedRow>, part: Float) = Triple(rows.first().cells.values.map { it.id }, rows.size, part)
        if (goTo != null) {
            last[0] = topNow()?.let { (rows, part) -> key(rows, part) }
            list.startOf(goTo)?.let { state.scrollToItem(it) }
            onWent()
            return@LaunchedEffect
        }
        snapshotFlow { topNow() }.collectLatest { at ->
            val (rows, part) = at ?: return@collectLatest
            val place = list.placeOf(rows, part) ?: return@collectLatest
            val here = key(rows, part)
            if (last[0] == here) return@collectLatest
            val i = place.toInt().coerceAtMost(list.items.size)
            fun height() = state.layoutInfo.visibleItemsInfo.firstOrNull { it.index == i }?.size
            if (height() == null) state.scrollToItem(i)
            state.scrollToItem(i, ((place - i) * (height() ?: 0)).toInt().coerceAtLeast(0))
            last[0] = here
        }
    }
}

/** The footnotes as one half of the split screen. A tap on a heading brings the text to its passage ([onPlace]: chapter, ref). */
@Composable
internal fun NotesPane(
    list: NoteList,
    state: LazyListState,
    size: Float,
    padding: PaddingValues,
    onAiAction: (AiAction, String, Note?) -> Unit,
    onReference: (String, Note?) -> Unit,
    onPlace: (Long, String) -> Unit,
    modifier: Modifier,
) {
    if (list.items.isEmpty()) {
        Text("There are no footnotes here.", color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = modifier.padding(16.dp))
        return
    }
    val now by rememberUpdatedState(list)
    val clipboard = LocalClipboardManager.current
    // Copied lines end with the passages and editions they are from.
    val citing = remember(clipboard) {
        CitingClipboard(clipboard) { marks ->
            val keys = marks.toSet()
            now.items.filter { it.line == null && it.key in keys }.map { "${it.passage.place(it.note)} (${it.note.credit})" }
                .distinct().joinToString("; ").ifEmpty { null }
        }
    }
    // The footnote that selected words are in (their spaces are evened out), for the AI and the lexicon.
    fun noteOf(text: String): Note? {
        val near = state.layoutInfo.visibleItemsInfo.mapNotNull { now.items.getOrNull(it.index)?.note }.distinct()
        return near.firstOrNull { text in it.text.replace(SPACES, " ") } ?: near.firstOrNull()
    }
    CompositionLocalProvider(LocalClipboardManager provides citing) {
        ReaderSelectionMenu(
            onAiAction = { a, t -> onAiAction(a, t, noteOf(t)) },
            onReference = { onReference(it, noteOf(it)) },
            hasGreek = { state.layoutInfo.visibleItemsInfo.any { i -> now.items.getOrNull(i.index)?.let { AiAction.Simplify.suits(it.note.text) } == true } },
        ) {
            // As with the text's own panes, the size goes on a plain Box.
            Box(modifier) { SelectionContainer(Modifier.fillMaxSize()) {
                LazyColumn(state = state, modifier = Modifier.fillMaxSize(), contentPadding = padding) {
                    items(list.items, key = { it.key }) { item ->
                        val p = item.passage
                        val line = item.line
                        if (line != null) NoteText(p.row, item.note, line, size, mark = item.key.substringBeforeLast(':'), inPane = true)
                        else DisableSelection {
                            Column(Modifier.fillMaxWidth().clickable(onClickLabel = "Show in the text") { onPlace(p.book, p.row.ref) }
                                .padding(top = 14.dp, bottom = 2.dp)) {
                                Text(p.place(item.note), style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                                // The edition of the readings is the same for a whole book: one line of it is enough.
                                Text(item.note.heading, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    maxLines = if (item.note.isReadings) 1 else Int.MAX_VALUE, overflow = TextOverflow.Ellipsis)
                            }
                        }
                    }
                    item(key = "end") { Spacer(Modifier.height(120.dp)) }
                }
            } }
        }
    }
}

private val SPACES = Regex("\\s+")

/** "words of the text] reading WITNESSES": the words of the text in bold. */
private fun boldLemma(line: String): AnnotatedString = AnnotatedString.Builder(line).apply {
    val end = line.indexOf("] ")
    if (end > 0) addStyle(SpanStyle(fontWeight = FontWeight.Bold), 0, end)
}.toAnnotatedString()

/** The sentence of [text] around [offset]: a whole footnote is too much for a flashcard. */
internal fun sentenceAt(text: String, offset: Int): String {
    val at = offset.coerceIn(0, text.length)
    val start = text.substring(0, at).indexOfLast { it in SENTENCE_STOPS } + 1
    val end = text.indexOfAny(SENTENCE_STOPS, at).let { if (it < 0) text.length else it + 1 }
    return text.substring(start, end).trim()
}

private val SENTENCE_STOPS = charArrayOf('.', '\u00B7', '\u0387', ';', '\u037E', '…')
