package app.anereader.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import app.anereader.data.AiClient
import app.anereader.data.AiSettings
import app.anereader.data.ReadingPrefs
import kotlinx.coroutines.launch

@Composable
fun SettingsScreen(
    ai: AiSettings,
    prefs: ReadingPrefs,
    onBack: () -> Unit,
) {
    var key by remember { mutableStateOf(ai.apiKey) }
    var showKey by remember { mutableStateOf(false) }
    var model by remember { mutableStateOf(ai.model) }
    var divineName by remember { mutableStateOf(ai.divineName) }
    var token by remember { mutableStateOf(prefs.githubToken) }
    var status by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    fun save() {
        ai.apiKey = key
        ai.model = model
        ai.divineName = divineName
        prefs.githubToken = token
    }
    // Also save when leaving by the system back gesture.
    DisposableEffect(Unit) { onDispose { save() } }

    ScreenScaffold(title = "Settings", onBack = { save(); onBack() }) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("AI translation and help", style = MaterialTheme.typography.titleMedium)
            Text(
                "Translate a passage or a whole chapter into English or Koine Greek, and select text to " +
                    "translate, parse or define it. Translations are saved on this phone. " +
                    "This uses your own Anthropic API key and is billed to your account. " +
                    "Create a key in the Claude Console at platform.claude.com.",
                style = MaterialTheme.typography.bodyMedium,
            )
            OutlinedTextField(
                value = key,
                onValueChange = { key = it.trim(); status = null },
                label = { Text("Anthropic API key") },
                placeholder = { Text("sk-ant-…") },
                singleLine = true,
                visualTransformation = if (showKey) VisualTransformation.None else PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, autoCorrectEnabled = false),
                trailingIcon = {
                    TextButton(onClick = { showKey = !showKey }) { Text(if (showKey) "Hide" else "Show") }
                },
                modifier = Modifier.fillMaxWidth(),
            )
            Text(
                "The key is stored only on this device, in the app's private storage, and is not included in backups.",
                style = MaterialTheme.typography.bodySmall,
            )

            Text("Model", style = MaterialTheme.typography.titleSmall)
            AiSettings.MODELS.forEach { (id, label) ->
                Row(
                    Modifier
                        .fillMaxWidth()
                        .selectable(selected = model == id, onClick = { model = id; status = null }, role = Role.RadioButton)
                        .padding(vertical = 4.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(selected = model == id, onClick = null)
                    Text(label, Modifier.padding(start = 12.dp))
                }
            }

            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(onClick = { save(); status = "Saved." }) { Text("Save") }
                OutlinedButton(
                    enabled = key.isNotBlank(),
                    onClick = {
                        save()
                        status = "Testing…"
                        scope.launch {
                            status = try {
                                AiClient(key, model).test()
                                "Key works with $model."
                            } catch (e: Exception) {
                                e.message ?: e.toString()
                            }
                        }
                    },
                ) { Text("Test key") }
                if (key.isNotBlank()) {
                    TextButton(onClick = { key = ""; ai.apiKey = ""; status = "Key removed." }) { Text("Remove") }
                }
            }
            status?.let { Text(it) }

            HorizontalDivider()
            Text(
                "When you translate or use these actions, the text, the passages around it, existing translations " +
                    "shown beside it and the work's title are sent to Anthropic. Nothing else from the app is sent.",
                style = MaterialTheme.typography.bodySmall,
            )

            HorizontalDivider()
            Text("Koine Greek translations", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(
                value = divineName,
                onValueChange = { divineName = it },
                label = { Text("Divine name (YHWH) in Koine") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Text(
                "Used when translating Hebrew and Aramaic texts into Koine. Default: ${AiSettings.DEFAULT_DIVINE_NAME}.",
                style = MaterialTheme.typography.bodySmall,
            )

            HorizontalDivider()
            Text("Library download", style = MaterialTheme.typography.titleMedium)
            Text(
                "While the app's GitHub repository is private, the library download needs a GitHub token with read " +
                    "access to it (a fine-grained token with Contents: Read-only). Leave this empty once the repository is public.",
                style = MaterialTheme.typography.bodyMedium,
            )
            OutlinedTextField(
                value = token,
                onValueChange = { token = it.trim() },
                label = { Text("GitHub token (optional)") },
                singleLine = true,
                visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, autoCorrectEnabled = false),
                modifier = Modifier.fillMaxWidth(),
            )
            Text(
                "The token is only sent to github.com when downloading the library.",
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
}
