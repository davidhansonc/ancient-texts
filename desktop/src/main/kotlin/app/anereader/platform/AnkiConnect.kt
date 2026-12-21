package app.anereader.platform

import app.anereader.data.Anki
import app.anereader.data.AnkiNote
import app.anereader.data.AnkiResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * Anki on this computer through the AnkiConnect add-on (code 2055492159), which listens on 127.0.0.1:8765 while Anki
 * is open: the note type and deck are made when missing, and notes Anki already has (canAddNotes: same first field)
 * are skipped. When Anki isn't reachable the cards go into a text file in Downloads for Anki's File > Import.
 */
internal object AnkiConnect {
    private const val URL_ = "http://127.0.0.1:8765"

    suspend fun add(notes: List<AnkiNote>): AnkiResult = withContext(Dispatchers.IO) {
        try {
            val models = call("modelNames", JSONObject()) as JSONArray
            if ((0 until models.length()).none { models.optString(it) == Anki.MODEL }) {
                call("createModel", JSONObject()
                    .put("modelName", Anki.MODEL)
                    .put("inOrderFields", JSONArray(Anki.FIELDS))
                    .put("css", Anki.CSS)
                    .put("isCloze", false)
                    .put("cardTemplates", JSONArray().put(JSONObject()
                        .put("Name", Anki.TEMPLATE).put("Front", Anki.QFMT).put("Back", Anki.AFMT))))
            }
            call("createDeck", JSONObject().put("deck", Anki.DECK))
            fun json(n: AnkiNote) = JSONObject()
                .put("deckName", Anki.DECK)
                .put("modelName", Anki.MODEL)
                .put("fields", JSONObject().put("Front", n.front).put("Back", n.back))
                .put("tags", JSONArray(n.tags))
                .put("options", JSONObject().put("allowDuplicate", false).put("duplicateScope", "collection"))
            val unique = notes.distinctBy { Anki.untag(it.front) }
            val ok = call("canAddNotes", JSONObject().put("notes", JSONArray(unique.map(::json)))) as JSONArray
            val todo = unique.filterIndexed { i, _ -> ok.optBoolean(i) }
            if (todo.isNotEmpty()) call("addNotes", JSONObject().put("notes", JSONArray(todo.map(::json))))
            AnkiResult(todo.size, notes.size - todo.size)
        } catch (e: java.io.IOException) {
            AnkiResult(0, 0, savedTo = saveFile(notes).path)
        } catch (e: Exception) {
            AnkiResult(0, 0, "Anki: " + (e.message ?: e.javaClass.simpleName))
        }
    }

    private fun call(action: String, params: JSONObject): Any? {
        val c = URL(URL_).openConnection() as HttpURLConnection
        try {
            c.connectTimeout = 3000
            c.readTimeout = 30000
            c.requestMethod = "POST"
            c.doOutput = true
            c.setRequestProperty("Content-Type", "application/json")
            c.outputStream.use { it.write(JSONObject().put("action", action).put("version", 6).put("params", params).toString().toByteArray()) }
            val r = JSONObject(c.inputStream.bufferedReader().readText())
            val err = r.opt("error")
            if (err != null && err != JSONObject.NULL) throw IllegalStateException(err.toString())
            return r.opt("result")
        } finally {
            c.disconnect()
        }
    }

    /** Anki's import format with file headers (Anki 2.1.55+): tab-separated Front, Back, tags. */
    private fun saveFile(notes: List<AnkiNote>): File {
        val dir = File(System.getProperty("user.home"), "Downloads").takeIf { it.isDirectory } ?: Platform.filesDir
        val f = File(dir, "Ancient Texts Anki cards.txt")
        val fresh = !f.exists()
        f.appendText(buildString {
            if (fresh) {
                append("#separator:tab\n#html:true\n#notetype:${Anki.MODEL}\n#deck:${Anki.DECK}\n#tags column:3\n")
            }
            for (n in notes) {
                fun clean(s: String) = s.replace('\t', ' ').replace('\n', ' ')
                append(clean(n.front)).append('\t').append(clean(n.back)).append('\t').append(n.tags.joinToString(" ")).append('\n')
            }
        })
        return f
    }
}
