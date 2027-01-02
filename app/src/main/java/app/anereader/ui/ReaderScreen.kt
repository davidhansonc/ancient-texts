package app.anereader.ui

import app.anereader.data.Figure
import app.anereader.data.Citation
import app.anereader.data.Bookmark
import app.anereader.data.Highlight
import app.anereader.data.Parsing

import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.draggable
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.runtime.key
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.withLink
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.text.selection.DisableSelection
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.automirrored.filled.ExitToApp
import androidx.compose.material.icons.filled.Place
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Create
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.Check
import androidx.compose.material3.Checkbox
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.foundation.layout.widthIn
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.material.icons.filled.Close
import app.anereader.data.WordGloss
import app.anereader.data.LogeionGloss
import app.anereader.data.Note
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.foundation.lazy.items
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.material3.OutlinedTextField
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.layout.onPlaced
import androidx.compose.ui.layout.positionInParent
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.anereader.DeepLink
import app.anereader.LibraryViewModel
import app.anereader.ReferenceRequest
import app.anereader.data.ReadingSpot
import app.anereader.data.AiClient
import app.anereader.data.AlignedRow
import app.anereader.data.continuedRows
import app.anereader.data.rangeLabel
import app.anereader.data.BookContext
import app.anereader.data.AiAction
import app.anereader.platform.ReaderSelectionMenu
import app.anereader.platform.Platform
import app.anereader.data.CrossRef
import app.anereader.data.GoTo
import app.anereader.data.Library
import app.anereader.data.Passage
import app.anereader.data.ReadingPrefs
import app.anereader.data.SavedTranslation
import app.anereader.data.Scripts
import app.anereader.data.Scroll
import app.anereader.data.scrollChapter
import app.anereader.data.Rendering
import app.anereader.data.Target
import app.anereader.data.TranslateRequest
import app.anereader.data.TranslationJob
import app.anereader.data.Version
import app.anereader.data.align
import app.anereader.data.jobPrefix
import app.anereader.data.passagesWith
import app.anereader.data.versionTab
import app.anereader.data.versionTag
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** The tapped passage, for the passage sheet (translate, copy, delete). */
private data class PassageTarget(val row: AlignedRow, val section: Section)

/** Which Hebrew marks the reader shows (⋮ menu): cantillation and vowel points can each be hidden. */
internal data class HebrewMarks(val accents: Boolean, val vowels: Boolean) {
    fun apply(t: String): String {
        if (accents && vowels) return t
        if (t.none { it in '\u0591'..'\u05C7' }) return t
        return t.filter { c ->
            when (c) {
                in '\u0591'..'\u05AF', '\u05BD', '\u05C0', '\u05C4', '\u05C5' -> accents      // accents, meteg, paseq, dots
                in '\u05B0'..'\u05BC', '\u05BF', '\u05C1', '\u05C2', '\u05C7' -> vowels       // vowels, dagesh, rafe, shin/sin dots
                else -> true
            }
        }
    }
}

internal val LocalHebrewMarks = androidx.compose.runtime.compositionLocalOf { HebrewMarks(accents = true, vowels = true) }

/** Set by the reader: what a tap on a word of an original-language text does (the quick gloss). */
internal val LocalWordTap = androidx.compose.runtime.compositionLocalOf<((WordTap) -> Unit)?> { null }

/** A tapped word: where it is on screen, the passage (row) it is in, that passage's text and its version. */
internal class WordTap(
    val word: String,
    val rect: androidx.compose.ui.geometry.Rect,
    val row: AlignedRow?,
    val context: String,
    val version: Version?,
    /** The footnote it is in, if it is not in the text itself. */
    val note: Note? = null,
    /** The highlight it is in. */
    val highlight: String? = null,
)

private val WORD_PUNCT = "᾽᾿ʼ’'"

/** The word of [text] around [offset] (letters and their marks), or null. */
internal fun wordAt(text: String, offset: Int): String? {
    fun inWord(c: Char) = Character.isLetter(c) || Character.getType(c) == Character.NON_SPACING_MARK.toInt() ||
        Character.getType(c) == Character.COMBINING_SPACING_MARK.toInt() || c in WORD_PUNCT
    var a = offset.coerceIn(0, text.length)
    if (a < text.length && !inWord(text[a]) && a > 0 && inWord(text[a - 1])) a--
    if (a >= text.length || !inWord(text[a])) return null
    var b = a
    while (a > 0 && inWord(text[a - 1])) a--
    while (b < text.length && inWord(text[b])) b++
    return text.substring(a, b).trim(*WORD_PUNCT.toCharArray()).takeIf { w -> w.any { Character.isLetter(it) } }
}

/** A tap (click) on a word of this text shows its quick gloss; links (verse numbers) and long presses are left alone. */
@Composable
internal fun Modifier.wordTap(
    text: AnnotatedString,
    version: Version?,
    /** The passage at a character offset of [text] and that passage's text. */
    passageAt: (Int) -> Pair<AlignedRow?, String>,
    note: Note? = null,
    layout: () -> androidx.compose.ui.text.TextLayoutResult?,
): Modifier {
    val onWord = LocalWordTap.current ?: return this
    var coords by remember { mutableStateOf<androidx.compose.ui.layout.LayoutCoordinates?>(null) }
    val highlights by androidx.compose.runtime.rememberUpdatedState(LocalHighlightLayer.current)
    return this.onGloballyPositioned { coords = it }.pointerInput(text) {
        detectTapGestures(onLongPress = {}) { pos ->
            val l = layout() ?: return@detectTapGestures
            val off = l.getOffsetForPosition(pos)
            if (text.getLinkAnnotations(off, off + 1).isNotEmpty()) return@detectTapGestures
            val highlight = highlights?.at(text, off)?.id
            val word = wordAt(text.text, off) ?: return@detectTapGestures
            // Where the word is on screen (its line, at the tap), for the gloss to open beside it.
            val line = l.getLineForOffset(off.coerceAtMost(text.length - 1).coerceAtLeast(0))
            val c = coords
            val rect = if (c != null && c.isAttached) androidx.compose.ui.geometry.Rect(
                c.localToWindow(androidx.compose.ui.geometry.Offset(pos.x - 1, l.getLineTop(line))),
                c.localToWindow(androidx.compose.ui.geometry.Offset(pos.x + 1, l.getLineBottom(line))),
            ) else androidx.compose.ui.geometry.Rect.Zero
            val (row, context) = passageAt(off)
            onWord(WordTap(word, rect, row, context, version, note, highlight))
        }
    }
}

/** Places the gloss under the tapped word (above it near the bottom of the window), inside the window. */
private class NextToWord(val word: androidx.compose.ui.geometry.Rect, val gapPx: Int) : androidx.compose.ui.window.PopupPositionProvider {
    override fun calculatePosition(
        anchorBounds: androidx.compose.ui.unit.IntRect,
        windowSize: androidx.compose.ui.unit.IntSize,
        layoutDirection: androidx.compose.ui.unit.LayoutDirection,
        popupContentSize: androidx.compose.ui.unit.IntSize,
    ): androidx.compose.ui.unit.IntOffset {
        val w = popupContentSize.width
        val h = popupContentSize.height
        val x = (word.center.x - w / 2f).toInt().coerceIn(gapPx, (windowSize.width - w - gapPx).coerceAtLeast(gapPx))
        val below = word.bottom.toInt() + gapPx
        val y = if (below + h <= windowSize.height - gapPx) below else (word.top.toInt() - gapPx - h).coerceAtLeast(gapPx)
        return androidx.compose.ui.unit.IntOffset(x, y)
    }
}

/** The quick gloss beside the tapped word: dictionary form, short meaning and parsing. */
@Composable
private fun GlossCard(word: String, gloss: WordGloss?, hasLexicon: Boolean, onMore: () -> Unit, onAnki: (() -> Unit)?, onClose: () -> Unit,
    highlight: @Composable () -> Unit = {}) {
    androidx.compose.material3.Surface(tonalElevation = 3.dp, shadowElevation = if (EInk.on) 0.dp else 8.dp,
        shape = androidx.compose.foundation.shape.RoundedCornerShape(12.dp),
        border = if (EInk.on) androidx.compose.foundation.BorderStroke(2.dp, MaterialTheme.colorScheme.outline)
            else androidx.compose.foundation.BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
        modifier = Modifier.widthIn(min = 220.dp, max = 340.dp)) {
        Column(Modifier.padding(start = 16.dp, end = 4.dp, top = 6.dp, bottom = 10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(withGreekFont(word), fontFamily = TextFont, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.titleMedium,
                    modifier = Modifier.weight(1f))
                if (onAnki != null) TextButton(onClick = onAnki) { Text("Anki") }
                TextButton(onClick = onMore) { Text("Lexicon") }
                IconButton(onClick = onClose) { Icon(Icons.Filled.Close, contentDescription = "Close") }
            }
            when {
                !hasLexicon -> Text("Download the lexicons (Lexicon tab) for quick glosses.",
                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                gloss == null -> WorkingBar(Modifier.fillMaxWidth().padding(end = 12.dp, top = 4.dp))
                gloss.lines.isEmpty() -> Text("Not found as written. Lexicon looks further (and can ask the AI).",
                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                else -> Column(Modifier.heightIn(max = 260.dp).padding(end = 12.dp).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    gloss.lines.forEach { g ->
                        Column {
                            Text(withGreekFont(g.lemma), fontFamily = TextFont, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.bodyLarge)
                            Text(g.meaning ?: "(no short meaning; open Lexicon)", style = MaterialTheme.typography.bodyMedium,
                                maxLines = 3, overflow = TextOverflow.Ellipsis,
                                color = if (g.meaning == null) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.onSurface)
                            g.parsings.forEach {
                                Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                        }
                    }
                }
            }
            highlight()
        }
    }
}

/** One chapter (book) of the continuous reading list, with what the reader needs of it. */
private class Section(
    val ctx: BookContext,
    val byVersion: Map<Long, List<Passage>>,
    val rows: List<AlignedRow>,
    val mine: List<SavedTranslation>,
    val marked: Set<String>,
    /** Verse refs after which a paragraph ends (Hebrew Bible marks), or null: no data for this work. */
    val paraEnds: Set<String>?,
    /** Rows that stay with the row before them: a passage of one of the shown versions is still running. */
    val continued: Set<AlignedRow>,
) {
    val mineByRef: Map<String, Map<Rendering, SavedTranslation>> =
        mine.sortedBy { it.rendering }.groupBy { it.ref }.mapValues { (_, l) -> l.associateBy { it.rendering } }
}

/** A list item: a chapter heading ([unit] null) or a passage / paragraph of [section]. */
private class ReaderItem(val section: Section, val unit: ReadUnit?, private val owners: Map<AlignedRow, Section>? = null) {
    /** The chapter a row of this item belongs to (a paragraph may run across chapters). */
    fun sectionOf(r: AlignedRow): Section = owners?.get(r) ?: section
    val key: String = section.ctx.book.id.toString() + ":" + (unit?.start?.toString() ?: "h")
}

/** The chapter's name where one chapter runs into the next. */
@Composable
private fun ChapterHeading(label: String, first: Boolean) {
    Text(
        label,
        style = MaterialTheme.typography.titleMedium,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.fillMaxWidth().padding(top = if (first) 4.dp else 28.dp, bottom = 10.dp),
    )
}

/** A chapter translation waiting for confirmation: [part] is the one of this kind to complete, [another] a new one. */
private data class ChapterAsk(val part: Rendering, val missing: Int, val total: Int, val another: Rendering)

@Composable
fun ReaderScreen(
    library: Library,
    vm: LibraryViewModel,
    bookId: Long,
    onBack: () -> Unit,
    onOpenSettings: () -> Unit,
    onGoToBook: (Long) -> Unit,
    onOpenChat: () -> Unit = {},
    onOpenReference: () -> Unit = {},
    onOpenSearch: () -> Unit = {},
    onOpenHighlights: () -> Unit = {},
) = androidx.compose.foundation.layout.BoxWithConstraints(Modifier.fillMaxSize()) {
    // A wide window (the Mac, a tablet in landscape): Chat, Search and Lexicon open in a drawer beside the text.
    val wide = maxWidth >= 900.dp
    var drawer by remember { mutableStateOf<String?>(null) }      // "chat", "search", "reference"
    var drawerGen by remember { mutableIntStateOf(0) }
    fun study(tab: String, page: () -> Unit) {
        if (wide) { drawer = tab; drawerGen++ } else page()
    }
    val openChat = { study("chat", onOpenChat) }
    val openSearch = { study("search", onOpenSearch) }
    val openReference = { study("reference", onOpenReference) }
    androidx.compose.foundation.layout.Row(Modifier.fillMaxSize()) {
        androidx.compose.foundation.layout.Box(Modifier.weight(1f).fillMaxHeight()) {
            ReaderPage(library, vm, bookId, onBack, onOpenSettings, openChat, openReference, openSearch, onOpenHighlights)
        }
        val tab = drawer
        if (wide && tab != null) {
            androidx.compose.material3.VerticalDivider()
            androidx.compose.foundation.layout.Box(Modifier.width(420.dp).fillMaxHeight()) {
                key(tab, drawerGen) {
                    val close = { drawer = null }
                    when (tab) {
                        "chat" -> ChatScreen(vm, onBack = close, onOpenSettings = onOpenSettings,
                            onOpenReference = { drawer = "reference" }, onOpenSearch = { drawer = "search" })
                        "search" -> SearchScreen(vm = vm, onBack = close, onOpenSettings = onOpenSettings,
                            onOpenChat = { drawer = "chat" }, onOpenReference = { drawer = "reference" },
                            onOpen = { link -> vm.pendingLink = link })
                        else -> ReferenceScreen(vm, onBack = close, onOpenSettings = onOpenSettings,
                            onOpenChat = { drawer = "chat" }, onOpenSearch = { drawer = "search" })
                    }
                }
            }
        }
    }
}

@Composable
private fun ReaderPage(
    library: Library,
    vm: LibraryViewModel,
    bookId: Long,
    onBack: () -> Unit,
    onOpenSettings: () -> Unit,
    onOpenChat: () -> Unit,
    onOpenReference: () -> Unit,
    onOpenSearch: () -> Unit,
    onOpenHighlights: () -> Unit,
) {
    val prefs = vm.prefs
    val store = vm.translations
    val openCtx = rememberQuery(library, bookId) { library.bookContext(bookId) }
    // The chapter on screen: reading runs on from chapter to chapter, and the title and menu follow it.
    var currentId by remember(bookId) { mutableStateOf(bookId) }
    val currentCtx = rememberQuery(library, currentId) { library.bookContext(currentId) }
    val ctx = currentCtx?.takeIf { it.book.id == currentId } ?: openCtx
    // Sizes are saved per script: the main text's script and the second text's (see ReadingPrefs.fontSize).
    var mainScript by remember { mutableStateOf("LATIN") }
    var secondScript by remember { mutableStateOf("LATIN") }
    val mainSizes = remember { mutableStateMapOf<String, Float>() }
    val secondSizes = remember { mutableStateMapOf<String, Float>() }
    val fontSize = mainSizes[mainScript] ?: prefs.fontSize(mainScript)
    val secondSize = secondSizes[secondScript] ?: prefs.secondFontSize(secondScript)
    var showSizes by remember { mutableStateOf(false) }
    var menu by remember { mutableStateOf(false) }
    var showLayers by remember { mutableStateOf(false) }
    var showGoTo by remember { mutableStateOf(false) }
    var paragraphs by remember { mutableStateOf(prefs.paragraphs) }
    var split by remember { mutableStateOf(prefs.split) }
    var splitNotes by remember { mutableStateOf(prefs.splitNotes) }
    var numbers by remember { mutableStateOf(prefs.verseNumbers) }
    var breaks by remember { mutableStateOf(prefs.chapterBreaks) }
    var accents by remember { mutableStateOf(prefs.hebrewAccents) }
    var vowels by remember { mutableStateOf(prefs.hebrewVowels) }
    var scrollMarks by remember { mutableStateOf(prefs.scrollMarks) }

    val title = ctx?.let { if (it.work.bookCount > 1) "${it.work.title} · ${it.book.label}" else it.work.title } ?: ""

    ScreenScaffold(
        title = title,
        subtitle = ctx?.groupName,
        onBack = onBack,
        actions = {
            IconButton(onClick = {
                if (vm.studyTab == "reference") {
                    vm.pendingReference = ReferenceRequest("", source = title,
                        language = ctx?.versions?.firstOrNull { it.kind == "original" && it.key !in app.anereader.data.Scripts.GENERATED_KEYS }?.languageName ?: "")
                    onOpenReference()
                } else if (vm.studyTab == "search") onOpenSearch() else onOpenChat()
            }) { Icon(AppIcons.Chat, contentDescription = "Chat, Search and Lexicon") }
            IconButton(onClick = { menu = true }) { Icon(Icons.Filled.MoreVert, contentDescription = "More") }
            ReaderMenu(
                expanded = menu,
                onDismiss = { menu = false },
                onTextSize = { menu = false; showSizes = true },
                vm = vm,
                ctx = ctx,
                onVersions = { menu = false; showLayers = true },
                onGoTo = { menu = false; showGoTo = true },
                onHighlights = { menu = false; onOpenHighlights() },
                library = library,
                paragraphs = paragraphs,
                onParagraphs = { menu = false; paragraphs = it; prefs.paragraphs = it },
                split = split,
                onSplit = { menu = false; split = it; prefs.split = it },
                numbers = numbers,
                onNumbers = { menu = false; numbers = it; prefs.verseNumbers = it },
                breaks = breaks,
                onBreaks = { menu = false; breaks = it; prefs.chapterBreaks = it },
                hebrew = ctx?.versions?.any { it.language == "hbo" || it.language == "arc" } == true,
                accents = accents,
                onAccents = { menu = false; accents = it; prefs.hebrewAccents = it },
                vowels = vowels,
                onVowels = { menu = false; vowels = it; prefs.hebrewVowels = it },
                scrollMarks = scrollMarks.takeIf { vm.scrolls != null && ctx?.work?.key?.startsWith("bible.") == true },
                onScrollMarks = { menu = false; scrollMarks = it; prefs.scrollMarks = it },
            )
            if (showSizes) TextSizeDialog(
                main = fontSize,
                second = secondSize,
                mainScript = mainScript,
                secondScript = secondScript,
                onMain = { mainSizes[mainScript] = it; prefs.setFontSize(mainScript, it) },
                onSecond = { secondSizes[secondScript] = it; prefs.setSecondFontSize(secondScript, it) },
                onDismiss = { showSizes = false },
            )
            if (showGoTo) GoToDialog(library, onOpen = { showGoTo = false; vm.pendingLink = it.toLink() }, onDismiss = { showGoTo = false })
        },
    ) { padding ->
        if (openCtx == null) return@ScreenScaffold Loading(padding)
        CompositionLocalProvider(LocalHebrewMarks provides HebrewMarks(accents, vowels)) {
        ReaderBody(library, vm, openCtx, fontSize, secondSize, { m, sc -> mainScript = m; secondScript = sc }, padding, showLayers,
            { showLayers = it }, onOpenSettings, onOpenChat, onOpenReference, paragraphs, split, splitNotes,
            { splitNotes = it; prefs.splitNotes = it }, numbers, breaks, scrollMarks,
            onCurrent = { currentId = it })
        }
    }
}

/** Chapter-wide actions live in the overflow menu; they talk to the body through [chapterRequests]. */
private val chapterRequests = mutableStateOf<Pair<String, String>?>(null)   // action -> rendering code

@Composable
private fun ReaderMenu(
    expanded: Boolean,
    onDismiss: () -> Unit,
    onTextSize: () -> Unit,
    vm: LibraryViewModel,
    ctx: BookContext?,
    onVersions: () -> Unit,
    onGoTo: () -> Unit,
    onHighlights: () -> Unit,
    library: Library,
    paragraphs: Boolean,
    onParagraphs: (Boolean) -> Unit,
    split: Boolean,
    onSplit: (Boolean) -> Unit,
    numbers: Boolean,
    onNumbers: (Boolean) -> Unit,
    breaks: Boolean,
    onBreaks: (Boolean) -> Unit,
    hebrew: Boolean,
    accents: Boolean,
    onAccents: (Boolean) -> Unit,
    vowels: Boolean,
    onVowels: (Boolean) -> Unit,
    /** Whether the Dead Sea Scrolls' margin marks show; null where there are none (not the Hebrew Bible). */
    scrollMarks: Boolean?,
    onScrollMarks: (Boolean) -> Unit,
) {
    var pick by remember { mutableStateOf(false) }   // translate: which kind?
    AppMenu(expanded = expanded, onDismissRequest = onDismiss) {
        @Composable
        fun Header(t: String) = Text(t, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary,
            modifier = Modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 2.dp))
        @Composable
        fun Toggle(label: String, on: Boolean, onClick: () -> Unit) = DropdownMenuItem(
            text = { Text(label) },
            onClick = onClick,
            trailingIcon = { if (on) Icon(Icons.Filled.Check, contentDescription = "On") },
        )
        Header("View")
        if (ctx != null) DropdownMenuItem(text = { Text("Versions…") }, onClick = onVersions,
            leadingIcon = { Icon(Icons.Filled.List, contentDescription = null) })
        DropdownMenuItem(text = { Text("Text size…") }, onClick = onTextSize,
            leadingIcon = { Icon(Icons.Filled.Create, contentDescription = null) })
        Toggle("Split screen", split) { onSplit(!split) }
        Toggle("Paragraphs", paragraphs) { onParagraphs(!paragraphs) }
        if (paragraphs) Toggle("Verse numbers", numbers) { onNumbers(!numbers) }
        if ((ctx?.work?.bookCount ?: 0) > 1) Toggle("Chapter headings", breaks) { onBreaks(!breaks) }
        if (vm.highlights.current.all.isNotEmpty()) Toggle("Show highlights", vm.highlights.showAll) {
            onDismiss(); vm.highlights.showAll = !vm.highlights.showAll
        }
        if (hebrew) {
            Toggle("Hebrew vowels", vowels) { onVowels(!vowels) }
            Toggle("Hebrew cantillation", accents) { onAccents(!accents) }
        }
        if (scrollMarks != null) {
            Toggle("Dead Sea Scroll marks", scrollMarks) { onScrollMarks(!scrollMarks) }
            DropdownMenuItem(text = { Text("Scrolls in this chapter…") }, onClick = { onDismiss(); chapterRequests.value = "scrolls" to "" })
        }
        if (ctx != null) {
            HorizontalDivider()
            Header("Go")
            DropdownMenuItem(text = { Text("Go to…") }, onClick = onGoTo,
                leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null) })
            DropdownMenuItem(text = { Text("Bookmark this place") }, onClick = { onDismiss(); chapterRequests.value = "bookmark" to "" },
                leadingIcon = { Icon(AppIcons.Bookmark, contentDescription = null) })
            DropdownMenuItem(text = { Text("Highlights…") }, onClick = onHighlights,
                leadingIcon = { Icon(AppIcons.Highlight, contentDescription = null) })
            val mapUrl = rememberQuery(ctx.work.key, ctx.book.ref) { GoTo.mapLink(library, ctx.work.key, ctx.book.ref, null) }
            if (mapUrl != null) DropdownMenuItem(text = { Text("Places on the map") },
                onClick = { onDismiss(); Platform.openExternal(mapUrl, "Ancient Maps") },
                leadingIcon = { Icon(Icons.Filled.Place, contentDescription = null) })
            val isBible = rememberQuery(ctx.work.key, ctx.book.ref) { GoTo.englishRef(library, ctx.work.key, ctx.book.ref, null) != null }
            if (isBible == true) {
                // The verse at the top of the screen, in David's Greek Bible app and in LSM's Recovery Version app
                DropdownMenuItem(text = { Text("Open in Greek Bible") }, onClick = { onDismiss(); chapterRequests.value = "greekbible" to "" },
                    leadingIcon = { Icon(Icons.AutoMirrored.Filled.ExitToApp, contentDescription = null) })
                DropdownMenuItem(text = { Text("Open in Recovery Version") }, onClick = { onDismiss(); chapterRequests.value = "rcv" to "" },
                    leadingIcon = { Icon(Icons.AutoMirrored.Filled.ExitToApp, contentDescription = null) })
            }
            HorizontalDivider()
            Header("My translation")
            val what = if (ctx.work.bookCount > 1) "chapter" else "text"
            DropdownMenuItem(text = { Text("Translate this $what…") }, onClick = { onDismiss(); pick = true },
                leadingIcon = { Icon(Icons.Filled.Edit, contentDescription = null) })
            DropdownMenuItem(text = { Text("Show my translations…") }, onClick = { onDismiss(); chapterRequests.value = "show" to "" },
                leadingIcon = { Icon(Icons.Filled.List, contentDescription = null) })
            DropdownMenuItem(text = { Text("Delete a saved translation…") }, onClick = { onDismiss(); chapterRequests.value = "delete" to "" },
                leadingIcon = { Icon(Icons.Filled.Delete, contentDescription = null) })
        }
    }
    if (pick) {
        AppDialog(
            onDismissRequest = { pick = false },
            title = { Text("Translate into") },
            text = {
                Column {
                    Rendering.KINDS.forEach { k ->
                        TextButton(onClick = { pick = false; chapterRequests.value = "translate" to k.code }) { Text(k.label) }
                    }
                    Text("Literal goes word for word; readable goes thought for thought. Each is saved by itself.",
                        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            },
            confirmButton = {},
            dismissButton = { TextButton(onClick = { pick = false }) { Text("Cancel") } },
        )
    }
}

@Composable
private fun ReaderBody(
    library: Library,
    vm: LibraryViewModel,
    openCtx: BookContext,
    fontSize: Float,
    secondSize: Float,
    onScripts: (main: String, second: String) -> Unit,
    padding: PaddingValues,
    showLayers: Boolean,
    setShowLayers: (Boolean) -> Unit,
    onOpenSettings: () -> Unit,
    onOpenChat: () -> Unit,
    onOpenReference: () -> Unit,
    paragraphs: Boolean,
    split: Boolean,
    splitNotes: Boolean,
    setSplitNotes: (Boolean) -> Unit,
    numbers: Boolean,
    breaks: Boolean,
    scrollMarks: Boolean,
    onCurrent: (Long) -> Unit,
) {
    val prefs = vm.prefs
    // The other half of the split screen has tabs: the footnotes, where the work has any, and every other version.
    val hasNotes = rememberQuery(library, openCtx.work.id) { library.workHasNotes(openCtx.work.id) } == true
    val notesTab = split && splitNotes && hasNotes
    val store = vm.translations
    val bookmarks = vm.bookmarks
    val workKey = openCtx.work.key
    val versions = openCtx.versions
    val scope = rememberCoroutineScope()
    val clipboard = LocalClipboardManager.current

    // Which versions to show, remembered for every work that has the same set of versions.
    val layerScope = remember(versions) { versions.map { it.key }.sorted().joinToString(",") }
    var layers by remember(layerScope) { mutableStateOf(prefs.layers(layerScope) ?: defaultLayers(versions)) }
    // Reading one Dead Sea Scroll: its text stands in for the Masoretic text, which is then the main text.
    val scrollDb = vm.scrolls?.takeIf { workKey.startsWith("bible.") }
    val following = scrollDb?.let { db -> vm.followScroll?.let { db.byKey(it) } }
    val primary = versions.firstOrNull { it.key == if (following != null) "wlc" else layers.primary }
        ?: versions.firstOrNull { it.key == layers.primary } ?: versions.firstOrNull()
    // Two texts at most: the main one and one more (a version, or your saved translations).
    val chosen = layers.parallel.mapNotNull { k -> versions.firstOrNull { it.key == k } }.firstOrNull { it != primary }
    // Split screen: the versions that have text for the passages on screen (null: not known yet). Where the chosen one
    // has none, the one read before it stands in, or else the usual second text, until the chosen one has text again.
    var present by remember(openCtx.work.id, primary?.id) { mutableStateOf<Set<Long>?>(null) }
    val lastChosen = remember(layerScope) { mutableStateListOf<String>() }
    val missing = chosen?.takeIf { v -> split && present?.let { v.id !in it } == true }
    val parallel = if (missing == null) listOfNotNull(chosen) else {
        val here = versions.filter { it != primary && it.id in present.orEmpty() }
        listOfNotNull((lastChosen.reversed() + defaultLayers(versions).parallel).firstNotNullOfOrNull { k -> here.firstOrNull { it.key == k } }
            ?: here.firstOrNull())
    }
    val showMine = layers.showMine && chosen == null
    val shown = listOfNotNull(primary) + parallel
    // Which of your saved translations stay out of the text (chosen in the ⋮ menu).
    var hidden by remember { mutableStateOf(prefs.hiddenRenderings) }
    fun hide(codes: Set<String>) { hidden = codes; prefs.hiddenRenderings = codes }
    fun setLayers(l: ReadingPrefs.Layers) { layers = l; prefs.saveLayers(layerScope, l) }

    // The version AI translations are made from, whatever is on screen: the original-language text
    // (for cuneiform, the transliteration the signs were made from, never the generated signs),
    // else the first ancient version, else whatever there is.
    val sourceVersion = versions.firstOrNull { it.kind == "original" && it.key !in app.anereader.data.Scripts.GENERATED_KEYS && !it.isEnglish }
        ?: versions.firstOrNull { !it.isEnglish && it.key !in app.anereader.data.Scripts.GENERATED_KEYS }
        ?: primary
    // Load the source too when it isn't shown, so translating never depends on the display.
    val loadIds = (shown + listOfNotNull(sourceVersion)).map { it.id }.distinct()
    val shownIds = shown.map { it.id }

    // Continuous reading: the chapters (books) loaded around the one opened, in order. The neighbours are
    // added as the reader nears either end of the list, so scrolling runs on from chapter to chapter.
    val books = remember(openCtx.book.id) { mutableStateListOf(openCtx.book.id) }
    val sections by produceState<List<Section>?>(null, books.toList(), loadIds, shownIds, store.revision, bookmarks.revision, vm.lexicon) {
        value = books.toList().mapNotNull { id ->
            val c = (if (id == openCtx.book.id) openCtx else withContext(Dispatchers.IO) { library.bookContext(id) })
                ?: return@mapNotNull null
            val bv = withContext(Dispatchers.IO) { library.passages(id, loadIds) }
            val ends = withContext(Dispatchers.IO) { runCatching { vm.lexicon?.paraEnds(workKey, c.book.ref) }.getOrNull() }
            val rows = align(shownIds, bv)
            val continued = withContext(Dispatchers.Default) { continuedRows(rows, shownIds) }
            Section(c, bv, rows, store.forBook(workKey, c.book.ref), bookmarks.refs(workKey, c.book.ref), ends, continued)
        }
    }
    val secs = sections
    if (secs == null || secs.isEmpty() || primary == null || sourceVersion == null) return Loading(padding)

    // What the list shows: a heading per chapter, then its passages (verse layout) or paragraphs.
    // Made anew with the split too: places measured with the second text under the main one don't hold without it.
    val items = remember(secs, paragraphs, primary.id, breaks, split) {
        val out = ArrayList<ReaderItem>()
        if (paragraphs && !breaks) {
            // No chapter headings: the paragraphs run on across chapters, and a chapter starts a new paragraph only
            // where the thought breaks (a paragraph mark, or else the end of a sentence).
            val owner = java.util.IdentityHashMap<AlignedRow, Section>()
            secs.forEach { s -> s.rows.forEach { owner[it] = s } }
            val all = secs.flatMap { it.rows }
            paragraphsOf(all, primary.id,
                ends = { r -> owner[r]?.paraEnds?.let { r.ref in it } },
                boundary = { a, b -> owner[a] !== owner[b] },
                continued = { r -> owner[r]?.continued?.contains(r) == true },
            ).forEach { u ->
                val s = owner[u.rows.first()]!!
                out.add(ReaderItem(s, ReadUnit(u.rows, s.rows.indexOfFirst { it === u.rows.first() }), owner))
            }
            return@remember out
        }
        secs.forEach { s ->
            if (breaks && s.ctx.work.bookCount > 1) out.add(ReaderItem(s, null))
            val units = if (paragraphs) paragraphsOf(s.rows, primary.id, ends = s.paraEnds?.let { e -> { r: AlignedRow -> r.ref in e } },
                    continued = { it in s.continued })
                else versesOf(s.rows) { it in s.continued }
            units.forEach { out.add(ReaderItem(s, it)) }
        }
        out
    }

    // The Dead Sea Scrolls: a mark at each verse some scroll has, and the text of the scroll being read.
    var compareAt by remember { mutableStateOf<Triple<String, Int, Int>?>(null) }     // USFM book, chapter, verse
    var stripOf by remember { mutableStateOf<Section?>(null) }
    var cardOf by remember { mutableStateOf<Scroll?>(null) }
    val scrollInk = scrollColors()
    val hebrewMarks = LocalHebrewMarks.current
    val scrollLayer by produceState<ScrollLayer?>(null, secs, scrollDb, scrollMarks, following, primary.id, scrollInk, hebrewMarks) {
        val db = scrollDb
        if (db == null || (!scrollMarks && following == null)) { value = null; return@produceState }
        value = withContext(Dispatchers.IO) {
            val counts = HashMap<Long, Int>()
            val texts = HashMap<Long, AnnotatedString>()
            val lacking = HashSet<Long>()
            secs.forEach { s ->
                val (book, ch) = scrollChapter(workKey, s.ctx.book.ref) ?: return@forEach
                val n = if (scrollMarks) db.counts(book, ch) else emptyMap()
                val mine = following?.let { db.chapterOf(it.id, book, ch) }
                s.rows.forEach { r ->
                    val p = r.cells[primary.id] ?: return@forEach
                    val v = r.ref.toIntOrNull() ?: return@forEach
                    n[v]?.let { counts[p.id] = it }
                    if (mine != null && mine[v] == null) lacking.add(p.id)
                    if (mine != null && primary.key == "wlc") texts[p.id] = mine[v]?.let { readingText(it, db.masoretic(book, ch, v), hebrewMarks, scrollInk) }
                        ?: buildAnnotatedString { withStyle(SpanStyle(color = scrollInk.lost)) { append(hebrewMarks.apply(p.text)) } }
                }
            }
            ScrollLayer(counts, texts, lacking) { r ->
                val s = secs.firstOrNull { s -> s.rows.any { it === r } }
                val at = s?.let { scrollChapter(workKey, it.ctx.book.ref) }
                val v = r.ref.toIntOrNull()
                if (at != null && v != null) compareAt = Triple(at.first, at.second, v)
            }
        }
    }

    // Footnotes: a mark after each section that has one.
    var openNotes by remember { mutableStateOf<OpenNotes?>(null) }
    val noteLayer by produceState<NoteLayer?>(null, secs, primary.id) {
        val notes = withContext(Dispatchers.IO) {
            secs.map { s -> placeNotes(library.notes(s.ctx.book.id), s.rows, primary) }.fold(emptyMap<Long, List<Note>>()) { a, b -> a + b }
        }
        value = NoteLayer(notes) { r, ns ->
            secs.firstOrNull { s -> s.rows.any { it === r } }?.let { s -> openNotes = OpenNotes(r, notePlace(s, ns.first()), ns) }
        }
    }
    // The same footnotes one after another, for the split screen.
    val noteList = remember(secs, noteLayer, primary.id, split) {
        val notes = noteLayer?.notes
        if (!split || notes == null) null else NoteList.of(secs.flatMap { s ->
            s.rows.map { r ->
                val p = r.cells[primary.id]
                NoteList.Passage(r, p?.id ?: 0, s.ctx.book.id, p?.let { notes[it.id] }.orEmpty()) { n -> notePlace(s, n) }
            }
        })
    }
    val notesState = rememberLazyListState()
    // A tapped mark's passage, until the footnotes have gone to it.
    var noteAt by remember { mutableStateOf<AlignedRow?>(null) }

    // Pictures: each after the passage (or the paragraph) that it belongs to.
    val figures by produceState(emptyMap<AlignedRow, List<Figure>>(), secs) {
        value = withContext(Dispatchers.IO) { secs.fold(emptyMap()) { all, s -> all + placeFigures(library.figures(s.ctx.book.id), s.rows) } }
    }

    val listState = rememberLazyListState()
    val lowerState = rememberLazyListState()
    val lead = remember(listState) { SplitLead(listState) }
    // Where the reader is (chapter, passage ref): restored after a change of layout, saved as the reading position.
    var anchor by remember(openCtx.book.id) { mutableStateOf(openCtx.book.id to prefs.position(workKey, openCtx.book.ref)) }
    val layoutKey = "$paragraphs|$split|$shownIds"
    var placedFor by remember(openCtx.book.id) { mutableStateOf<String?>(null) }
    val itemsNow by androidx.compose.runtime.rememberUpdatedState(items)
    // Scroll so that passage [ref] of chapter [book] is at the top, also inside a paragraph that runs across chapters.
    suspend fun scrollToAnchor(book: Long, ref: String?) {
        val list = itemsNow
        var i = list.indexOfFirst { it.unit?.rows?.any { r -> r.ref == ref && it.sectionOf(r).ctx.book.id == book } == true }
        if (i < 0) i = list.indexOfFirst { it.section.ctx.book.id == book || it.unit?.rows?.any { r -> it.sectionOf(r).ctx.book.id == book } == true }
        i = i.coerceAtLeast(0)
        lead.list = listState
        listState.scrollToItem(i)
        // Only when the lower pane is there: on a list that is never laid out, scrollToItem waits for ever.
        if (split && !notesTab && (parallel.isNotEmpty() || showMine)) lowerState.scrollToItem(i)
        val rows = list.getOrNull(i)?.unit?.rows ?: return
        val k = rows.indexOfFirst { r -> r.ref == ref && list[i].sectionOf(r).ctx.book.id == book }
            .takeIf { it > 0 } ?: rows.indexOfFirst { r -> list[i].sectionOf(r).ctx.book.id == book }
        if (k <= 0) return
        androidx.compose.runtime.withFrameNanos { }
        listState.scrollToItem(i, list[i].unit!!.offsetOf(k))
    }
    val placed = placedFor == layoutKey

    fun visibleItem(): ReaderItem? {
        val i = listState.firstVisibleItemIndex
        return itemsNow.getOrNull(i)?.takeIf { it.unit != null } ?: itemsNow.getOrNull(i + 1)
    }
    // The passage at the top of the screen, also inside a long paragraph (which may run across chapters).
    // Until the paragraph is laid out: its first passage, or null if [measured] asks for the real one only.
    fun rowAtTop(measured: Boolean = false): Pair<Section, AlignedRow>? {
        val i = listState.firstVisibleItemIndex
        val item = itemsNow.getOrNull(i)?.takeIf { it.unit != null } ?: return itemsNow.getOrNull(i + 1)?.let { n ->
            n.unit?.rows?.firstOrNull()?.let { n.sectionOf(it) to it } }
        val unit = item.unit!!
        val row = unit.rowAt(listState.firstVisibleItemScrollOffset) ?: if (measured) return null else unit.rows.first()
        return item.sectionOf(row) to row
    }
    LaunchedEffect(items, layoutKey) {
        if (placedFor == layoutKey) return@LaunchedEffect
        val (book, ref) = anchor
        // Another version in the other half leaves the main text as it is: no need to move it.
        val onlyOther = split && placedFor?.substringBeforeLast('|') == layoutKey.substringBeforeLast('|')
        val top = if (onlyOther) rowAtTop(measured = true) else null
        if (top == null || top.first.ctx.book.id != book || top.second.ref != ref) scrollToAnchor(book, ref)
        placedFor = layoutKey
    }

    // Which versions have text for which passages of the main one, for the chapters loaded.
    val coverage = remember(openCtx.work.id, primary.id) { mutableStateMapOf<Long, Map<Long, Set<Long>>>() }
    LaunchedEffect(split, coverage, books.toList()) {
        if (split) books.toList().filter { it !in coverage }.forEach { id ->
            coverage[id] = withContext(Dispatchers.Default) {
                val all = library.passages(id, versions.map { it.id })
                versions.filter { it.id != primary.id }.associate { it.id to passagesWith(primary, it, all) }
            }
        }
    }
    // The main version's passages on screen, by chapter.
    fun onScreen(): List<Pair<Long, Long>> {
        val info = listState.layoutInfo
        return info.visibleItemsInfo.flatMap { at ->
            val item = itemsNow.getOrNull(at.index)?.takeIf { it.key == at.key } ?: return@flatMap emptyList()
            item.unit?.rowsIn(-at.offset, info.viewportEndOffset - at.offset).orEmpty()
                .mapNotNull { r -> r.cells[primary.id]?.let { item.sectionOf(r).ctx.book.id to it.id } }
        }
    }
    val secondNow by androidx.compose.runtime.rememberUpdatedState(parallel.firstOrNull()?.id)
    LaunchedEffect(split, coverage, secs, listState) {
        if (!split) return@LaunchedEffect
        val order = secs.flatMap { s -> s.rows.mapNotNull { r -> r.cells[primary.id]?.let { s.ctx.book.id to it.id } } }
        snapshotFlow { onScreen() to coverage.keys.toSet() }.distinctUntilChanged().collectLatest { (ids, known) ->
            if (ids.isEmpty() || ids.any { it.first !in known }) return@collectLatest
            // Only when the scrolling stops, so that the tabs don't come and go under the reader's eyes.
            if (present != null) kotlinx.coroutines.delay(250)
            fun has(v: Long, at: List<Pair<Long, Long>>) = at.any { (book, id) -> coverage[book]?.get(v)?.contains(id) == true }
            // The version being read stays until it is a passage away: at the very edge it must not come and go.
            val from = (order.indexOf(ids.first()) - 1).coerceAtLeast(0)
            val near = order.subList(from, (order.indexOf(ids.last()) + 2).coerceIn(from, order.size))
            present = versions.map { it.id }.filter { v -> v != primary.id && has(v, if (v == secondNow) near + ids else ids) }.toSet()
        }
    }

    // The passages at the top of the screen and how far through them it is (0 to 1), for the footnotes to keep up.
    fun spanAtTop(): Pair<List<AlignedRow>, Float>? {
        val i = listState.firstVisibleItemIndex
        val unit = itemsNow.getOrNull(i)?.unit
            ?: return itemsNow.getOrNull(i + 1)?.unit?.rows?.firstOrNull()?.let { listOf(it) to 0f }
        val height = listState.layoutInfo.visibleItemsInfo.firstOrNull { it.index == i }?.size ?: return null
        return unit.spanAt(listState.firstVisibleItemScrollOffset, height)
    }
    val currentBook by remember { derivedStateOf { rowAtTop()?.first?.ctx?.book?.id } }
    val cur = secs.firstOrNull { it.ctx.book.id == currentBook } ?: secs.firstOrNull { it.ctx.book.id == openCtx.book.id } ?: secs.first()
    val ctx = cur.ctx
    val bookRef = ctx.book.ref
    val title = if (ctx.work.bookCount > 1) "${ctx.work.title} · ${ctx.book.label}" else ctx.work.title
    LaunchedEffect(ctx.book.id) {
        onCurrent(ctx.book.id)
        prefs.saveLastRead(workKey, bookRef, title)
    }
    LaunchedEffect(listState, placed) {
        if (!placed) return@LaunchedEffect
        snapshotFlow { rowAtTop(measured = true) }
            .distinctUntilChanged { a, b -> a?.second === b?.second }
            .collect { top ->
                val (sec, r) = top ?: return@collect
                val c = sec.ctx
                anchor = c.book.id to r.ref
                prefs.savePosition(workKey, c.book.ref, r.ref)
                vm.readingSpot = ReadingSpot(workKey, c.work.title, c.book.ref, c.book.label, r.ref)
            }
    }
    // When the list changes under the reader (a chapter loaded above joins the top paragraph), stay on the same passage.
    LaunchedEffect(items) {
        if (!placed) return@LaunchedEffect
        androidx.compose.runtime.withFrameNanos { }
        val (book, ref) = anchor
        val top = itemsNow.getOrNull(listState.firstVisibleItemIndex)
        val ok = top?.unit?.rows?.any { r -> r.ref == ref && top.sectionOf(r).ctx.book.id == book } == true
        if (!ok) scrollToAnchor(book, ref)
    }
    // Load the previous / next chapter when the reader nears the top / end of what is loaded.
    val nearTop by remember { derivedStateOf { listState.firstVisibleItemIndex < 4 } }
    val nearEnd by remember {
        derivedStateOf {
            val l = listState.layoutInfo
            (l.visibleItemsInfo.lastOrNull()?.index ?: 0) >= l.totalItemsCount - 5
        }
    }
    LaunchedEffect(nearTop, secs, placed) {
        if (placed && nearTop) secs.first().ctx.prevBookId?.let { if (it !in books) books.add(0, it) }
    }
    LaunchedEffect(nearEnd, secs, placed) {
        if (placed && nearEnd) secs.last().ctx.nextBookId?.let { if (it !in books) books.add(it) }
    }

    // The scripts of the main and second texts, from the text itself, for the sizes saved per script.
    // The second text is the other version, or else your translations (English or Koine).
    val first = secs.first()
    val mainScript = remember(first, primary) {
        Scripts.scriptOf(first.byVersion[primary.id].orEmpty().take(5).joinToString(" ") { it.text })
    }
    val secondScript = remember(first, parallel, hidden) {
        parallel.firstOrNull()?.let { v -> Scripts.scriptOf(first.byVersion[v.id].orEmpty().take(5).joinToString(" ") { it.text }) }
            ?: Scripts.scriptOf(first.mine.filter { it.rendering.code !in hidden }.take(5).joinToString(" ") { it.text })
    }
    LaunchedEffect(mainScript, secondScript) { onScripts(mainScript, secondScript) }

    // Without chapter headings, a chapter's first passage shows its chapter: "3:1".
    fun refLabel(sec: Section, r: AlignedRow): String {
        val num = r.ref.substringAfterLast('.').substringAfterLast(':')
        val first = !breaks && sec.ctx.work.bookCount > 1 && sec.rows.firstOrNull() === r && ':' !in r.ref && '.' !in r.ref
        return if (first) "${sec.ctx.book.ref ?: sec.ctx.book.label}:$num" else if (paragraphs) num else r.ref
    }

    // Your saved translations of the chapters loaded, and which of them are in the text.
    val saved = remember(secs) { secs.flatMap { it.mine }.map { it.rendering }.distinct().sorted() }
    fun isShown(r: Rendering) = showMine && r.code !in hidden
    fun show(r: Rendering, on: Boolean) {
        val others = saved.filter { it != r }
        if (on) {
            // Coming from another second text, only the one asked for; else beside those already there.
            hide(if (showMine) hidden - r.code else hidden + others.map { it.code } - r.code)
            if (!showMine) setLayers(layers.copy(parallel = emptyList(), showMine = true))
        } else {
            hide(hidden + r.code)
            // The last one off: the second text is the usual one again.
            if (others.none { it.code !in hidden }) setLayers(defaultLayers(versions).let { d ->
                layers.copy(parallel = d.parallel - layers.primary, showMine = false) })
        }
    }

    val rows = cur.rows
    val mineByRef = cur.mineByRef
    val chapterSource = cur.byVersion[sourceVersion.id]
    fun visibleRowIndex(): Int = visibleItem()?.takeIf { it.section === cur }?.unit?.start ?: 0

    fun toggleBookmark(s: Section, row: AlignedRow, add: Boolean = row.ref !in s.marked) {
        scope.launch {
            if (add) {
                val snippet = (row.cells[primary.id] ?: row.cells.values.firstOrNull())?.text.orEmpty()
                bookmarks.add(Bookmark(workKey, s.ctx.book.ref, row.ref, s.ctx.work.title, s.ctx.book.label, snippet, "",
                    System.currentTimeMillis()))
            } else {
                bookmarks.remove(workKey, s.ctx.book.ref, row.ref)
            }
        }
    }

    var passageTarget by remember { mutableStateOf<PassageTarget?>(null) }
    var aiTarget by remember { mutableStateOf<AiTarget?>(null) }
    // A word tapped or clicked in the text: its quick gloss, from the lexicons and the parsing download (no AI).
    var tapped by remember { mutableStateOf<WordTap?>(null) }
    var ankiFor by remember { mutableStateOf<AnkiDraft?>(null) }
    val gloss by produceState<WordGloss?>(null, tapped, vm.lexicon) {
        value = null
        val w = tapped?.word ?: return@produceState
        val lx = vm.lexicon ?: return@produceState
        val g = withContext(Dispatchers.IO) { lx.gloss(w) }
        value = g
        // Greek and Latin: Logeion's own short definition when online (what the site shows above LSJ / Lewis & Short)
        if (tapped?.version?.language in setOf("grc", "lat") && g.lines.isNotEmpty()) {
            val better = g.lines.map { l -> LogeionGloss.get(l.lemma)?.let { l.copy(meaning = it, source = "Logeion") } ?: l }
            if (better != g.lines) value = g.copy(lines = better)
        }
    }
    var ask by remember { mutableStateOf<ChapterAsk?>(null) }
    var showPick by remember { mutableStateOf(false) }
    var deletePick by remember { mutableStateOf(false) }
    var deleteAsk by remember { mutableStateOf<Rendering?>(null) }

    fun aids(s: Section): List<Pair<String, Map<String, String>>> =
        shown.filter { it != sourceVersion && (it.isEnglish || it.kind == "ancient") }
            .mapNotNull { v -> s.byVersion[v.id]?.let { ps -> v.label to ps.associate { it.ref to it.text } } }

    fun job(s: Section, rendering: Rendering, passages: List<Pair<String, String>>) = TranslationJob(
        workKey = workKey, workTitle = s.ctx.work.title, bookRef = s.ctx.book.ref, bookLabel = s.ctx.book.label,
        source = sourceVersion, passages = passages, aids = aids(s), rendering = rendering,
    )

    fun translateChapter(rendering: Rendering, passages: List<Passage>) {
        hide(hidden - rendering.code)     // what you have just asked for is shown
        vm.translator.start(job(cur, rendering, passages.map { it.ref to it.text }))
    }

    // Requests from the overflow menu: about the chapter on screen.
    val request by chapterRequests
    LaunchedEffect(request) {
        val (action, code) = request ?: return@LaunchedEffect
        chapterRequests.value = null
        if (action == "bookmark") {
            // The passage at the top of the screen, also inside a long paragraph (not the paragraph's first verse).
            rowAtTop()?.let { (sec, r) -> toggleBookmark(sec, r, add = true) }
            return@LaunchedEffect
        }
        if (action == "scrolls") {
            stripOf = cur
            return@LaunchedEffect
        }
        if (action == "greekbible" || action == "rcv") {
            val (sec, r) = rowAtTop() ?: return@LaunchedEffect
            openBibleApp(library, action, sec.ctx.work.key, sec.ctx.book.ref, r.ref)
            return@LaunchedEffect
        }
        when (action) {
            "translate" -> {
                val src = chapterSource.orEmpty()
                val kind = Rendering.of(code) ?: return@LaunchedEffect
                val here = cur.mine.map { it.rendering } + vm.translator.running(workKey, bookRef)
                // Complete the fullest translation of this kind, not a second one of a single passage.
                val part = here.filter { it.kind == kind }.groupingBy { it }.eachCount().entries
                    .maxWithOrNull(compareBy({ it.value }, { -it.key.n }))?.key ?: kind
                ask = ChapterAsk(part, src.count { mineByRef[it.ref]?.get(part) == null }, src.size, kind.free(here))
            }
            "show" -> showPick = true
            "delete" -> deletePick = true
        }
    }

    // What surrounds a word or selection: the open footnote, or else the passages on screen.
    fun contextOf(text: String): String = openNotes?.notes?.joinToString("\n") { it.text }?.take(5000)
        ?: contextAround(rows, primary.id, text, visibleRowIndex())
    fun languageOf(text: String): String = openNotes?.notes?.first()?.languageName ?: guessLanguage(text, shown)
    // [note]: the footnote the words are in, when they are in the footnotes' half of the split screen.
    fun refRequest(text: String, note: Note? = null) = ReferenceRequest(
        query = text,
        context = note?.text?.take(5000) ?: contextOf(text),
        source = title,
        language = note?.languageName ?: languageOf(text),
    )
    fun selectionAi(action: AiAction, text: String, note: Note? = null) {
        // Parse: the parsing download answers without AI when it knows every word (up to three) of the selection.
        val words = Parsing.words(text, max = 4)
        val known = action == AiAction.Parse && words.size in 1..3 &&
            vm.lexicon?.parse(text)?.size == words.size
        if (known) {
            vm.pendingReference = refRequest(text, note)
            openNotes = null
            onOpenReference()
        } else {
            aiTarget = AiTarget(
                action = action,
                selection = text,
                context = note?.text?.take(5000) ?: contextOf(text),
                source = title,
                language = note?.languageName ?: languageOf(text),
            )
            openNotes = null
        }
    }
    val onSelectionAi = { action: AiAction, text: String -> selectionAi(action, text) }
    // Whether there is Greek to select: a Greek version, your own Koine translations, or Greek quoted in another text.
    fun greekShown(): Boolean = shown.any { it.language == "grc" } ||
        showMine && secs.any { s -> s.mineByRef.values.any { m -> m.keys.any { it.target == Target.Koine && isShown(it) } } } ||
        rows.any { r -> shown.any { v -> r.cells[v.id]?.let { AiAction.Simplify.suits(it.text) } == true } }
    val onSelectionReference = { text: String ->
        vm.pendingReference = refRequest(text)
        openNotes = null
        onOpenReference()
    }

    // Text copied from the reader ends with its reference: author, work, passages and version.
    val reference by androidx.compose.runtime.rememberUpdatedState { marks: List<String> ->
        referenceFor(secs, marks, following?.siglum)
    }
    val citing = remember(clipboard) { CitingClipboard(clipboard) { reference(it) } }

    // Highlights: the passages on screen, by the marks their texts carry, and what is highlighted in them.
    val highlightStore = vm.highlights
    var editing by remember { mutableStateOf<String?>(null) }
    var justMade by remember { mutableStateOf(false) }
    var notice by remember { mutableStateOf<Notice?>(null) }
    val highlightLines = remember(secs, scrollLayer, following?.key, primary.id, shownIds, showMine) {
        highlightLines(secs, shown, showMine, primary, scrollLayer, following?.key)
    }
    val highlighted = highlightStore.current.all.filter { it.work == workKey && highlightStore.isShown(it) }
    val highlightLayer = remember(highlightLines, highlighted, editing) {
        HighlightLayer(highlightLines, highlighted, editing) { justMade = false; editing = it }
    }
    val selectionHighlights = SelectionHighlights(
        add = { sel ->
            val had = highlightStore.current
            val h = highlightLayer.add(sel, highlightStore, workKey) { marks -> referenceFor(secs, marks, following?.siglum) }
            tapped = null
            if (h == null) notice = Notice("Select words of the text to highlight.") else {
                notice = null
                justMade = had.highlight(h.id) == null && h.groups.isEmpty()
                editing = h.id
            }
        },
        touching = { highlightLayer.touching(it) },
        edit = { justMade = false; editing = it.id },
    )

    val wordPopup: @Composable () -> Unit = {
        tapped?.let { tap ->
            val w = tap.word
            val rect = tap.rect
            val gap = with(androidx.compose.ui.platform.LocalDensity.current) { 6.dp.roundToPx() }
            androidx.compose.ui.window.Popup(
                popupPositionProvider = remember(rect) { NextToWord(rect, gap) },
                onDismissRequest = { tapped = null },
                properties = androidx.compose.ui.window.PopupProperties(focusable = false, dismissOnClickOutside = true),
            ) {
                GlossCard(
                    word = w,
                    gloss = gloss,
                    hasLexicon = vm.lexicon != null,
                    onMore = { vm.pendingReference = refRequest(w, tap.note); tapped = null; openNotes = null; onOpenReference() },
                    onAnki = gloss?.let { g ->
                        {
                            val sec = tap.row?.let { r -> items.firstOrNull { it.unit?.rows?.any { x -> x === r } == true }?.sectionOf(r) }
                            ankiFor = AnkiDraft.of(tap.word, g, tap.context, tap.version, sec?.let { s -> tap.row?.let { r -> placeLabel(s, r) } })
                            tapped = null
                        }
                    },
                    onClose = { tapped = null },
                    highlight = {
                        tap.highlight?.let { highlightStore.current.highlight(it) }?.let { h ->
                            HighlightLink(h, highlightStore.current.groupsOf(h)) { tapped = null; justMade = false; editing = h.id }
                        }
                    },
                )
            }
        }
    }

    Column(Modifier.fillMaxSize().padding(top = padding.calculateTopPadding())) {
        val jobs = jobPrefix(workKey, bookRef)
        vm.translator.states.filterKeys { it.startsWith(jobs) }.forEach { (key, st) ->
            Rendering.of(key.removePrefix(jobs))?.let { t ->
                JobBar(
                    label = "${t.label}: ${st.done} of ${st.total} passages",
                    progress = if (st.total == 0) 0f else st.done.toFloat() / st.total,
                    running = st.running,
                    error = st.error,
                    onStop = { vm.translator.cancel(key) },
                    onDismiss = { vm.translator.dismiss(key) },
                    onShow = if (isShown(t) || t !in saved) null else ({ show(t, true) }),
                )
            }
        }
        following?.let { s -> ScrollBanner(s, onCard = { cardOf = s }, onClose = { vm.followScroll = null }) }
        // In split screen a mark opens its notes in the Footnotes tab, not over the text.
        val marks = remember(noteLayer, noteList) {
            if (noteList == null) noteLayer else noteLayer?.let { l -> NoteLayer(l.notes) { r, _ -> noteAt = r; setSplitNotes(true) } }
        }
        CompositionLocalProvider(LocalWordTap provides { t: WordTap -> tapped = t; editing = null }, LocalScrollLayer provides scrollLayer,
            LocalNoteLayer provides marks, LocalHighlightLayer provides highlightLayer) {
        CompositionLocalProvider(LocalClipboardManager provides citing) {
            val listPadding = { bottom: Boolean ->
                PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp,
                    bottom = (if (bottom) padding.calculateBottomPadding() else 0.dp) + 24.dp)
            }
            @Composable
            fun Pane(state: androidx.compose.foundation.lazy.LazyListState, upper: Boolean, bottom: Boolean, modifier: Modifier) {
                // The size (weight) goes on a plain Box: on the Mac, SelectionContainer wraps its content in a
                // context-menu area of its own, so a weight given to it never reaches the Row or Column.
                // The selection menu goes inside each pane: the footnotes' half has its own, and on the Mac nested ones add up.
                ReaderSelectionMenu(onAiAction = onSelectionAi, onReference = onSelectionReference, hasGreek = ::greekShown,
                    highlights = selectionHighlights) {
                val watch = remember(lead, state) { lead.watch(state) }
                androidx.compose.foundation.layout.Box(modifier.nestedScroll(watch)) { SelectionContainer(Modifier.fillMaxSize()) {
                    LazyColumn(state = state, modifier = Modifier.fillMaxSize(), contentPadding = listPadding(bottom)) {
                        items(items, key = { it.key }) { item ->
                            val s = item.section
                            val u = item.unit
                            if (u == null) {
                                ChapterHeading(s.ctx.book.label, first = s === secs.first())
                                return@items
                            }
                            val mineFor: (AlignedRow) -> Map<Rendering, SavedTranslation> =
                                { r -> if (showMine) item.sectionOf(r).mineByRef[r.ref].orEmpty().filterKeys { it.code !in hidden } else emptyMap() }
                            val noMine: (AlignedRow) -> Map<Rendering, SavedTranslation> = { emptyMap() }
                            // Single view: everything in one list. Split: the main text above; the rest below.
                            val main = if (!split || upper) primary else null
                            val others = if (!split) parallel else if (upper) emptyList() else parallel
                            val withMine = !split || !upper
                            if (paragraphs) {
                                ParaBlock(u, main, others, if (withMine) mineFor else noMine, fontSize, secondSize,
                                    { r -> r.ref in item.sectionOf(r).marked }, numbers, { r -> refLabel(item.sectionOf(r), r) }, places = !split || upper,
                                    onRef = { r -> passageTarget = PassageTarget(r, item.sectionOf(r)) })
                            } else if (u.rows.size > 1) {
                                RunBlock(u, main, others, if (withMine) mineFor else noMine, fontSize, secondSize,
                                    { r -> r.ref in s.marked }, { r -> refLabel(s, r) }, places = !split || upper,
                                    onRef = { r -> passageTarget = PassageTarget(r, s) })
                            } else {
                                val row = u.rows.first()
                                RowBlock(
                                    row = row,
                                    primary = main,
                                    parallel = others,
                                    mine = if (withMine) mineFor(row) else emptyMap(),
                                    fontSize = fontSize,
                                    secondSize = secondSize,
                                    bookmarked = row.ref in s.marked,
                                    refLabel = refLabel(s, row),
                                    onRef = { passageTarget = PassageTarget(row, s) },
                                )
                            }
                            if (!split || upper) u.rows.forEach { r -> figures[r]?.forEach { FigureBlock(it) } }
                        }
                        item(key = "end") { Spacer(Modifier.heightIn(min = 120.dp)) }
                    }
                } }
                }
            }
            if (!split) {
                Pane(listState, upper = true, bottom = true, modifier = Modifier.weight(1f))
            } else {
                if (!notesTab) SyncScroll(lead, lowerState, items)
                else if (noteList != null) NotesFollow(notesState, noteList, noteAt, { noteAt = null }, ::spanAtTop)
                var ratio by remember { mutableFloatStateOf(prefs.splitRatio) }
                androidx.compose.foundation.layout.BoxWithConstraints(Modifier.weight(1f)) {
                    // A wide window (the Mac, a tablet in landscape) puts the two texts side by side;
                    // a narrow one stacks them, as on the phone.
                    val wide = maxWidth >= 720.dp && maxWidth > maxHeight * 0.9f
                    val total = (if (wide) constraints.maxWidth else constraints.maxHeight).toFloat().coerceAtLeast(1f)
                    @Composable
                    fun Lower(outer: Modifier) = Column(outer) {
                        val m = Modifier.weight(1f).fillMaxWidth()
                        val others = versions.filter { it != primary }
                        SplitTabs(buildList {
                            if (hasNotes) add(SplitTab("Footnotes", notesTab) { setSplitNotes(true) })
                            // Only those with text for what is on screen: the others come back where they have some.
                            others.filter { v -> v in parallel || present?.contains(v.id) != false }.forEach { v -> add(SplitTab(versionTab(v, others), !notesTab && v in parallel) {
                                setSplitNotes(false)
                                (parallel.firstOrNull()?.key)?.let { k -> lastChosen.remove(k); lastChosen.add(k) }
                                setLayers(layers.copy(parallel = listOf(v.key), showMine = false))
                            }) }
                            if (saved.isNotEmpty() || showMine) add(SplitTab("My translations", !notesTab && showMine) {
                                setSplitNotes(false)
                                if (saved.all { it.code in hidden }) hide(hidden - saved.map { it.code }.toSet())
                                setLayers(layers.copy(parallel = emptyList(), showMine = true))
                            })
                        })
                        if (missing != null && !notesTab) Text("${versionTab(missing, others)} has no text here. It comes back where it has.",
                            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
                            modifier = Modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp))
                        if (notesTab) {
                            if (noteList != null) NotesPane(
                                noteList, notesState, secondSize, PaddingValues(start = 16.dp, end = 16.dp, bottom = padding.calculateBottomPadding() + 24.dp),
                                onAiAction = ::selectionAi,
                                onReference = { text, note -> vm.pendingReference = refRequest(text, note); onOpenReference() },
                                onPlace = { book, ref -> scope.launch { scrollToAnchor(book, ref) } },
                                modifier = m,
                            )
                        } else if (missing != null && parallel.isEmpty()) {
                            Text("No other version has text here.", color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = m.padding(16.dp))
                        } else if (parallel.isEmpty() && !showMine) {
                            Column(m.padding(16.dp)) {
                                Text("Choose the second text in Versions… (⋮ menu).",
                                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                                TextButton(onClick = { setShowLayers(true) }) { Text("Versions…") }
                            }
                        } else {
                            Pane(lowerState, upper = false, bottom = true, modifier = m)
                        }
                    }
                    val drag = { d: Float -> ratio = (ratio + d / total).coerceIn(0.2f, 0.8f) }
                    if (wide) {
                        androidx.compose.foundation.layout.Row(Modifier.fillMaxSize()) {
                            Pane(listState, upper = true, bottom = true, modifier = Modifier.weight(ratio).fillMaxSize())
                            SplitHandle(vertical = true, onDrag = drag, onDragEnd = { prefs.splitRatio = ratio })
                            Lower(Modifier.weight(1f - ratio).fillMaxSize())
                        }
                    } else {
                        Column(Modifier.fillMaxSize()) {
                            Pane(listState, upper = true, bottom = false, modifier = Modifier.weight(ratio).fillMaxWidth())
                            SplitHandle(vertical = false, onDrag = drag, onDragEnd = { prefs.splitRatio = ratio })
                            Lower(Modifier.weight(1f - ratio).fillMaxWidth())
                        }
                    }
                }
            }
        }
        }
        val below = PaddingValues(bottom = padding.calculateBottomPadding())
        editing?.let { highlightStore.current.highlight(it) }?.let { h ->
            HighlightPanel(h, justMade, highlightStore, below, onDone = { editing = null }, onRemove = {
                editing = null
                highlightStore.remove(h)
                notice = Notice("Highlight removed") { highlightStore.put(h) }
            })
        } ?: notice?.let { NoticeBar(it, below) { notice = null } }
        if (openNotes == null) wordPopup()
    }
    openNotes?.let { o ->
        CompositionLocalProvider(LocalWordTap provides { t: WordTap -> tapped = t }) {
            NotesSheet(o, fontSize, onSelectionAi, onSelectionReference, onDismiss = { tapped = null; openNotes = null }, popup = wordPopup)
        }
    }
    if (scrollDb != null) {
        compareAt?.let { (book, ch, v) ->
            ScrollCompareSheet(scrollDb, library, book, ch, v, size = (fontSize * 0.9f).coerceIn(16f, 30f), onScroll = { cardOf = it },
                onChapter = { compareAt = null; stripOf = secs.firstOrNull { it.ctx.book.ref == ch.toString() } ?: cur },
                onDismiss = { compareAt = null })
        }
        stripOf?.let { s ->
            val at = scrollChapter(workKey, s.ctx.book.ref)
            if (at != null) ScrollChapterSheet(scrollDb, "${s.ctx.work.title} ${at.second}", at.first, at.second,
                verseCount = s.byVersion[sourceVersion.id].orEmpty().maxOfOrNull { it.ref.toIntOrNull() ?: 0 } ?: 0,
                onVerse = { v -> stripOf = null; compareAt = Triple(at.first, at.second, v) },
                onScroll = { cardOf = it }, onDismiss = { stripOf = null })
        }
        cardOf?.let { s ->
            val here = rememberQuery(s.id, ctx.book.id) {
                scrollChapter(workKey, ctx.book.ref)?.let { (b, c) -> scrollDb.chapterOf(s.id, b, c).isNotEmpty() }
            } == true
            val own = rememberQuery(s.id) { library.workByKey("dss.${s.key}")?.key }
            ScrollCard(scrollDb, library, s, hasHere = here, onRead = { at ->
                cardOf = null; compareAt = null; stripOf = null
                vm.followScroll = s.key
                if (at != null) vm.pendingLink = DeepLink("bible.${at.first}", at.second.toString(), at.third.toString(), inApp = true)
            }, onTranscription = own?.let { k ->
                { cardOf = null; compareAt = null; stripOf = null; vm.pendingLink = DeepLink(k, null, null, inApp = true) }
            }, onDismiss = { cardOf = null })
        }
    }
    ankiFor?.let { AnkiDialog(it, vm.ai) { ankiFor = null } }
    if (showLayers) {
        LayersSheet(
            versions = versions,
            layers = layers,
            onChange = {
                // Turned on here with every one of them off: show them all rather than nothing.
                if (it.showMine && !layers.showMine && saved.all { r -> r.code in hidden }) hide(hidden - saved.map { r -> r.code }.toSet())
                if (it.parallel != layers.parallel || it.showMine != layers.showMine) setSplitNotes(false)
                setLayers(it)
            },
            onDismiss = { setShowLayers(false) },
        )
    }

    passageTarget?.let { t ->
        val s = t.section
        val ctx = s.ctx
        val bookRef = ctx.book.ref
        val mineByRef = s.mineByRef
        val chapterSource = s.byVersion[sourceVersion.id]
        val xrefs = rememberQuery(library, ctx.book.id, t.row.ref) { library.crossRefs(ctx.book.id, t.row.ref) }
        PassageSheet(
            row = t.row,
            crossRefs = xrefs.orEmpty(),
            mapUrl = rememberQuery(library, ctx.book.id, t.row.ref) { GoTo.mapLink(library, ctx.work.key, ctx.book.ref, t.row.ref) },
            onOpenMap = { url -> Platform.openExternal(url, "Ancient Maps") },
            bibleApps = rememberQuery(library, ctx.book.id, t.row.ref) {
                GoTo.englishRef(library, ctx.work.key, ctx.book.ref, t.row.ref) != null
            } == true,
            onOpenBibleApp = { app -> openBibleApp(library, app, ctx.work.key, ctx.book.ref, t.row.ref) },
            onOpenRef = { x ->
                passageTarget = null
                vm.pendingLink = DeepLink(x.workKey, x.bookRef, x.ref, inApp = true)
            },
            versions = shown,
            mine = mineByRef[t.row.ref].orEmpty(),
            source = sourceVersion,
            sourceText = t.row.cells[sourceVersion.id]?.text ?: chapterSource?.firstOrNull { it.ref == t.row.ref }?.text,
            hasKey = vm.ai.hasKey,
            onTranslate = { kind, text ->
                val j = job(s, kind, listOf(t.row.ref to text))
                AiClient(vm.ai.apiKey, vm.ai.model).translate(
                    TranslateRequest("${j.workTitle}, ${j.bookLabel}", j.source.languageName, j.source.label,
                        j.passages, j.aids, kind.target, kind.style, vm.ai.divineName),
                ).values.firstOrNull()?.also { out ->
                    // Beside what is saved, never over it; nor under a chapter translation that is still running.
                    val taken = store.forBook(workKey, bookRef).filter { it.ref == t.row.ref }.map { it.rendering } +
                        vm.translator.running(workKey, bookRef)
                    val rendering = kind.free(taken)
                    withContext(Dispatchers.Main) { hide(hidden - rendering.code) }
                    store.save(listOf(SavedTranslation(workKey, bookRef, t.row.ref, rendering, out, sourceVersion.key,
                        vm.ai.model, System.currentTimeMillis(), ctx.work.title, ctx.book.label)))
                } ?: throw IllegalStateException("The model returned no translation.")
            },
            onDelete = { r -> scope.launch { store.delete(workKey, bookRef, r, t.row.ref) } },
            onSaveEdit = { rendering, text ->
                val old = mineByRef[t.row.ref]?.get(rendering)
                val by = when {
                    old == null -> "written by you"
                    old.model == "written by you" || old.model.endsWith("edited by you") -> old.model
                    else -> "${old.model}, edited by you"
                }
                if (old == null) hide(hidden - rendering.code)
                scope.launch {
                    store.save(listOf(SavedTranslation(workKey, bookRef, t.row.ref, rendering, text, old?.sourceVersion ?: sourceVersion.key,
                        by, System.currentTimeMillis(), ctx.work.title, ctx.book.label)))
                }
            },
            clipboard = citing,
            bookmarked = t.row.ref in s.marked,
            onToggleBookmark = { toggleBookmark(s, t.row) },
            onOpenSettings = { passageTarget = null; onOpenSettings() },
            onDismiss = { passageTarget = null },
        )
    }

    aiTarget?.let { target ->
        AiSheet(
            target = target,
            settings = vm.ai,
            onDismiss = { aiTarget = null },
            onOpenSettings = { aiTarget = null; onOpenSettings() },
            onContinueInChat = { seed -> aiTarget = null; vm.startChat(seed); onOpenChat() },
        )
    }

    ask?.let { a ->
        val src = chapterSource.orEmpty()
        val chars = src.sumOf { it.text.length }
        AppDialog(
            onDismissRequest = { ask = null },
            title = { Text("Translate into ${a.part.kind.label}?") },
            text = {
                Text(
                    if (!vm.ai.hasKey) "Add your Anthropic API key in Settings first."
                    else "From ${sourceVersion.label}: ${a.total} passages (about ${formatCount(chars)} characters). " +
                        (if (a.missing < a.total) "${a.total - a.missing} already have a saved translation of this kind, which is kept. " else "") +
                        "Uses ${vm.ai.model}, billed to your API key. You can leave the reader while it works.",
                )
            },
            confirmButton = {
                if (!vm.ai.hasKey) {
                    TextButton(onClick = { ask = null; onOpenSettings() }) { Text("Open Settings") }
                } else if (a.missing > 0) {
                    TextButton(onClick = {
                        ask = null
                        translateChapter(a.part, src.filter { mineByRef[it.ref]?.get(a.part) == null })
                    }) { Text(if (a.missing < a.total) "Translate ${a.missing} missing" else "Translate") }
                } else {
                    TextButton(onClick = {
                        ask = null
                        translateChapter(a.another, src)
                    }) { Text("Make another") }
                }
            },
            dismissButton = {
                if (vm.ai.hasKey && a.missing in 1 until a.total) {
                    TextButton(onClick = {
                        ask = null
                        translateChapter(a.another, src)
                    }) { Text("Make another") }
                }
                TextButton(onClick = { ask = null }) { Text("Cancel") }
            },
        )
    }

    if (showPick) {
        AppDialog(
            onDismissRequest = { showPick = false },
            title = { Text("Show my translations") },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    if (saved.isEmpty()) Text("There is no saved translation here yet.")
                    saved.forEach { r ->
                        Row(
                            Modifier
                                .fillMaxWidth()
                                .toggleable(value = isShown(r), role = Role.Checkbox, onValueChange = { show(r, it) })
                                .padding(vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Checkbox(checked = isShown(r), onCheckedChange = null)
                            Text(r.label, Modifier.padding(start = 12.dp))
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { showPick = false }) { Text("Done") } },
        )
    }

    if (deletePick) {
        AppDialog(
            onDismissRequest = { deletePick = false },
            title = { Text("Delete a saved translation") },
            text = {
                Column {
                    val counts = cur.mine.groupingBy { it.rendering }.eachCount().toSortedMap()
                    if (counts.isEmpty()) Text("There is no saved translation of ${cur.ctx.book.label}.")
                    counts.forEach { (r, n) ->
                        TextButton(onClick = { deletePick = false; deleteAsk = r }) { Text("${r.label} · $n passage${if (n == 1) "" else "s"}") }
                    }
                }
            },
            confirmButton = {},
            dismissButton = { TextButton(onClick = { deletePick = false }) { Text("Cancel") } },
        )
    }

    deleteAsk?.let { t ->
        val n = cur.mine.count { it.rendering == t }
        AppDialog(
            onDismissRequest = { deleteAsk = null },
            title = { Text("Delete your translation (${t.label})?") },
            text = { Text("$n saved passage${if (n == 1) "" else "s"} will be deleted.") },
            confirmButton = {
                TextButton(enabled = n > 0, onClick = {
                    deleteAsk = null
                    scope.launch { store.delete(workKey, bookRef, t) }
                }) { Text("Delete") }
            },
            dismissButton = { TextButton(onClick = { deleteAsk = null }) { Text("Cancel") } },
        )
    }
}

/**
 * Default: the first (original-language) version, with the first English one beside it.
 * Generated scripts (Avestan, cuneiform) also show the romanized text they are generated from.
 * A text written in English (the Book of Mormon) stands alone: its early texts are there to choose.
 */
internal fun defaultLayers(versions: List<Version>): ReadingPrefs.Layers {
    val primary = versions.firstOrNull()
    val translit = if (primary != null && primary.key in app.anereader.data.Scripts.GENERATED_KEYS)
        versions.firstOrNull { it != primary && it.kind == "original" && it.key !in app.anereader.data.Scripts.GENERATED_KEYS } else null
    val english = if (primary?.kind == "original" && primary.isEnglish) null else versions.firstOrNull { it.isEnglish && it != primary }
    val second = english ?: translit
    return ReadingPrefs.Layers(primary?.key ?: "", listOfNotNull(second?.key), showMine = second == null)
}

/** Which shown version a selection most likely came from, by script. */
private fun guessLanguage(text: String, shown: List<Version>): String {
    fun script(s: String): Character.UnicodeScript? = s.firstOrNull { it.isLetter() }?.let { Character.UnicodeScript.of(it.code) }
    val sel = script(text)
    val hit = shown.firstOrNull { v -> !v.isEnglish && v.rtl == (sel == Character.UnicodeScript.HEBREW || sel == Character.UnicodeScript.SYRIAC) &&
        (sel != Character.UnicodeScript.GREEK || v.language == "grc") && (sel != Character.UnicodeScript.LATIN || v.language !in setOf("hbo", "arc", "syc", "grc")) }
    // Greek on a page with no Greek version: a Koine translation of your own, or a quotation.
    if (hit == null && sel == Character.UnicodeScript.GREEK) return "Greek"
    return (hit ?: shown.firstOrNull())?.languageName ?: "the original language"
}

/** The rows around a selection, in the main version, for the AI to read it in context. */
private fun contextAround(rows: List<AlignedRow>, versionId: Long, selection: String, visible: Int): String {
    val probe = selection.take(30)
    val hit = rows.indexOfFirst { r -> r.cells.values.any { probe in it.text } }
    val center = if (hit >= 0) hit else visible.coerceIn(0, (rows.size - 1).coerceAtLeast(0))
    val from = (center - 3).coerceAtLeast(0)
    val to = (center + 3).coerceAtMost(rows.size - 1)
    if (from > to) return ""
    return (from..to).joinToString("\n") { i ->
        val r = rows[i]
        val cell = r.cells[versionId] ?: r.cells.values.first()
        "[${r.ref}] ${cell.text}"
    }.take(5000)
}

/** One passage: ref, main text, then each parallel version and your translations underneath. [primary] is null in the lower pane of the split screen. */
@Composable
private fun RowBlock(
    row: AlignedRow,
    primary: Version?,
    parallel: List<Version>,
    mine: Map<Rendering, SavedTranslation>,
    fontSize: Float,
    secondSize: Float,
    bookmarked: Boolean,
    refLabel: String = row.ref,
    onRef: () -> Unit,
) {
    val main = primary?.let { row.cells[it.id] }
    Column(Modifier.fillMaxWidth().padding(bottom = (fontSize * 0.7f).dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.clickable(onClick = onRef)) {
            Text(
                refLabel,
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.padding(vertical = 2.dp),
            )
            if (bookmarked) Icon(AppIcons.Bookmark, contentDescription = "Bookmarked",
                tint = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(start = 4.dp).size(14.dp))
            val layer = LocalScrollLayer.current
            main?.let { layer?.counts?.get(it.id) }?.let { n ->
                Text("◆ $n", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.tertiary,
                    modifier = Modifier.padding(start = 6.dp).clickable(onClickLabel = "Compare $n Dead Sea Scrolls") { layer?.onMark?.invoke(row) }
                        .padding(horizontal = 8.dp, vertical = 2.dp))
            }
        }
        if (main != null && primary != null) VersionText(main, primary, fontSize, tag = null, row = row, notes = LocalNoteLayer.current)
        // In the lower pane the versions are the reading text: full size, tagged only when there are several.
        val size = secondSize
        parallel.forEach { v ->
            row.cells[v.id]?.let { VersionText(it, v, size, tag = if (primary == null && parallel.size == 1) null else versionTag(v), row = row) }
        }
        val tagColor = MaterialTheme.colorScheme.secondary
        mine.forEach { (t, m) ->
            key(t) {
                val text = buildAnnotatedString {
                    append(markedPassage(withGreekFont(m.text), copyMark(row, null, t)))
                    if (mine.size > 1) withStyle(SpanStyle(fontSize = (secondSize * 0.72f).sp, color = tagColor,
                        fontFamily = FontFamily.Default, fontStyle = FontStyle.Normal)) { append(tagText(t.short)) }
                }
                var layout by remember { mutableStateOf<androidx.compose.ui.text.TextLayoutResult?>(null) }
                Text(
                    text,
                    onTextLayout = { layout = it },
                    fontFamily = TextFont,
                    fontSize = secondSize.sp,
                    lineHeight = (secondSize * 1.45f).sp,
                    fontStyle = FontStyle.Italic,
                    color = MaterialTheme.colorScheme.tertiary,
                    modifier = Modifier.padding(top = 4.dp).highlights(text) { layout }.highlightTap(text) { layout },
                )
            }
        }
    }
}

/**
 * Passages that one version has as one and the other in several (verse layout): the main text's passages one by one,
 * then the second text's, each labelled with all the passages it covers.
 */
@Composable
private fun RunBlock(
    unit: ReadUnit,
    primary: Version?,
    parallel: List<Version>,
    mine: (AlignedRow) -> Map<Rendering, SavedTranslation>,
    fontSize: Float,
    secondSize: Float,
    isMarked: (AlignedRow) -> Boolean,
    refLabel: (AlignedRow) -> String,
    places: Boolean,
    onRef: (AlignedRow) -> Unit,
) {
    val rows = unit.rows
    fun place(text: String, r: AlignedRow) = if (!places) Modifier else
        Modifier.onPlaced { c -> unit.place(text to System.identityHashCode(r), listOf(c.positionInParent().y.toInt() to r)) }
    Column(Modifier.fillMaxWidth()) {
        if (primary != null) rows.forEach { r ->
            if (primary.id in r.cells) androidx.compose.foundation.layout.Box(place("main", r)) {
                RowBlock(r, primary, emptyList(), emptyMap(), fontSize, secondSize, isMarked(r), refLabel(r)) { onRef(r) }
            }
        }
        rows.forEachIndexed { i, r ->
            val own = mine(r)
            val has = parallel.any { it.id in r.cells }
            if (!has && own.isEmpty()) return@forEachIndexed
            val next = (i + 1 until rows.size).firstOrNull { j -> parallel.any { it.id in rows[j].cells } } ?: rows.size
            val label = if (has) rangeLabel(r.ref, refLabel(r), rows[next - 1].ref) else refLabel(r)
            androidx.compose.foundation.layout.Box(place("second", r)) {
                RowBlock(r, null, parallel, own, fontSize, secondSize, primary == null && isMarked(r), label) { onRef(r) }
            }
        }
    }
}

/** One list item: a passage, or (paragraph layout) several passages run together. [start] = index of its first row. */
internal class ReadUnit(val rows: List<AlignedRow>, val start: Int) {
    /** Where each passage begins in the item as laid out (pixels from its top), by text: the main version's, and the second's. */
    private val tops = androidx.compose.runtime.mutableStateMapOf<Any, List<Pair<Int, AlignedRow>>>()

    fun place(text: Any, at: List<Pair<Int, AlignedRow>>) {
        // Only what changed: the reader's place is worked out again whenever this is written.
        if (tops[text]?.map { it.first } != at.map { it.first }) tops[text] = at
    }

    /** The passage at [offset] pixels from the top of the item; null while it isn't laid out. */
    fun rowAt(offset: Int): AlignedRow? {
        if (rows.size == 1) return rows.first()
        val all = tops.values.flatten()
        val top = all.filter { it.first <= offset }.maxOfOrNull { it.first } ?: return if (all.isEmpty()) null else rows.first()
        return all.first { it.first == top }.second
    }

    /**
     * The passages at [offset] pixels from the top of the item, [height] pixels high, and how far through them that is
     * (0 to 1): all those up to the next one whose beginning is further down. Null while the item isn't laid out.
     */
    fun spanAt(offset: Int, height: Int): Pair<List<AlignedRow>, Float>? {
        fun part(from: Int, to: Int) = ((offset - from).toFloat() / (to - from).coerceAtLeast(1)).coerceIn(0f, 1f)
        if (rows.size == 1) return rows to part(0, height)
        // Of each text (the verse layout places its passages one by one), where its passages begin, from the top down.
        val texts = tops.entries.groupBy({ (it.key as? Pair<*, *>)?.first ?: it.key }, { it.value }).values
            .map { l -> l.flatten().sortedBy { it.first } }
        val all = texts.flatten()
        if (all.isEmpty()) return null
        val top = all.filter { it.first <= offset }.maxOfOrNull { it.first } ?: return rows.take(1) to 0f
        val text = texts.first { l -> l.any { it.first == top } }
        fun index(r: AlignedRow) = rows.indexOfFirst { it === r }
        val from = index(text.first { it.first == top }.second)
        val to = text.firstOrNull { it.first > top }?.let { index(it.second) } ?: rows.size
        if (from < 0 || to <= from) return null
        return rows.subList(from, to) to part(top, all.filter { it.first > top }.minOfOrNull { it.first } ?: height)
    }

    /** The passages between [top] and [bottom], in pixels from the top of the item; all of them while it isn't laid out. */
    fun rowsIn(top: Int, bottom: Int): List<AlignedRow> {
        if (rows.size == 1) return rows
        val all = tops.values.flatten().sortedBy { it.first }
        if (all.isEmpty()) return rows
        return all.filterIndexed { i, (y, _) ->
            y < bottom && (all.drop(i + 1).firstOrNull { it.first > y }?.first ?: Int.MAX_VALUE) > top
        }.map { it.second }
    }

    /** Where row [k] begins (0 if it isn't laid out). */
    fun offsetOf(k: Int): Int = tops.values.flatten().filter { it.second === rows[k] }.minOfOrNull { it.first } ?: 0
}

private val SENTENCE_END = Regex("""[.;·;?!׃।॥。？！۔:\u0589\u0703\u0704]['"’”»)\]]*\s*$""")

/**
 * Passages grouped into paragraphs for the paragraph layout. Where the text's paragraphs are known ([ends]: the
 * Hebrew Bible's marks) a paragraph ends there, and only very long ones are cut at a sentence end. Otherwise: a new
 * paragraph where the citation's upper level changes (1.9 -> 2.1), else after about 600 characters at the end of a
 * sentence (by the main version's text), and at the latest after about 1,400. Where [boundary] says two rows are in
 * different chapters, a new paragraph starts only at a paragraph mark (or, without marks, a sentence end).
 * A row that is [continued] never starts a paragraph: the other version's passage runs on from the row before.
 */
internal fun paragraphsOf(
    rows: List<AlignedRow>,
    mainId: Long,
    ends: ((AlignedRow) -> Boolean?)? = null,
    boundary: ((AlignedRow, AlignedRow) -> Boolean)? = null,
    continued: (AlignedRow) -> Boolean = { false },
): List<ReadUnit> {
    val out = ArrayList<ReadUnit>()
    var cur = ArrayList<AlignedRow>()
    var start = 0
    var len = 0
    var lastText = ""
    fun upper(ref: String) = ref.split('.', ':', ',').dropLast(1).joinToString(".")
    rows.forEachIndexed { i, r ->
        val text = (r.cells[mainId] ?: r.cells.values.firstOrNull())?.text.orEmpty()
        if (cur.isNotEmpty() && !continued(r)) {
            val prev = cur.last()
            val sentence = SENTENCE_END.containsMatchIn(lastText)
            val mark = ends?.invoke(prev)
            val brk = when {
                boundary?.invoke(prev, r) == true -> mark ?: sentence
                mark != null -> mark || (len >= 2400 && sentence) || len >= 3600
                else -> upper(r.ref) != upper(prev.ref) || (len >= 600 && sentence) || len >= 1400
            }
            if (brk) {
                out.add(ReadUnit(cur, start))
                cur = ArrayList(); start = i; len = 0
            }
        }
        cur.add(r)
        len += text.length
        lastText = text
    }
    if (cur.isNotEmpty()) out.add(ReadUnit(cur, start))
    return out
}

/** The verse layout: a row to each item, with the rows that are [continued] kept beside the passage they belong to. */
internal fun versesOf(rows: List<AlignedRow>, continued: (AlignedRow) -> Boolean): List<ReadUnit> {
    val out = ArrayList<ReadUnit>()
    var start = 0
    for (i in 1..rows.size) if (i == rows.size || !continued(rows[i])) {
        if (i > start) out.add(ReadUnit(rows.subList(start, i), start))
        start = i
    }
    return out
}

/** A paragraph: each shown version's passages run together, with small verse numbers you can tap. */
@Composable
private fun ParaBlock(
    unit: ReadUnit,
    primary: Version?,
    parallel: List<Version>,
    mine: (AlignedRow) -> Map<Rendering, SavedTranslation>,
    fontSize: Float,
    secondSize: Float,
    isMarked: (AlignedRow) -> Boolean,
    numbers: Boolean,
    numText: (AlignedRow) -> String,
    places: Boolean,
    onRef: (AlignedRow) -> Unit,
) {
    val numColor = MaterialTheme.colorScheme.primary
    val tagColor = MaterialTheme.colorScheme.secondary
    @Composable
    fun Flow(v: Version?, size: Float, tag: String?, italic: Boolean, own: Rendering? = null, textOf: (AlignedRow) -> String?) {
        val marks = LocalHebrewMarks.current
        // The main text may be a Dead Sea Scroll's, and carries the marks of the scrolls that have a verse.
        val layer = LocalScrollLayer.current.takeIf { v != null && v == primary }
        fun idOf(r: AlignedRow): Long? = v?.let { r.cells[it.id]?.id }
        val notes = LocalNoteLayer.current.takeIf { v != null && v == primary }
        val markColor = MaterialTheme.colorScheme.tertiary
        val parts = unit.rows.mapNotNull { r -> textOf(r)?.let { r to (layer?.texts?.get(idOf(r)) ?: withGreekFont(marks.apply(it))) } }
        if (parts.isEmpty()) return
        val starts = IntArray(parts.size)
        val text = buildAnnotatedString {
            pushStringAnnotation(CopyMarks.BLOCK, "")
            fun passage(r: AlignedRow, t: AnnotatedString) {
                val mark = copyMark(r, v, own, layer?.reads(idOf(r)) == true)
                if (mark == null) append(t) else appendPassage(t, mark)
            }
            parts.forEachIndexed { k, (r, t) ->
                if (k > 0) append(" ")
                starts[k] = length
                fun noteMark() {
                    val ns = notes?.notes?.get(idOf(r)) ?: return
                    appendNoteMark(r, ns, size, markColor, notes.onMark)
                }
                fun scrollMark() {
                    val n = layer?.counts?.get(idOf(r)) ?: return
                    withLink(LinkAnnotation.Clickable("scrolls:${r.ref}") { layer.onMark(r) }) {
                        withStyle(SpanStyle(fontSize = (size * 0.5f).sp, color = markColor, baselineShift = BaselineShift.Superscript,
                            fontFamily = FontFamily.Default)) { append("\u2009◆$n") }
                    }
                }
                if (!numbers) {
                    scrollMark()
                    passage(r, t)
                    noteMark()
                    return@forEachIndexed
                }
                val num = numText(r)
                withLink(LinkAnnotation.Clickable("ref:${r.ref}") { onRef(r) }) {
                    withStyle(SpanStyle(fontSize = (size * 0.6f).sp, color = numColor, baselineShift = BaselineShift.Superscript,
                        fontFamily = FontFamily.Default,
                        fontWeight = if (isMarked(r)) FontWeight.Bold else FontWeight.Normal)) {
                        append(if (isMarked(r)) "•$num" else num)
                    }
                }
                scrollMark()
                append("\u2009")
                passage(r, t)
                noteMark()
            }
            if (tag != null) withStyle(SpanStyle(fontSize = (size * 0.72f).sp, color = tagColor, fontFamily = FontFamily.Default, fontStyle = FontStyle.Normal)) {
                append(tagText(tag))
            }
        }
        var layout by remember { mutableStateOf<androidx.compose.ui.text.TextLayoutResult?>(null) }
        Text(
            text,
            onTextLayout = { layout = it },
            fontFamily = v?.let { fontFor(it) } ?: TextFont,
            fontSize = size.sp,
            lineHeight = (size * 1.5f).sp,
            fontStyle = if (italic) FontStyle.Italic else FontStyle.Normal,
            color = when {
                italic -> MaterialTheme.colorScheme.tertiary
                v == primary -> MaterialTheme.colorScheme.onSurface
                else -> MaterialTheme.colorScheme.onSurfaceVariant
            },
            style = TextStyle(textDirection = if (v?.rtl == true) TextDirection.Rtl else TextDirection.Content),
            modifier = Modifier.fillMaxWidth().padding(top = 4.dp).onPlaced { c ->
                val l = layout
                if (places && l != null) unit.place(own ?: v ?: 0, parts.mapIndexed { k, (r, _) ->
                    val top = c.positionInParent().y + l.getLineTop(l.getLineForOffset(starts[k].coerceAtMost(l.layoutInput.text.length)))
                    (if (k == 0 && v == primary) 0 else top.toInt()) to r
                })
            }.highlights(text) { layout }.let { m -> if (v != null && !v.isEnglish) m.wordTap(text, v, { off ->
                val k = (starts.indexOfLast { it <= off }).coerceAtLeast(0)
                parts[k].first to parts[k].second.text
            }) { layout } else m.highlightTap(text) { layout } },
        )
    }
    Column(Modifier.fillMaxWidth().padding(bottom = (fontSize * 0.9f).dp)) {
        if (primary != null) Flow(primary, fontSize, null, false) { r -> r.cells[primary.id]?.text }
        val size = secondSize
        parallel.forEach { v ->
            Flow(v, size, if (primary == null && parallel.size == 1) null else versionTag(v), false) { r -> r.cells[v.id]?.text }
        }
        val own = unit.rows.flatMap { mine(it).keys }.distinct().sorted()
        own.forEach { t -> key(t) { Flow(null, secondSize, if (own.size > 1) t.short else null, true, t) { r -> mine(r)[t]?.text } } }
    }
}

/** Which half of the split screen was last scrolled by hand; the main text to begin with. */
private class SplitLead(val main: androidx.compose.foundation.lazy.LazyListState) {
    var list = main

    /** Notices when [state]'s list is scrolled by hand: moves made by the app, and by a new layout, don't pass here. */
    fun watch(state: androidx.compose.foundation.lazy.LazyListState) = object : androidx.compose.ui.input.nestedscroll.NestedScrollConnection {
        override fun onPostScroll(
            consumed: androidx.compose.ui.geometry.Offset,
            available: androidx.compose.ui.geometry.Offset,
            source: androidx.compose.ui.input.nestedscroll.NestedScrollSource,
        ): androidx.compose.ui.geometry.Offset {
            if (consumed.y != 0f) list = state
            return androidx.compose.ui.geometry.Offset.Zero
        }
    }
}

/**
 * Keeps two lists on the same passage, as in Global Bible Tools: whichever one is moved by hand (a drag, a fling,
 * a mouse wheel or trackpad) leads, and the other is scrolled to the same item at the same fraction of its height.
 * A list that moves because its text changed, or is too short to follow all the way, doesn't pull the other along.
 */
@Composable
private fun SyncScroll(lead: SplitLead, b: androidx.compose.foundation.lazy.LazyListState, content: Any) {
    val a = lead.main
    LaunchedEffect(a, b, content) {
        // Coming from another tab, or with new content, [b] has to catch up with the main text, once it is laid out.
        lead.list = a
        androidx.compose.runtime.withFrameNanos { }
        match(a, b)
        launch { follow(a, b, lead) }
        launch { follow(b, a, lead) }
    }
}

private suspend fun follow(
    from: androidx.compose.foundation.lazy.LazyListState,
    to: androidx.compose.foundation.lazy.LazyListState,
    lead: SplitLead,
) {
    snapshotFlow { from.firstVisibleItemIndex to from.firstVisibleItemScrollOffset }.collect {
        if (lead.list === from) match(from, to)
    }
}

/** Scrolls [to] to the item at the top of [from], and as far through it. */
private suspend fun match(from: androidx.compose.foundation.lazy.LazyListState, to: androidx.compose.foundation.lazy.LazyListState) {
    val i = from.firstVisibleItemIndex
    val off = from.firstVisibleItemScrollOffset
    val h = from.layoutInfo.visibleItemsInfo.firstOrNull { it.index == i }?.size ?: return
    val frac = if (h > 0) off.toFloat() / h else 0f
    var th = to.layoutInfo.visibleItemsInfo.firstOrNull { it.index == i }?.size
    if (th == null) {
        to.scrollToItem(i)
        th = to.layoutInfo.visibleItemsInfo.firstOrNull { it.index == i }?.size ?: 0
    }
    to.scrollToItem(i, (frac * th).toInt())
}

private class SplitTab(val label: String, val selected: Boolean, val onClick: () -> Unit)

/** What the other half of the split screen can show, side by side; a long row scrolls. */
@Composable
private fun SplitTabs(tabs: List<SplitTab>) {
    if (tabs.isEmpty()) return
    val at = tabs.indexOfFirst { it.selected }
    androidx.compose.material3.ScrollableTabRow(
        selectedTabIndex = at.coerceAtLeast(0),
        edgePadding = 4.dp,
        containerColor = MaterialTheme.colorScheme.surface,
        divider = {},      // it would end with the last tab
        indicator = { places ->
            if (at in places.indices) androidx.compose.material3.TabRowDefaults.SecondaryIndicator(
                with(androidx.compose.material3.TabRowDefaults) { Modifier.tabIndicatorOffset(places[at]) })
        },
    ) {
        tabs.forEach { t -> AppTab(selected = t.selected, onClick = t.onClick, label = t.label) }
    }
}

/** The bar between the two panes (a column between them when [vertical]); drag it to give either more room. */
@Composable
private fun SplitHandle(vertical: Boolean, onDrag: (Float) -> Unit, onDragEnd: () -> Unit) {
    val size = if (vertical) Modifier.fillMaxHeight().width(14.dp) else Modifier.fillMaxWidth().height(14.dp)
    Surface(color = MaterialTheme.colorScheme.surfaceVariant, modifier = size.einkBorder(androidx.compose.ui.graphics.RectangleShape)
        .draggable(
            orientation = if (vertical) androidx.compose.foundation.gestures.Orientation.Horizontal
                else androidx.compose.foundation.gestures.Orientation.Vertical,
            state = androidx.compose.foundation.gestures.rememberDraggableState { onDrag(it) },
            onDragStopped = { onDragEnd() },
        )) {
        androidx.compose.foundation.layout.Box(contentAlignment = Alignment.Center) {
            androidx.compose.foundation.layout.Box(
                (if (vertical) Modifier.width(4.dp).height(36.dp) else Modifier.width(36.dp).height(4.dp))
                    .background(MaterialTheme.colorScheme.outline, androidx.compose.foundation.shape.RoundedCornerShape(2.dp)))
        }
    }
}

/** Two sliders: the main text's size and the second text's (another version or your translation). */
@Composable
private fun TextSizeDialog(main: Float, second: Float, mainScript: String, secondScript: String, onMain: (Float) -> Unit, onSecond: (Float) -> Unit, onDismiss: () -> Unit) {
    AppDialog(
        onDismissRequest = onDismiss,
        title = { Text("Text size") },
        text = {
            Column {
                Text("Main text · ${Scripts.scriptLabel(mainScript)}", style = MaterialTheme.typography.labelLarge)
                Text("Arma virumque cano", fontFamily = TextFont, fontSize = main.sp, lineHeight = (main * 1.3f).sp)
                androidx.compose.material3.Slider(value = main, onValueChange = { onMain(Math.round(it).toFloat()) }, valueRange = 12f..40f, colors = sliderColors())
                Text("Second text · ${Scripts.scriptLabel(secondScript)} (other version or your translation)", style = MaterialTheme.typography.labelLarge)
                Text("Arms and the man I sing", fontFamily = TextFont, fontSize = second.sp, lineHeight = (second * 1.3f).sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                androidx.compose.material3.Slider(value = second, onValueChange = { onSecond(Math.round(it).toFloat()) }, valueRange = 10f..40f, colors = sliderColors())
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Done") } },
    )
}

/**
 * A text's version tag, kept left to right after Hebrew too. With marks, not isolates (U+2068, U+2069): Compose for
 * Desktop throws "Directionality #22 is not defined" when a selection is dragged past the end of a line with one.
 */
private fun tagText(tag: String) = "\u200E  — $tag\u200E"

@Composable
private fun VersionText(p: Passage, v: Version, size: Float, tag: String?, row: AlignedRow? = null, notes: NoteLayer? = null) {
    val tagColor = MaterialTheme.colorScheme.secondary
    val own = LocalScrollLayer.current?.texts?.get(p.id)     // a Dead Sea Scroll read in place of the Masoretic text
    val shown = own?.text ?: LocalHebrewMarks.current.apply(p.text)
    val body = own ?: withGreekFont(shown)
    val mark = row?.let { copyMark(it, v, null, LocalScrollLayer.current?.reads(p.id) == true) }
    val noteColor = MaterialTheme.colorScheme.tertiary
    val text = if (tag == null) buildAnnotatedString {
        append(markedPassage(body, mark))
        notes?.notes?.get(p.id)?.let { ns -> if (row != null) appendNoteMark(row, ns, size, noteColor, notes.onMark) }
    } else buildAnnotatedString {
        pushStringAnnotation(CopyMarks.BLOCK, "")
        withGreekFont(shown).let { if (mark != null) appendPassage(it, mark) else append(it) }
        // Where the text comes from, after it, small, in its own direction.
        withStyle(SpanStyle(fontSize = (size * 0.72f).sp, color = tagColor, fontFamily = FontFamily.Default)) {
            append(tagText(tag))
        }
    }
    var layout by remember { mutableStateOf<androidx.compose.ui.text.TextLayoutResult?>(null) }
    Text(
        text,
        onTextLayout = { layout = it },
        fontFamily = fontFor(v),
        fontSize = size.sp,
        lineHeight = (size * 1.5f).sp,
        color = if (tag == null) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.onSurfaceVariant,
        style = TextStyle(textDirection = if (v.rtl) TextDirection.Rtl else TextDirection.Content),
        modifier = Modifier.fillMaxWidth().padding(top = if (tag == null) 0.dp else 4.dp).highlights(text) { layout }
            .let { m -> if (!v.isEnglish) m.wordTap(text, v, { row to shown }) { layout } else m.highlightTap(text) { layout } },
    )
}

@Composable
private fun JobBar(
    label: String,
    progress: Float,
    running: Boolean,
    error: String?,
    onStop: () -> Unit,
    onDismiss: () -> Unit,
    onShow: (() -> Unit)?,
) {
    Surface(color = panelColor(MaterialTheme.colorScheme.secondaryContainer), modifier = Modifier.fillMaxWidth().einkBorder(androidx.compose.ui.graphics.RectangleShape)) {
        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    if (running) "Translating · $label" else if (error == null) "Done · $label" else label,
                    style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.weight(1f),
                )
                if (onShow != null) TextButton(onClick = onShow) { Text("Show") }
                if (running) TextButton(onClick = onStop) { Text("Stop") }
                else TextButton(onClick = onDismiss) { Text("OK") }
            }
            if (running) LinearProgressIndicator(progress = { progress }, modifier = Modifier.fillMaxWidth())
            error?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun LayersSheet(
    versions: List<Version>,
    layers: ReadingPrefs.Layers,
    onChange: (ReadingPrefs.Layers) -> Unit,
    onDismiss: () -> Unit,
) {
    AppSheet(onDismiss) {
        Column(
            Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp)
                .padding(bottom = 24.dp),
        ) {
            Text("Main text", style = MaterialTheme.typography.titleMedium)
            versions.forEach { v ->
                Row(
                    Modifier
                        .fillMaxWidth()
                        .selectable(
                            selected = layers.primary == v.key,
                            role = Role.RadioButton,
                            onClick = { onChange(layers.copy(primary = v.key, parallel = layers.parallel - v.key)) },
                        )
                        .padding(vertical = 4.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(selected = layers.primary == v.key, onClick = null)
                    VersionLabel(v, Modifier.padding(start = 12.dp))
                }
            }
            HorizontalDivider(Modifier.padding(vertical = 8.dp))
            Text("Second text", style = MaterialTheme.typography.titleMedium)
            Text("Shown under each passage, or in the other half in split screen.",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            val secondKey = layers.parallel.firstOrNull { k -> k != layers.primary && versions.any { it.key == k } }
            @Composable
            fun Choice(selected: Boolean, onPick: () -> Unit, content: @Composable () -> Unit) {
                Row(
                    Modifier
                        .fillMaxWidth()
                        .selectable(selected = selected, role = Role.RadioButton, onClick = onPick)
                        .padding(vertical = 4.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(selected = selected, onClick = null)
                    Column(Modifier.padding(start = 12.dp)) { content() }
                }
            }
            Choice(secondKey == null && !layers.showMine, { onChange(layers.copy(parallel = emptyList(), showMine = false)) }) {
                Text("None")
            }
            Choice(secondKey == null && layers.showMine, { onChange(layers.copy(parallel = emptyList(), showMine = true)) }) {
                Text("My saved translations")
                Text("Your AI or edited translations of this text", style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            versions.filter { it.key != layers.primary }.forEach { v ->
                Choice(secondKey == v.key, { onChange(layers.copy(parallel = listOf(v.key), showMine = false)) }) {
                    VersionLabel(v)
                }
            }
        }
    }
}

@Composable
private fun VersionLabel(v: Version, modifier: Modifier = Modifier) {
    Column(modifier) {
        Text(v.label)
        v.license?.takeIf { it.isNotBlank() }?.let {
            Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2)
        }
    }
}

/** Tapping a passage's ref: translate just that passage, copy it, or edit or delete your translations of it. */
@OptIn(ExperimentalMaterial3Api::class, androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
@Composable
private fun PassageSheet(
    row: AlignedRow,
    crossRefs: List<CrossRef>,
    onOpenRef: (CrossRef) -> Unit,
    mapUrl: String?,
    onOpenMap: (String) -> Unit,
    bibleApps: Boolean,
    onOpenBibleApp: (String) -> Unit,
    versions: List<Version>,
    mine: Map<Rendering, SavedTranslation>,
    source: Version,
    sourceText: String?,
    hasKey: Boolean,
    onTranslate: suspend (Rendering, String) -> String,
    onDelete: (Rendering) -> Unit,
    onSaveEdit: (Rendering, String) -> Unit,
    clipboard: CitingClipboard,
    bookmarked: Boolean,
    onToggleBookmark: () -> Unit,
    onOpenSettings: () -> Unit,
    onDismiss: () -> Unit,
) {
    val scope = rememberCoroutineScope()
    var busy by remember { mutableStateOf<Rendering?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var editing by remember { mutableStateOf<Rendering?>(null) }
    var draft by remember { mutableStateOf("") }
    @Composable
    fun Editor(t: Rendering) {
        OutlinedTextField(
            value = draft,
            onValueChange = { draft = it },
            label = { Text("Your translation (${t.label})") },
            textStyle = MaterialTheme.typography.bodyLarge.copy(fontFamily = fontFor(draft)),
            modifier = Modifier.fillMaxWidth(),
            minLines = 3,
        )
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            MainButton(enabled = draft.isNotBlank(), onClick = { onSaveEdit(t, draft.trim()); editing = null }) { Text("Save") }
            TextButton(onClick = { editing = null }) { Text("Cancel") }
        }
    }
    AppSheet(onDismiss) {
        Column(
            Modifier
                .fillMaxWidth()
                .heightIn(max = 640.dp)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp)
                .padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(row.ref, style = MaterialTheme.typography.titleMedium)
            // The sheet is a window of its own, with the system's clipboard until told otherwise.
            CompositionLocalProvider(LocalClipboardManager provides clipboard) { SelectionContainer {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    versions.forEach { v ->
                        row.cells[v.id]?.let { p ->
                            Text(markedPassage(AnnotatedString(v.label), null), style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.secondary)
                            Text(
                                markedPassage(withGreekFont(p.text), copyMark(row, v, null)), fontFamily = fontFor(v),
                                style = TextStyle(textDirection = if (v.rtl) TextDirection.Rtl else TextDirection.Content),
                            )
                        }
                    }
                    mine.forEach { (t, m) ->
                        if (editing == t) DisableSelection { Editor(t) } else key(t) {
                            Text(markedPassage(AnnotatedString("${t.label} (${m.model})"), null), style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.tertiary)
                            Text(markedPassage(withGreekFont(m.text), copyMark(row, null, t)), fontFamily = TextFont)
                            if (editing == null) DisableSelection {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    TextButton(onClick = { draft = m.text; editing = t }) { Text("Edit") }
                                    TextButton(onClick = { onDelete(t) }) { Text("Delete") }
                                }
                            }
                        }
                    }
                }
            } }
            if (mapUrl != null || bibleApps) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                mapUrl?.let { u -> OutlinedButton(onClick = { onOpenMap(u) }) { Text("Map") } }
                if (bibleApps) {
                    OutlinedButton(onClick = { onOpenBibleApp("greekbible") }) { Text("Greek Bible") }
                    OutlinedButton(onClick = { onOpenBibleApp("rcv") }) { Text("RcV") }
                }
            }
            if (crossRefs.isNotEmpty()) CrossRefList(crossRefs, onOpenRef)
            editing?.takeIf { it !in mine }?.let { Editor(it) }
            if (editing == null) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Target.entries.forEach { t ->
                    TextButton(onClick = { draft = ""; editing = Rendering(t).free(mine.keys) }) {
                        Text("Write my own ${t.short}")
                    }
                }
            }
            HorizontalDivider()
            if (sourceText == null) {
                Text("${source.label} has no text for this passage, so it can't be translated here.",
                    style = MaterialTheme.typography.bodySmall)
            } else if (!hasKey) {
                Text("Add your Anthropic API key in Settings to translate passages.")
                MainButton(onClick = onOpenSettings) { Text("Open Settings") }
            } else {
                Text("Translate from ${source.label}", style = MaterialTheme.typography.bodySmall)
                androidx.compose.foundation.layout.FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Rendering.KINDS.forEach { t ->
                        OutlinedButton(
                            enabled = busy == null,
                            onClick = {
                                busy = t
                                error = null
                                scope.launch {
                                    try {
                                        withContext(Dispatchers.Default) { onTranslate(t, sourceText) }
                                    } catch (e: CancellationException) {
                                        throw e
                                    } catch (e: Exception) {
                                        error = e.message ?: e.toString()
                                    } finally {
                                        busy = null
                                    }
                                }
                            },
                        ) { Text(if (mine.keys.none { it.kind == t }) t.label else "Another: ${t.label}") }
                    }
                    if (busy != null) Waiting(if (EInk.on) Modifier else Modifier.size(24.dp))
                }
            }
            error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = onToggleBookmark) {
                    Icon(if (bookmarked) AppIcons.Bookmark else AppIcons.BookmarkBorder, contentDescription = null,
                        modifier = Modifier.size(18.dp))
                    Text(if (bookmarked) " Bookmarked" else " Bookmark")
                }
                TextButton(onClick = {
                    // Each text on its own line, after its tag when there are several; the reference follows them.
                    val texts = versions.mapNotNull { v -> row.cells[v.id]?.let { Triple(versionTag(v), it.text, copyMark(row, v, null)) } } +
                        mine.values.map { Triple(it.rendering.short, it.text, copyMark(row, null, it.rendering)) }
                    clipboard.setText(buildAnnotatedString {
                        texts.forEach { (tag, text, mark) ->
                            append(markedPassage(AnnotatedString(if (texts.size > 1) "$tag: $text" else text), mark))
                        }
                    })
                }) { Text("Copy") }
            }
            Text(
                "AI translations can contain mistakes. Saved translations stay on this ${Platform.device}.",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

/** Cross-references of a passage: OpenBible.info (most-voted first), then Sefaria's links. */
@Composable
private fun CrossRefList(refs: List<CrossRef>, onOpen: (CrossRef) -> Unit) {
    var all by remember(refs) { mutableStateOf(false) }
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        refs.groupBy { it.source }.forEach { (source, list) ->
            Text(
                if (source == "sefaria") "Linked passages (Sefaria)" else "Cross-references (OpenBible.info)",
                style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.secondary,
            )
            val shown = if (all) list else list.take(12)
            shown.forEach { x ->
                Text(
                    x.label, color = MaterialTheme.colorScheme.primary,
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { onOpen(x) }
                        .padding(vertical = 6.dp),
                )
            }
            if (!all && list.size > 12) TextButton(onClick = { all = true }) { Text("Show all ${list.size}") }
        }
    }
}

@Composable
private fun BookFooter(prevId: Long?, nextId: Long?, onGoToBook: (Long) -> Unit) {
    if (prevId == null && nextId == null) return
    Row(
        Modifier
            .fillMaxWidth()
            .padding(top = 24.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        if (prevId != null) OutlinedButton(onClick = { onGoToBook(prevId) }) { Text("← Previous") }
        else Spacer(Modifier.width(1.dp))
        if (nextId != null) MainButton(onClick = { onGoToBook(nextId) }) { Text("Next →") }
    }
}

/**
 * Opens a Bible verse in another app, in English numbering: [app] "greekbible" = David's Greek Bible app
 * (greekbible://open?ref=John.1.14), "rcv" = LSM's Recovery Version app (its online text when the app isn't installed).
 */
private fun openBibleApp(library: Library, app: String, workKey: String, chapter: String?, verse: String?) {
    if (app == "rcv") {
        GoTo.rcvLink(library, workKey, chapter, verse)?.let { Platform.openExternal(it, "Recovery Version", GoTo.RCV_PACKAGE) }
    } else {
        GoTo.greekBibleLink(library, workKey, chapter, verse)?.let { Platform.openExternal(it, "The Greek Bible app") }
    }
}

private const val SCROLL_MARK = "scroll"

/** The reference for the copied passages [marks] (see [copyMark]). [scroll]: the scroll being read. */
private fun referenceFor(secs: List<Section>, marks: List<String>, scroll: String?): String? {
    val ctx = secs.firstOrNull()?.ctx ?: return null
    val wanted = marks.map { it.split('/') }
    val places = LinkedHashSet<Citation.Place>()
    val versions = LinkedHashSet<String>()
    secs.forEach { s ->
        s.rows.forEach { r ->
            wanted.filter { (v, p) -> r.cells[v.toLong()]?.id == p.toLong() }.forEach { (v, _, own) ->
                places.add(Citation.Place(s.ctx.book.ref, s.ctx.book.label, r.ref))
                val version = s.ctx.versions.firstOrNull { it.id == v.toLong() }
                val name = when {
                    own == SCROLL_MARK -> scroll
                    own.isNotEmpty() -> Rendering.of(own)?.let { s.mineByRef[r.ref]?.get(it) }?.let { m ->
                        if (m.model == "written by you") "my ${m.rendering.phrase} translation"
                        else "${m.rendering.phrase} translation by ${m.model.replace("edited by you", "edited")}"
                    }
                    else -> version?.let { Citation.versionName(ctx.work, it) }
                }
                name?.let { versions.add(it) }
            }
        }
    }
    return if (places.isEmpty()) null else Citation.of(ctx.work, ctx.groupName, places.toList(), versions.toList())
}

/**
 * Says which passage a text on screen is, for the reference added when it is copied: [v]'s, or your [mine]
 * translation, or with [scroll] the text of the Dead Sea Scroll being read in place of [v].
 */
private fun copyMark(row: AlignedRow, v: Version?, mine: Rendering?, scroll: Boolean = false): String? {
    val p = (if (v != null) row.cells[v.id] else row.cells.values.firstOrNull()) ?: return null
    return "${p.versionId}/${p.id}/${mine?.code ?: if (scroll) SCROLL_MARK else ""}"
}

/** The texts on screen passage by passage, for highlights: each version's, your translations', and the scroll's being read ([follow]). */
private fun highlightLines(secs: List<Section>, shown: List<Version>, showMine: Boolean, primary: Version, layer: ScrollLayer?, follow: String?): List<HighlightLine> {
    val out = ArrayList<HighlightLine>()
    secs.forEach { s ->
        val seen = HashMap<Pair<String, String>, Int>()
        fun add(r: AlignedRow, version: String, mark: String?, text: String) {
            if (mark != null) out.add(HighlightLine(version, s.ctx.book.ref, r.ref, seen.merge(version to r.ref, 1, Int::plus)!! - 1, mark, text))
        }
        s.rows.forEach { r ->
            shown.forEach { v ->
                val p = r.cells[v.id] ?: return@forEach
                val scroll = if (v == primary && follow != null && layer?.reads(p.id) == true) layer.texts[p.id]?.text else null
                add(r, if (scroll != null) Highlight.scrollVersion(follow!!) else v.key, copyMark(r, v, null, scroll != null), scroll ?: p.text)
            }
            if (showMine) s.mineByRef[r.ref]?.forEach { (t, m) -> add(r, Highlight.myVersion(t.code), copyMark(r, null, t), m.text) }
        }
    }
    return out
}

/** The section a footnote belongs to: "Adversus haereses (Against Heresies) 1.10.2". */
private fun notePlace(s: Section, n: Note): String {
    val w = s.ctx.work.title
    val b = s.ctx.book.ref?.substringBefore("-part")     // a long book comes in parts: "1-part2"
    return if (b != null && b.all { it.isDigit() }) "$w $b.${n.ref}" else if (b == null) "$w ${n.ref}" else "$w, ${s.ctx.book.label} ${n.ref}"
}

/** Where a passage is, for an Anki card: "Genesis 1:1", "Iliad 1.5". */
private fun placeLabel(s: Section, r: AlignedRow): String {
    val w = s.ctx.work.title
    val b = s.ctx.book.ref
    return when {
        b == null -> "$w ${r.ref}"
        b.all { it.isDigit() } && r.ref.all { it.isDigit() } -> "$w $b:${r.ref}"
        else -> "$w, ${s.ctx.book.label} ${r.ref}"
    }
}
