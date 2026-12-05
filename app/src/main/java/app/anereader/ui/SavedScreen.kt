package app.anereader.ui

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ListItem
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import app.anereader.data.Library
import app.anereader.data.SavedBook
import app.anereader.data.TranslationStore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.text.DateFormat
import java.util.Date

/** Your saved AI translations, by chapter and language; export and import for backup. */
@Composable
fun SavedScreen(library: Library, store: TranslationStore, onBack: () -> Unit, onOpen: (Long) -> Unit) {
    val books by produceState<List<SavedBook>?>(null, store.revision) { value = store.books() }
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    var message by remember { mutableStateOf<String?>(null) }
    var deleting by remember { mutableStateOf<SavedBook?>(null) }

    val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            message = try {
                val json = store.exportJson()
                withContext(Dispatchers.IO) {
                    context.contentResolver.openOutputStream(uri)!!.use { it.write(json.toByteArray(Charsets.UTF_8)) }
                }
                "Exported."
            } catch (e: Exception) {
                "Export failed: ${e.message}"
            }
        }
    }
    val import = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            message = try {
                val json = withContext(Dispatchers.IO) {
                    context.contentResolver.openInputStream(uri)!!.use { it.readBytes().toString(Charsets.UTF_8) }
                }
                "Imported ${store.importJson(json)} passages."
            } catch (e: Exception) {
                "Import failed: ${e.message}"
            }
        }
    }

    ScreenScaffold(
        title = "Saved translations",
        onBack = onBack,
        actions = {
            TextButton(onClick = { export.launch("ane-reader-translations.json") }) { Text("Export") }
            TextButton(onClick = { import.launch(arrayOf("application/json", "text/plain", "*/*")) }) { Text("Import") }
        },
    ) { padding ->
        val list = books ?: return@ScreenScaffold Loading(padding)
        LazyColumn(contentPadding = padding) {
            message?.let { m -> item { Text(m, Modifier.padding(16.dp)) } }
            if (list.isEmpty()) {
                item {
                    Text(
                        "No saved translations yet. In the reader, tap a passage's number to translate it, " +
                            "or use the menu to translate a whole chapter into English or Koine Greek.",
                        Modifier.padding(16.dp),
                    )
                }
            }
            items(list, key = { "${it.workKey}|${it.bookRef}|${it.target.code}" }) { b ->
                ListItem(
                    headlineContent = {
                        Text(
                            if (b.bookRef == null) b.workTitle else "${b.workTitle} · ${b.bookLabel}",
                            maxLines = 2, overflow = TextOverflow.Ellipsis,
                        )
                    },
                    supportingContent = {
                        Text("${b.target.label} · ${b.count} passages · " +
                            DateFormat.getDateInstance(DateFormat.MEDIUM).format(Date(b.updatedAt)))
                    },
                    trailingContent = {
                        IconButton(onClick = { deleting = b }) { Icon(Icons.Filled.Delete, contentDescription = "Delete") }
                    },
                    modifier = Modifier.clickable {
                        scope.launch {
                            val id = withContext(Dispatchers.IO) { library.findBook(b.workKey, b.bookRef) }
                            if (id != null) onOpen(id) else message = "That text is not in the current library."
                        }
                    },
                )
                HorizontalDivider()
            }
        }
    }

    deleting?.let { b ->
        AlertDialog(
            onDismissRequest = { deleting = null },
            title = { Text("Delete ${b.count} saved passages?") },
            text = { Text("Your ${b.target.label} translation of ${b.workTitle} ${b.bookLabel}.") },
            confirmButton = {
                TextButton(onClick = {
                    deleting = null
                    scope.launch { store.delete(b.workKey, b.bookRef, b.target) }
                }) { Text("Delete") }
            },
            dismissButton = { TextButton(onClick = { deleting = null }) { Text("Cancel") } },
        )
    }
}
