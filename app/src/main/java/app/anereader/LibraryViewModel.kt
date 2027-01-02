package app.anereader

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import app.anereader.data.AiSettings
import app.anereader.data.ChatSeed
import app.anereader.data.ChatStore
import app.anereader.data.ChatTools
import app.anereader.data.Lexicon
import app.anereader.data.ReadingSpot
import app.anereader.data.KeysBackup
import app.anereader.data.Library
import app.anereader.data.LexiconDb
import app.anereader.data.PackLibrary
import app.anereader.data.Packs
import kotlinx.coroutines.sync.withLock
import app.anereader.data.LibraryInstaller
import app.anereader.data.LibraryManifest
import app.anereader.data.ReadingPrefs
import app.anereader.data.ScrollDb
import app.anereader.data.SyncManager
import app.anereader.data.SyncSettings
import app.anereader.data.TranslationStore
import app.anereader.data.Translator
import app.anereader.platform.Platform
import java.net.URI
import java.net.URLDecoder
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

sealed interface LibraryState {
    data object Loading : LibraryState
    /** No database yet: the setup screen offers the download. */
    data class Missing(val manifest: LibraryManifest?, val error: String?) : LibraryState
    data class Ready(val library: Library, val generation: Int) : LibraryState
}

/** What the Reference screen opens with: a word or selection, and where it came from. */
data class ReferenceRequest(
    val query: String,
    val context: String = "",
    val source: String = "",
    val language: String = "",    // language name, e.g. "Hebrew"
)

/** A passage to open: from another app (ancienttexts://open?...) or from a link in the AI chat ([inApp]). */
data class DeepLink(
    val workKey: String,
    val bookRef: String?,
    val ref: String?,
    val version: String? = null,   // a version key to show (added beside the main text if needed)
    val inApp: Boolean = false,    // opened from inside the app: Back returns there
)

sealed interface UpdateState {
    data object Idle : UpdateState
    data object Checking : UpdateState
    data object UpToDate : UpdateState
    data class Available(val manifest: LibraryManifest) : UpdateState
    data class AppTooOld(val manifest: LibraryManifest) : UpdateState
    data class Downloading(val progress: Float) : UpdateState
    data class Failed(val message: String) : UpdateState
}

/** Owns the open Library and the install/update flow; survives rotation. */
class LibraryViewModel : ViewModel() {

    val prefs = ReadingPrefs()
    val ai = AiSettings()
    private val syncSettings = SyncSettings()
    val keysBackup = KeysBackup(ai, syncSettings)
    val translations = TranslationStore()
    val bookmarks = app.anereader.data.BookmarkStore()
    val highlights = app.anereader.data.HighlightStore(viewModelScope)
    /** Runs AI translations; lives here so a chapter keeps translating when you leave the reader. */
    val translator = Translator(translations, ai, viewModelScope)

    /** Keeps what you saved the same on your devices, through a private GitHub repository. */
    val sync = SyncManager(viewModelScope, syncSettings, listOf(bookmarks.synced, translations.synced) + highlights.synced,
        revision = { bookmarks.revision + translations.revision + highlights.revision }, busy = { translator.busy })

    var state: LibraryState by mutableStateOf(LibraryState.Loading)
        private set

    /** The joined lexicon downloads; null until one is installed. */
    var lexicon: Lexicon? by mutableStateOf(null)
        private set

    /** The Dead Sea Scrolls lined up with the Hebrew Bible, bundled with the app; null until opened. */
    var scrolls: ScrollDb? by mutableStateOf(null)
        private set
    /** The scroll read in place of the Masoretic text ([app.anereader.data.Scroll.key]), or null. */
    var followScroll: String? by mutableStateOf(null)

    /**
     * One download: a pack (library database) or a lexicon database, each with its own manifest,
     * installed version and update state. Packs and lexicons work the same way; only what is reopened
     * after a swap differs.
     */
    inner class Slot(
        val key: String,
        val name: String,
        dbName: String,
        private val manifestUrl: String,
        private val maxSchema: () -> Int,
        private val isLexicon: Boolean,
    ) {
        val installer = LibraryInstaller(dbName)
        var update: UpdateState by mutableStateOf(UpdateState.Idle)
            private set
        var installed: Boolean by mutableStateOf(installer.isInstalled())
            private set
        private var job: Job? = null
        private val prefKey = (if (isLexicon) "lexicon|" else "pack|") + key

        fun check() {
            if (job?.isActive == true) return
            update = UpdateState.Checking
            job = viewModelScope.launch {
                update = try {
                    val m = installer.fetchManifest(manifestUrl)
                    when {
                        m.schemaVersion > maxSchema() -> UpdateState.AppTooOld(m)
                        installer.isInstalled() && m.version <= prefs.installedVersion(prefKey) -> UpdateState.UpToDate
                        else -> UpdateState.Available(m)
                    }
                } catch (e: Exception) {
                    UpdateState.Failed(if (e is java.io.FileNotFoundException) "Not published yet." else e.message ?: e.toString())
                }
            }
        }

        fun download(manifest: LibraryManifest) {
            if (job?.isActive == true) return
            update = UpdateState.Downloading(0f)
            job = viewModelScope.launch {
                try {
                    installer.download(manifest) { p -> update = UpdateState.Downloading(p) }
                    // Past this point the swap must finish even if the user cancels.
                    withContext(NonCancellable) {
                        swap {
                            withContext(Dispatchers.IO) { installer.commit() }
                            prefs.setInstalledVersion(prefKey, manifest.version)
                        }
                        installed = true
                        update = UpdateState.UpToDate
                    }
                } catch (e: CancellationException) {
                    installer.cleanUp()
                    update = UpdateState.Idle
                    throw e
                } catch (e: Exception) {
                    installer.cleanUp()
                    update = UpdateState.Failed(e.message ?: e.toString())
                }
            }
        }

        fun cancel() {
            job?.cancel()
        }

        /** Delete the database (the saved translations and bookmarks stay). */
        fun remove() {
            if (job?.isActive == true) return
            viewModelScope.launch {
                swap {
                    withContext(Dispatchers.IO) { installer.dbFile.delete() }
                    prefs.setInstalledVersion(prefKey, 0L)
                }
                installed = false
                update = UpdateState.Idle
            }
        }

        /** Close what uses this database, run [block], reopen. */
        private suspend fun swap(block: suspend () -> Unit) = swapLock.withLock {
            if (isLexicon) {
                lexicon?.close()
                lexicon = null
                block()
                openLexicons()
            } else {
                (state as? LibraryState.Ready)?.library?.close()
                state = LibraryState.Loading
                block()
                openLibrary()
            }
        }
    }

    private val swapLock = kotlinx.coroutines.sync.Mutex()

    /** The library packs, in the order of [Packs.all]. */
    val packs: List<Slot> = Packs.all.map {
        Slot(it.key, it.name, it.dbName, it.manifestUrl, { Platform.supportedSchema }, isLexicon = false)
    }

    /** The lexicon downloads, in the order of [Packs.lexicons]. */
    val lexicons: List<Slot> = Packs.lexicons.map {
        Slot(it.key, it.name, it.dbName, it.manifestUrl, { LEXICON_SCHEMA }, isLexicon = true)
    }

    fun pack(key: String): Slot? = packs.firstOrNull { it.key == key }
    fun lexiconSlot(key: String): Slot? = lexicons.firstOrNull { it.key == key }

    /** The lexicon downloads that go with the installed packs (or all of them, before any pack is installed). */
    fun lexiconsForInstalledPacks(): List<Slot> {
        var keys = Packs.all.filter { pack(it.key)?.installed == true }.mapNotNull { it.lexicon }.toSet()
        if ("ane" in keys) keys = keys + "parsing"      // the ANE, Greek and Latin packs: parsing goes with them
        return if (keys.isEmpty()) lexicons else lexicons.filter { it.key in keys }
    }

    // ---- AI chat ----
    private val chatTools = ChatTools(
        library = { (state as? LibraryState.Ready)?.library },
        lexicon = { lexicon },
    )
    val chats = ChatStore(viewModelScope, ai, chatTools)
    /** AI search and word search (the Search tab). */
    val search = app.anereader.data.AiSearch(viewModelScope, ai, chatTools,
        library = { (state as? LibraryState.Ready)?.library }, lexicon = { lexicon })
    /** Where the reader is, for the chat (set by the reader screen). */
    var readingSpot: ReadingSpot? = null
    /** Which of the study tabs (chat, search, reference) the top-bar button opens. */
    var studyTab: String = "chat"
    /** The word or selection the Reference screen opens with. */
    var pendingReference: ReferenceRequest? by mutableStateOf(null)

    fun startChat(seed: ChatSeed) = chats.startSeeded(seed)

    /** A link from another app waiting to be opened (ancienttexts://open?w=<work key>&b=<book ref>&r=<passage ref>):
     *  the reader opens that book at that passage once the library is ready. */
    var pendingLink: DeepLink? by mutableStateOf(null)

    /** A reference from another app (ancienttexts://goto?q=...), shown in the Go to box. */
    var pendingGoTo: String? by mutableStateOf(null)

    private var generation = 0

    init {
        viewModelScope.launch { load() }
        viewModelScope.launch { runCatching { highlights.load() } }
        viewModelScope.launch { swapLock.withLock { openLexicons() } }
        viewModelScope.launch { scrolls = withContext(Dispatchers.IO) { runCatching { ScrollDb.open() }.getOrNull() } }
    }

    private suspend fun openLexicons() {
        val dbs = Packs.lexicons.mapNotNull { lp ->
            val slot = lexiconSlot(lp.key) ?: return@mapNotNull null
            slot.installer.cleanUp()
            if (!slot.installer.isInstalled()) return@mapNotNull null
            runCatching { withContext(Dispatchers.IO) { LexiconDb.open(slot.installer.dbFile, lp.index) } }.getOrNull()
        }
        lexicon = if (dbs.isEmpty()) null else Lexicon(dbs)
    }

    private suspend fun load() {
        try {
            swapLock.withLock {
                packs.forEach { it.installer.cleanUp() }
                openLibrary()
            }
            if (state is LibraryState.Missing) packs.forEach { it.check() }
        } catch (e: Exception) {
            state = LibraryState.Missing(null, e.message ?: e.toString())
        }
    }

    /** Open every installed pack as one Library; Missing when there is none. */
    private suspend fun openLibrary() {
        val opened = withContext(Dispatchers.IO) {
            Packs.all.mapNotNull { p ->
                val slot = pack(p.key) ?: return@mapNotNull null
                if (!slot.installer.isInstalled()) return@mapNotNull null
                runCatching { p to PackLibrary.open(slot.installer.dbFile) }.getOrNull()
            }
        }
        state = if (opened.isEmpty()) LibraryState.Missing(null, null) else LibraryState.Ready(Library.of(opened), ++generation)
    }

    /**
     * A link from another app: ancienttexts://open?w=bible.MAL&b=3&r=23 opens Malachi 3 at verse 23 (see AppNav);
     * ancienttexts://goto?q=... shows the Go to box with that reference.
     */
    fun openLink(link: String) {
        val u = runCatching { URI(link) }.getOrNull() ?: return
        if (u.scheme !in LINK_SCHEMES) return
        val q = (u.rawQuery ?: "").split('&').mapNotNull { kv ->
            val i = kv.indexOf('=')
            if (i <= 0) null else kv.substring(0, i) to URLDecoder.decode(kv.substring(i + 1), "UTF-8")
        }.toMap().filterValues { it.isNotBlank() }
        when (u.host) {
            "goto" -> q["q"]?.let { pendingGoTo = it }
            "open" -> q["w"]?.let { w -> pendingLink = DeepLink(w, q["b"], q["r"]) }
        }
    }

    override fun onCleared() {
        (state as? LibraryState.Ready)?.library?.close()
        lexicon?.close()
        scrolls?.close()
    }

    companion object {
        const val LEXICON_SCHEMA = 1
        /** ancienttexts:// is this app's own; the single-library apps' links open here too. */
        val LINK_SCHEMES = setOf("ancienttexts", "anereader", "religionreader")
    }
}
