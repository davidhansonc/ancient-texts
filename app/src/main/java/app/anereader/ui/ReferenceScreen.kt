package app.anereader.ui

import androidx.compose.foundation.clickable
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.Alignment
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.OutlinedCard
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.key
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.fromHtml
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import app.anereader.LibraryViewModel
import app.anereader.ReferenceRequest
import app.anereader.UpdateState
import app.anereader.data.AiAction
import app.anereader.data.AiClient
import app.anereader.data.ChatSeed
import app.anereader.data.ChatTools
import app.anereader.data.LANGUAGES
import app.anereader.data.LexEntry
import app.anereader.data.Parsing
import app.anereader.data.WordParse
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Language filters: label -> codes. */
private val LANG_FILTERS = listOf(
    "Hebrew" to setOf("hbo", "arc"), "Aramaic" to setOf("arc"), "Syriac" to setOf("syc"), "Greek" to setOf("grc"),
    "Latin" to setOf("lat"), "Coptic" to setOf("cop"), "Sumerian" to setOf("sux"), "Akkadian" to setOf("akk"),
    "Other cuneiform" to setOf("elx", "hit", "xhu", "xur", "uga", "qeb", "peo"),
    "Arabic" to setOf("ar"), "Sanskrit" to setOf("sa"), "Pali" to setOf("pi"), "Chinese" to setOf("lzh", "zh"),
)

private fun filterFor(languageName: String): String? {
    val code = LANGUAGES.entries.firstOrNull { it.value.equals(languageName, true) }?.key ?: return null
    return LANG_FILTERS.firstOrNull { code in it.second }?.first
}

/**
 * Lexicon: dictionary lookup only, in the open lexicons, by the word, its dictionary form or an English gloss.
 * The AI lives in Chat; each entry has "Ask in chat".
 */
@Composable
fun ReferenceScreen(vm: LibraryViewModel, onBack: () -> Unit, onOpenSettings: () -> Unit, onOpenChat: () -> Unit, onOpenSearch: () -> Unit = {}) {
    vm.studyTab = "reference"
    val req = remember { vm.pendingReference.also { vm.pendingReference = null } ?: ReferenceRequest("") }
    ScreenScaffold(
        title = "Lexicon",
        subtitle = req.source.ifBlank { null },
        onBack = onBack,
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).imePadding()) {
            StudyTabs(2, onChat = onOpenChat, onSearch = onOpenSearch, onReference = {})
            LexiconContent(vm, req, onOpenChat)
        }
    }
}

/**
 * The lexicon lookup itself (search box, language chips, parsing and entries): the Lexicon tab's page, and the
 * drawer beside the text in a wide reader window (the Mac).
 */
@Composable
fun LexiconContent(vm: LibraryViewModel, req: ReferenceRequest, onOpenChat: () -> Unit) = key(req) {
    var query by rememberSaveable { mutableStateOf(req.query) }
    var submitted by rememberSaveable { mutableStateOf(req.query) }
    var filter by rememberSaveable { mutableStateOf(filterFor(req.language)) }
    var results by remember { mutableStateOf<List<LexEntry>?>(null) }
    var english by remember { mutableStateOf<List<LexEntry>>(emptyList()) }
    var aiLemmas by remember { mutableStateOf<List<String>?>(null) }
    var aiBusy by remember { mutableStateOf(false) }
    var parses by remember { mutableStateOf<List<WordParse>>(emptyList()) }
    val lexicon = vm.lexicon
    val langs = LANG_FILTERS.firstOrNull { it.first == filter }?.second.orEmpty()
    val languageName = filter ?: req.language.ifBlank { "the original language" }

    fun words(q: String): List<String> {
        val base = (listOf(q) + q.split(Regex("[\\s,;:.·־׃،؛।॥，。、；：！？「」『』]+"))).map { it.trim() }.filter { it.isNotEmpty() }.distinct()
        // Chinese is written without spaces: also try the words of 2-4 characters and each character
        val han = q.filter { Character.UnicodeScript.of(it.code) == Character.UnicodeScript.HAN }
        if (han.isEmpty()) return base.take(9)
        val cjk = ArrayList<String>()
        val h = han.take(16)
        for (n in 4 downTo 1) for (i in 0..h.length - n) cjk.add(h.substring(i, i + n))
        return (base.take(3) + cjk).distinct().take(60)
    }

    fun askInChat(entries: List<LexEntry>) {
        val word = submitted.ifBlank { query }
        vm.startChat(ChatSeed("Lexicon", word, req.context, req.source, ChatTools.entriesText(entries, 6000), languageName))
        onOpenChat()
    }

    LaunchedEffect(submitted, filter, lexicon) {
        val lx = lexicon ?: return@LaunchedEffect
        val q = submitted.trim()
        if (q.isEmpty()) { results = null; english = emptyList(); return@LaunchedEffect }
        aiLemmas = null
        // Dictionary forms from the parsing tables first (no AI): look those up, exact entries first.
        parses = withContext(Dispatchers.IO) { lx.parse(q) }
        val hits = parses.flatMap { it.hits }
        val lemmaWords = hits.map { it.lemma }.distinct().take(12)
        results = withContext(Dispatchers.IO) { lx.rank(lx.lookup((lemmaWords + words(q)).distinct(), langs), hits) }
        english = if (q.all { it.code < 0x250 }) withContext(Dispatchers.IO) { lx.searchEnglish(q, langs, 40) } else emptyList()
        // Nothing for an inflected form: ask the AI for its dictionary forms (lemma, root) and look those up.
        val nonEnglish = q.any { it.code >= 0x250 } || filter != null
        if (results.isNullOrEmpty() && parses.isEmpty() && english.isEmpty() && nonEnglish && vm.ai.hasKey) {
            aiBusy = true
            try {
                val lemmas = vm.ai.client().lemmas(q, languageName, req.context)
                aiLemmas = lemmas
                if (lemmas.isNotEmpty()) results = withContext(Dispatchers.IO) { lx.lookup(lemmas.flatMap { words(it) }.distinct(), langs) }
            } catch (e: kotlinx.coroutines.CancellationException) {
                throw e
            } catch (_: Exception) {
            } finally {
                aiBusy = false
            }
        }
    }

    Column(Modifier.fillMaxSize().imePadding()) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = query,
                onValueChange = { query = it },
                modifier = Modifier.weight(1f),
                singleLine = true,
                textStyle = MaterialTheme.typography.bodyLarge.copy(fontFamily = fontFor(query)),
                placeholder = { Text("A word, its dictionary form, or English") },
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                keyboardActions = KeyboardActions(onSearch = { submitted = query.trim() }),
            )
            Button(onClick = { submitted = query.trim() }, modifier = Modifier.padding(top = 4.dp)) { Text("Look up") }
        }
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            FilterChip(selected = filter == null, onClick = { filter = null }, label = { Text("All") })
            LANG_FILTERS.forEach { (label, _) ->
                FilterChip(selected = filter == label, onClick = { filter = label }, label = { Text(label) })
            }
        }
        if (lexicon == null) {
            LexiconDownload(vm)
        } else {
            LazyColumn(
                Modifier.fillMaxSize(),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                item {
                    if (submitted.isBlank()) {
                        Text("Look up a word in ${lexicon.lexicons.size} open lexicons. Select a word in a text and choose Lexicon, " +
                            "or type one here: in its own script (vowels, points and accents optional), in transliteration, " +
                            "or an English word to find the words glossed that way.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    } else if (aiBusy) {
                        Text("Not found as written; asking the AI for its dictionary form…", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    } else if (!aiLemmas.isNullOrEmpty() && !results.isNullOrEmpty()) {
                        Text("Dictionary form (AI): ${aiLemmas!!.joinToString(", ")}", style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    } else if (results?.isEmpty() == true && english.isEmpty()) {
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text("Nothing found${filter?.let { " in the $it lexicons" } ?: ""}. An inflected form may need its dictionary form.",
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                            OutlinedButton(onClick = { askInChat(emptyList()) }) { Text("Ask in chat about “$submitted”") }
                        }
                    }
                }
                if (submitted.isNotBlank() && parses.isNotEmpty()) item(key = "parsing") { ParsingCard(parses) }
                if (submitted.isNotBlank() && !lexicon.canParse && Parsing.words(submitted).isNotEmpty()) item(key = "get-parsing") {
                    ParsingOffer(vm)
                }
                entryGroups(results.orEmpty(), "e") { askInChat(listOf(it)) }
                val glossed = english.filter { e -> results.orEmpty().none { it.id == e.id } }
                if (glossed.isNotEmpty()) {
                    item { Text("Glossed “${submitted}”", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(top = 8.dp)) }
                    entryGroups(glossed, "g") { askInChat(listOf(it)) }
                }
                item { LexiconList(vm) }
            }
        }
    }
}


/** The dictionary forms and parsings of the looked-up words, from the parsing download (no AI). */
@Composable
private fun ParsingCard(parses: List<WordParse>) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Parsing", style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
        OutlinedCard(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                parses.forEach { wp ->
                    var all by remember(wp.word) { mutableStateOf(false) }
                    val shown = if (all) wp.hits else wp.hits.take(4)
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        if (parses.size > 1) Text(withGreekFont(wp.word), fontFamily = TextFont, fontWeight = FontWeight.Bold,
                            style = MaterialTheme.typography.titleMedium)
                        shown.forEach { a ->
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text(withGreekFont(a.lemma), fontFamily = TextFont, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.bodyLarge)
                                Text(listOfNotNull(a.description, a.dial.ifBlank { null }, a.ref).joinToString(" · "),
                                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    modifier = Modifier.weight(1f).padding(top = 2.dp))
                            }
                        }
                        if (wp.hits.size > shown.size) TextButton(onClick = { all = true },
                            contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp)) { Text("${wp.hits.size - shown.size} more") }
                    }
                }
            }
        }
    }
}

/** Offer the parsing download when a Greek, Latin or Hebrew word was looked up without it. */
@Composable
private fun ParsingOffer(vm: LibraryViewModel) {
    val slot = vm.lexiconSlot("parsing") ?: return
    if (slot.installed) return
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Get the dictionary form and parsing without AI", style = MaterialTheme.typography.titleSmall,
            color = MaterialTheme.colorScheme.primary)
        LexiconPackList(vm, onlyNeeded = false, only = "parsing")
    }
}

/** Entries under one heading per lexicon, as compact rows in one card; a row opens to the full entry. */
private fun LazyListScope.entryGroups(entries: List<LexEntry>, keyPrefix: String, onAsk: (LexEntry) -> Unit) {
    entries.groupBy { it.lexicon.id }.values.forEach { group ->
        val lex = group.first().lexicon
        item(key = "$keyPrefix-lex-${lex.id}") {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(lex.name, style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.padding(top = 4.dp))
                OutlinedCard(Modifier.fillMaxWidth()) {
                    group.forEachIndexed { i, e ->
                        if (i > 0) HorizontalDivider()
                        EntryRow(e) { onAsk(e) }
                    }
                }
            }
        }
    }
}

@Composable
private fun EntryRow(e: LexEntry, onAsk: () -> Unit) {
    var open by remember(e.id) { mutableStateOf(false) }
    // A few entries have no gloss: show the start of the entry instead.
    val gloss = e.gloss?.takeIf { it.isNotBlank() } ?: e.plainBody.replace(Regex("\\s+"), " ").trim()
        .removePrefix(e.headword).trim().take(160)
    Row(
        Modifier.fillMaxWidth().clickable { open = !open }.padding(start = 14.dp, top = 8.dp, bottom = 8.dp, end = 2.dp),
        verticalAlignment = Alignment.Top,
    ) {
        Column(Modifier.weight(1f).padding(top = 4.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(withGreekFont(e.headword), fontFamily = TextFont, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.titleMedium)
            if (!open) {
                if (gloss.isNotEmpty()) Text(withGreekFont(gloss), style = MaterialTheme.typography.bodyMedium, maxLines = 2, overflow = TextOverflow.Ellipsis,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            } else {
                SelectionContainer {
                    Text(remember(e.body) { withGreekFont(AnnotatedString.fromHtml(e.body)) }, fontFamily = TextFont, style = MaterialTheme.typography.bodyMedium)
                }
                Text(e.lexicon.license, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        IconButton(onClick = onAsk) {
            Icon(AppIcons.Chat, contentDescription = "Ask in chat", tint = MaterialTheme.colorScheme.primary)
        }
    }
}

@Composable
private fun LexiconDownload(vm: LibraryViewModel) {
    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("The lexicons are a separate download.", style = MaterialTheme.typography.titleMedium)
        Text("Open lexicons for the languages of your packs, where they exist. Meanwhile, " +
            "use Explain on a selected word, or ask in Chat.")
        LexiconPackList(vm, onlyNeeded = true)
    }
}

/** Every lexicon with its size, license and source; and a check for a newer build. */
@Composable
private fun LexiconList(vm: LibraryViewModel) {
    var open by remember { mutableStateOf(false) }
    val lx = vm.lexicon ?: return
    Column(Modifier.fillMaxWidth().padding(top = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        TextButton(onClick = { open = !open }) { Text(if (open) "Hide the lexicons and licenses" else "The lexicons and their licenses") }
        if (!open) return
        lx.lexicons.forEach { l ->
            Column {
                Text(l.name, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.bodyMedium)
                Text("${"%,d".format(l.entries)} entries · ${l.languages.joinToString(", ") { LANGUAGES[it] ?: it }}",
                    style = MaterialTheme.typography.bodySmall)
                l.info?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                Text(l.license, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                l.source?.let { Text("Source: $it", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant) }
            }
        }
        LexiconPackList(vm, onlyNeeded = false)
    }
}
