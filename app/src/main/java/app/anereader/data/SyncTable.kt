package app.anereader.data

import app.anereader.platform.SqlDb
import org.json.JSONObject
import java.security.MessageDigest

/** A table's row as it is synced: column -> String or Long. */
typealias SyncRow = Map<String, Any>

/** A file of the sync repository that has to be written. */
class SyncUpload(val table: SyncTable, val path: String, val rows: Map<String, SyncRow>) {
    val bytes: ByteArray = table.write(rows).toByteArray(Charsets.UTF_8)
    val sha: String = gitBlobSha(bytes)
}

/** The name git gives a file's contents, so that an uploaded file needn't be fetched again. */
fun gitBlobSha(bytes: ByteArray): String =
    MessageDigest.getInstance("SHA-1").run {
        update("blob ${bytes.size}\u0000".toByteArray())
        digest(bytes)
    }.joinToString("") { "%02x".format(it.toInt() and 0xff) }

/**
 * One SQL table of yours (bookmarks, translations...) that syncs between devices through files in a repository.
 *
 * Beside the table, in the same database file, it keeps the rows as they were when they last matched the
 * repository ("base"). What differs from the base changed on this device, and what differs between the base and
 * the repository changed on another: so edits and deletions are found without the app recording them, and a lost
 * database takes its base with it and is filled again rather than read as "everything was deleted".
 *
 * @param keys the columns that say which row it is, the same on every device
 * @param text the other text columns; [numbers] the integer ones
 * @param ownsFile whether a path in the repository belongs to this table
 * @param fileOf the path a row goes to
 * @param conflict the rows to keep when both devices changed (or added) the same row: see [merge]
 */
class SyncTable(
    val name: String,
    private val open: () -> SqlDb,
    private val keys: List<String>,
    private val text: List<String>,
    private val numbers: List<String>,
    val ownsFile: (String) -> Boolean,
    private val fileOf: (SyncRow) -> String,
    private val conflict: (Conflict) -> List<SyncRow>,
    private val onChanged: () -> Unit,
) {
    /** [base] is the row before both changes, null when both devices added it; [taken] holds the keys in use. */
    class Conflict(val base: SyncRow?, val local: SyncRow, val remote: SyncRow, val taken: (SyncRow) -> Boolean)

    private val columns = keys + text + numbers
    private val db: SqlDb by lazy {
        open().also {
            it.exec("CREATE TABLE IF NOT EXISTS sync_base (tbl TEXT NOT NULL, file TEXT NOT NULL, k TEXT NOT NULL, row TEXT NOT NULL, PRIMARY KEY (tbl, file, k))")
            it.exec("CREATE TABLE IF NOT EXISTS sync_files (tbl TEXT NOT NULL, file TEXT NOT NULL, sha TEXT NOT NULL, PRIMARY KEY (tbl, file))")
        }
    }

    private fun keyOf(r: SyncRow): String = keys.joinToString("\u0001") { r[it].toString() }

    // ---- as text ----

    private fun json(r: SyncRow): String = columns.joinToString(",", "{", "}") { c ->
        val v = r.getValue(c)
        quote(c) + ":" + if (v is Long) v.toString() else quote(v.toString())
    }

    private fun row(o: JSONObject): SyncRow = columns.associateWith { c ->
        if (c in numbers) o.optLong(c) else if (o.isNull(c)) "" else o.optString(c)
    }

    /** The file: one row per line, in a fixed order, so that the same rows always give the same file. */
    fun write(rows: Map<String, SyncRow>): String = buildString {
        append("{\"format\":\"$FORMAT\",\"version\":$VERSION,\"table\":").append(quote(name)).append(",\"rows\":[\n")
        append(rows.toSortedMap().values.joinToString(",\n") { json(it) })
        append("\n]}\n")
    }

    fun read(text: String, path: String): Map<String, SyncRow> {
        val o = runCatching { JSONObject(text) }.getOrNull()
        if (o?.optString("format") != FORMAT) throw SyncException("The file $path in the sync repository can't be read.")
        if (o.optInt("version") > VERSION) throw SyncException("Another device has a newer version of this app. Update this one to sync.")
        val rows = o.getJSONArray("rows")
        return (0 until rows.length()).map { row(rows.getJSONObject(it)) }.associateBy { keyOf(it) }
    }

    // ---- the last state shared with the repository ----

    /** Start over when syncing with a repository other than the last one: nothing counts as deleted there. */
    fun useRepository(id: String) = db.transaction {
        if (shas()[""] != id) {
            db.exec("DELETE FROM sync_base WHERE tbl = ?", arrayOf(name))
            db.exec("DELETE FROM sync_files WHERE tbl = ?", arrayOf(name))
            putSha("", id)
        }
    }

    /** Path -> the version of that file the base holds ("" -> the repository). */
    fun shas(): Map<String, String> =
        db.query("SELECT file, sha FROM sync_files WHERE tbl = ?", arrayOf(name)) { it.getString(0) to it.getString(1) }.toMap()

    private fun putSha(file: String, sha: String) =
        db.exec("INSERT OR REPLACE INTO sync_files (tbl, file, sha) VALUES (?, ?, ?)", arrayOf(name, file, sha))

    private fun putBase(file: String, rows: Map<String, SyncRow>, sha: String?) {
        db.exec("DELETE FROM sync_base WHERE tbl = ? AND file = ?", arrayOf(name, file))
        rows.forEach { (k, r) -> db.exec("INSERT INTO sync_base (tbl, file, k, row) VALUES (?, ?, ?, ?)", arrayOf(name, file, k, json(r))) }
        if (sha == null) db.exec("DELETE FROM sync_files WHERE tbl = ? AND file = ?", arrayOf(name, file)) else putSha(file, sha)
    }

    // ---- syncing ----

    private fun localRows(): List<SyncRow> =
        db.query("SELECT ${columns.joinToString()} FROM $name") { c ->
            columns.withIndex().associate { (i, col) -> col to if (col in numbers) c.getLong(i) else c.getString(i) }
        }

    /**
     * Bring in what changed in the repository, whose files of this table are [files] (path -> sha); [fetched] holds
     * the rows of those that aren't the version in the base. Returns the files to write because of changes made here.
     */
    fun pull(files: Map<String, String>, fetched: Map<String, Map<String, SyncRow>>): List<SyncUpload> {
        var changed = false
        val uploads = db.transaction {
            val local = localRows().groupBy(fileOf).mapValues { (_, rows) -> rows.associateBy { keyOf(it) } }
            val bases = HashMap<String, HashMap<String, SyncRow>>()
            db.query("SELECT file, k, row FROM sync_base WHERE tbl = ?", arrayOf(name)) {
                bases.getOrPut(it.getString(0)) { HashMap() }[it.getString(1)] = row(JSONObject(it.getString(2)))
            }
            val paths = (local.keys + bases.keys + files.keys).toSortedSet()
            paths.mapNotNull { path ->
                val sha = files[path]
                val mine = local[path].orEmpty()
                // A file that is gone from the repository was not emptied by a device (that leaves a file without rows).
                val base = if (sha == null) emptyMap() else bases[path].orEmpty()
                val theirs = if (sha == null) emptyMap() else fetched[path] ?: base
                val merged = merge(base, mine, theirs)
                (mine.keys - merged.keys).forEach { k ->
                    db.exec("DELETE FROM $name WHERE ${keys.joinToString(" AND ") { "$it = ?" }}", keys.map { mine.getValue(k)[it] }.toTypedArray())
                    changed = true
                }
                merged.forEach { (k, r) ->
                    if (mine[k] != r) {
                        db.exec("INSERT OR REPLACE INTO $name (${columns.joinToString()}) VALUES (${columns.joinToString { "?" }})",
                            columns.map { r[it] }.toTypedArray())
                        changed = true
                    }
                }
                if (sha == null || path in fetched) putBase(path, theirs, sha)
                if (merged != theirs) SyncUpload(this, path, merged) else null
            }
        }
        if (changed) onChanged()
        return uploads
    }

    /** The repository now holds [u]. */
    fun pushed(u: SyncUpload) = db.transaction { putBase(u.path, u.rows, u.sha) }

    /** Both sides' changes since [base]. A row deleted on one side and changed on the other is kept. */
    fun merge(base: Map<String, SyncRow>, local: Map<String, SyncRow>, remote: Map<String, SyncRow>): Map<String, SyncRow> {
        val out = HashMap<String, SyncRow>()
        (base.keys + local.keys + remote.keys).forEach { k ->
            val b = base[k]; val l = local[k]; val r = remote[k]
            val keep = when {
                l == r || r == b -> listOfNotNull(l)
                l == b -> listOfNotNull(r)
                l == null || r == null -> listOfNotNull(l, r)
                else -> conflict(Conflict(b, l, r) { x -> keyOf(x).let { it in local || it in remote || it in out } })
            }
            keep.forEach { out[keyOf(it)] = it }
        }
        return out
    }

    companion object {
        private const val FORMAT = "ancient-texts-sync"
        private const val VERSION = 1

        /** [s] as part of a file name that GitHub takes as it is. */
        fun fileName(s: String): String = buildString {
            s.toByteArray(Charsets.UTF_8).forEach { b ->
                val c = (b.toInt() and 0xff).toChar()
                if (c in 'a'..'z' || c in 'A'..'Z' || c in '0'..'9' || c in ".-") append(c) else append("_%02x".format(c.code))
            }
        }

        /** Column by column, what one side changed; where both changed a column, the one in the repository. */
        fun mergeColumns(c: Conflict): SyncRow = c.remote.mapValues { (col, r) ->
            val l = c.local.getValue(col)
            if (c.base != null && r == c.base[col]) l else r
        }

        // org.json writes some characters differently on Android and the Mac; the files must come out the same.
        private fun quote(s: String): String = buildString {
            append('"')
            s.forEach { ch ->
                when {
                    ch == '"' || ch == '\\' -> append('\\').append(ch)
                    ch == '\n' -> append("\\n")
                    ch < ' ' -> append("\\u%04x".format(ch.code))
                    else -> append(ch)
                }
            }
            append('"')
        }
    }
}
