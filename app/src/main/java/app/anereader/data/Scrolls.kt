package app.anereader.data

import app.anereader.platform.Platform
import app.anereader.platform.SqlDb
import java.io.File
import java.io.IOException

/** A Dead Sea Scroll with Bible text, and what is known about it (pipeline/scrolls/scroll_info.tsv). */
data class Scroll(
    val id: Long,
    val key: String,           // the ETCBC id, e.g. "4Q51"
    val siglum: String,        // "4QSamᵃ"
    val number: String?,       // "4Q51", when it isn't the siglum
    val kind: String,          // scroll | tefillin | mezuzah
    val site: String?,         // "Qumran Cave 4"
    val siteInfo: String?,     // how and when that place was found
    val date: String?,
    val script: String?,
    val material: String?,
    val about: String?,
    val photo: String?,        // a page with photographs
    val source: String?,       // where the facts come from
    val contents: String,      // "1 Samuel 1–12, 2 Samuel 2–24"
    val verses: Int,
) {
    val label: String get() = if (number == null) siglum else "$siglum · $number"
}

/** How a scroll's word stands to the Masoretic one (the codes of pipeline/scrolls/build_scrolls.py). */
enum class Reading(val code: Char) {
    Same('='), Ketiv('k'), Spelling('o'), Different('d'), Unsure('u'), Extra('+'), Restored('r'), Omitted('-'), Lost('.'), Gap('~');

    /** Whether the scroll itself (not an editor's restoration) has text here. */
    val preserved: Boolean get() = this != Restored && this != Omitted && this != Lost && this != Gap
    val differs: Boolean get() = this == Different || this == Extra || this == Omitted

    companion object {
        private val byCode = entries.associateBy { it.code }
        fun of(c: Char): Reading = byCode[c] ?: Different
    }
}

/** Letters of a scroll written (or restored) in one way. */
data class ScrollLetters(val text: String, val restored: Boolean, val damaged: Boolean, val erased: Boolean, val above: Boolean)

/** One word of a scroll lined up with [count] Masoretic words from [at] (0: a word the Masoretic text doesn't have). */
data class ScrollWord(val reading: Reading, val at: Int, val count: Int, val raw: String) {
    val letters: List<ScrollLetters> by lazy { parseLetters(raw) }
    /** The word with its restored letters in brackets, for copying. */
    val plain: String get() = raw.replace(DAMAGED.toString(), "")

    companion object {
        /** After a damaged letter in the data. */
        const val DAMAGED = '\u05AF'

        internal fun parseLetters(raw: String): List<ScrollLetters> {
            val out = ArrayList<ScrollLetters>()
            var restored = false
            var erased = false
            var above = false
            var i = 0
            while (i < raw.length) {
                when (val c = raw[i]) {
                    '[' -> restored = true
                    ']' -> restored = false
                    '{' -> erased = true
                    '}' -> erased = false
                    '<' -> above = true
                    '>' -> above = false
                    DAMAGED -> Unit
                    else -> {
                        val damaged = raw.getOrNull(i + 1) == DAMAGED
                        val last = out.lastOrNull()
                        if (last != null && last.restored == restored && last.damaged == damaged && last.erased == erased && last.above == above)
                            out[out.size - 1] = last.copy(text = last.text + c)
                        else out.add(ScrollLetters(c.toString(), restored, damaged, erased, above))
                    }
                }
                i++
            }
            return out
        }

        fun parse(words: String): List<ScrollWord> = words.split('\t').mapNotNull { t ->
            val colon = t.indexOf(':')
            val comma = t.indexOf(',')
            if (colon < 0 || comma < 1 || comma > colon) return@mapNotNull null
            ScrollWord(Reading.of(t[0]), t.substring(1, comma).toInt(), t.substring(comma + 1, colon).toInt(), t.substring(colon + 1))
        }
    }
}

/** A verse as one scroll has it. [n] counts repeats of the verse within the scroll. */
data class ScrollVerse(val scroll: Scroll, val verse: Int, val n: Int, val words: List<ScrollWord>) {
    /** The scroll leaves the whole verse out, though its text runs on. */
    val omitted: Boolean get() = words.all { it.reading == Reading.Omitted }
    val differences: Int get() = words.count { it.reading.differs }

    /** How much of the verse the scroll bears witness to, 0 to 1, by Masoretic words: preserved, or seen to be left out. */
    val coverage: Float get() {
        if (omitted) return 0f
        val total = words.sumOf { it.count }.coerceAtLeast(1)
        return words.filter { it.reading.preserved || it.reading == Reading.Omitted }.sumOf { it.count }.toFloat() / total
    }
}

/**
 * The Dead Sea Scrolls' Bible verses lined up with the Masoretic text (scrolls.db, bundled with the app;
 * built by pipeline/scrolls/build_scrolls.py). Verses are numbered as in the Hebrew Bible, like the library's.
 */
class ScrollDb private constructor(private val db: SqlDb) {

    val scrolls: Map<Long, Scroll> by lazy {
        db.query("SELECT id, key, siglum, number, kind, site, site_info, date, script, material, about, photo, source, contents, verses FROM scrolls") {
            Scroll(it.getLong(0), it.getString(1), it.getString(2), it.getStringOrNull(3), it.getString(4), it.getStringOrNull(5),
                it.getStringOrNull(6), it.getStringOrNull(7), it.getStringOrNull(8), it.getStringOrNull(9), it.getStringOrNull(10),
                it.getStringOrNull(11), it.getStringOrNull(12), it.getString(13), it.getInt(14))
        }.associateBy { it.id }
    }

    fun byKey(key: String): Scroll? = scrolls.values.firstOrNull { it.key == key }

    /** Verse -> how many scrolls have (or knowingly omit) it, for a chapter. */
    fun counts(book: String, chapter: Int): Map<Int, Int> =
        db.query("SELECT v, COUNT(DISTINCT scroll) FROM verses WHERE book = ? AND ch = ? GROUP BY v",
            arrayOf(book, chapter.toString())) { it.getInt(0) to it.getInt(1) }.toMap()

    /** A verse in every scroll that has it: the fullest first. */
    fun verse(book: String, chapter: Int, verse: Int): List<ScrollVerse> =
        read("book = ? AND ch = ? AND v = ?", arrayOf(book, chapter.toString(), verse.toString()))
            .sortedWith(compareBy({ it.scroll.kind != "scroll" }, { -it.coverage }, { it.scroll.id }, { it.n }))

    /** A chapter in every scroll that has some of it: the scroll with most of it first. */
    fun chapter(book: String, chapter: Int): List<Pair<Scroll, List<ScrollVerse>>> =
        read("book = ? AND ch = ?", arrayOf(book, chapter.toString())).groupBy { it.scroll }.toList()
            .sortedWith(compareBy({ it.first.kind != "scroll" }, { (_, vs) -> -vs.sumOf { it.coverage.toDouble() } }))

    /** A chapter in one scroll, by verse (the first copy of a verse it repeats). */
    fun chapterOf(scroll: Long, book: String, chapter: Int): Map<Int, ScrollVerse> =
        read("book = ? AND ch = ? AND scroll = CAST(? AS INTEGER) AND n = 1", arrayOf(book, chapter.toString(), scroll.toString()))
            .associateBy { it.verse }

    /** The Masoretic words the scrolls' words are numbered by; a word joined to the next ends in a maqaf. */
    fun masoretic(book: String, chapter: Int, verse: Int): List<String> =
        db.query("SELECT words FROM mt WHERE book = ? AND ch = ? AND v = ?",
            arrayOf(book, chapter.toString(), verse.toString())) { it.getString(0) }.firstOrNull()?.split(' ').orEmpty()

    /** The chapters a scroll has something of, in the order of the Hebrew Bible: (USFM book, chapter, first verse). */
    fun chapters(scroll: Long): List<Triple<String, Int, Int>> =
        db.query("SELECT v.book, v.ch, MIN(v.v) FROM verses v JOIN books b ON b.book = v.book " +
            "WHERE v.scroll = CAST(? AS INTEGER) AND v.seen > 0 GROUP BY v.book, v.ch ORDER BY b.ord, v.ch",
            arrayOf(scroll.toString())) { Triple(it.getString(0), it.getInt(1), it.getInt(2)) }

    private fun read(where: String, args: Array<String>): List<ScrollVerse> {
        val all = scrolls
        return db.query("SELECT scroll, v, n, words FROM verses WHERE $where ORDER BY scroll, v, n", args) {
            all[it.getLong(0)]?.let { s -> ScrollVerse(s, it.getInt(1), it.getInt(2), ScrollWord.parse(it.getString(3))) }
        }.filterNotNull()
    }

    fun close() = db.close()

    companion object {
        private const val NAME = "scrolls.db"

        /** The bundled database, copied out of the app the first time and after an update that changes it. */
        fun open(): ScrollDb {
            val version = Platform.openBundled("scrolls.version")?.use { it.bufferedReader().readText().trim() }
                ?: throw IOException("No bundled $NAME")
            val prefs = Platform.prefs("scrolls")
            val file = File(Platform.filesDir, NAME)
            if (!file.exists() || prefs.getString("version", null) != version) {
                val tmp = File(Platform.filesDir, "$NAME.tmp")
                (Platform.openBundled(NAME) ?: throw IOException("No bundled $NAME")).use { input ->
                    tmp.outputStream().use { input.copyTo(it, 64 * 1024) }
                }
                if (!tmp.renameTo(file)) {
                    file.delete()
                    if (!tmp.renameTo(file)) throw IOException("Could not install $NAME")
                }
                prefs.putString("version", version)
            }
            return ScrollDb(Platform.openDb(file, readOnly = true))
        }
    }
}

/** A Bible chapter for [ScrollDb]: the USFM book and chapter number of a "bible.ISA" work's book "40", or null. */
fun scrollChapter(workKey: String, bookRef: String?): Pair<String, Int>? {
    if (!workKey.startsWith("bible.")) return null
    return (bookRef?.toIntOrNull() ?: return null).let { workKey.removePrefix("bible.") to it }
}
