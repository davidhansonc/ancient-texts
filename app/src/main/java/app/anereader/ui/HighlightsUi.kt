package app.anereader.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.relocation.BringIntoViewRequester
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material3.Checkbox
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import app.anereader.data.Highlight
import app.anereader.data.HighlightColor
import app.anereader.data.HighlightGroup
import app.anereader.data.HighlightStore
import app.anereader.data.Library
import app.anereader.data.TextWords
import app.anereader.data.WordPlace
import app.anereader.platform.rememberOpenFilePicker
import app.anereader.platform.rememberSaveFilePicker
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/*
 * Highlights, as in the Greek Bible app: select words and choose Highlight, give it a color and any number of groups.
 * The Highlights screen shows or hides each group and lists what is in it.
 */

/** One passage of one version as the reader shows it; [mark] is what its text on screen carries ([CopyMarks.PASSAGE]). */
internal class HighlightLine(val version: String, val book: String?, val ref: String, val nth: Int, val mark: String, val text: String)

/** What of a highlight is in one passage: from its first word, or the passage's ([from] null), to its last, or the passage's. */
internal class HighlightPart(val highlight: Highlight, val from: WordPlace?, val to: WordPlace?) {
    /** The words of [s] that are in it, by their place among its [words]. */
    fun range(s: String, words: List<IntRange>): IntRange {
        if (words.isEmpty()) return IntRange.EMPTY
        val a = from?.let { TextWords.find(s, words, it.word, it.fold) } ?: 0
        val b = to?.let { TextWords.find(s, words, it.word, it.fold) } ?: words.lastIndex
        return a..b
    }
}

/** The passages on screen and the highlights in them. */
internal class HighlightLayer(
    lines: List<HighlightLine>,
    /** The highlights to draw, oldest first. */
    shown: List<Highlight>,
    /** The one open in the panel. */
    val editing: String?,
    val onEdit: (String) -> Unit,
) {
    private val byVersion = lines.groupBy { it.version }
    private val byMark = lines.associateBy { it.mark }
    private val parts = HashMap<String, MutableList<HighlightPart>>()

    init {
        val places = byVersion.mapValues { (_, l) -> HashMap<Triple<String?, String, Int>, Int>().also { m -> l.forEachIndexed { i, x -> m[Triple(x.book, x.ref, x.nth)] = i } } }
        shown.forEach { h ->
            val l = byVersion[h.version] ?: return@forEach
            val at = places.getValue(h.version)
            fun find(p: WordPlace) = at[Triple(p.book, p.ref, p.nth)] ?: at[Triple(p.book, p.ref, 0)]
            fun loaded(book: String?) = l.any { it.book == book }
            // A highlight over several chapters is drawn in those that are loaded.
            val a = find(h.from)
            val b = find(h.to)
            val first = a ?: if (loaded(h.from.book)) return@forEach else l.indexOfFirst { it.book in h.books }
            val last = b ?: if (loaded(h.to.book)) return@forEach else l.indexOfLast { it.book in h.books }
            if (first < 0) return@forEach
            for (i in first..last) parts.getOrPut(l[i].mark) { ArrayList() }.add(
                HighlightPart(h, h.from.takeIf { i == a }, h.to.takeIf { i == b }))
        }
    }

    class Drawn(val start: Int, val end: Int, val part: HighlightPart)

    /** Where the highlights are in a [text] on screen. */
    fun of(text: AnnotatedString): List<Drawn> {
        if (parts.isEmpty()) return emptyList()
        return text.getStringAnnotations(CopyMarks.PASSAGE, 0, text.length).flatMap { p ->
            val here = parts[p.item] ?: return@flatMap emptyList()
            val s = text.text.substring(p.start, p.end)
            val words = TextWords.of(s)
            here.mapNotNull { part ->
                val r = part.range(s, words)
                if (r.isEmpty()) null else Drawn(p.start + words[r.first].first, p.start + words[r.last].last + 1, part)
            }
        }
    }

    /** The newest highlight at a character of [text]. */
    fun at(text: AnnotatedString, offset: Int): Highlight? =
        of(text).filter { offset >= it.start && offset < it.end }.map { it.part.highlight }.maxByOrNull { it.at }

    /** The words of a selection, each with its passage and its place there; only those of the version it begins in. */
    private fun wordsIn(selection: AnnotatedString): List<Pair<HighlightLine, Int>> {
        val passages = selection.getStringAnnotations(CopyMarks.PASSAGE, 0, selection.length)
        val all = selection.getStringAnnotations(CopyMarks.WORD, 0, selection.length)
            .filter { selection.text.substring(it.start, it.end).isNotBlank() }.sortedBy { it.start }
            .mapNotNull { w -> passages.firstOrNull { it.start <= w.start && it.end >= w.end }?.let { byMark[it.item] }?.let { it to w.item.toInt() } }
        return all.filter { it.first.version == all.first().first.version }
    }

    /** The newest highlight that a selection touches. */
    fun touching(selection: AnnotatedString): Highlight? = wordsIn(selection).groupBy({ it.first }, { it.second }).flatMap { (line, at) ->
        val here = parts[line.mark] ?: return@flatMap emptyList()
        val words = TextWords.of(line.text)
        here.filter { p -> val r = p.range(line.text, words); at.any { it in r } }.map { it.highlight }
    }.maxByOrNull { it.at }

    /** Highlights the words of a selection. [place] names the passages with these marks. Null if it has no words of the text. */
    fun add(selection: AnnotatedString, store: HighlightStore, work: String, place: (List<String>) -> String?): Highlight? {
        val sel = wordsIn(selection)
        val (a, i) = sel.firstOrNull() ?: return null
        val (b, j) = sel.last()
        val l = byVersion.getValue(a.version)
        val over = l.subList(l.indexOf(a), l.indexOf(b) + 1)
        fun words(line: HighlightLine) = TextWords.of(line.text)
        fun end(line: HighlightLine, k: Int): WordPlace? =
            words(line).getOrNull(k)?.let { WordPlace(line.book, line.ref, line.nth, k, TextWords.fold(line.text.substring(it))) }
        val text = over.joinToString(" ") { line ->
            val w = words(line)
            if (w.isEmpty()) "" else line.text.substring(w[if (line === a) i.coerceAtMost(w.lastIndex) else 0].first, w[if (line === b) j.coerceAtMost(w.lastIndex) else w.lastIndex].last + 1)
        }.replace(Regex("\\s+"), " ").trim()
        return store.add(work, a.version, over.map { it.book }.distinct(), end(a, i) ?: return null, end(b, j) ?: return null,
            place(over.map { it.mark }) ?: "", text)
    }
}

internal val LocalHighlightLayer = compositionLocalOf<HighlightLayer?> { null }

/** What the selection menu does with highlights: null where the text can't be highlighted (the footnotes). */
class SelectionHighlights(
    val add: (AnnotatedString) -> Unit,
    /** The highlight a selection touches, to edit, where the system tells what is selected (the Mac). */
    val touching: (AnnotatedString) -> Highlight?,
    val edit: (Highlight) -> Unit,
)

// ---- drawing

private fun HighlightColor.solid() = Color(rgb)

/** Draws the highlights of [text] behind it, and keeps the one open in the panel in view. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
internal fun Modifier.highlights(text: AnnotatedString, layout: () -> TextLayoutResult?): Modifier {
    val layer = LocalHighlightLayer.current ?: return this
    val drawn = remember(text, layer) { layer.of(text) }
    val eink = EInk.on
    val dark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val current by rememberUpdatedState(drawn)
    val view = remember { BringIntoViewRequester() }
    val density = androidx.compose.ui.platform.LocalDensity.current
    LaunchedEffect(layer.editing) {
        val d = current.firstOrNull { it.part.highlight.id == layer.editing && it.part.from != null } ?: return@LaunchedEffect
        repeat(2) { withFrameNanos { } }       // until the panel has taken its room
        val em = with(density) { 8.dp.toPx() }
        val rects = layout()?.let { lineRects(it, d.start, d.end, density) }.orEmpty()
        if (rects.isEmpty()) return@LaunchedEffect
        view.bringIntoView(rects.last().inflate(em))
        view.bringIntoView(rects.first().inflate(em))
    }
    if (drawn.isEmpty()) return bringIntoViewRequester(view)
    return bringIntoViewRequester(view).drawWithCache {
        val l = layout()?.takeIf { it.layoutInput.text.length == text.length }
        val rects = if (l == null) emptyList() else drawn.map { it.part.highlight.color to lineRects(l, it.start, it.end, this) }
        val em = l?.layoutInput?.style?.fontSize?.toPx() ?: 0f
        onDrawBehind {
            rects.forEach { (color, list) ->
                list.forEach { r ->
                    drawRect(if (eink) Color(0xFFDDDDDD) else color.solid().copy(alpha = if (dark) 0.42f else 0.38f), r.topLeft,
                        if (eink) Size(r.width, r.height - em * (BELOW - LINE) + 6.dp.toPx()) else r.size)
                    // Under the tails of the letters and the Hebrew vowel points.
                    if (eink) einkLine(color, r.left, r.right, r.bottom - em * (BELOW - LINE))
                }
            }
        }
    }
}

/** How far a highlight reaches above and below the line the letters stand on, in parts of the text's size. */
private const val ABOVE = 1f
private const val BELOW = 0.34f
/** How far below it the line of e-ink mode begins. */
private const val LINE = 0.25f

/** The words from [start] to [end] as boxes, one on each line (or more, where the line runs in both directions). */
private fun lineRects(l: TextLayoutResult, start: Int, end: Int, density: Density): List<Rect> {
    val to = end.coerceAtMost(l.layoutInput.text.length)
    if (start >= to) return emptyList()
    val em = with(density) { l.layoutInput.style.fontSize.toPx() }
    val out = ArrayList<Rect>()
    for (line in l.getLineForOffset(start)..l.getLineForOffset(to - 1)) {
        val a = maxOf(start, l.getLineStart(line))
        val b = minOf(to, l.getLineEnd(line, visibleEnd = true))
        val base = l.getLineBaseline(line)
        val spans = (a until b).map { l.getBoundingBox(it) }.filter { it.width > 0f }.map { it.left to it.right }.sortedBy { it.first }
        var run: Pair<Float, Float>? = null
        fun flush() { run?.let { (x, y) -> out.add(Rect(x, base - em * ABOVE, y, base + em * BELOW)) } }
        spans.forEach { s ->
            val r = run
            run = if (r != null && s.first <= r.second + 1.5f) r.first to maxOf(r.second, s.second) else { flush(); s }
        }
        flush()
    }
    return out
}

/** In e-ink mode each color is a line of its own kind under the words, the same as in the Greek Bible app; [y] is its top. */
private fun DrawScope.einkLine(color: HighlightColor, x0: Float, x1: Float, y: Float) {
    fun line(width: Float, at: Float = y, on: Float = 0f, off: Float = 0f, cap: StrokeCap = StrokeCap.Butt) = drawLine(
        Color.Black, Offset(x0, at + width.dp.toPx() / 2), Offset(x1, at + width.dp.toPx() / 2), width.dp.toPx(), cap,
        if (on == 0f && off == 0f) null else PathEffect.dashPathEffect(floatArrayOf(on.dp.toPx().coerceAtLeast(0.1f), off.dp.toPx())))
    when (color) {
        HighlightColor.Yellow -> line(2f)
        HighlightColor.Orange -> line(2f, on = 6f, off = 4f)
        HighlightColor.Red -> { line(1.3f); line(1.3f, y + 3.dp.toPx()) }
        HighlightColor.Pink -> line(3f, off = 6f, cap = StrokeCap.Round)
        HighlightColor.Blue -> line(4f)
        HighlightColor.Teal -> line(4f, on = 8f, off = 5f)
        HighlightColor.Green -> line(5f, off = 9f, cap = StrokeCap.Round)
        HighlightColor.Purple -> {
            val step = 3.dp.toPx()
            val path = Path().apply {
                val mid = y + 2.dp.toPx()
                moveTo(x0, mid)
                var x = x0
                var up = true
                while (x < x1) {
                    val next = minOf(x + step, x1)
                    quadraticTo((x + next) / 2, mid + if (up) -step else step, next, mid)
                    x = next; up = !up
                }
            }
            drawPath(path, Color.Black, style = Stroke(1.2.dp.toPx()))
        }
    }
}

/** A tap on a highlight in a text whose words have no gloss (English, your translations) opens it in the panel. */
@Composable
internal fun Modifier.highlightTap(text: AnnotatedString, layout: () -> TextLayoutResult?): Modifier {
    val layer = LocalHighlightLayer.current ?: return this
    if (remember(text, layer) { layer.of(text).isEmpty() }) return this
    val now by rememberUpdatedState(layer)
    return pointerInput(text) {
        detectTapGestures(onLongPress = {}) { pos ->
            val off = layout()?.getOffsetForPosition(pos) ?: return@detectTapGestures
            if (text.getLinkAnnotations(off, off + 1).isNotEmpty()) return@detectTapGestures
            now.at(text, off)?.let { now.onEdit(it.id) }
        }
    }
}

// ---- the panel

/** The color as a dot; nothing in e-ink mode, where the colors look alike. */
@Composable
private fun ColorDot(c: HighlightColor, modifier: Modifier = Modifier) {
    if (!EInk.on) Box(modifier.size(14.dp).background(c.solid(), CircleShape))
}

@Composable
private fun Swatches(selected: HighlightColor, onPick: (HighlightColor) -> Unit) {
    Row(Modifier.widthIn(max = 420.dp).fillMaxWidth().padding(vertical = 6.dp), horizontalArrangement = Arrangement.SpaceBetween) {
        HighlightColor.entries.forEach { c ->
            val on = c == selected
            Box(
                Modifier.size(40.dp)
                    .selectable(selected = on, role = Role.RadioButton) { onPick(c) }
                    .semantics { contentDescription = c.label }
                    .let { if (on) it.border(if (EInk.on) 3.dp else 2.dp, MaterialTheme.colorScheme.onSurface, CircleShape) else it }
                    .padding(5.dp)
                    .let { if (EInk.on) it else it.background(c.solid(), CircleShape) },
                contentAlignment = Alignment.Center,
            ) {
                if (EInk.on) Text("A", fontFamily = TextFont, fontWeight = FontWeight.Bold, modifier = Modifier.drawBehind {
                    einkLine(c, -4.dp.toPx(), size.width + 4.dp.toPx(), size.height - 4.dp.toPx())
                })
            }
        }
    }
}

@Composable
private fun GroupChip(g: HighlightGroup, selected: Boolean, onClick: () -> Unit) {
    if (EInk.on) ChoiceChip(selected, onClick, g.name)
    else FilterChip(selected = selected, onClick = onClick, label = { Text(g.name) },
        leadingIcon = { ColorDot(g.color) },
        border = FilterChipDefaults.filterChipBorder(enabled = true, selected = selected,
            selectedBorderColor = MaterialTheme.colorScheme.primary, selectedBorderWidth = 1.5.dp))
}

/** Under the text: the color and groups of highlight [h]. [fresh]: it was just made, and takes the color of the group it is put in. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun HighlightPanel(h: Highlight, fresh: Boolean, store: HighlightStore, bottom: PaddingValues, onRemove: () -> Unit, onDone: () -> Unit) {
    var picked by remember(h.id) { mutableStateOf(!fresh) }
    // The group just made here, which takes the color chosen next.
    var made by remember(h.id) { mutableStateOf<String?>(null) }
    var naming by remember(h.id) { mutableStateOf(false) }
    val own = store.current.groupsOf(h)
    Surface(tonalElevation = 3.dp, shadowElevation = if (EInk.on) 0.dp else 8.dp, modifier = Modifier.fillMaxWidth()) {
        Column {
            if (EInk.on) HorizontalDivider(thickness = 3.dp, color = Color.Black)
            Column(Modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 10.dp).padding(bottom)) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(withGreekFont(h.place), Modifier.weight(1f), fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    TextButton(onClick = onRemove) { Text("Remove") }
                    MainButton(onClick = onDone) { Text("Done") }
                }
                Swatches(h.color) { c ->
                    picked = true
                    made?.let { store.current.group(it) }?.let { store.put(it.copy(color = c)) }
                    store.change(h.copy(color = c))
                }
                FlowRow(Modifier.heightIn(max = 160.dp).verticalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    store.current.groups.forEach { g ->
                        val on = g in own
                        GroupChip(g, on) {
                            made = null
                            val ids = own.map { it.id } - g.id
                            store.change(if (on) h.copy(groups = ids)
                                else h.copy(groups = ids + g.id, color = if (picked) h.color else g.color))
                        }
                    }
                    ChoiceChip(selected = false, onClick = { naming = true }, label = "+ New group")
                }
            }
        }
    }
    if (naming) GroupNameDialog("New group", "", "Add", onDismiss = { naming = false }) { name ->
        naming = false
        val known = store.current.named(name) != null
        store.groupNamed(name, h.color)?.let { g ->
            picked = true
            made = g.id.takeIf { !known }
            store.change(h.copy(groups = own.map { it.id } - g.id + g.id))
        }
    }
}

@Composable
private fun GroupNameDialog(title: String, name: String, action: String, onDismiss: () -> Unit, onName: (String) -> Unit) {
    var draft by remember { mutableStateOf(name) }
    AppDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = {
            val focus = remember { FocusRequester() }
            LaunchedEffect(Unit) { focus.requestFocus() }
            OutlinedTextField(draft, { draft = it.take(60) }, Modifier.fillMaxWidth().focusRequester(focus), singleLine = true, placeholder = { Text("Topic, e.g. Covenant") })
        },
        confirmButton = { TextButton(enabled = draft.isNotBlank(), onClick = { onName(draft.trim()) }) { Text(action) } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

/** A line at the bottom that goes away by itself, with Undo where there is something to undo. */
internal class Notice(val text: String, val undo: (() -> Unit)? = null)

@Composable
internal fun NoticeBar(notice: Notice, bottom: PaddingValues, onGone: () -> Unit) {
    val gone by rememberUpdatedState(onGone)
    LaunchedEffect(notice) { delay(6000); gone() }
    Surface(color = MaterialTheme.colorScheme.inverseSurface, modifier = Modifier.fillMaxWidth()) {
        Row(Modifier.padding(start = 16.dp, end = 8.dp).padding(bottom).heightIn(min = 48.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(notice.text, Modifier.weight(1f))
            notice.undo?.let { u ->
                TextButton(onClick = { u(); onGone() }) { Text("Undo", color = MaterialTheme.colorScheme.inversePrimary) }
            }
        }
    }
}

/** In the card of a tapped word that is highlighted: its groups; a tap opens the highlight. */
@Composable
internal fun HighlightLink(h: Highlight, groups: List<HighlightGroup>, onClick: () -> Unit) {
    Row(Modifier.clickable(onClick = onClick).padding(end = 12.dp).heightIn(min = 40.dp), verticalAlignment = Alignment.CenterVertically) {
        ColorDot(h.color, Modifier.padding(end = 0.dp))
        Text(groups.joinToString(", ") { it.name }.ifEmpty { "Highlight" }, Modifier.padding(horizontal = 8.dp).weight(1f, fill = false),
            style = MaterialTheme.typography.labelLarge, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Icon(Icons.Filled.Edit, contentDescription = "Edit highlight", modifier = Modifier.size(16.dp))
    }
}

// ---- the list

private val NUMBER = Regex("""\d+|\D+""")

/** By the numbers in them: "2" before "10", "1.9" before "1.10". */
private fun compareRefs(a: String, b: String): Int {
    val x = NUMBER.findAll(a).map { it.value }.toList()
    val y = NUMBER.findAll(b).map { it.value }.toList()
    for (i in 0 until minOf(x.size, y.size)) {
        val m = x[i].toBigIntegerOrNull()
        val n = y[i].toBigIntegerOrNull()
        val c = if (m != null && n != null) m.compareTo(n) else x[i].compareTo(y[i])
        if (c != 0) return c
    }
    return x.size - y.size
}

/** Your highlights by group: show or hide each, rename and recolor it, open a highlight; export and import for backup. */
@Composable
fun HighlightsScreen(store: HighlightStore, syncProblem: String?, library: Library, onBack: () -> Unit, onOpen: (Highlight) -> Unit) {
    val scope = rememberCoroutineScope()
    val now = store.current
    var open by rememberSaveable { mutableStateOf<String?>(null) }
    var adding by remember { mutableStateOf(false) }
    var renaming by remember { mutableStateOf<HighlightGroup?>(null) }
    var notice by remember { mutableStateOf<Notice?>(null) }
    val exportFile = rememberSaveFilePicker("ancient-texts-highlights.json") { f ->
        val json = store.exportJson()
        scope.launch {
            notice = Notice(try { withContext(Dispatchers.IO) { f.writeText(json) }; "Exported." } catch (e: Exception) { "Export failed: ${e.message}" })
        }
    }
    val importFile = rememberOpenFilePicker { f ->
        scope.launch {
            notice = Notice(try {
                val n = store.importJson(withContext(Dispatchers.IO) { f.readText() })
                "Imported $n new highlight${if (n == 1) "" else "s"}."
            } catch (e: Exception) { "Import failed: ${e.message}" })
        }
    }
    // In the order of the library, then of the text.
    val books = rememberQuery(library, now) { now.all.map { it.work to it.from.book }.distinct().associateWith { (w, b) -> library.findBook(w, b) ?: Long.MAX_VALUE } }
    val sorted = remember(now, books) {
        now.all.sortedWith(compareBy<Highlight> { books?.get(it.work to it.from.book) ?: Long.MAX_VALUE }.thenBy { it.work }
            .then { a, b -> compareRefs(a.from.ref, b.from.ref) }.thenBy { it.from.nth }.thenBy { it.from.word })
    }
    val lists = remember(sorted) {
        now.groups.associate { g -> g.id to sorted.filter { g.id in it.groups } } +
            (HighlightStore.NO_GROUP to sorted.filter { now.groupsOf(it).isEmpty() })
    }

    ScreenScaffold(
        title = "Highlights",
        onBack = onBack,
        actions = {
            TextButton(onClick = { exportFile() }) { Text("Export") }
            TextButton(onClick = { importFile() }) { Text("Import") }
        },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(top = padding.calculateTopPadding())) {
            LazyColumn(Modifier.weight(1f), contentPadding = PaddingValues(bottom = padding.calculateBottomPadding() + 24.dp)) {
                syncProblem?.let { p -> item(key = "sync") { SyncProblem(p) } }
                item(key = "all") {
                    Row(Modifier.fillMaxWidth().toggleable(store.showAll, role = Role.Switch) { store.showAll = it }.padding(horizontal = 16.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically) {
                        Text("Show highlights", Modifier.weight(1f))
                        Switch(checked = store.showAll, onCheckedChange = null, colors = switchColors())
                    }
                    HorizontalDivider()
                }
                if (now.all.isEmpty()) item(key = "none") {
                    Text("Select words in a text and choose Highlight (on the Mac, right-click the selection).", Modifier.padding(16.dp),
                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                fun group(id: String, g: HighlightGroup?) {
                    val list = lists[id].orEmpty()
                    val isOpen = open == id
                    item(key = "g|$id") {
                        Row(Modifier.fillMaxWidth().clickable { open = if (isOpen) null else id }.padding(start = 4.dp, end = 12.dp),
                            verticalAlignment = Alignment.CenterVertically) {
                            Checkbox(checked = store.isShown(id), onCheckedChange = { store.setShown(id, it) }, enabled = store.showAll,
                                modifier = Modifier.semantics { contentDescription = "Show ${g?.name ?: "No group"}" })
                            if (g != null) ColorDot(g.color, Modifier.padding(end = 0.dp))
                            Text(g?.name ?: "No group", Modifier.padding(start = 8.dp).weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text("${list.size}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            Icon(if (isOpen) Icons.Filled.KeyboardArrowUp else Icons.Filled.KeyboardArrowDown, contentDescription = if (isOpen) "Close" else "Open")
                        }
                    }
                    if (!isOpen) return
                    if (g != null) item(key = "e|$id") {
                        Column(Modifier.padding(horizontal = 16.dp)) {
                            Swatches(g.color) { store.recolor(g, it) }
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                TextButton(onClick = { renaming = g }) { Text("Rename") }
                                TextButton(onClick = {
                                    open = null
                                    store.remove(g)
                                    notice = Notice("Deleted “${g.name}”; its highlights are kept.") { store.put(g) }
                                }) { Text("Delete group") }
                            }
                        }
                    }
                    items(list, key = { "$id|${it.id}" }) { h ->
                        Row(Modifier.fillMaxWidth().clickable { store.reveal(h); onOpen(h) }.padding(start = 16.dp, end = 4.dp, top = 4.dp, bottom = 4.dp),
                            verticalAlignment = Alignment.CenterVertically) {
                            ColorDot(h.color)
                            Column(Modifier.padding(start = 10.dp).weight(1f)) {
                                Text(withGreekFont(h.place), style = MaterialTheme.typography.labelLarge)
                                Text(withGreekFont(h.text), fontFamily = TextFont, maxLines = 2, overflow = TextOverflow.Ellipsis,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            IconButton(onClick = {
                                store.remove(h)
                                notice = Notice("Highlight removed") { store.put(h) }
                            }) { Icon(Icons.Filled.Close, contentDescription = "Remove highlight") }
                        }
                    }
                }
                now.groups.forEach { g -> group(g.id, g) }
                if (lists[HighlightStore.NO_GROUP].orEmpty().isNotEmpty()) group(HighlightStore.NO_GROUP, null)
                item(key = "new") { TextButton(onClick = { adding = true }, modifier = Modifier.padding(start = 8.dp)) { Text("+ New group") } }
            }
            notice?.let { NoticeBar(it, PaddingValues(bottom = padding.calculateBottomPadding())) { notice = null } }
        }
    }
    if (adding) GroupNameDialog("New group", "", "Add", onDismiss = { adding = false }) { adding = false; store.groupNamed(it, store.nextColor()) }
    renaming?.let { g -> GroupNameDialog("Rename group", g.name, "Save", onDismiss = { renaming = null }) { renaming = null; store.rename(g, it) } }
}
