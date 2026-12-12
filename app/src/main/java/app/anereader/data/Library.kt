package app.anereader.data

import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import java.io.File

data class Group(
    val id: Long,
    val parentId: Long?,
    val name: String,
    val nameNative: String?,
    val info: String?,
    val workCount: Int,
)

data class Work(
    val id: Long,
    val groupId: Long,
    val key: String,
    val title: String,
    val titleNative: String?,
    val info: String?,
    val citation: String,
    val bookCount: Int,
    val firstBookId: Long,
)

data class Version(
    val id: Long,
    val key: String,
    val label: String,
    val language: String,
    val kind: String,        // original | ancient | english | modern
    val rtl: Boolean,
    val license: String?,
    val source: String?,
) {
    val isEnglish: Boolean get() = language == "en"
    /** "Greek · Septuagint (Rahlfs 1935)" -> "Septuagint (Rahlfs 1935)" */
    val shortLabel: String get() = label.substringAfter(" · ")
    val languageName: String get() = LANGUAGES[language] ?: label.substringBefore(" · ")
}

data class Book(
    val id: Long,
    val workId: Long,
    val ref: String?,        // null when the work is a single book
    val label: String,
    val ord: Int,
)

data class Passage(
    val id: Long,
    val versionId: Long,
    val ref: String,
    val text: String,
)

/** A book plus what the reader screen needs around it. */
data class BookContext(
    val book: Book,
    val work: Work,
    val groupName: String,
    val versions: List<Version>,
    val prevBookId: Long?,
    val nextBookId: Long?,
)

val LANGUAGES = mapOf(
    "hbo" to "Hebrew", "arc" to "Aramaic", "syc" to "Syriac", "grc" to "Greek", "lat" to "Latin",
    "cop" to "Coptic", "egy" to "Egyptian", "sux" to "Sumerian", "akk" to "Akkadian", "elx" to "Elamite",
    "xhu" to "Hurrian", "xur" to "Urartian", "uga" to "Ugaritic", "hit" to "Hittite", "peo" to "Old Persian",
    "qeb" to "Eblaite", "nlc" to "Akkadian", "qcu" to "Cuneiform", "en" to "English", "de" to "German",
    "fr" to "French", "it" to "Italian", "es" to "Spanish",
)

/**
 * Read-only access to ane.db (built by pipeline/build_db.py).
 * Row ids change on every rebuild, so anything saved across launches
 * (reading position, saved translations) is keyed by work key + refs instead.
 */
class Library private constructor(private val db: SQLiteDatabase) {

    fun close() = db.close()

    fun meta(key: String): String? =
        query("SELECT value FROM meta WHERE key = ?", arrayOf(key)) { it.getString(0) }.firstOrNull()

    fun groups(parentId: Long?): List<Group> = query(
        "$GROUP_SELECT WHERE parent_id ${if (parentId == null) "IS NULL" else "= ?"} ORDER BY sort_key",
        parentId?.let { arrayOf(it.toString()) },
        ::readGroup,
    )

    fun group(id: Long): Group? =
        query("$GROUP_SELECT WHERE id = ?", arrayOf(id.toString()), ::readGroup).firstOrNull()

    /** Ancestors from the top down, ending with the group itself. */
    fun groupPath(id: Long): List<Group> {
        val out = ArrayDeque<Group>()
        var g = group(id)
        while (g != null) {
            out.addFirst(g)
            g = g.parentId?.let { group(it) }
        }
        return out.toList()
    }

    fun works(groupId: Long, limit: Int = 5000, offset: Int = 0): List<Work> = query(
        "$WORK_SELECT WHERE w.group_id = ? ORDER BY w.sort_key LIMIT $limit OFFSET $offset",
        arrayOf(groupId.toString()),
        ::readWork,
    )

    fun work(id: Long): Work? =
        query("$WORK_SELECT WHERE w.id = ?", arrayOf(id.toString()), ::readWork).firstOrNull()

    fun workByKey(key: String): Work? =
        query("$WORK_SELECT WHERE w.key = ?", arrayOf(key), ::readWork).firstOrNull()

    /** Title search across the whole library, or within one group's subtree. */
    fun searchWorks(folded: String, limit: Int = 200): List<Work> = query(
        "$WORK_SELECT WHERE w.search LIKE ? ORDER BY length(w.title), w.title LIMIT $limit",
        arrayOf("%${folded.replace("%", "").replace("_", "")}%"),
        ::readWork,
    )

    fun books(workId: Long): List<Book> = query(
        "SELECT id, work_id, ref, label, ord FROM books WHERE work_id = ? ORDER BY ord",
        arrayOf(workId.toString()),
    ) { Book(it.getLong(0), it.getLong(1), it.getStringOrNull(2), it.getString(3), it.getInt(4)) }

    fun versions(workId: Long): List<Version> = query(
        "SELECT id, key, label, language, kind, rtl, license, source FROM versions WHERE work_id = ? ORDER BY ord",
        arrayOf(workId.toString()),
    ) {
        Version(it.getLong(0), it.getString(1), it.getString(2), it.getString(3), it.getString(4),
            it.getInt(5) != 0, it.getStringOrNull(6), it.getStringOrNull(7))
    }

    fun bookContext(bookId: Long): BookContext? {
        val book = query(
            "SELECT id, work_id, ref, label, ord FROM books WHERE id = ?",
            arrayOf(bookId.toString()),
        ) { Book(it.getLong(0), it.getLong(1), it.getStringOrNull(2), it.getString(3), it.getInt(4)) }
            .firstOrNull() ?: return null
        val work = work(book.workId) ?: return null
        fun sibling(ord: Int): Long? = query(
            "SELECT id FROM books WHERE work_id = ? AND ord = ?",
            arrayOf(book.workId.toString(), ord.toString()),
        ) { it.getLong(0) }.firstOrNull()
        return BookContext(
            book = book,
            work = work,
            groupName = group(work.groupId)?.name ?: "",
            versions = versions(work.id),
            prevBookId = sibling(book.ord - 1),
            nextBookId = sibling(book.ord + 1),
        )
    }

    /** Passages of one book in the given versions, each version in its own order. */
    fun passages(bookId: Long, versionIds: Collection<Long>): Map<Long, List<Passage>> {
        if (versionIds.isEmpty()) return emptyMap()
        val ids = versionIds.joinToString(",")
        return query(
            "SELECT id, version_id, ref, text FROM passages WHERE book_id = ? AND version_id IN ($ids) ORDER BY version_id, ord",
            arrayOf(bookId.toString()),
        ) { Passage(it.getLong(0), it.getLong(1), it.getString(2), it.getString(3)) }
            .groupBy { it.versionId }
    }

    /** The versions that have passage [ref] in a book, with their text. */
    fun versionsAt(bookId: Long, ref: String): List<Pair<Version, String>> {
        val book = bookContext(bookId) ?: return emptyList()
        val byId = book.versions.associateBy { it.id }
        return query(
            "SELECT version_id, text FROM passages WHERE book_id = ? AND ref = ?",
            arrayOf(bookId.toString(), ref),
        ) { (byId[it.getLong(0)]) to it.getString(1) }
            .mapNotNull { (v, t) -> v?.let { it to t } }
            .distinctBy { it.first.id }
            .sortedBy { book.versions.indexOf(it.first) }
    }

    /** Find a book by its stable identity (work key + book ref). */
    fun findBook(workKey: String, bookRef: String?): Long? {
        val sql = "SELECT b.id FROM books b JOIN works w ON w.id = b.work_id WHERE w.key = ? AND " +
            if (bookRef == null) "b.ref IS NULL" else "b.ref = ?"
        val args = if (bookRef == null) arrayOf(workKey) else arrayOf(workKey, bookRef)
        return query(sql, args) { it.getLong(0) }.firstOrNull()
    }

    private fun <T> query(sql: String, args: Array<String>? = null, map: (Cursor) -> T): List<T> =
        db.rawQuery(sql, args).use { c ->
            buildList { while (c.moveToNext()) add(map(c)) }
        }

    private fun readGroup(c: Cursor) = Group(
        id = c.getLong(0), parentId = if (c.isNull(1)) null else c.getLong(1), name = c.getString(2),
        nameNative = c.getStringOrNull(3), info = c.getStringOrNull(4), workCount = c.getInt(5),
    )

    private fun readWork(c: Cursor) = Work(
        id = c.getLong(0), groupId = c.getLong(1), key = c.getString(2), title = c.getString(3),
        titleNative = c.getStringOrNull(4), info = c.getStringOrNull(5), citation = c.getString(6),
        bookCount = c.getInt(7), firstBookId = c.getLong(8),
    )

    companion object {
        private const val GROUP_SELECT =
            "SELECT id, parent_id, name, name_native, info, work_count FROM groups"
        private const val WORK_SELECT = """
            SELECT w.id, w.group_id, w.key, w.title, w.title_native, w.info, w.citation,
                   (SELECT COUNT(*) FROM books b WHERE b.work_id = w.id),
                   (SELECT b.id FROM books b WHERE b.work_id = w.id ORDER BY b.ord LIMIT 1)
            FROM works w"""

        fun open(file: File): Library = Library(
            SQLiteDatabase.openDatabase(
                file.path, null,
                SQLiteDatabase.OPEN_READONLY or SQLiteDatabase.NO_LOCALIZED_COLLATORS,
            ),
        )
    }
}

private fun Cursor.getStringOrNull(i: Int): String? = if (isNull(i)) null else getString(i)
