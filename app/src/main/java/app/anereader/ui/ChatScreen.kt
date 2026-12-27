package app.anereader.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.List
import androidx.compose.material3.Button
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.withLink
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import app.anereader.DeepLink
import app.anereader.LibraryViewModel
import app.anereader.data.ChatLinks
import app.anereader.data.ChatTurn
import java.text.DateFormat
import java.util.Date

/** The AI chat: several conversations, kept on the phone; the model can read the library and the lexicons. */
@Composable
fun ChatScreen(vm: LibraryViewModel, onBack: () -> Unit, onOpenSettings: () -> Unit, onOpenReference: () -> Unit = {}, onOpenSearch: () -> Unit = {}) {
    vm.studyTab = "chat"
    val store = vm.chats
    val chat = store.current
    var showList by remember { mutableStateOf(false) }
    var input by rememberSaveable { mutableStateOf("") }
    val status = chat?.let { store.busy[it.id] }
    val listState = rememberLazyListState()
    val turns = chat?.turns.orEmpty()

    LaunchedEffect(chat?.id, turns.size, status) {
        val n = turns.size + (if (status != null) 1 else 0)
        if (n > 0) { if (EInk.on) listState.scrollToItem(n - 1) else listState.animateScrollToItem(n - 1) }
    }

    ScreenScaffold(
        title = chat?.title?.ifBlank { null } ?: "Chat",
        subtitle = if (chat == null) "New chat" else null,
        onBack = onBack,
        actions = {
            IconButton(onClick = { store.newChat(); input = "" }) { Icon(Icons.Filled.Add, contentDescription = "New chat") }
            Box {
                IconButton(onClick = { showList = true }) { Icon(Icons.Filled.List, contentDescription = "Chats") }
                AppMenu(expanded = showList, onDismissRequest = { showList = false }) {
                    if (store.chats.isEmpty()) DropdownMenuItem(text = { Text("No chats yet") }, onClick = { showList = false })
                    store.chats.forEach { c ->
                        DropdownMenuItem(
                            text = {
                                Column(Modifier.widthIn(max = 260.dp)) {
                                    Text(c.title.ifBlank { "New chat" }, maxLines = 1, overflow = TextOverflow.Ellipsis,
                                        fontWeight = if (c.id == chat?.id) FontWeight.Bold else null)
                                    Text(DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(Date(c.time)),
                                        style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                            },
                            onClick = { store.select(c.id); showList = false },
                            trailingIcon = {
                                IconButton(onClick = { store.delete(c.id) }) { Icon(Icons.Filled.Delete, contentDescription = "Delete chat") }
                            },
                        )
                    }
                }
            }
        },
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .imePadding(),
        ) {
            StudyTabs(0, onChat = {}, onSearch = onOpenSearch, onReference = onOpenReference)
            LazyColumn(
                state = listState,
                modifier = Modifier.weight(1f).fillMaxWidth(),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                if (turns.isEmpty()) {
                    item {
                        Text(
                            "Ask anything about the texts and their languages: what a line of Gilgamesh says, how a Hebrew verb is built, " +
                                "what Thucydides means here, how a Sanskrit compound is built, the Latin words for “king”. The AI can open any text " +
                                "in the library and look words up in the lexicons. Uses your API key.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        if (!vm.ai.hasKey) {
                            Button(onClick = onOpenSettings, modifier = Modifier.padding(top = 12.dp)) { Text("Add your API key in Settings") }
                        }
                    }
                    val saved = store.chats.filter { it.id != chat?.id && it.turns.isNotEmpty() }
                    if (saved.isNotEmpty()) {
                        item { Text("Your chats", style = MaterialTheme.typography.titleSmall, modifier = Modifier.padding(top = 8.dp)) }
                        items(saved, key = { "saved-${it.id}" }) { c ->
                            Row(Modifier.fillMaxWidth().clickable { store.select(c.id) }, verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f).padding(vertical = 6.dp)) {
                                    Text(c.title.ifBlank { "Chat" }, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    Text(DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(Date(c.time)),
                                        style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                                IconButton(onClick = { store.delete(c.id) }) { Icon(Icons.Filled.Delete, contentDescription = "Delete chat") }
                            }
                        }
                    }
                }
                items(turns) { t ->
                    TurnView(t, onRetry = { store.retry(vm.readingSpot) }, last = t === turns.last(), onLink = { l -> vm.pendingLink = l })
                }
                if (status != null) {
                    item {
                        val linkColor = MaterialTheme.colorScheme.primary
                        val onLink = { l: DeepLink -> vm.pendingLink = l }
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text(remember(status) { richText(status, linkColor, onLink) }, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            WorkingBar(Modifier.fillMaxWidth())
                            TextButton(onClick = { store.stop() }) { Text("Stop") }
                        }
                    }
                }
            }
            HorizontalDivider()
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                OutlinedTextField(
                    value = input,
                    onValueChange = { input = it },
                    modifier = Modifier.weight(1f),
                    placeholder = { Text("Message") },
                    maxLines = 6,
                )
                IconButton(
                    onClick = { store.send(input, vm.readingSpot); input = "" },
                    enabled = input.isNotBlank() && status == null,
                ) { Icon(Icons.AutoMirrored.Filled.Send, contentDescription = "Send") }
            }
        }
    }
}

@Composable
private fun TurnView(t: ChatTurn, onRetry: () -> Unit, last: Boolean, onLink: (DeepLink) -> Unit) {
    val seed = t.seed
    when {
        seed != null -> Surface(
            shape = RoundedCornerShape(12.dp),
            color = panelColor(MaterialTheme.colorScheme.secondaryContainer),
            modifier = Modifier.fillMaxWidth().einkBorder(RoundedCornerShape(12.dp)),
        ) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(seed.label + if (seed.ref.isNotBlank()) " · ${seed.ref}" else "", style = MaterialTheme.typography.labelMedium)
                Text(withGreekFont(seed.text), fontFamily = TextFont, style = MaterialTheme.typography.titleMedium)
            }
        }
        t.role == "user" -> Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
            Surface(shape = RoundedCornerShape(12.dp), color = MaterialTheme.colorScheme.primaryContainer,
                modifier = Modifier.einkBorder(RoundedCornerShape(12.dp))) {
                SelectionContainer { Text(withGreekFont(t.text), Modifier.padding(12.dp)) }
            }
        }
        else -> Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            if (t.steps.isNotEmpty()) Steps(t.steps, onLink)
            if (t.text.isNotBlank()) SelectionContainer {
                val linkColor = MaterialTheme.colorScheme.primary
                Text(remember(t.text) { withGreekFont(richText(t.text, linkColor, onLink)) }, fontFamily = TextFont, style = MaterialTheme.typography.bodyLarge)
            }
            t.error?.let {
                Text(it, color = MaterialTheme.colorScheme.error)
                if (last) OutlinedButton(onClick = onRetry) { Text("Try again") }
            }
        }
    }
}

@Composable
private fun Steps(steps: List<String>, onLink: (DeepLink) -> Unit) {
    val linkColor = MaterialTheme.colorScheme.primary
    var open by remember { mutableStateOf(false) }
    Column(
        Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(MaterialTheme.colorScheme.surfaceVariant)
            .einkBorder(RoundedCornerShape(8.dp))
            .clickable { open = !open }
            .padding(horizontal = 10.dp, vertical = 6.dp),
    ) {
        Text(
            (if (open) "▾ " else "▸ ") + "${steps.size} step" + (if (steps.size > 1) "s" else ""),
            style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        if (open) steps.forEach { Text(remember(it) { richText(it, linkColor, onLink) }, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant) }
    }
}


private val EMPHASIS = Regex("\\*\\*(.+?)\\*\\*|(?<![*\\w])\\*(?!\\s)(.+?)(?<!\\s)\\*(?![*\\w])")
private const val LINK_MARK = '\uFFFC'

/** **bold**, *italic* and passage links (see [ChatLinks]), as the chat's answers use them. */
fun richText(s: String, linkColor: Color = Color.Unspecified, onLink: (DeepLink) -> Unit = {}): AnnotatedString = buildAnnotatedString {
    // Each link is one character while the emphasis is worked out, so that it may stand inside or around a link.
    val links = ChatLinks.parse(s)
    val text = buildString {
        var last = 0
        for (l in links) {
            append(s.substring(last, l.range.first).replace(LINK_MARK, ' ')).append(LINK_MARK)
            last = l.range.last + 1
        }
        append(s.substring(last).replace(LINK_MARK, ' '))
    }
    var next = 0
    fun emphasis(t: String, plain: (String) -> Unit) {
        var last = 0
        for (m in EMPHASIS.findAll(t)) {
            plain(t.substring(last, m.range.first))
            val bold = m.groups[1]
            if (bold != null) withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { plain(bold.value) }
            else withStyle(SpanStyle(fontStyle = FontStyle.Italic)) { plain(m.groups[2]!!.value) }
            last = m.range.last + 1
        }
        plain(t.substring(last))
    }
    emphasis(text) { run ->
        for (c in run) {
            if (c != LINK_MARK) { append(c); continue }
            val l = links[next++]
            withLink(LinkAnnotation.Clickable("open", TextLinkStyles(SpanStyle(color = linkColor, textDecoration = TextDecoration.Underline))) {
                onLink(l.target)
            }) { emphasis(l.label) { append(it) } }
        }
    }
}
