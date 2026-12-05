package app.anereader.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

/** One saved AI translation of one passage. Keyed by work key + book ref + passage ref + target. */
data class SavedTranslation(
    val workKey: String,
    val bookRef: String?,
    val ref: String,
    val target: Target,
    val text: String,
    val sourceVersion: String,
    val model: String,
    val createdAt: Long,
    val workTitle: String,
    val bookLabel: String,
)

/** Saved translations of one book in one target language, for the Saved translations screen. */
data class SavedBook(
    val workKey: String,
    val workTitle: String,
    val bookRef: String?,
    val bookLabel: String,
    val target: Target,
    val count: Int,
    val updatedAt: Long,
)

/**
 * Your AI translations, kept in their own database (translations.db) so they survive
 * library updates. [revision] changes on every write so screens can recompose.
 */
class TranslationStore(context: Context) {
    private val helper = object : SQLiteOpenHelper(context, "translations.db", null, 1) {
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL(
                """CREATE TABLE translations (
                    work_key TEXT NOT NULL, book_ref TEXT NOT NULL, ref TEXT NOT NULL, target TEXT NOT NULL,
                    text TEXT NOT NULL, source_version TEXT NOT NULL, model TEXT NOT NULL, created_at INTEGER NOT NULL,
                    work_title TEXT NOT NULL, book_label TEXT NOT NULL,
                    PRIMARY KEY (work_key, book_ref, ref, target))""",
            )
        }

        override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {}
    }

    var revision by mutableIntStateOf(0)
        private set

    private fun SQLiteDatabase.rows(sql: String, args: Array<String>): List<SavedTranslation> =
        rawQuery(sql, args).use { c ->
            buildList {
                while (c.moveToNext()) {
                    val target = Target.of(c.getString(3)) ?: continue
                    add(
                        SavedTranslation(
                            workKey = c.getString(0), bookRef = c.getString(1).ifEmpty { null }, ref = c.getString(2),
                            target = target, text = c.getString(4), sourceVersion = c.getString(5),
                            model = c.getString(6), createdAt = c.getLong(7), workTitle = c.getString(8),
                            bookLabel = c.getString(9),
                        ),
                    )
                }
            }
        }

    private val columns = "work_key, book_ref, ref, target, text, source_version, model, created_at, work_title, book_label"

    suspend fun forBook(workKey: String, bookRef: String?): List<SavedTranslation> = withContext(Dispatchers.IO) {
        helper.readableDatabase.rows(
            "SELECT $columns FROM translations WHERE work_key = ? AND book_ref = ?",
            arrayOf(workKey, bookRef ?: ""),
        )
    }

    suspend fun books(): List<SavedBook> = withContext(Dispatchers.IO) {
        helper.readableDatabase.rawQuery(
            """SELECT work_key, MAX(work_title), book_ref, MAX(book_label), target, COUNT(*), MAX(created_at)
               FROM translations GROUP BY work_key, book_ref, target ORDER BY MAX(created_at) DESC""",
            null,
        ).use { c ->
            buildList {
                while (c.moveToNext()) {
                    val target = Target.of(c.getString(4)) ?: continue
                    add(SavedBook(c.getString(0), c.getString(1), c.getString(2).ifEmpty { null }, c.getString(3),
                        target, c.getInt(5), c.getLong(6)))
                }
            }
        }
    }

    suspend fun save(items: List<SavedTranslation>) {
        if (items.isEmpty()) return
        withContext(Dispatchers.IO) {
            val db = helper.writableDatabase
            db.beginTransaction()
            try {
                items.forEach { t ->
                    db.insertWithOnConflict("translations", null, ContentValues().apply {
                        put("work_key", t.workKey); put("book_ref", t.bookRef ?: ""); put("ref", t.ref)
                        put("target", t.target.code); put("text", t.text); put("source_version", t.sourceVersion)
                        put("model", t.model); put("created_at", t.createdAt); put("work_title", t.workTitle)
                        put("book_label", t.bookLabel)
                    }, SQLiteDatabase.CONFLICT_REPLACE)
                }
                db.setTransactionSuccessful()
            } finally {
                db.endTransaction()
            }
        }
        revision++
    }

    suspend fun delete(workKey: String, bookRef: String?, target: Target, ref: String? = null) {
        withContext(Dispatchers.IO) {
            if (ref == null) {
                helper.writableDatabase.delete("translations", "work_key = ? AND book_ref = ? AND target = ?",
                    arrayOf(workKey, bookRef ?: "", target.code))
            } else {
                helper.writableDatabase.delete("translations", "work_key = ? AND book_ref = ? AND target = ? AND ref = ?",
                    arrayOf(workKey, bookRef ?: "", target.code, ref))
            }
        }
        revision++
    }

    /** Everything, as JSON, for backup or moving to another phone. */
    suspend fun exportJson(): String = withContext(Dispatchers.IO) {
        val all = helper.readableDatabase.rows("SELECT $columns FROM translations ORDER BY work_key, book_ref, ref", arrayOf())
        val arr = JSONArray()
        all.forEach { t ->
            arr.put(JSONObject()
                .put("work", t.workKey).put("book", t.bookRef ?: JSONObject.NULL).put("ref", t.ref)
                .put("target", t.target.code).put("text", t.text).put("source_version", t.sourceVersion)
                .put("model", t.model).put("created_at", t.createdAt).put("work_title", t.workTitle)
                .put("book_label", t.bookLabel))
        }
        JSONObject().put("format", "ane-reader-translations").put("version", 1).put("translations", arr).toString(1)
    }

    /** Merge an export; newer entries win. Returns how many were added or replaced. */
    suspend fun importJson(json: String): Int {
        val arr = JSONObject(json).getJSONArray("translations")
        val existing = withContext(Dispatchers.IO) {
            helper.readableDatabase.rows("SELECT $columns FROM translations", arrayOf())
                .associateBy { listOf(it.workKey, it.bookRef ?: "", it.ref, it.target.code) }
        }
        val items = (0 until arr.length()).mapNotNull { i ->
            val o = arr.getJSONObject(i)
            val target = Target.of(o.optString("target")) ?: return@mapNotNull null
            val t = SavedTranslation(
                workKey = o.getString("work"), bookRef = if (o.isNull("book")) null else o.getString("book"),
                ref = o.getString("ref"), target = target, text = o.getString("text"),
                sourceVersion = o.optString("source_version"), model = o.optString("model"),
                createdAt = o.optLong("created_at"), workTitle = o.optString("work_title"),
                bookLabel = o.optString("book_label"),
            )
            val old = existing[listOf(t.workKey, t.bookRef ?: "", t.ref, t.target.code)]
            t.takeIf { old == null || old.createdAt < it.createdAt }
        }
        save(items)
        return items.size
    }
}
