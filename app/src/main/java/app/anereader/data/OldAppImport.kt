package app.anereader.data

import app.anereader.LibraryViewModel
import app.anereader.platform.DocFile
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

/**
 * Files from the single-library reader apps, recognized by their contents:
 * - keys backup files ({"settings": ...}) of any reader app: the API key;
 * - saved-translation exports of ANE Reader / World Religion Reader ({"translations": [...]});
 * - bookmark exports of ANE Reader / World Religion Reader ({"bookmarks": [{"work": ...}]});
 * - Greek Reader's bookmarks.json ({"bookmarks": [{"w": urn, "b", "r", "p", "t", "a", "at"}]}).
 * Work keys are the same in the packs (the Greek pack keeps Greek Reader's edition URNs), so nothing is renamed.
 */
object OldAppImport {

    /** A Greek Reader passage (ref + paragraph) as the Greek and Latin packs cite it (pipeline/packs/convert_cts.py). */
    fun ctsRef(ref: String, para: Int): String = if (para > 0) "$ref ($para)" else ref

    suspend fun import(f: DocFile, vm: LibraryViewModel): String {
        val text = withContext(Dispatchers.IO) { f.readText() }
        val o = try { JSONObject(text) } catch (e: Exception) { error("${f.name} isn't a file from one of the reader apps.") }
        return when {
            o.has("settings") -> vm.keysBackup.restoreFrom(f).getOrThrow()
            o.has("translations") -> {
                val n = vm.translations.importJson(text)
                "Imported $n saved translation${if (n == 1) "" else "s"} from ${f.name}."
            }
            o.has("highlights") -> {
                val n = vm.highlights.importJson(text)
                "Imported $n new highlight${if (n == 1) "" else "s"} from ${f.name}."
            }
            o.has("bookmarks") -> {
                val arr = o.getJSONArray("bookmarks")
                val greek = arr.length() > 0 && arr.optJSONObject(0)?.has("w") == true
                val n = vm.bookmarks.importJson(if (greek) fromGreekReader(arr) else text)
                "Imported $n new bookmark${if (n == 1) "" else "s"} from ${f.name}."
            }
            else -> error("${f.name} isn't a file from one of the reader apps.")
        }
    }

    private fun fromGreekReader(arr: JSONArray): String {
        val out = JSONArray()
        for (i in 0 until arr.length()) {
            val j = arr.optJSONObject(i) ?: continue
            val w = j.optString("w")
            if (w.isEmpty()) continue
            val title = j.optString("t")
            out.put(JSONObject()
                .put("work", w)
                .put("book", if (j.isNull("b")) JSONObject.NULL else j.optString("b"))
                .put("ref", ctsRef(j.optString("r"), j.optInt("p")))
                .put("work_title", title.substringBefore(" · "))
                .put("book_label", title.substringAfter(" · ", ""))
                .put("snippet", j.optString("a"))
                .put("note", "")
                .put("created_at", j.optLong("at")))
        }
        return JSONObject().put("bookmarks", out).toString()
    }
}
