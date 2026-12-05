package app.anereader.data

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.time.Instant

/**
 * A file on the phone (Documents, Downloads, ...) holding the Anthropic API key, model, Koine
 * divine name and GitHub token, as in the Greek and Spanish readers. The app's own storage is
 * erased on uninstall; this file is not. Save it once: the app keeps write access and rewrites it
 * whenever the keys change. After a reinstall, Restore reads it back.
 *
 * Restore also takes the backup file of David's other reader apps (any file with a "settings"
 * object), but only their API key and model: their GitHub token is for a different repository.
 * Their files are never written to. The file is plain JSON: the key and token are in clear text.
 */
class KeysBackup(private val context: Context, private val ai: AiSettings, private val reading: ReadingPrefs) {

    private val prefs = context.getSharedPreferences(AiSettings.PREFS, Context.MODE_PRIVATE)
    private val io = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    /** The file being kept up to date, if any. */
    val uri: Uri? get() = prefs.getString(URI, null)?.let(Uri::parse)

    fun fileName(u: Uri? = uri): String? {
        u ?: return null
        return try {
            context.contentResolver.query(u, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
                if (c.moveToFirst()) c.getString(0) else null
            } ?: u.lastPathSegment
        } catch (e: Exception) {
            u.lastPathSegment
        }
    }

    fun json(): String = JSONObject()
        .put("app", APP)
        .put("saved", Instant.now().toString())
        .put(
            "settings",
            JSONObject()
                .put("apiKey", ai.apiKey)
                .put("model", ai.model)
                .put("divineName", ai.divineName)
                .put("ghToken", reading.githubToken),
        )
        .toString(1)

    /** Write the keys to a file just chosen with the system's "create document" picker, and keep it. */
    suspend fun saveTo(u: Uri): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            write(u)
            keep(u)
            fileName(u) ?: "the file"
        }
    }

    /** Rewrite the kept file, if there is one (call after the keys change). Runs in the background. */
    fun updateLater() {
        val u = uri ?: return
        io.launch { runCatching { write(u) } }
    }

    /** Read a backup file (this app's or another reader app's) and apply what it holds. */
    suspend fun restoreFrom(u: Uri): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            val text = context.contentResolver.openInputStream(u)?.use { it.readBytes().decodeToString() }
                ?: error("Couldn't open the file.")
            val o = try { JSONObject(text) } catch (e: Exception) { null }
            val s = o?.optJSONObject("settings") ?: error("That isn't a backup file from this app or another reader app.")
            val own = o.optString("app") == APP
            val got = mutableListOf<String>()
            s.optString("apiKey").trim().takeIf { it.isNotEmpty() }?.let { ai.apiKey = it; got += "API key" }
            s.optString("model").trim().takeIf { m -> AiSettings.MODELS.any { it.first == m } }?.let { ai.model = it }
            if (own) {
                s.optString("divineName").trim().takeIf { it.isNotEmpty() }?.let { ai.divineName = it }
                s.optString("ghToken").trim().takeIf { it.isNotEmpty() }?.let { reading.githubToken = it; got += "GitHub token" }
                keep(u)   // our own file: keep it up to date from now on
            }
            val name = fileName(u) ?: "the file"
            when {
                got.isEmpty() -> "$name has no API key or token in it."
                own -> "Restored the ${got.joinToString(" and ")} from $name."
                else -> "Restored the API key from $name (another app's file). " +
                    "Use \"Save backup file\" to make this app's own file."
            }
        }
    }

    /** Stop updating the file (the file itself is left alone). */
    fun forget() {
        uri?.let { u ->
            runCatching {
                context.contentResolver.releasePersistableUriPermission(
                    u, Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION,
                )
            }
        }
        prefs.edit().remove(URI).apply()
    }

    private fun write(u: Uri) {
        val out = context.contentResolver.openOutputStream(u, "wt") ?: error("Couldn't open the file for writing.")
        out.use { it.write(json().toByteArray()) }
    }

    private fun keep(u: Uri) {
        runCatching {
            context.contentResolver.takePersistableUriPermission(
                u, Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION,
            )
        }
        prefs.edit().putString(URI, u.toString()).apply()
    }

    companion object {
        const val APP = "ane-reader"
        const val SUGGESTED_NAME = "ane-reader-keys.json"
        private const val URI = "backup_uri"
    }
}
