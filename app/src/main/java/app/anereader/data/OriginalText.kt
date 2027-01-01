package app.anereader.data

import java.text.Normalizer

// Word search in the original-language texts (Greek, Latin, Hebrew, Aramaic, and the French, German, Dutch, Spanish, Czech and Russian of
// later Christian writers): the packs' orig_fts index
// (pipeline/packs/index_originals.py) finds the passages, the parsing download gives every form of a word.

/** Words of a text or query as the index spells them. Same as fold_table in index_originals.py. */
object OriginalText {
    /** Language code -> script indexed. */
    val SCRIPTS = mapOf("grc" to "grc", "lat" to "lat", "hbo" to "heb", "arc" to "heb",
        "fr" to "lat", "de" to "lat", "nl" to "lat", "da" to "lat", "es" to "lat", "it" to "lat", "cs" to "lat", "ru" to "cyr")

    private const val IN_WORD = "[]⟦⟧⟨⟩<>{}⸢⸣〈〉†\u00ad\u200c\u200d\u200e\u200f\u2060׳״ъЪ"
    private val SPECIAL = mapOf('ך' to "כ", 'ם' to "מ", 'ן' to "נ", 'ף' to "פ", 'ץ' to "צ", 'ς' to "σ", 'ϲ' to "σ", 'Ϲ' to "σ",
        'v' to "u", 'V' to "u", 'j' to "i", 'J' to "i", 'æ' to "ae", 'Æ' to "ae", 'œ' to "oe", 'Œ' to "oe",
        'ѣ' to "е", 'ѳ' to "ф", 'і' to "и", 'ѵ' to "и")          // the Russian spelling before 1918

    private fun isMark(c: Char) = Character.getType(c) == Character.NON_SPACING_MARK.toInt()

    private fun inScript(c: Char, script: String) = when (script) {
        "grc" -> c in 'α'..'ω'
        "heb" -> c in 'א'..'ת'
        "cyr" -> c in 'а'..'я'
        else -> c in 'a'..'z'
    }

    /** The letters [c] stands for: "" when it is dropped (accents, points, brackets), null when it ends a word. */
    private fun foldChar(c: Char, script: String): String? {
        if (c in IN_WORD || isMark(c)) return ""
        val out = StringBuilder()
        for (d in if (c.code < 128) c.toString() else Normalizer.normalize(c.toString(), Normalizer.Form.NFD)) {
            if (isMark(d)) continue
            val s = SPECIAL[d] ?: d.lowercase().let { l -> l.singleOrNull()?.let { SPECIAL[it] } ?: l }
            if (!s.all { inScript(it, script) }) return null
            out.append(s)
        }
        return out.toString().ifEmpty { null }
    }

    private val cache = mapOf("grc" to HashMap<Char, String?>(), "lat" to HashMap(), "heb" to HashMap(), "cyr" to HashMap())

    /** A word of a text: its place there and its folded spelling. */
    data class Token(val start: Int, val end: Int, val folded: String)

    fun tokens(text: String, script: String): List<Token> {
        val seen = cache.getValue(script)
        val out = ArrayList<Token>()
        val sb = StringBuilder()
        var start = 0
        var end = 0
        fun close() {
            if (sb.isNotEmpty()) out.add(Token(start, end, sb.toString()))
            sb.setLength(0)
        }
        synchronized(seen) {
            for (i in text.indices) {
                val c = text[i]
                val f = if (seen.containsKey(c)) seen[c] else foldChar(c, script).also { seen[c] = it }
                when {
                    f == null -> close()
                    f.isNotEmpty() -> {
                        if (sb.isEmpty()) start = i
                        sb.append(f)
                        end = i + 1
                    }
                    sb.isNotEmpty() && isMark(c) -> end = i + 1
                }
            }
        }
        close()
        return out
    }

    fun fold(word: String, script: String): String = tokens(word, script).joinToString("") { it.folded }

    // Particles written together with a Hebrew or Aramaic word.
    private val PARTICLES = listOf("ו", "ה", "ב", "כ", "ל", "מ", "ש", "ד", "וה", "וב", "וכ", "ול", "ומ", "וש", "שה", "מה", "כש")

    /** Hebrew [forms] and, for those without one, the same with a particle in front (texts have more of them than the Bible). */
    fun withParticles(forms: Set<String>): Set<String> {
        val bare = forms.filter { f -> PARTICLES.none { f.startsWith(it) && f.removePrefix(it) in forms } }
        return if (bare.size > 200) forms else forms + bare.flatMap { f -> PARTICLES.map { it + f } }
    }
}

/**
 * The forms of a word (see Lexicon.wordForms): [folded] as the index spells them. The folded spelling can also be
 * another word's (ἤ and ἡ), so [isForm] decides on the word as the text has it.
 */
class WordForms(val lemmas: List<String>, val folded: Set<String>, val isForm: (String) -> Boolean)

/** One part of a query: a word in all its [forms], a word or [phrase] as spelled, or the beginning of a word. */
class OriginalTerm(val script: String, val phrase: List<String>, val prefix: Boolean, val forms: WordForms?) {
    /** FTS queries that together find every passage with it. */
    val matches: List<String>
        get() = when {
            forms != null -> forms.folded.chunked(400).map { it.joinToString(" OR ") }
            prefix -> listOf(phrase.single() + "*")
            phrase.size == 1 -> phrase
            else -> listOf(phrase.joinToString(" ", "\"", "\""))
        }

    /** How many tokens from [i] on it matches (0 = none). */
    fun matchAt(text: String, tokens: List<OriginalText.Token>, i: Int): Int {
        val t = tokens[i]
        return when {
            forms != null -> if (t.folded in forms.folded && forms.isForm(text.substring(t.start, t.end))) 1 else 0
            prefix -> if (t.folded.startsWith(phrase.single())) 1 else 0
            else -> if (phrase.indices.all { tokens.getOrNull(i + it)?.folded == phrase[it] }) phrase.size else 0
        }
    }
}

/**
 * Passages found in the original texts. [complete] is false when there were too many to go through, and [hits] is
 * then only the first of them. [notIndexed]: installed packs with such texts that need an update to be searched.
 */
data class OriginalHits(
    val hits: List<TextHit>,
    val complete: Boolean,
    val lemmas: List<String> = emptyList(),
    val unknown: List<String> = emptyList(),
    val notIndexed: List<String> = emptyList(),
)

object OriginalSearch {
    /** Whether [q] is written in Greek, Hebrew or Russian letters, so it can only be meant for the original texts. */
    fun isOriginal(q: String) = q.any { Parsing.isGreek(it) || Parsing.isHebrew(it) || isRussian(it) }

    private fun isRussian(c: Char) = c in '\u0400'..'\u04FF'

    /**
     * Passages with every part of [q]: a word (in all its forms where the parsing download knows it, unless [exact]),
     * "a phrase" as spelled, or the beginning of a word*. Accents, vowel points and case don't matter.
     * [language] (grc, lat, hbo, arc) and [workPrefix] limit the texts.
     */
    fun search(
        lib: Library, lexicon: Lexicon?, q: String, exact: Boolean = false, language: String? = null, workPrefix: String? = null,
    ): OriginalHits {
        val unknown = ArrayList<String>()
        val terms = Regex("[\"“”]([^\"“”]+)[\"“”]|\\S+").findAll(q).mapNotNull { m ->
            val quoted = m.groupValues[1]
            val raw = quoted.ifEmpty { m.value }
            val script = Parsing.langOf(raw) ?: if (raw.any(::isRussian)) "cyr" else return@mapNotNull null
            val words = OriginalText.tokens(raw, script).map { it.folded }
            if (words.isEmpty()) return@mapNotNull null
            val prefix = quoted.isEmpty() && raw.trimEnd().endsWith("*") && words.size == 1
            val single = quoted.isEmpty() && !prefix && words.size == 1
            val word = raw.trim { !it.isLetter() && Character.getType(it) != Character.NON_SPACING_MARK.toInt() && it != '’' && it != '᾽' }
            val forms = if (single && !exact) lexicon?.wordForms(word) else null
            if (single && !exact && forms == null && script != "cyr") unknown.add(word)
            OriginalTerm(script, words, prefix, forms)
        }.toList()
        if (terms.isEmpty()) return OriginalHits(emptyList(), true, notIndexed = lib.originalsNotIndexed())
        return lib.searchOriginal(terms, language, workPrefix)
            .copy(lemmas = terms.flatMap { it.forms?.lemmas.orEmpty() }.distinct(), unknown = unknown)
    }

    /** The part of [text] around its first match, with the matches between [TextHit.OPEN] and [TextHit.CLOSE]; null if a term is missing. */
    fun snippet(text: String, script: String, terms: List<OriginalTerm>): String? {
        val tokens = OriginalText.tokens(text, script)
        val found = BooleanArray(terms.size)
        val spans = ArrayList<IntRange>()          // token index ranges
        for (i in tokens.indices) {
            var n = 0
            terms.forEachIndexed { k, t ->
                val m = if (t.script == script) t.matchAt(text, tokens, i) else 0
                if (m > 0) found[k] = true
                n = maxOf(n, m)
            }
            if (n > 0 && (spans.isEmpty() || i > spans.last().last)) spans.add(i until i + n)
        }
        if (spans.isEmpty() || !found.all { it }) return null
        val first = (spans.first().first - 14).coerceAtLeast(0)
        val last = (spans.first().last + 26).coerceAtMost(tokens.size - 1)
        val from = if (first == 0) 0 else tokens[first].start
        val to = if (last == tokens.size - 1) text.length else tokens[last].end
        return buildString {
            if (from > 0) append('…')
            var at = from
            for (s in spans) {
                if (s.last > last) break
                append(text, at, tokens[s.first].start).append(TextHit.OPEN)
                at = tokens[s.last].end
                append(text, tokens[s.first].start, at).append(TextHit.CLOSE)
            }
            append(text, at, to)
            if (to < text.length) append('…')
        }.replace('\n', ' ')
    }
}
