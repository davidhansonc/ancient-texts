package app.anereader.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import app.anereader.platform.Platform
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.drop
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.IOException

/** The GitHub token and repository. In the same private settings as the API key, so never synced or backed up by Android. */
class SyncSettings {
    private val prefs = Platform.prefs(AiSettings.PREFS)
    private var tokenState by mutableStateOf(prefs.getString("sync_token", "") ?: "")

    var token: String
        get() = tokenState
        set(v) { tokenState = v.trim(); prefs.putString("sync_token", tokenState) }

    var repo: String
        get() = prefs.getString("sync_repo", "")?.takeIf { it.isNotBlank() } ?: DEFAULT_REPO
        set(v) = prefs.putString("sync_repo", v.trim().removePrefix("https://github.com/").trim('/'))

    var lastSync: Long
        get() = prefs.getLong("sync_last", 0L)
        set(v) = prefs.putLong("sync_last", v)

    val on: Boolean get() = token.isNotEmpty()

    companion object {
        const val DEFAULT_REPO = "ancient-texts-sync"
    }
}

/** Brings [tables] and one repository into the same state. Keeps what it learned about the repository between runs. */
class SyncEngine(private val repo: GitHubRepo, private val tables: List<SyncTable>, private val device: String) {
    private var head: String? = null              // the commit that [files] describes
    private var files: Map<String, String> = emptyMap()
    private var behind: String? = null            // the commit ours replaced: GitHub may still answer with it for a moment

    /** Returns how many files were sent and received. */
    suspend fun run(): Int = withContext(Dispatchers.IO) {
        if (!repo.isPrivate) throw SyncException("${repo.fullName} is public, so anyone could read what you save. Make it private to sync.")
        tables.forEach { it.useRepository(repo.id) }
        var moved = 0
        repeat(TRIES) {
            var now = repo.head()
            if (now == null) {
                repo.start()
                now = repo.head()
            }
            if (now == null || now == behind) { delay(1500); return@repeat }
            if (now != head) { files = repo.files(now); head = now }

            val uploads = tables.flatMap { t ->
                val theirs = files.filterKeys(t.ownsFile)
                val have = t.shas()
                val fetched = theirs.filter { (path, sha) -> have[path] != sha }.mapValues { (path, sha) -> t.read(repo.read(sha), path) }
                moved += fetched.size
                t.pull(theirs, fetched)
            }
            if (batches(uploads).all { push(it) }) return@withContext moved + uploads.size
        }
        throw SyncException("The other device is syncing too. This one will try again.", passing = true)
    }

    private fun push(batch: List<SyncUpload>): Boolean {
        val parent = head ?: return false
        val made = repo.commit(parent, "Sync from $device", batch.map { it.path to it.bytes }) ?: return false
        batch.forEach { it.table.pushed(it) }
        behind = parent
        head = made
        files = files + batch.associate { it.path to it.sha }
        return true
    }

    /** Commits of a few megabytes at most. */
    private fun batches(uploads: List<SyncUpload>): List<List<SyncUpload>> {
        val out = ArrayList<MutableList<SyncUpload>>()
        var size = 0
        uploads.forEach { u ->
            if (out.isEmpty() || size + u.bytes.size > BATCH) { out.add(ArrayList()); size = 0 }
            out.last().add(u)
            size += u.bytes.size
        }
        return out
    }

    private companion object {
        const val TRIES = 6
        const val BATCH = 4_000_000
    }
}

/**
 * Syncs by itself: when the app comes to the front, every few minutes while it is there, and shortly after a change.
 * Use from the main thread.
 *
 * @param revision grows with every change to what is synced
 * @param busy true while a chapter is being translated, whose numbering (see [Rendering]) must not move under it
 */
class SyncManager(
    private val scope: CoroutineScope,
    val settings: SyncSettings,
    private val tables: List<SyncTable>,
    private val revision: () -> Int,
    private val busy: () -> Boolean,
) {
    var running by mutableStateOf(false)
        private set
    /** Why the last sync failed, or null. */
    var problem: String? by mutableStateOf(null)
        private set
    /** Whether [problem] needs you, as opposed to a connection that comes back by itself. */
    var needsYou by mutableStateOf(false)
        private set
    var lastSync by mutableStateOf(settings.lastSync)
        private set

    private var job: Job? = null
    private var again = false
    private var synced = -1           // the revision that the last sync left everything at
    private var lastTry = 0L
    private var engine: SyncEngine? = null
    private var engineFor = ""

    init {
        scope.launch {
            snapshotFlow { revision() }.drop(1).collectLatest {
                delay(AFTER_CHANGE)
                flush()
            }
        }
    }

    /** Sync if something changed here. */
    fun flush() {
        if (settings.on && revision() != synced) now()
    }

    /** Sync unless that just happened (the window came to the front, or some minutes passed). */
    fun auto() {
        if (settings.on && System.currentTimeMillis() - lastTry > MIN_GAP) now()
    }

    fun now() {
        if (!settings.on) return
        if (job?.isActive == true) { again = true; return }
        job = scope.launch {
            do {
                again = false
                while (busy()) delay(3000)
                once()
            } while (again)
        }
    }

    private suspend fun once() {
        running = true
        lastTry = System.currentTimeMillis()
        val before = revision()
        try {
            val key = settings.token + " " + settings.repo
            val e = engine?.takeIf { engineFor == key }
                ?: SyncEngine(withContext(Dispatchers.IO) { GitHubRepo.open(settings.token, settings.repo) }, tables, Platform.device)
                    .also { engine = it; engineFor = key }
            e.run()
            // Bringing changes in also raises the revision; at worst this costs one more look.
            synced = before
            lastSync = System.currentTimeMillis()
            settings.lastSync = lastSync
            problem = null
            needsYou = false
        } catch (e: CancellationException) {
            throw e
        } catch (e: SyncException) {
            engine = null   // the repository may have been renamed, made public or replaced
            problem = e.message
            needsYou = !e.passing
        } catch (e: IOException) {
            problem = "Couldn't reach GitHub. Syncing goes on when there is a connection."
            needsYou = false
        } catch (e: Exception) {
            engine = null
            problem = "Sync failed: ${e.message ?: e}"
            needsYou = true
        } finally {
            running = false
        }
    }

    /** Stop syncing on this device. What is saved stays, here and on GitHub. */
    fun disconnect() {
        job?.cancel()
        settings.token = ""
        engine = null
        problem = null
        needsYou = false
    }

    private companion object {
        const val AFTER_CHANGE = 5_000L
        const val MIN_GAP = 10_000L
    }
}
