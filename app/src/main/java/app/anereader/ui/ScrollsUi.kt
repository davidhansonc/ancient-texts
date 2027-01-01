package app.anereader.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.anereader.data.AlignedRow
import app.anereader.data.Library
import app.anereader.data.Reading
import app.anereader.data.Scroll
import app.anereader.data.ScrollDb
import app.anereader.data.ScrollVerse
import app.anereader.data.ScrollWord
import app.anereader.platform.Platform

/** What the reader's main text needs of the scrolls: by passage id of the main version. */
internal class ScrollLayer(
    /** How many scrolls have the verse: the margin mark. */
    val counts: Map<Long, Int>,
    /** The verse as the scroll being read has it, with the Masoretic text in grey where it is lost. */
    val texts: Map<Long, AnnotatedString>,
    /** The verses the scroll being read doesn't have: their text above is only the Masoretic one. */
    val lacking: Set<Long>,
    val onMark: (AlignedRow) -> Unit,
) {
    /** Whether passage [id] shows the scroll being read. */
    fun reads(id: Long?): Boolean = id != null && id in texts && id !in lacking
}

internal val LocalScrollLayer = compositionLocalOf<ScrollLayer?> { null }

/** The colors of the comparison, from the theme. */
internal data class ScrollColors(
    val text: Color, val spelling: Color, val different: Color, val differentBack: Color, val lost: Color,
    /** Without colors (e-ink): a different word is highlighted in the running text too, and a different spelling underlined. */
    val plain: Boolean = false,
) {
    val spellingLine: TextDecoration? get() = if (plain) TextDecoration.Underline else null
    val differentStyle: SpanStyle get() = SpanStyle(color = different, background = if (plain) differentBack else Color.Unspecified)
}

@Composable
internal fun scrollColors(): ScrollColors {
    val c = MaterialTheme.colorScheme
    if (EInk.on) return ScrollColors(c.onSurface, c.onSurface, c.onSurface, EInk.Highlight, EInk.Pale, plain = true)
    return ScrollColors(c.onSurface, c.onSurface.copy(alpha = 0.55f), c.primary, c.primary.copy(alpha = 0.14f), c.onSurface.copy(alpha = 0.38f))
}

/** A scroll's word with its state shown: restored letters pale (and bracketed), damaged ones lighter, erased struck out. */
private fun AnnotatedString.Builder.appendWord(w: ScrollWord, base: Color, lost: Color, brackets: Boolean) {
    var open = false
    w.letters.forEach { l ->
        if (brackets && l.restored != open) {
            withStyle(SpanStyle(color = lost)) { append(if (l.restored) "[" else "]") }
            open = l.restored
        }
        withStyle(SpanStyle(
            color = if (l.restored) lost else if (l.damaged) base.copy(alpha = base.alpha * 0.7f) else base,
            textDecoration = if (l.erased) TextDecoration.LineThrough else null,
            baselineShift = if (l.above) BaselineShift(0.25f) else null,
        )) { append(l.text) }
    }
    if (open) withStyle(SpanStyle(color = lost)) { append("]") }
}

/** A verse as [v]'s scroll has it, run together for reading; the Masoretic words it lost are pale. */
internal fun readingText(v: ScrollVerse, masoretic: List<String>, marks: HebrewMarks, colors: ScrollColors): AnnotatedString = buildAnnotatedString {
    var space = false
    fun gap() { if (space) append(" "); space = true }
    v.words.forEach { w ->
        when (w.reading) {
            Reading.Gap -> Unit
            Reading.Omitted -> {
                gap()
                withStyle(colors.differentStyle) { append("—") }
            }
            Reading.Lost -> masoretic.drop(w.at).take(w.count).forEach { m ->
                gap()
                withStyle(SpanStyle(color = colors.lost)) { append(marks.apply(m)) }
                if (m.endsWith("־")) space = false
            }
            else -> {
                gap()
                val differs = w.reading == Reading.Different || w.reading == Reading.Extra
                withStyle(if (differs) colors.differentStyle else SpanStyle()) {
                    appendWord(w, if (differs) colors.different else colors.text, colors.lost, brackets = false)
                }
            }
        }
    }
}

// ---------------------------------------------------------------- a verse in every scroll

/** A column of the comparison: Masoretic word [mt], or the [extra]th word some scroll adds before it. */
private data class Col(val mt: Int, val extra: Int?)

private fun columns(verses: List<ScrollVerse>, count: Int): List<Col> {
    val extras = HashMap<Int, Int>()
    verses.forEach { v ->
        v.words.filter { it.count == 0 && it.reading != Reading.Gap }.groupBy { it.at }
            .forEach { (at, l) -> extras[at] = maxOf(extras[at] ?: 0, l.size) }
    }
    return (0..count).flatMap { i ->
        (0 until (extras[i] ?: 0)).map { Col(i, it) } + if (i < count) listOf(Col(i, null)) else emptyList()
    }
}

private fun cell(v: ScrollVerse, c: Col): ScrollWord? =
    if (c.extra != null) v.words.filter { it.count == 0 && it.reading != Reading.Gap && it.at == c.mt }.getOrNull(c.extra)
    else v.words.firstOrNull { it.count > 0 && c.mt >= it.at && c.mt < it.at + it.count }

/** The Masoretic verse with each scroll's words under its own, as wide as fits, then the next line of them. */
@Composable
private fun CompareTable(masoretic: List<String>, verses: List<ScrollVerse>, size: Float, onScroll: (Scroll) -> Unit) {
    val colors = scrollColors()
    val marks = LocalHebrewMarks.current
    val measurer = rememberTextMeasurer()
    val density = LocalDensity.current
    val style = TextStyle(fontFamily = TextFont, fontSize = size.sp, lineHeight = (size * 1.5f).sp, textDirection = TextDirection.Rtl)

    fun shown(v: ScrollVerse, c: Col): AnnotatedString {
        val w = cell(v, c) ?: return AnnotatedString("")
        if (w.count > 1 && c.mt > w.at && w.reading.preserved) return AnnotatedString("″")     // joined to the word before
        return buildAnnotatedString {
            when (w.reading) {
                Reading.Omitted -> withStyle(SpanStyle(color = colors.different, fontWeight = FontWeight.Bold)) { append("—") }
                Reading.Lost -> withStyle(SpanStyle(color = colors.lost)) { append("…") }
                else -> withStyle(SpanStyle(fontWeight = if (w.reading.differs) FontWeight.Bold else null,
                    textDecoration = if (w.reading == Reading.Spelling) colors.spellingLine else null)) {
                    appendWord(w, when {
                        w.reading.differs || w.reading == Reading.Unsure -> colors.different
                        w.reading == Reading.Spelling -> colors.spelling
                        else -> colors.text
                    }, colors.lost, brackets = true)
                    if (w.reading == Reading.Unsure) withStyle(SpanStyle(color = colors.different)) { append("?") }
                }
            }
        }
    }

    BoxWithConstraints(Modifier.fillMaxWidth()) {
        val label = 76.dp
        val gap = 10.dp
        val room = with(density) { (maxWidth - label).toPx() }
        val gapPx = with(density) { gap.toPx() }
        val lines = remember(masoretic, verses, room, size, marks, colors) {
            val cols = columns(verses, masoretic.size)
            val out = ArrayList<MutableList<Pair<Col, Float>>>()
            var used = 0f
            cols.forEach { c ->
                val texts = verses.map { shown(it, c) } + if (c.extra == null) listOf(AnnotatedString(marks.apply(masoretic[c.mt]))) else emptyList()
                val w = (texts.maxOfOrNull { measurer.measure(it, style, softWrap = false).size.width } ?: 0) + gapPx + 1f
                if (out.isEmpty() || used + w > room) { out.add(ArrayList()); used = 0f }
                out.last().add(c to minOf(w, room))
                used += w
            }
            out
        }
        Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
            lines.forEach { line ->
                Column {
                    @Composable
                    fun Line(name: String, onName: (() -> Unit)?, content: @Composable () -> Unit) {
                        // Hebrew runs from the right; the names stand at the left edge.
                        CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Rtl) {
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                content()
                                Spacer(Modifier.weight(1f))
                                CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr) {
                                    Text(name, style = MaterialTheme.typography.labelSmall, maxLines = 1, overflow = TextOverflow.Ellipsis,
                                        color = if (onName == null) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.tertiary,
                                        modifier = Modifier.width(label).let { if (onName != null) it.clickable(onClick = onName) else it }
                                            .padding(vertical = 4.dp))
                                }
                            }
                        }
                    }
                    Line("Masoretic", null) {
                        line.forEach { (c, w) ->
                            Box(Modifier.width(with(density) { w.toDp() })) {
                                if (c.extra == null) Text(marks.apply(masoretic[c.mt]), style = style, color = colors.text, softWrap = false)
                            }
                        }
                    }
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                    verses.forEach { v ->
                        // A scroll gets a line only where it has evidence for these words.
                        val any = line.any { (c, _) -> cell(v, c)?.let { it.reading.preserved || it.reading == Reading.Omitted } == true }
                        if (any) Line(v.scroll.siglum + if (v.n > 1) " (${v.n})" else "", { onScroll(v.scroll) }) {
                            line.forEach { (c, w) ->
                                val word = cell(v, c)
                                val mark = word?.reading?.differs == true
                                Box(Modifier.width(with(density) { w.toDp() })) {
                                    Text(shown(v, c), style = style, softWrap = false,
                                        modifier = if (mark) Modifier.background(colors.differentBack, RoundedCornerShape(4.dp)) else Modifier)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun Legend() {
    val colors = scrollColors()
    Text(buildAnnotatedString {
        withStyle(SpanStyle(color = colors.different, background = colors.differentBack, fontWeight = FontWeight.Bold)) { append("different or added word") }
        append("  ")
        withStyle(SpanStyle(color = colors.different, fontWeight = FontWeight.Bold)) { append("—") }
        append(" left out  ")
        withStyle(SpanStyle(color = colors.different)) { append("word?") }
        append(" differs only in damaged letters  ")
        withStyle(SpanStyle(color = colors.spelling, textDecoration = colors.spellingLine)) { append("spelling only") }
        append("  ")
        withStyle(SpanStyle(color = colors.lost)) { append("[restored by the editors]  … lost") }
    }, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
}

private fun percent(f: Float): String = when {
    f >= 0.995f -> "whole verse"
    f < 0.01f -> "a few letters"
    else -> "${(f * 100).toInt().coerceAtLeast(1)}% of the verse"
}

private fun kindName(s: Scroll): String? = when (s.kind) {
    "tefillin" -> "phylactery (tefillin)"
    "mezuzah" -> "mezuzah"
    else -> null
}

/** The Septuagint of a Hebrew-numbered verse: its own reference and text, or null. */
private fun septuagint(library: Library, book: String, chapter: Int, verse: Int): Pair<String, String>? {
    // The library's Septuagint Psalms are already numbered as in Hebrew; the other books keep the Greek numbers.
    val (c, v) = (if (book == "PSA") null else library.unmapVerse("lxx", book, chapter, verse)) ?: (chapter to verse)
    val id = library.findBook("bible.$book", c.toString()) ?: return null
    val text = library.versionsAt(id, v.toString()).firstOrNull { it.first.key == "lxx" }?.second ?: return null
    return "$c:$v" to text
}

/** Tapping a margin mark: the verse in the Masoretic text, every scroll that has it, and the Septuagint. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun ScrollCompareSheet(
    db: ScrollDb,
    library: Library,
    book: String,
    chapter: Int,
    startVerse: Int,
    size: Float,
    onScroll: (Scroll) -> Unit,
    onChapter: () -> Unit,
    onDismiss: () -> Unit,
) {
    var verse by remember(book, chapter, startVerse) { mutableIntStateOf(startVerse) }
    val title = rememberQuery(book) { library.workByKey("bible.$book")?.title } ?: ""
    val attested = rememberQuery(book, chapter) { db.counts(book, chapter).keys.sorted() }.orEmpty()
    val data = rememberQuery(book, chapter, verse) { Triple(verse, db.masoretic(book, chapter, verse), db.verse(book, chapter, verse)) }
    val greek = rememberQuery(book, chapter, verse) { verse to septuagint(library, book, chapter, verse) }
    AppSheet(onDismiss) {
        Column(
            Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("$title $chapter:$verse", style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
                val before = attested.lastOrNull { it < verse }
                val after = attested.firstOrNull { it > verse }
                TextButton(enabled = before != null, onClick = { before?.let { verse = it } }) { Text(before?.let { "‹ $it" } ?: "‹") }
                TextButton(enabled = after != null, onClick = { after?.let { verse = it } }) { Text(after?.let { "$it ›" } ?: "›") }
            }
            val (shown, masoretic, verses) = data ?: Triple(0, emptyList(), emptyList())
            if (shown == verse) {
                CompareTable(masoretic, verses, size, onScroll)
                greek?.takeIf { it.first == verse }?.second?.let { (ref, text) ->
                    Column {
                        Text("Septuagint" + if (ref != "$chapter:$verse") " ($ref)" else "", style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                        val clipboard = LocalClipboardManager.current
                        val citing = remember(clipboard, title, ref) { CitingClipboard(clipboard) { "$title $ref (Septuagint)" } }
                        CompositionLocalProvider(LocalClipboardManager provides citing) {
                            SelectionContainer {
                                Text(markedPassage(AnnotatedString(text), "lxx"), fontFamily = GreekFont, fontSize = (size * 0.85f).sp,
                                    lineHeight = (size * 1.25f).sp)
                            }
                        }
                    }
                }
                Legend()
                HorizontalDivider()
                verses.distinctBy { it.scroll.id }.forEach { v ->
                    ScrollLine(v.scroll, if (v.omitted) "leaves this verse out" else percent(v.coverage) + when (val d = v.differences) {
                        0 -> ""
                        1 -> " · 1 difference"
                        else -> " · $d differences"
                    }) { onScroll(v.scroll) }
                }
            }
            OutlinedButton(onClick = onChapter) { Text("Scrolls in $title $chapter") }
        }
    }
}

@Composable
private fun ScrollLine(s: Scroll, detail: String, onClick: () -> Unit) {
    Column(Modifier.fillMaxWidth().clickable(onClick = onClick).padding(vertical = 4.dp)) {
        Text(s.label, color = MaterialTheme.colorScheme.tertiary)
        Text(listOfNotNull(kindName(s), s.site, s.date, detail).joinToString(" · "), style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

// ---------------------------------------------------------------- a chapter's scrolls

/** One bar per scroll: which of the chapter's verses it has, and how much of each. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun ScrollChapterSheet(
    db: ScrollDb,
    title: String,
    book: String,
    chapter: Int,
    verseCount: Int,
    onVerse: (Int) -> Unit,
    onScroll: (Scroll) -> Unit,
    onDismiss: () -> Unit,
) {
    val list = rememberQuery(book, chapter) { db.chapter(book, chapter) }
    AppSheet(onDismiss) {
        Column(
            Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text("$title in the scrolls", style = MaterialTheme.typography.titleMedium)
            if (list == null) return@Column
            if (list.isEmpty()) {
                Text("No scroll preserves any of this chapter.")
                return@Column
            }
            Text("Tap a bar to compare that verse, or a name for the scroll.", style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
            val n = maxOf(verseCount, list.maxOf { (_, vs) -> vs.maxOf { it.verse } })
            val label = 92.dp
            Row {
                Spacer(Modifier.width(label))
                Row(Modifier.weight(1f), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("1", style = MaterialTheme.typography.labelSmall)
                    Text("$n", style = MaterialTheme.typography.labelSmall)
                }
            }
            val fill = MaterialTheme.colorScheme.primary
            val back = MaterialTheme.colorScheme.surfaceVariant
            list.forEach { (s, vs) ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(s.siglum, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.tertiary, maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.width(label).clickable { onScroll(s) }.padding(vertical = 8.dp).padding(end = 6.dp))
                    Canvas(Modifier.weight(1f).height(24.dp).clip(RoundedCornerShape(3.dp)).background(back).einkBorder(RoundedCornerShape(3.dp)).pointerInput(vs, n) {
                        detectTapGestures { pos ->
                            val at = (pos.x / this.size.width * n).toInt() + 1
                            vs.minByOrNull { kotlin.math.abs(it.verse - at) }?.let { onVerse(it.verse) }
                        }
                    }) {
                        val w = this.size.width / n
                        vs.forEach { v ->
                            val at = Offset((v.verse - 1) * w, 0f)
                            val box = Size(maxOf(w, 2f), this.size.height)
                            if (v.omitted) drawRect(fill, at, box, style = Stroke(1.dp.toPx()))
                            else drawRect(fill.copy(alpha = 0.3f + 0.7f * v.coverage), at, box)
                        }
                    }
                }
            }
            Text("Darker: more of the verse is preserved. An outline: the scroll leaves the verse out.",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

// ---------------------------------------------------------------- a scroll's card

/** What is known about a scroll: where and when it was found, its date, contents and character, and what to do with it. */
@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
internal fun ScrollCard(
    db: ScrollDb,
    library: Library,
    scroll: Scroll,
    /** Read this scroll at a chapter and verse (USFM book, chapter, verse); null: here. */
    onRead: (Triple<String, Int, Int>?) -> Unit,
    /** The scroll itself, line by line (its own work in the library), or null. */
    onTranscription: (() -> Unit)?,
    hasHere: Boolean,
    onDismiss: () -> Unit,
) {
    val chapters = rememberQuery(scroll.id) {
        db.chapters(scroll.id).groupBy { it.first }.map { (b, l) -> (library.workByKey("bible.$b")?.title ?: b) to l }
    }.orEmpty()
    AppSheet(onDismiss) {
        Column(
            Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Column {
                Text(scroll.siglum, style = MaterialTheme.typography.titleLarge)
                Text(listOfNotNull(scroll.number, kindName(scroll)).joinToString(" · "), color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            scroll.about?.let { Text(it) }
            @Composable
            fun Fact(name: String, value: String?) {
                if (value.isNullOrBlank()) return
                Column {
                    Text(name, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                    Text(value)
                }
            }
            Fact("Written", listOfNotNull(scroll.date, scroll.script).joinToString(" · "))
            Fact("Material", scroll.material)
            Fact("Contains", "${scroll.contents} (parts of ${scroll.verses} verse${if (scroll.verses == 1) "" else "s"})")
            Fact("Found", listOfNotNull(scroll.site, scroll.siteInfo).joinToString(". "))
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (hasHere) OutlinedButton(onClick = { onRead(null) }) { Text("Read this scroll here") }
                scroll.photo?.let { u -> OutlinedButton(onClick = { Platform.openExternal(u, "The photographs") }) { Text("Photographs") } }
                if (onTranscription != null) OutlinedButton(onClick = onTranscription) { Text("Line by line") }
            }
            if (chapters.isNotEmpty()) {
                Text("Read it at", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                chapters.forEach { (name, l) ->
                    Text(name, style = MaterialTheme.typography.bodyMedium)
                    FlowRow {
                        l.forEach { c ->
                            Text("${c.second}", color = MaterialTheme.colorScheme.tertiary,
                                modifier = Modifier.clickable { onRead(c) }.padding(horizontal = 10.dp, vertical = 8.dp))
                        }
                    }
                }
            }
            Text(listOfNotNull(scroll.source, "Text: Martin Abegg's transcription (ETCBC/dss, CC BY-NC 4.0), compared by this app with the " +
                "Westminster Leningrad Codex (Open Scriptures Hebrew Bible, CC BY 4.0).").joinToString(" "),
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

/** Above the text while one scroll is being read. */
@Composable
internal fun ScrollBanner(scroll: Scroll, onCard: () -> Unit, onClose: () -> Unit) {
    Surface(color = panelColor(MaterialTheme.colorScheme.secondaryContainer), modifier = Modifier.fillMaxWidth().einkBorder(androidx.compose.ui.graphics.RectangleShape)) {
        Row(Modifier.padding(start = 16.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f).clickable(onClick = onCard).padding(vertical = 8.dp)) {
                Text("Reading ${scroll.siglum}", style = MaterialTheme.typography.labelLarge)
                Text("Pale: not preserved (Masoretic text or restored). ${if (EInk.on) "Grey background" else "Colored"}: differs from the Masoretic text (— leaves words out).",
                    style = MaterialTheme.typography.bodySmall)
            }
            IconButton(onClick = onClose) { Icon(Icons.Filled.Close, contentDescription = "Back to the Masoretic text") }
        }
    }
}
