package app.anereader.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import app.anereader.LibraryViewModel
import app.anereader.UpdateState
import app.anereader.data.Packs

/**
 * The library packs, each with its own download, update check and Remove: on the setup screen,
 * in Settings and in About. Checks every pack's manifest once when shown.
 */
@Composable
fun PackList(vm: LibraryViewModel) {
    LaunchedEffect(Unit) { vm.packs.forEach { if (it.update is UpdateState.Idle) it.check() } }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Packs.all.forEach { p ->
            val slot = vm.pack(p.key) ?: return@forEach
            SlotCard(slot, p.name, p.blurb)
        }
    }
}

/** The lexicon downloads; [onlyNeeded] lists just those that go with the installed packs. */
@Composable
fun LexiconPackList(vm: LibraryViewModel, onlyNeeded: Boolean, only: String? = null) {
    val slots = (if (onlyNeeded) vm.lexiconsForInstalledPacks() else vm.lexicons).filter { only == null || it.key == only }
    LaunchedEffect(slots.size) { slots.forEach { if (it.update is UpdateState.Idle) it.check() } }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        slots.forEach { slot ->
            val lp = Packs.lexiconByKey(slot.key) ?: return@forEach
            SlotCard(slot, if (lp.key == "parsing") lp.name else "Lexicons: ${lp.name}", lp.blurb)
        }
    }
}

@Composable
private fun SlotCard(slot: LibraryViewModel.Slot, title: String, blurb: String) {
    var confirmRemove by remember { mutableStateOf(false) }
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                if (slot.installed) Text("Installed", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
            }
            Text(blurb, style = MaterialTheme.typography.bodySmall)
            when (val u = slot.update) {
                UpdateState.Idle -> OutlinedButton(onClick = slot::check) { Text("Check") }
                UpdateState.Checking -> LinearProgressIndicator(Modifier.fillMaxWidth())
                UpdateState.UpToDate -> Text("Up to date.", style = MaterialTheme.typography.bodySmall)
                is UpdateState.Available -> Button(onClick = { slot.download(u.manifest) }) {
                    Text((if (slot.installed) "Update" else "Download") + " (${u.manifest.sizeMb} MB)")
                }
                is UpdateState.AppTooOld -> Text("The newest build needs a newer version of the app.", style = MaterialTheme.typography.bodySmall)
                is UpdateState.Downloading -> {
                    LinearProgressIndicator(progress = { u.progress }, modifier = Modifier.fillMaxWidth())
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(if (u.progress >= 1f) "Unpacking…" else "${(u.progress * 100).toInt()}%", Modifier.weight(1f))
                        TextButton(onClick = slot::cancel) { Text("Cancel") }
                    }
                }
                is UpdateState.Failed -> {
                    Text(u.message, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                    OutlinedButton(onClick = slot::check) { Text("Try again") }
                }
            }
            if (slot.installed && slot.update !is UpdateState.Downloading) {
                TextButton(onClick = { confirmRemove = true }, contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp)) {
                    Text("Remove from this device")
                }
            }
        }
    }
    if (confirmRemove) {
        AlertDialog(
            onDismissRequest = { confirmRemove = false },
            title = { Text("Remove $title?") },
            text = { Text("Frees its space. Your saved translations and bookmarks stay; you can download it again any time.") },
            confirmButton = { TextButton(onClick = { confirmRemove = false; slot.remove() }) { Text("Remove") } },
            dismissButton = { TextButton(onClick = { confirmRemove = false }) { Text("Cancel") } },
        )
    }
}
