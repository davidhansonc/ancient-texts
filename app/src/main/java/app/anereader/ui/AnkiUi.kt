package app.anereader.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Checkbox
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import app.anereader.data.AiSettings
import app.anereader.data.Anki
import app.anereader.data.AnkiNote
import app.anereader.data.AnkiResult
import app.anereader.data.Version
import app.anereader.data.WordGloss
import app.anereader.platform.Platform
import kotlinx.coroutines.launch

/** What the Anki dialog starts from: the tapped word, its passage and its quick gloss. */
class AnkiDraft(
    val form: String,
    val context: String,
    val language: String,
    val ref: String,
    val lemma: String,
    val parsing: String,
    val gloss: String,
    val source: String,
) {
    companion object {
        fun of(word: String, g: WordGloss, context: String, version: Version?, place: String?): AnkiDraft {
            val line = g.lines.firstOrNull()
            val lemma = line?.lemma ?: word
            val parsing = line?.parsings?.firstOrNull()?.let { p -> if (lemma.isNotEmpty() && lemma != word) "$p of $lemma" else p }
                ?: if (lemma != word) "from $lemma" else ""
            return AnkiDraft(
                form = word, context = context, language = version?.languageName.orEmpty(), ref = place.orEmpty(),
                lemma = lemma, parsing = parsing, gloss = line?.meaning.orEmpty(), source = line?.source.orEmpty(),
            )
        }
    }
}

/**
 * Two Anki cards for a tapped word, shown for editing first: the form as written (its translation here, from the AI
 * when a key is set, else the gloss) and the dictionary form with its short gloss.
 */
@Composable
fun AnkiDialog(d: AnkiDraft, ai: AiSettings, onDismiss: () -> Unit) {
    var translation by remember(d) { mutableStateOf(d.gloss) }
    var translating by remember(d) { mutableStateOf(ai.hasKey && d.context.isNotBlank()) }
    var parsing by remember(d) { mutableStateOf(d.parsing) }
    var lemma by remember(d) { mutableStateOf(d.lemma) }
    var gloss by remember(d) { mutableStateOf(d.gloss) }
    var useForm by remember(d) { mutableStateOf(true) }
    var useLemma by remember(d) { mutableStateOf(true) }
    var sending by remember { mutableStateOf(false) }
    var result by remember { mutableStateOf<AnkiResult?>(null) }
    val scope = rememberCoroutineScope()
    LaunchedEffect(d) {
        if (!translating) return@LaunchedEffect
        runCatching { ai.client().wordInContext(d.form, d.language.ifEmpty { "the original language" }, d.context) }
            .getOrNull()?.takeIf { it.isNotBlank() }?.let { translation = it }
        translating = false
    }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Anki cards") },
        text = {
            Column(Modifier.heightIn(max = 560.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(useForm, { useForm = it })
                    Text(withGreekFont("The word as written: ${d.form}"), style = MaterialTheme.typography.titleSmall, fontFamily = TextFont)
                }
                if (useForm) {
                    if (d.context.isNotBlank()) Text(withGreekFont(d.context), style = MaterialTheme.typography.bodySmall, fontFamily = TextFont,
                        color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 4)
                    OutlinedTextField(translation, { translation = it }, label = { Text("Translation here") },
                        modifier = Modifier.fillMaxWidth(), singleLine = false)
                    if (translating) LinearProgressIndicator(Modifier.fillMaxWidth())
                    OutlinedTextField(parsing, { parsing = it }, label = { Text("Parsing") }, modifier = Modifier.fillMaxWidth())
                    if (d.ref.isNotBlank()) Text(d.ref, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(useLemma, { useLemma = it })
                    Text("The dictionary form", style = MaterialTheme.typography.titleSmall)
                }
                if (useLemma) {
                    OutlinedTextField(lemma, { lemma = it }, label = { Text("Dictionary form") }, modifier = Modifier.fillMaxWidth(),
                        textStyle = MaterialTheme.typography.bodyLarge.copy(fontFamily = fontFor(lemma)))
                    OutlinedTextField(gloss, { gloss = it }, label = { Text("Gloss" + (d.source.takeIf { it.isNotBlank() }?.let { " ($it)" } ?: "")) },
                        modifier = Modifier.fillMaxWidth())
                }
                Text("Deck “${Anki.DECK}”, note type “${Anki.MODEL}”. " + if (Platform.isDesktop)
                    "Anki must be open with the AnkiConnect add-on (code 2055492159); otherwise the cards are saved to a file to import."
                else "Sent to AnkiDroid.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                if (sending) LinearProgressIndicator(Modifier.fillMaxWidth())
                result?.let { r ->
                    val msg = when {
                        r.error != null -> r.error
                        r.savedTo != null -> "Anki isn't open (or AnkiConnect isn't installed), so the cards were saved to " +
                            "${r.savedTo}. In Anki: File → Import."
                        r.added == 0 && r.dup > 0 -> "Already in Anki."
                        else -> "Added ${r.added} card${if (r.added == 1) "" else "s"} to Anki" + (if (r.dup > 0) " (${r.dup} already there)." else ".")
                    }
                    Text(msg, color = if (r.error != null) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary)
                }
            }
        },
        confirmButton = {
            val done = result?.let { it.error == null } == true
            TextButton(
                enabled = !sending && !translating && (useForm || useLemma) && !done,
                onClick = {
                    val notes = buildList<AnkiNote> {
                        if (useForm) add(Anki.formNote(d.form, d.context, translation, parsing, d.ref, d.language))
                        if (useLemma && lemma.isNotBlank()) add(Anki.lemmaNote(lemma, gloss, d.source, d.language))
                    }
                    sending = true
                    scope.launch {
                        result = runCatching { Platform.ankiAdd(notes) }.getOrElse { AnkiResult(0, 0, it.message ?: "Couldn't add the cards.") }
                        sending = false
                    }
                },
            ) { Text("Add to Anki") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text(if (result?.error == null && result != null) "Close" else "Cancel") } },
    )
}
