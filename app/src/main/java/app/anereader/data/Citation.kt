package app.anereader.data

/**
 * The reference put after copied text: "Homer, Iliad 1.1–7 (Samuel Butler, 1898)", "Genesis 1:31–2:3".
 * The author is named only in the Greek, Latin and Church Fathers packs, where a work's group is its author; elsewhere
 * the group is a collection or a genre.
 */
object Citation {

    /** One copied passage: the chapter (book) it is in, and its ref there. */
    data class Place(val bookRef: String?, val bookLabel: String, val ref: String)

    /** The reference for [places], in reading order, all of one work, copied from the versions named [versions]. */
    fun of(work: Work, groupName: String, places: List<Place>, versions: List<String>): String {
        val segments = work.citation == "segment"
        // SuttaCentral's groups of suttas have only a code for a title ("VAGGA8"): name the collection instead.
        val title = if (segments && work.title == work.title.uppercase()) groupName else work.title
        val name = when {
            isClassical(work) && groupName != work.title -> "$groupName, $title"
            else -> title
        }
        val names = versions.filter { it.isNotBlank() }.distinct()
        val from = if (names.isEmpty()) "" else names.joinToString("; ", " (", ")")
        return "$name${span(work, places)}$from"
    }

    /** What a reference calls version [v] of [work], or null when it adds nothing (the only original text there is). */
    fun versionName(work: Work, v: Version): String? = when {
        !v.isEnglish && isClassical(work) -> null
        " · " !in v.label -> null
        // It goes inside parentheses, so it has none of its own: "Septuagint, Rahlfs 1935".
        else -> v.shortLabel.replace(" (", ", ").replace("(", "").replace(")", "")
    }

    private fun isClassical(work: Work) = work.key.startsWith("urn:cts:") || work.key.startsWith("fathers.") ||
        work.key.startsWith("christian.")

    /** " 1.1–7", " 1:31–2:3", ", Tablet I obv. 1–5"; empty without places. */
    private fun span(work: Work, places: List<Place>): String {
        val a = places.firstOrNull() ?: return ""
        val b = places.last()
        val from = place(work, a)
        val to = place(work, b)
        return when {
            from == to -> from
            a.bookRef == b.bookRef && a.bookLabel == b.bookLabel -> "$from–${tail(ref(work, a), ref(work, b))}"
            else -> "$from–${to.removePrefix(",").trim()}"
        }
    }

    private fun place(work: Work, p: Place): String {
        val ref = ref(work, p)
        val book = p.bookRef?.takeIf { it.isNotEmpty() } ?: return " $ref"
        return when {
            isClassical(work) -> " $book${if ("verse" in work.citation) ":" else "."}$ref"
            work.citation == "segment" -> ", $book:$ref"
            listOf("bible.", "coptic.", "sefaria.").any { work.key.startsWith(it) } -> " $book:$ref"
            book.all { it.isDigit() } && ref.first().isDigit() -> " $book:$ref"
            else -> ", ${p.bookLabel} $ref"
        }
    }

    /** A long passage of those packs is split into paragraphs, "12 (1)", "12 (2)": the passage is 12. */
    private fun ref(work: Work, p: Place): String =
        if (isClassical(work)) p.ref.replace(PART, "") else p.ref

    /** The end of a range without what it shares with the start: 1.1.2 to 1.1.5 is "1.1.2–5". */
    private fun tail(from: String, to: String): String {
        val a = LAST_NUMBER.matchEntire(from)
        val b = LAST_NUMBER.matchEntire(to)
        return if (a != null && b != null && a.groupValues[1] == b.groupValues[1]) b.groupValues[2] else to
    }

    private val PART = Regex(""" \(\d+\)$""")
    private val LAST_NUMBER = Regex("""(.*?)(\d+[^\s.\d]{0,2})""")
}
