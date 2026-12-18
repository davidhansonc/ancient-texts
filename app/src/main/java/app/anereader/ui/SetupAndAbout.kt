package app.anereader.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.OutlinedTextField
import app.anereader.platform.rememberOpenFilePicker
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.rememberCoroutineScope
import kotlinx.coroutines.launch
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.anereader.LibraryViewModel
import app.anereader.UpdateState
import app.anereader.data.Library

/** Shown when no pack is installed yet: pick the libraries to download. */
@Composable
fun SetupScreen(vm: LibraryViewModel, error: String?) {
    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("Ancient Texts", style = MaterialTheme.typography.headlineMedium, fontFamily = TextFont)
        Text(
            "Choose the libraries to download. Each is a separate download (Wi-Fi recommended); " +
                "you can add or remove them later in Settings.",
            textAlign = TextAlign.Center,
        )
        if (error != null) Text(error, color = MaterialTheme.colorScheme.error, textAlign = TextAlign.Center)
        PackList(vm)
        var restoreMsg by remember { mutableStateOf<String?>(null) }
        val scope = rememberCoroutineScope()
        val openFile = rememberOpenFilePicker { u ->
            scope.launch {
                restoreMsg = vm.keysBackup.restoreFrom(u).fold({ it }, { it.message ?: "Couldn't read the file." })
            }
        }
        TextButton(onClick = { openFile() }) {
            Text("Restore keys from backup file…")
        }
        restoreMsg?.let { Text(it, textAlign = TextAlign.Center) }
    }
}

/** What each installed pack was built from, the packs' downloads, and attribution. */
@Composable
fun AboutScreen(library: Library, vm: LibraryViewModel, onBack: () -> Unit) {
    val built = rememberQuery(library) { library.packMeta("built_at") }
    ScreenScaffold(title = "About", onBack = onBack) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("Library packs", style = MaterialTheme.typography.titleMedium)
            built?.forEach { (p, at) -> Text("${p.name}: built ${at ?: "—"}", style = MaterialTheme.typography.bodySmall) }
            PackList(vm)

            HorizontalDivider()
            Text("Texts and licenses", style = MaterialTheme.typography.titleMedium)
            Text(
                "Each version shows its own source and license in the Versions panel of the reader. " +
                    "Texts marked CC BY-NC may be used for non-commercial purposes only.",
                style = MaterialTheme.typography.bodySmall,
            )
            library.installed.forEach { p ->
                Text(p.name, style = MaterialTheme.typography.titleSmall)
                p.sources.forEach { (name, line) ->
                    Text(name, style = MaterialTheme.typography.labelLarge)
                    Text(line, style = MaterialTheme.typography.bodySmall)
                }
            }
            Text("Lexicons", style = MaterialTheme.typography.titleSmall)
            Text(
                "Separate downloads (Settings or Reference). Each lexicon names its own source and license in Reference.",
                style = MaterialTheme.typography.bodySmall,
            )
            Text(
                "The texts have been converted to plain text; notes and apparatus were removed. Converted texts " +
                    "are shared under the same license as their source.",
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
}
