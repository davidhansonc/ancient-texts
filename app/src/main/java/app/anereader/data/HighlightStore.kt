package app.anereader.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.anereader.platform.Platform
import app.anereader.platform.SqlDb
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.text.Normalizer

/** The colors of highlights, as in the Greek Bible app. [code] is what is saved. */
enum class HighlightColor(val code: String, val label: String, val rgb: Long) {
    Yellow("y", "Yellow", 0xFFFFD600), Orange("o", "Orange", 0xFFFF9100),
    Red("r", "Red", 0xFFEF4444), Pink("p", "Pink", 0xFFEC4899),
    Purple("v", "Purple", 0xFF9350EB), Blue("b", "Blue", 0xFF2D7DF6),
    Teal("t", "Teal", 0xFF00B2B2), Green("g", "Green", 0xFF3CB446);

    companion object {
        fun of(code: String): HighlightColor = entries.firstOrNull { it.code == code } ?: Yellow
    }
}

/**
 * One end of a highlight: the passage [ref] of chapter [book], and the place of the [word] in it. A version may have a
 * ref more than once: [nth] of them. [fold] is the word itself without accents, to find it again if the text changes.
 */
data class WordPlace(val book: String?, val ref: String, val nth: Int, val word: Int, val fold: String)

/** A group (topic) that highlights can be put in, any number of them. */
data class HighlightGroup(val id: String, val name: String, val color: HighlightColor, val at: Long)

/**
 * Highlighted words of one version of a work. [version] is its key, or [myVersion] of a saved translation, or
 * [scrollVersion] of a Dead Sea Scroll read in place of the Masoretic text. [books] are the chapters it runs over.
 */
data class Highlight(
    val id: String,
    val work: String,
    val version: String,
    val books: List<String?>,
    val from: WordPlace,
    val to: WordPlace,
    val color: HighlightColor,
    val groups: List<String>,
    /** Where it is, for showing: "Genesis 1:1–3". */
    val place: String,
    /** The highlighted words, shortened. */
    val text: String,
    val at: Long,
) {
    companion object {
        fun myVersion(code: String) = "my:$code"
        fun scrollVersion(key: String) = "scroll:$key"
    }
}

/** Everything highlighted, without what was removed. Made anew on each change. */
class Highlights(groups: Collection<HighlightGroup>, highlights: Collection<Highlight>) {
    val groups: List<HighlightGroup> = groups.sortedBy { it.name.lowercase() }
    private val groupById = groups.associateBy { it.id }
    /** Oldest first: a newer one is drawn over an older one. */
    val all: List<Highlight> = highlights.sortedBy { it.at }
    private val byId = highlights.associateBy { it.id }

    fun group(id: String): HighlightGroup? = groupById[id]
    fun highlight(id: String): Highlight? = byId[id]
    /** The groups of [h] that still exist: deleting a group leaves its highlights. */
    fun groupsOf(h: Highlight): List<HighlightGroup> = h.groups.mapNotNull { groupById[it] }
    fun named(name: String): HighlightGroup? = groups.firstOrNull { it.name.equals(name, ignoreCase = true) }
}

/**
 * Your highlights and their groups, in their own database (highlights.db) so they survive library updates: the tables
 * highlights and highlight_groups, a row each with its id, the time it was last changed and the entry itself as JSON.
 * A removed one stays as {"id", "del": true}, so that merging two devices or an export keeps the newest of each.
 * Only these tables go from device to device; which groups are shown, and the last color used, are settings of this one.
 */
class HighlightStore(private val scope: CoroutineScope) {
    private val db: SqlDb by lazy {
        Platform.openDb(Platform.databaseFile("highlights.db"), readOnly = false).also {
            listOf(HIGHLIGHT, GROUP).forEach { t ->
                it.exec("CREATE TABLE IF NOT EXISTS $t (id TEXT NOT NULL PRIMARY KEY, updated_at INTEGER NOT NULL, json TEXT NOT NULL)")
            }
        }
    }
    /** How highlights and groups sync between devices ([SyncManager]): of one changed on both, the newest stays. */
    val synced: List<SyncTable> = listOf(HIGHLIGHT, GROUP).map { t ->
        SyncTable(
            name = t, open = { db }, keys = listOf("id"), text = listOf("json"), numbers = listOf("updated_at"),
            ownsFile = { it == "$t.json" }, fileOf = { "$t.json" },
            conflict = { c -> listOf(if (c.local["updated_at"] as Long > c.remote["updated_at"] as Long) c.local else c.remote) },
            onChanged = { scope.launch(Dispatchers.Main) { load() } },
        )
    }

    private val prefs = Platform.prefs("highlights")
    private val writing = Mutex()

    /** Every entry as JSON, by table and id, with the removed ones. Only touched on the main thread. */
    private val entries = HashMap<Pair<String, String>, JSONObject>()
    private var loaded = false

    /** Changes on every write. */
    var revision by mutableIntStateOf(0)
        private set

    var current: Highlights by mutableStateOf(Highlights(emptyList(), emptyList()))
        private set

    // ---- which are shown
    private var allHidden by mutableStateOf(prefs.getString("hidden", "") == "1")
    private var hiddenGroups by mutableStateOf(prefs.getString("hidden_groups", "").orEmpty().split(",").filter { it.isNotEmpty() }.toSet())

    var showAll: Boolean
        get() = !allHidden
        set(v) { allHidden = !v; prefs.putString("hidden", if (v) "" else "1") }

    /** Whether group [id] is shown; [NO_GROUP] for the highlights in no group. */
    fun isShown(id: String): Boolean = id !in hiddenGroups

    fun setShown(id: String, on: Boolean) {
        hiddenGroups = if (on) hiddenGroups - id else hiddenGroups + id
        prefs.putString("hidden_groups", hiddenGroups.joinToString(","))
    }

    fun isShown(h: Highlight): Boolean {
        val g = current.groupsOf(h)
        return showAll && if (g.isEmpty()) isShown(NO_GROUP) else g.any { isShown(it.id) }
    }

    /** A highlight just made, moved to a group or opened from the list is always seen. */
    fun reveal(h: Highlight) {
        if (isShown(h)) return
        showAll = true
        if (!isShown(h)) setShown(current.groupsOf(h).firstOrNull()?.id ?: NO_GROUP, true)
    }

    // ---- reading and writing
    /** Reads the tables, at the start and again after something else (the sync) has written to them. */
    suspend fun load() {
        val start = System.currentTimeMillis()
        val rows = writing.withLock { withContext(Dispatchers.IO) {
            listOf(HIGHLIGHT, GROUP).flatMap { t -> db.query("SELECT id, json FROM $t") { c -> Triple(t, c.getString(0), c.getString(1)) } }
                .mapNotNull { (t, id, j) -> runCatching { (t to id) to JSONObject(j) }.getOrNull() }.toMap()
        } }
        // What was changed here while they were read is on its way to them.
        val newer = entries.filter { (k, o) -> o.optLong("at") >= start && o.optLong("at") > (rows[k]?.optLong("at") ?: 0L) }
        entries.clear()
        entries.putAll(rows)
        entries.putAll(newer)
        loaded = true
        refresh()
    }

    private fun refresh() {
        fun live(kind: String) = entries.filter { (k, o) -> k.first == kind && !o.optBoolean("del") }.values
        current = Highlights(live(GROUP).mapNotNull { runCatching { readGroup(it) }.getOrNull() },
            live(HIGHLIGHT).mapNotNull { runCatching { readHighlight(it) }.getOrNull() })
    }

    private fun write(list: List<Pair<String, JSONObject>>) {
        list.forEach { (kind, o) ->
            val key = kind to o.getString("id")
            o.put("at", maxOf(System.currentTimeMillis(), (entries[key]?.optLong("at") ?: 0L) + 1))
            entries[key] = o
        }
        save(list)
    }

    private fun save(list: List<Pair<String, JSONObject>>) {
        refresh()
        val rows = list.map { (table, o) -> table to arrayOf<Any?>(o.getString("id"), o.getLong("at"), o.toString()) }
        // One after another, in the order they were made.
        scope.launch { writing.withLock { withContext(Dispatchers.IO) {
            db.transaction { rows.forEach { (table, row) -> db.exec("INSERT OR REPLACE INTO $table (id, updated_at, json) VALUES (?, ?, ?)", row) } }
        } }
            revision++
        }
    }

    fun put(h: Highlight) = write(listOf(HIGHLIGHT to json(h)))
    fun put(g: HighlightGroup) = write(listOf(GROUP to json(g)))
    fun remove(h: Highlight) = write(listOf(HIGHLIGHT to gone(h.id)))
    fun remove(g: HighlightGroup) = write(listOf(GROUP to gone(g.id)))

    // ---- what the panel and the list do
    /** The color and groups of the next highlight: those last used. */
    private var last: Pair<HighlightColor, List<String>>
        get() = HighlightColor.of(prefs.getString("last_color", "").orEmpty()) to
            prefs.getString("last_groups", "").orEmpty().split(",").filter { it.isNotEmpty() }
        set(v) { prefs.putString("last_color", v.first.code); prefs.putString("last_groups", v.second.joinToString(",")) }

    /** Highlights these words, in the color and groups last used; the same words again give the highlight they have. */
    fun add(work: String, version: String, books: List<String?>, from: WordPlace, to: WordPlace, place: String, text: String): Highlight {
        current.all.firstOrNull { it.work == work && it.version == version && it.from == from && it.to == to }?.let { reveal(it); return it }
        val (color, groups) = last
        val h = Highlight(newId(), work, version, books, from, to, color, groups.filter { current.group(it) != null }, place,
            if (text.length > 110) text.take(110).trimEnd() + "…" else text, System.currentTimeMillis())
        reveal(h)
        put(h)
        return current.highlight(h.id) ?: h
    }

    /** A change made in the panel, which the next highlight starts from. */
    fun change(h: Highlight) {
        last = h.color to h.groups
        reveal(h)
        put(h)
    }

    /** The group of that [name], made in [color] if there is none yet; null without a name. */
    fun groupNamed(name: String, color: HighlightColor): HighlightGroup? {
        val n = cleanName(name)
        if (n.isEmpty()) return null
        return current.named(n) ?: HighlightGroup(newId(), n, color, 0).also { put(it) }
    }

    fun rename(g: HighlightGroup, name: String) {
        val n = cleanName(name)
        if (n.isNotEmpty() && n != g.name) put(g.copy(name = n))
    }

    /** A new [color] for a group, and for its highlights that had the old one. */
    fun recolor(g: HighlightGroup, color: HighlightColor) {
        if (g.color == color) return
        write(current.all.filter { it.color == g.color && g.id in it.groups }.map { HIGHLIGHT to json(it.copy(color = color)) } +
            (GROUP to json(g.copy(color = color))))
    }

    /** A color no group has yet. */
    fun nextColor(): HighlightColor =
        HighlightColor.entries.firstOrNull { c -> current.groups.none { it.color == c } } ?: HighlightColor.Yellow

    // ---- backup
    /** Everything, as JSON, for backup or moving to another device. */
    fun exportJson(): String {
        fun list(kind: String) = JSONArray().also { a ->
            entries.filterKeys { it.first == kind }.entries.sortedBy { it.key.second }.forEach { a.put(it.value) }
        }
        return JSONObject().put("format", "ancient-texts-highlights").put("version", 1)
            .put("groups", list(GROUP)).put("highlights", list(HIGHLIGHT)).toString(1)
    }

    /** Merge an export: the newest of each entry stays. Returns how many highlights are new here. */
    fun importJson(text: String): Int {
        check(loaded) { "Your highlights are still being read; try again." }
        val o = JSONObject(text)
        require(o.optString("format") == "ancient-texts-highlights") { "This isn't a file of highlights from this app." }
        val before = current
        val changed = ArrayList<Pair<String, JSONObject>>()
        listOf("groups" to GROUP, "highlights" to HIGHLIGHT).forEach { (name, kind) ->
            val arr = o.optJSONArray(name) ?: JSONArray()
            for (i in 0 until arr.length()) {
                val x = arr.optJSONObject(i) ?: continue
                val id = x.optString("id").ifEmpty { null } ?: continue
                val ok = x.optBoolean("del") || runCatching { if (kind == GROUP) readGroup(x) else readHighlight(x) }.isSuccess
                val old = entries[kind to id]
                if (!ok || old != null && old.optLong("at") >= x.optLong("at")) continue
                x.put("at", x.optLong("at"))
                entries[kind to id] = x
                changed.add(kind to x)
            }
        }
        if (changed.isNotEmpty()) save(changed)
        return current.all.count { before.highlight(it.id) == null }
    }

    companion object {
        /** In place of a group's id: the highlights that are in no group. */
        const val NO_GROUP = "-"
        private const val GROUP = "highlight_groups"
        private const val HIGHLIGHT = "highlights"

        private fun newId() = java.util.UUID.randomUUID().toString()
        private fun cleanName(s: String) = s.replace(Regex("\\s+"), " ").trim().take(60)
        private fun gone(id: String) = JSONObject().put("id", id).put("del", true)

        private fun json(g: HighlightGroup) = JSONObject().put("id", g.id).put("name", g.name).put("color", g.color.code).put("at", g.at)
        private fun readGroup(o: JSONObject) =
            HighlightGroup(o.getString("id"), o.getString("name"), HighlightColor.of(o.optString("color")), o.optLong("at"))

        private fun strings(a: JSONArray): List<String?> = (0 until a.length()).map { if (a.isNull(it)) null else a.getString(it) }
        private fun array(l: List<String?>) = JSONArray().also { a -> l.forEach { a.put(it ?: JSONObject.NULL) } }

        private fun json(p: WordPlace) = JSONObject().put("book", p.book ?: JSONObject.NULL).put("ref", p.ref).put("nth", p.nth)
            .put("word", p.word).put("fold", p.fold)
        private fun readPlace(o: JSONObject) = WordPlace(if (o.isNull("book")) null else o.getString("book"), o.getString("ref"),
            o.optInt("nth"), o.getInt("word"), o.optString("fold"))

        private fun json(h: Highlight) = JSONObject().put("id", h.id).put("work", h.work).put("text_version", h.version)
            .put("books", array(h.books)).put("from", json(h.from)).put("to", json(h.to)).put("color", h.color.code)
            .put("groups", array(h.groups)).put("place", h.place).put("text", h.text).put("at", h.at)
        private fun readHighlight(o: JSONObject) = Highlight(
            id = o.getString("id"), work = o.getString("work"), version = o.getString("text_version"),
            books = strings(o.getJSONArray("books")), from = readPlace(o.getJSONObject("from")), to = readPlace(o.getJSONObject("to")),
            color = HighlightColor.of(o.optString("color")), groups = strings(o.optJSONArray("groups") ?: JSONArray()).filterNotNull(),
            place = o.optString("place"), text = o.optString("text"), at = o.optLong("at"),
        )
    }
}

/** The words of a text by their place, which is how a highlight is kept: it stays on them when accents or vowel points are hidden. */
object TextWords {
    /** Where each word of [s] begins and ends. In Chinese and Japanese, every character counts as a word. */
    fun of(s: String): List<IntRange> {
        val out = ArrayList<IntRange>()
        var start = -1
        var i = 0
        while (i < s.length) {
            val c = s.codePointAt(i)
            val n = Character.charCount(c)
            if (Character.isIdeographic(c)) {
                if (start >= 0) out.add(start until i)
                out.add(i until i + n)
                start = -1
            } else if (Character.isLetterOrDigit(c) || Character.getType(c) == Character.LETTER_NUMBER.toInt()) {
                if (start < 0) start = i
            } else if (!(start >= 0 && (isMark(c) || inside(s, i)))) {
                if (start >= 0) out.add(start until i)
                start = -1
            }
            i += n
        }
        if (start >= 0) out.add(start until s.length)
        return out
    }

    private fun isMark(c: Int) = Character.getType(c).let {
        it == Character.NON_SPACING_MARK.toInt() || it == Character.COMBINING_SPACING_MARK.toInt() || it == Character.ENCLOSING_MARK.toInt() ||
            it == Character.FORMAT.toInt()
    }

    /** An apostrophe within a word or at its end: ἀλλ’, don't. */
    private fun inside(s: String, i: Int): Boolean = s[i] in "᾽᾿ʼ’'" && Character.isLetter(s.codePointBefore(i).let { if (isMark(it)) 'a'.code else it })

    /** [word] with only its letters, without accents and points. */
    fun fold(word: String): String = Normalizer.normalize(word, Normalizer.Form.NFD).filter { Character.isLetterOrDigit(it) || Character.isSurrogate(it) }
        .lowercase().replace('ς', 'σ')

    /** Where the word is that was at [index] and reads [fold]: there, or the nearest same word if the text has changed, or else about there. */
    fun find(s: String, words: List<IntRange>, index: Int, fold: String): Int {
        if (words.isEmpty()) return -1
        if (index in words.indices && fold(s.substring(words[index])) == fold) return index
        return words.indices.filter { fold(s.substring(words[it])) == fold }.minByOrNull { kotlin.math.abs(it - index) }
            ?: index.coerceIn(words.indices)
    }
}
