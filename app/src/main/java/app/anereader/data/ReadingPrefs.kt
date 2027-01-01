package app.anereader.data

import app.anereader.platform.Platform

/** Reading position, last book read, chosen versions and display settings. Keyed by work key and refs. */
class ReadingPrefs {
    private val prefs = Platform.prefs("reader")

    /**
     * Text sizes are kept per writing system ([Scripts.scriptOf]: GREEK, LATIN, HEBREW, CUNEIFORM…), so making
     * Greek bigger leaves Latin alone. A script not yet sized starts at the old single size.
     */
    fun fontSize(script: String): Float = prefs.getFloat("font_size|$script", prefs.getFloat("font_size", 20f))

    fun setFontSize(script: String, v: Float) = prefs.putFloat("font_size|$script", v.coerceIn(12f, 40f))

    /** Size of the second text (the other version or your translation), set apart from the main text's; per script too. */
    fun secondFontSize(script: String): Float =
        prefs.getFloat("second_font_size|$script", prefs.getFloat("second_font_size", 16f))

    fun setSecondFontSize(script: String, v: Float) = prefs.putFloat("second_font_size|$script", v.coerceIn(10f, 40f))

    /** The manifest version of an installed pack ("pack|ane") or lexicon download ("lexicon|world"); 0 = none. */
    fun installedVersion(slot: String): Long = prefs.getLong("installed|$slot", 0L)

    fun setInstalledVersion(slot: String, v: Long) = prefs.putLong("installed|$slot", v)

    /** GitHub token, only needed while the library's repository is private. */
    var githubToken: String
        get() = prefs.getString("github_token", "") ?: ""
        set(v) = prefs.putString("github_token", v.trim())

    /** Reader layout: passages run together as paragraphs (false = one passage per line, as verses). */
    var paragraphs: Boolean
        get() = prefs.getLong("paragraphs", 0L) == 1L
        set(v) = prefs.putLong("paragraphs", if (v) 1L else 0L)

    /** Paragraph layout: show the small verse (passage) numbers in the text. */
    var verseNumbers: Boolean
        get() = prefs.getLong("verse_numbers", 1L) == 1L
        set(v) = prefs.putLong("verse_numbers", if (v) 1L else 0L)

    /** Hebrew (and Aramaic) text: show the cantillation marks (accents, meteg). */
    var hebrewAccents: Boolean
        get() = prefs.getLong("hebrew_accents", 1L) == 1L
        set(v) = prefs.putLong("hebrew_accents", if (v) 1L else 0L)

    /** Hebrew (and Aramaic) text: show the vowel points (with dagesh and the shin/sin dots). */
    var hebrewVowels: Boolean
        get() = prefs.getLong("hebrew_vowels", 1L) == 1L
        set(v) = prefs.putLong("hebrew_vowels", if (v) 1L else 0L)

    /** Hebrew Bible: a mark at each verse that survives in a Dead Sea Scroll. */
    var scrollMarks: Boolean
        get() = prefs.getLong("scroll_marks", 1L) == 1L
        set(v) = prefs.putLong("scroll_marks", if (v) 1L else 0L)

    /** Continuous reading: a heading where one chapter runs into the next (off: the text runs straight on). */
    var chapterBreaks: Boolean
        get() = prefs.getLong("chapter_breaks", 1L) == 1L
        set(v) = prefs.putLong("chapter_breaks", if (v) 1L else 0L)

    /** Reader split screen: the main text above, the other versions and your translations below, scrolling together. */
    var split: Boolean
        get() = prefs.getLong("split", 0L) == 1L
        set(v) = prefs.putLong("split", if (v) 1L else 0L)

    /** In split screen, the other half has the main text's footnotes instead of the second text. */
    var splitNotes: Boolean
        get() = prefs.getLong("split_notes", 0L) == 1L
        set(v) = prefs.putLong("split_notes", if (v) 1L else 0L)

    /** The upper pane's share of the height in split screen. */
    var splitRatio: Float
        get() = prefs.getFloat("split_ratio", 0.5f)
        set(v) = prefs.putFloat("split_ratio", v.coerceIn(0.2f, 0.8f))

    data class LastRead(val workKey: String, val bookRef: String?, val label: String)

    fun savePosition(workKey: String, bookRef: String?, ref: String) {
        prefs.putString(posKey(workKey, bookRef), ref)
    }

    fun position(workKey: String, bookRef: String?): String? = prefs.getString(posKey(workKey, bookRef), null)

    fun saveLastRead(workKey: String, bookRef: String?, label: String) {
        prefs.putString("last_work", workKey)
        prefs.putString("last_book", bookRef ?: "")
        prefs.putString("last_label", label)
    }

    fun lastRead(): LastRead? {
        val key = prefs.getString("last_work", null) ?: return null
        val ref = prefs.getString("last_book", "")?.takeIf { it.isNotEmpty() }
        return LastRead(key, ref, prefs.getString("last_label", "") ?: "")
    }

    /**
     * Which versions to show: the main one and the parallel ones, by version key.
     * Saved per collection (e.g. all Bible books share a choice), so a choice made in
     * Genesis carries over to Exodus.
     */
    data class Layers(val primary: String, val parallel: List<String>, val showMine: Boolean)

    fun layers(scope: String): Layers? {
        val v = prefs.getString("layers|$scope", null) ?: return null
        val parts = v.split("|")
        if (parts.size < 3) return null
        return Layers(parts[0], parts[1].split(",").filter { it.isNotEmpty() }, parts[2] == "1")
    }

    fun saveLayers(scope: String, l: Layers) {
        prefs.putString("layers|$scope", "${l.primary}|${l.parallel.joinToString(",")}|${if (l.showMine) 1 else 0}")
    }

    /** Saved translations not shown in the reader, by [Rendering.code]; the same for every text. */
    var hiddenRenderings: Set<String>
        get() = prefs.getString("hidden_renderings", "").orEmpty().split(",").filter { it.isNotEmpty() }.toSet()
        set(v) = prefs.putString("hidden_renderings", v.joinToString(","))

    private fun posKey(workKey: String, bookRef: String?) = "pos|$workKey|${bookRef ?: ""}"
}
