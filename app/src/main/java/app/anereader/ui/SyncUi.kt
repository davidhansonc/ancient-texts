package app.anereader.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import app.anereader.data.SyncManager
import app.anereader.data.SyncSettings
import app.anereader.platform.Platform
import java.text.DateFormat
import java.util.Date

private const val NEW_REPO = "https://github.com/new?name=${SyncSettings.DEFAULT_REPO}&visibility=private&description=Ancient+Texts+bookmarks+and+translations"
private const val NEW_TOKEN = "https://github.com/settings/personal-access-tokens/new?name=Ancient+Texts+sync&contents=write&expires_in=none"

/** Settings: connect this device to the private repository that keeps your devices in step, and how syncing is going. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun SyncSection(sync: SyncManager, onKeysChanged: () -> Unit) {
    val settings = sync.settings
    Text("Sync between devices", style = MaterialTheme.typography.titleMedium)
    if (settings.on) {
        Text(
            "Bookmarks with their notes, highlights and saved translations sync through ${settings.repo} on GitHub: when you " +
                "open the app, every few minutes while it is open, and after a change. Your API key and the token are not synced.",
            style = MaterialTheme.typography.bodyMedium,
        )
        Text(
            when {
                sync.running -> "Syncing…"
                sync.lastSync == 0L -> "Not synced yet."
                else -> "Last synced: " + DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(Date(sync.lastSync))
            },
            style = MaterialTheme.typography.bodySmall,
        )
        sync.problem?.takeIf { !sync.running }?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            MainButton(onClick = { sync.now() }, enabled = !sync.running) { Text("Sync now") }
            TextButton(onClick = { sync.disconnect(); onKeysChanged() }) { Text("Stop syncing") }
        }
        return
    }

    var token by remember { mutableStateOf("") }
    var repo by remember { mutableStateOf(settings.repo) }
    Text(
        "Keep bookmarks with their notes, highlights and saved translations the same on your phone and Mac, through a private " +
            "repository in your GitHub account.\n\n" +
            "1. Create the repository (once). It must be private.\n" +
            "2. Create a token: under Repository access choose \"Only select repositories\" and pick ${SyncSettings.DEFAULT_REPO}. " +
            "Contents is already set to Read and write.\n" +
            "3. Paste the token here, and on your other device too.",
        style = MaterialTheme.typography.bodyMedium,
    )
    FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        OutlinedButton(onClick = { Platform.openExternal(NEW_REPO, "A browser") }) { Text("1. Create repository") }
        OutlinedButton(onClick = { Platform.openExternal(NEW_TOKEN, "A browser") }) { Text("2. Create token") }
    }
    OutlinedTextField(
        value = repo, onValueChange = { repo = it }, label = { Text("Repository") }, singleLine = true,
        modifier = Modifier.fillMaxWidth(),
    )
    OutlinedTextField(
        value = token, onValueChange = { token = it.trim() }, label = { Text("GitHub token") },
        placeholder = { Text("github_pat_…") }, singleLine = true,
        visualTransformation = PasswordVisualTransformation(),
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, autoCorrectEnabled = false),
        modifier = Modifier.fillMaxWidth(),
    )
    MainButton(
        enabled = token.isNotEmpty() && repo.isNotBlank(),
        onClick = { settings.repo = repo; settings.token = token; onKeysChanged(); sync.now() },
    ) { Text("Start syncing") }
}

/** A line on the screens of synced things, when syncing has stopped until you do something. */
@Composable
fun SyncProblem(problem: String) =
    Text("Not syncing: $problem See Settings.", Modifier.padding(16.dp), color = MaterialTheme.colorScheme.error,
        style = MaterialTheme.typography.bodySmall)
