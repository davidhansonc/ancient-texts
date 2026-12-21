package app.anereader.platform

import android.content.ContentProviderClient
import android.content.ContentValues
import android.content.pm.PackageManager
import android.net.Uri
import android.os.DeadObjectException
import app.anereader.data.Anki
import app.anereader.data.AnkiNote
import app.anereader.data.AnkiResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * AnkiDroid's content provider (FlashCardsContract, the one its AddContentApi uses), as the Greek Bible app does:
 * the note type and deck are made when missing, notes already there (same Front, tags stripped) are skipped, and the
 * rest go in with one bulkInsert into notes?deckId=... The provider is held "unstable", so if AnkiDroid stops,
 * this app gets an error instead of being closed along with it.
 */
internal object AnkiDroid {
    private const val PKG = "com.ichi2.anki"
    private const val AUTH = "com.ichi2.anki.flashcards"
    private const val PERM = "com.ichi2.anki.permission.READ_WRITE_DATABASE"
    private val BASE = Uri.parse("content://$AUTH")

    suspend fun add(notes: List<AnkiNote>): AnkiResult {
        val ctx = Platform.appContext
        val installed = runCatching { ctx.packageManager.getPackageInfo(PKG, 0) }.isSuccess
        if (!installed) return AnkiResult(0, 0, "AnkiDroid isn't installed. Install it from Google Play, open it once, then try again.")
        if (ctx.checkSelfPermission(PERM) != PackageManager.PERMISSION_GRANTED) {
            val ok = Platform.askPermission?.invoke(PERM) ?: false
            if (!ok) return AnkiResult(0, 0, "Ancient Texts needs AnkiDroid's permission to add cards. Allow it when asked " +
                "(or in Android Settings → Apps → Ancient Texts → Permissions).")
        }
        return withContext(Dispatchers.IO) {
            val cp = ctx.contentResolver.acquireUnstableContentProviderClient(AUTH)
                ?: return@withContext AnkiResult(0, 0, "AnkiDroid isn't available. Open AnkiDroid once, then try again.")
            try {
                val mid = modelId(cp) ?: createModel(cp)
                val did = deckId(cp) ?: createDeck(cp)
                val have = fronts(cp).toMutableSet()
                val todo = ArrayList<ContentValues>()
                var dup = 0
                for (n in notes) {
                    val key = Anki.untag(n.front)
                    if (!have.add(key)) { dup++; continue }
                    todo += ContentValues().apply {
                        put("mid", mid)
                        put("flds", listOf(n.front, n.back).joinToString("\u001f"))
                        put("tags", n.tags.joinToString(" "))
                    }
                }
                val added = if (todo.isEmpty()) 0 else cp.bulkInsert(
                    BASE.buildUpon().appendPath("notes").appendQueryParameter("deckId", did.toString()).build(),
                    todo.toTypedArray(),
                )
                AnkiResult(added, dup)
            } catch (e: DeadObjectException) {
                AnkiResult(0, 0, "AnkiDroid stopped. Open AnkiDroid once, then try again.")
            } catch (e: SecurityException) {
                AnkiResult(0, 0, "AnkiDroid refused: no permission.")
            } catch (e: Exception) {
                AnkiResult(0, 0, "AnkiDroid: " + (e.message ?: e.javaClass.simpleName))
            } finally {
                cp.close()
            }
        }
    }

    private fun modelId(cp: ContentProviderClient): Long? =
        cp.query(Uri.withAppendedPath(BASE, "models"), arrayOf("_id", "name"), null, null, null)?.use { c ->
            while (c.moveToNext()) if (c.getString(1) == Anki.MODEL) return c.getLong(0)
            null
        }

    private fun createModel(cp: ContentProviderClient): Long {
        val v = ContentValues().apply {
            put("name", Anki.MODEL)
            put("field_names", Anki.FIELDS.joinToString("\u001f"))
            put("num_cards", 1)
            put("css", Anki.CSS)
            put("sort_field_index", 0)
            put("type", 0)
        }
        val uri = cp.insert(Uri.withAppendedPath(BASE, "models"), v) ?: error("couldn't make the note type")
        val t = ContentValues().apply {
            put("name", Anki.TEMPLATE)
            put("question_format", Anki.QFMT)
            put("answer_format", Anki.AFMT)
        }
        cp.update(Uri.withAppendedPath(uri, "templates/0"), t, null, null)
        return uri.lastPathSegment!!.toLong()
    }

    private fun deckId(cp: ContentProviderClient): Long? =
        cp.query(Uri.withAppendedPath(BASE, "decks"), arrayOf("deck_id", "deck_name"), null, null, null)?.use { c ->
            while (c.moveToNext()) if (c.getString(1).equals(Anki.DECK, ignoreCase = true)) return c.getLong(0)
            null
        }

    private fun createDeck(cp: ContentProviderClient): Long {
        val uri = cp.insert(Uri.withAppendedPath(BASE, "decks"), ContentValues().apply { put("deck_name", Anki.DECK) })
            ?: error("couldn't make the deck ${Anki.DECK}")
        return uri.lastPathSegment!!.toLong()
    }

    /** The Front of every note of the note type, tags stripped. */
    private fun fronts(cp: ContentProviderClient): List<String> =
        cp.query(Uri.withAppendedPath(BASE, "notes"), arrayOf("_id", "flds"), "\"note:${Anki.MODEL}\"", null, null)?.use { c ->
            buildList { while (c.moveToNext()) add(Anki.untag(c.getString(1).substringBefore('\u001f'))) }
        }.orEmpty()
}
