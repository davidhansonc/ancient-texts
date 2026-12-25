package app.anereader.data

import app.anereader.DeepLink

/** A passage link in an answer: [label](open:WORK_KEY|BOOK_REF|REF|VERSION_KEY), at [range] of the text. */
data class ChatLink(val range: IntRange, val label: String, val target: DeepLink)

/**
 * The passage links of the AI chat. The tools hand them to the model ([write]), the model puts them in its answer,
 * the screen shows them ([parse]). [complete] checks the links of a finished answer against the library and
 * links the citations the model left as plain text.
 *
 * Titles, keys and refs have spaces, brackets and parentheses of their own ("De febribus [Sp.]",
 * "sefaria.Bava Batra", "239 (2)"), so a link ends at the parenthesis that balances its first one. "|" inside
 * a part ("f1|4") and unbalanced parentheses are written as %7C, %28 and %29.
 */
object ChatLinks {

    fun write(label: String, workKey: String, bookRef: String?, ref: String?, version: String? = null): String {
        val l = if (balanced(label, '[', ']')) label else label.replace('[', '(').replace(']', ')')
        val parts = listOf(workKey, bookRef.orEmpty(), ref.orEmpty()) + listOfNotNull(version)
        return "[$l](open:${parts.joinToString("|", transform = ::escape)})"
    }

    private fun escape(s: String): String {
        var t = s.replace("%", "%25").replace("|", "%7C")
        if (t.startsWith(" ")) t = "%20" + t.drop(1)   // some refs are only a paragraph: " (12)"
        return if (balanced(t, '(', ')')) t else t.replace("(", "%28").replace(")", "%29")
    }

    private val ESCAPED = Regex("%(25|7C|28|29|20)", RegexOption.IGNORE_CASE)

    private fun unescape(s: String) = ESCAPED.replace(s) { it.groupValues[1].toInt(16).toChar().toString() }

    private fun balanced(s: String, open: Char, close: Char): Boolean {
        var depth = 0
        for (c in s) {
            if (c == open) depth++
            if (c == close && --depth < 0) return false
        }
        return depth == 0
    }

    fun parse(s: String): List<ChatLink> {
        val out = ArrayList<ChatLink>()
        var from = 0
        while (true) {
            val mid = s.indexOf(MIDDLE, from)
            if (mid < 0) return out
            val start = labelStart(s, mid, from)
            val end = targetEnd(s, mid + 2)
            if (start < 0 || end < 0) {
                from = mid + MIDDLE.length
                continue
            }
            val parts = s.substring(mid + MIDDLE.length, end).split('|').map { unescape(it.trim()) }
            fun part(i: Int) = parts.getOrNull(i)?.ifEmpty { null }
            part(0)?.let { out += ChatLink(start..end, s.substring(start + 1, mid), DeepLink(it, part(1), part(2), part(3), inApp = true)) }
            from = end + 1
        }
    }

    /** The "[" that the "]" at [close] belongs to, on the same line and not before [from]; -1 if there is none. */
    private fun labelStart(s: String, close: Int, from: Int): Int {
        var depth = 0
        for (i in close - 1 downTo from) when (s[i]) {
            '\n' -> return -1
            ']' -> depth++
            '[' -> if (depth-- == 0) return i
        }
        return -1
    }

    /** The ")" that ends a target whose first character is at [start]; -1 if the line ends before it. */
    private fun targetEnd(s: String, start: Int): Int {
        var depth = 0
        for (i in start until s.length) when (s[i]) {
            '\n' -> return -1
            '(' -> depth++
            ')' -> if (depth-- == 0) return i
        }
        return -1
    }

    /**
     * [answer] with working links only, and with links for the citations written without one: "Title 1.155" for the
     * works in [seen] (keys of works the tools showed), and Bible verses anywhere.
     */
    fun complete(answer: String, lib: Library, seen: Set<String>): String {
        val goTo = GoTo(lib)
        val links = parse(answer)
        val works = (seen + links.map { it.target.workKey }).mapNotNull { lib.workByKey(it) }
        val titled = works.filterNot { it.key.startsWith("bible.") || it.key.startsWith("coptic.nt.") }
            .flatMap { w -> names(w).map { it to w } }
            .groupBy({ it.first.lowercase() }, { it.second })
        val cited = if (titled.isEmpty()) null else Regex(
            "(?<![\\p{L}\\p{N}])(\\*{0,2})(" + titled.keys.sortedByDescending { it.length }.joinToString("|") { Regex.escape(it) } +
                ")\\1,?\\s+(?:§+\\s*)?($NUMBERS(?: \\(\\d+\\))?)$RANGE$AFTER", RegexOption.IGNORE_CASE)

        fun link(text: String): String {
            val bible = BIBLE.replace(text) { m ->
                val hit = goTo.bibleVerse(m.groupValues[2], m.groupValues[3], m.groupValues[4], m.groupValues[5])
                if (hit == null) m.value else write(m.value, hit.workKey, hit.bookRef, hit.ref)
            }
            if (cited == null) return bible
            return outsideLinks(bible) { t ->
                cited.replace(t) { m ->
                    val hit = titled[m.groupValues[2].lowercase()].orEmpty().firstNotNullOfOrNull { goTo.cite(it, m.groupValues[3]) }
                    if (hit == null) m.value else write(m.value, hit.workKey, hit.bookRef, hit.ref)
                }
            }
        }

        return outsideLinks(answer, onLink = { l -> check(l, lib, goTo) }, onText = ::link)
    }

    private fun outsideLinks(s: String, onLink: (ChatLink) -> String? = { null }, onText: (String) -> String): String = buildString {
        var last = 0
        for (l in parse(s)) {
            append(onText(s.substring(last, l.range.first)))
            append(onLink(l) ?: s.substring(l.range))
            last = l.range.last + 1
        }
        append(onText(s.substring(last)))
    }

    /** The link as it should be: its passage found in the library, or the label alone when there is no such work. */
    private fun check(l: ChatLink, lib: Library, goTo: GoTo): String {
        val t = l.target
        val work = lib.workByKey(t.workKey) ?: return l.label
        val book = lib.findBook(work.key, t.bookRef)
        if (book != null) {
            val ref = t.ref?.let { r -> goTo.refs(book).firstOrNull { it.trim() == r.trim() } }
            if (t.ref == null || ref != null) return write(l.label, work.key, t.bookRef, ref, t.version)
        }
        // Book and passage run together ("1.155"), a ref written another way, or a book given for a single-book work.
        val numbers = listOfNotNull(t.bookRef, t.ref)
        val hit = goTo.cite(work, numbers.joinToString(".")) ?: t.ref?.let { goTo.cite(work, it) }
        if (hit != null) return write(l.label, work.key, hit.bookRef, hit.ref, t.version)
        return write(l.label, work.key, if (book != null) t.bookRef else null, null, t.version)
    }

    /** The title, and the title without what follows it in parentheses: "De Vita Mosis (Lib. I-II)". */
    private fun names(w: Work): List<String> =
        listOf(w.title, w.title.substringBefore(" (")).map { it.trim() }.distinct().filter { it.length >= 3 }

    private const val MIDDLE = "](open:"
    private const val NUMBERS = "\\d+[a-z]?(?:[.:]\\d+[a-z]?)*"
    private const val RANGE = "(?:\\s?[-–]\\s?$NUMBERS)?"
    // Not a count ("in Iliad 3 times"), nor the start of a longer number.
    private const val AFTER = "(?![\\p{L}\\p{N}]|\\s+(?:times|passages|occurrences|instances|places)\\b)"
    private val BIBLE = Regex("(?<![\\p{L}\\p{N}])(\\*{0,2})((?:[1-4]\\s?)?\\p{L}[\\p{L}\\p{M}]+(?: of \\p{L}+)?)\\.?\\1\\s+(\\d+)[:.](\\d+)" +
        "(?:\\s?[-–]\\s?\\d+(?::\\d+)?)?(?![\\p{L}\\p{N}]|[.:]\\d)(?:\\s+\\(?(LXX|Vulg)\\b\\.?\\)?)?")
}
