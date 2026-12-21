package app.anereader.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.util.concurrent.ConcurrentHashMap

/**
 * The short definition Logeion's site shows above its dictionaries (University of Chicago), asked for when online:
 * better than the offline file for common words (λόγος "word, speech, story"). Same as the Greek Bible app:
 * detail.shortdef from anastrophe.uchicago.edu/logeion-api/detail, a list like "λόγος, λόγου, ὁ, word, speech, story";
 * the headword and grammar parts are dropped, homographs numbered. Null when offline or Logeion has nothing.
 */
object LogeionGloss {
    private val cache = ConcurrentHashMap<String, String>()
    private const val NONE = "\u0000"

    suspend fun get(lemma: String): String? {
        val key = lemma.trim()
        if (key.isEmpty()) return null
        cache[key]?.let { return it.takeIf { v -> v != NONE } }
        val r = withContext(Dispatchers.IO) { runCatching { fetch(key) } }
        if (r.isSuccess) cache[key] = r.getOrNull() ?: NONE   // offline: not remembered, asked again next time
        return r.getOrNull()
    }

    private fun fetch(lemma: String): String? {
        val url = "https://anastrophe.uchicago.edu/logeion-api/detail?type=normal&w=" + URLEncoder.encode(lemma, "UTF-8")
        val c = URL(url).openConnection() as HttpURLConnection
        try {
            c.connectTimeout = 4000
            c.readTimeout = 6000
            c.setRequestProperty("Accept", "application/json")
            if (c.responseCode !in 200..299) return null
            val j = JSONObject(c.inputStream.bufferedReader().readText())
            val arr = j.optJSONObject("detail")?.optJSONArray("shortdef") ?: return null
            val lines = (0 until arr.length()).mapNotNull { clean(arr.optString(it)) }.distinct()
            return when (lines.size) {
                0 -> null
                1 -> lines[0]
                else -> lines.mapIndexed { i, l -> "(${i + 1}) $l" }.joinToString("; ")
            }
        } finally {
            c.disconnect()
        }
    }

    /** "λόγος, λόγου, ὁ, word, speech, story" -> "word, speech, story" */
    private fun clean(s: String): String? {
        val parts = s.replace(Regex("<[^>]+>"), "").split(", ").map { it.trim() }
        val i = parts.indexOfFirst { p -> p.any { it in 'a'..'z' || it in 'A'..'Z' } && p.none { it in '\u0370'..'\u03FF' || it in '\u1F00'..'\u1FFF' } }
        if (i < 0) return null
        return parts.drop(i).joinToString(", ").trim().takeIf { it.isNotEmpty() }
    }
}
