package app.anereader.data

import java.text.Normalizer

// Parsing without AI: parsing.db (pipeline/parsing/build_parsing.py), opened with the lexicons. A word form gives
// its dictionary forms and parsings: Greek and Latin from Morpheus (Greek also MorphGNT / CATSS), Hebrew and
// Biblical Aramaic from the Open Scriptures Hebrew Bible.

/** One analysis of a word: its dictionary form ([ref]: Strong's number for Hebrew), code and dialect note. */
data class Analysis(val lemma: String, val ref: String?, val code: String, val dial: String, val lang: String) {
    val description: String get() = Parsing.describe(lang, code)
}

/** A looked-up word and its analyses, most likely first. [n] = occurrences of the form in the source texts. */
data class WordParse(val word: String, val n: Int, val hits: List<Analysis>)

object Parsing {
    private const val APOS = "᾽᾿ʼ’'"

    fun isGreek(c: Char) = c in 'Ͱ'..'Ͽ' || c in 'ἀ'..'῿'
    fun isHebrew(c: Char) = c in '\u0590'..'\u05FF'
    fun isLatin(c: Char) = c in 'a'..'z' || c in 'A'..'Z' || c in 'À'..'ɏ'

    /** "grc", "lat" or "heb" by the script of [w], or null. */
    fun langOf(w: String): String? = when {
        w.any { isHebrew(it) } -> "heb"
        w.any { isGreek(it) } -> "grc"
        w.any { isLatin(it) } -> "lat"
        else -> null
    }

    /** The words of a selection or query (at most [max]). */
    fun words(text: String, max: Int = 6): List<String> =
        Regex("[\\p{L}\\p{M}$APOS]+").findAll(text).map { it.value.trim(*APOS.toCharArray()).ifEmpty { it.value } }
            .filter { langOf(it) != null }.take(max).toList()

    /** Greek lookup form, as Greek Reader's refKey(): lower case, grave as acute, a second accent dropped. */
    fun grcKey(w: String): String {
        var s = Normalizer.normalize(w.trim().lowercase(), Normalizer.Form.NFD)
        s = s.map { if (it in APOS) '’' else it }.joinToString("").replace('̀', '́')
        val acc = s.indices.filter { s[it] == '́' || s[it] == '͂' }
        if (acc.size > 1 && s[acc.last()] == '́') s = s.removeRange(acc.last(), acc.last() + 1)
        s = s.filter { Character.isLetter(it) || Character.getType(it) == Character.NON_SPACING_MARK.toInt() || it == '’' }
        if (s.endsWith("ϲ")) s = s.dropLast(1) + "ς"
        s = s.replace('ϲ', 'σ')
        return Normalizer.normalize(s, Normalizer.Form.NFC)
    }

    /** As build_parsing.py lat_key(). */
    fun latKey(w: String): String =
        Normalizer.normalize(w.lowercase(), Normalizer.Form.NFD).replace("æ", "ae").replace("œ", "oe").filter { it in 'a'..'z' }

    /** As build_parsing.py heb_key(): letters and (if [points]) vowels, dagesh, shin/sin dots; no accents. */
    fun hebKey(w: String, points: Boolean = true): String {
        val s = Normalizer.normalize(w, Normalizer.Form.NFD).filter {
            it in '\u05D0'..'\u05EA' || (points && (it in '\u05B0'..'\u05BC' || it == '\u05C1' || it == '\u05C2' || it == '\u05C7'))
        }
        return Normalizer.normalize(s, Normalizer.Form.NFC)
    }

    /** The (table language, key) pairs to try for a word, best first. */
    fun keys(w: String): List<Pair<String, String>> = when (langOf(w)) {
        "heb" -> listOf("heb" to hebKey(w), "heb0" to hebKey(w, false))
        "grc" -> grcKey(w).let { k -> listOfNotNull("grc" to k, k.takeIf { it.endsWith("ν") }?.let { "grc" to it.dropLast(1) }) }
        "lat" -> latKey(w).let { k -> listOf("lat" to k, "lat" to k.replace('v', 'u').replace('j', 'i')) }
        else -> emptyList()
    }.filter { it.second.isNotEmpty() }.distinct()

    /** A comparable form of a headword or lemma, to rank exact lexicon entries first. */
    fun sameWord(a: String, b: String): Boolean {
        fun k(s: String) = when (langOf(s)) {
            "heb" -> hebKey(s)
            "grc" -> Normalizer.normalize(grcKey(s), Normalizer.Form.NFD).filter { Character.isLetter(it) }
            else -> latKey(s)
        }
        val x = k(a.substringBefore(',').trim())
        return x.isNotEmpty() && x == k(b)
    }

    fun describe(lang: String, code: String): String = when (lang) {
        "heb", "heb0" -> hebrew(code)
        else -> classical(code)
    }

    // ---- Greek and Latin (Greek Reader's codes; Latin adds ablative, locative, gerundive, supine, gerund) ----
    private val POS = mapOf("N" to "noun", "V" to "verb", "A" to "adjective", "RA" to "article", "RP" to "personal pronoun",
        "RD" to "demonstrative pronoun", "RI" to "interrogative/indefinite pronoun", "RR" to "relative pronoun",
        "RX" to "indefinite relative pronoun", "C" to "conjunction", "P" to "preposition", "D" to "adverb", "X" to "particle",
        "I" to "interjection", "M" to "numeral")
    private val TENSE = mapOf('P' to "present", 'I' to "imperfect", 'F' to "future", 'A' to "aorist", 'X' to "perfect",
        'Y' to "pluperfect", 'Z' to "future perfect")
    private val VOICE = mapOf('A' to "active", 'M' to "middle", 'P' to "passive", 'E' to "middle/passive")
    private val MOOD = mapOf('I' to "indicative", 'S' to "subjunctive", 'O' to "optative", 'D' to "imperative",
        'N' to "infinitive", 'P' to "participle", 'G' to "gerundive", 'U' to "supine", 'R' to "gerund")
    private val CASE = mapOf('N' to "nominative", 'G' to "genitive", 'D' to "dative", 'A' to "accusative", 'V' to "vocative",
        'B' to "ablative", 'L' to "locative")
    private val NUM = mapOf('S' to "singular", 'P' to "plural", 'D' to "dual")
    private val GEN = mapOf('M' to "masculine", 'F' to "feminine", 'N' to "neuter")
    private val DEG = mapOf('C' to "comparative", 'S' to "superlative")
    private val PER = mapOf('1' to "1st person", '2' to "2nd person", '3' to "3rd person")

    private fun posName(pos: String) = pos.split("+").joinToString(" + ") { POS[it] ?: it }

    /** "V-3AAI-S--" -> "verb, aorist active indicative, 3rd person singular". */
    fun classical(code: String): String {
        val i = code.indexOf('-')
        if (i < 0 || code.length < i + 9) return code
        val pos = code.substring(0, i)
        val p = code.substring(i + 1)
        val parts = mutableListOf<String>()
        if (pos == "V") {
            val mood = MOOD[p[3]]
            parts.add(if (mood == "participle" || mood == "gerundive" || mood == "infinitive" || mood == "supine" || mood == "gerund") mood else "verb")
            listOfNotNull(TENSE[p[1]], VOICE[p[2]], mood.takeIf { parts[0] == "verb" }).joinToString(" ").takeIf { it.isNotEmpty() }?.let(parts::add)
            listOfNotNull(PER[p[0]], NUM[p[5]].takeIf { CASE[p[4]] == null }).joinToString(" ").takeIf { it.isNotEmpty() }?.let(parts::add)
        } else parts.add(posName(pos))
        listOfNotNull(CASE[p[4]], NUM[p[5]].takeIf { CASE[p[4]] != null }, GEN[p[6]]).joinToString(" ").takeIf { it.isNotEmpty() }?.let(parts::add)
        DEG[p[7]]?.let(parts::add)
        return parts.joinToString(", ")
    }

    // ---- Hebrew and Aramaic: Open Scriptures Hebrew Bible morphology codes ----
    private val H_STEM = mapOf('q' to "qal", 'N' to "niphal", 'p' to "piel", 'P' to "pual", 'h' to "hiphil", 'H' to "hophal",
        't' to "hithpael", 'o' to "polel", 'O' to "polal", 'r' to "hithpolel", 'm' to "poel", 'M' to "poal", 'k' to "palel",
        'K' to "pulal", 'Q' to "qal passive", 'l' to "pilpel", 'L' to "polpal", 'f' to "hithpalpel", 'D' to "nithpael",
        'j' to "pealal", 'i' to "pilel", 'u' to "hothpaal", 'c' to "tiphil", 'v' to "hishtaphel", 'w' to "nithpalel",
        'y' to "nithpoel", 'z' to "hithpoel")
    private val A_STEM = mapOf('q' to "peal", 'Q' to "peil", 'u' to "hithpeel", 'p' to "pael", 'P' to "ithpaal",
        'M' to "hithpaal", 'a' to "aphel", 'h' to "haphel", 's' to "saphel", 'e' to "shaphel", 'H' to "hophal",
        'i' to "ithpeel", 't' to "hishtaphel", 'v' to "ishtaphel", 'w' to "hithaphel", 'o' to "polel", 'z' to "ithpoel",
        'r' to "hithpolel", 'f' to "hithpalpel", 'b' to "hephal", 'c' to "tiphel", 'm' to "poel", 'l' to "palpel",
        'L' to "ithpalpel", 'O' to "ithpolel", 'G' to "ittaphal")
    private val H_ASPECT = mapOf('p' to "perfect", 'q' to "sequential perfect", 'i' to "imperfect", 'w' to "sequential imperfect",
        'h' to "cohortative", 'j' to "jussive", 'v' to "imperative", 'r' to "participle", 's' to "passive participle",
        'a' to "infinitive absolute", 'c' to "infinitive construct")
    private val H_PER = mapOf('1' to "1st person", '2' to "2nd person", '3' to "3rd person")
    private val H_GEN = mapOf('m' to "masculine", 'f' to "feminine", 'b' to "common", 'c' to "common")
    private val H_NUM = mapOf('s' to "singular", 'p' to "plural", 'd' to "dual")
    private val H_STATE = mapOf('a' to "absolute", 'c' to "construct", 'd' to "determined")
    private val H_NOUN = mapOf('c' to "noun", 'g' to "gentilic noun", 'p' to "proper name")
    private val H_ADJ = mapOf('a' to "adjective", 'c' to "cardinal number", 'g' to "gentilic adjective", 'o' to "ordinal number")
    private val H_PRON = mapOf('d' to "demonstrative pronoun", 'f' to "indefinite pronoun", 'i' to "interrogative pronoun",
        'p' to "personal pronoun", 'r' to "relative pronoun")
    private val H_PART = mapOf('a' to "affirmation", 'd' to "article", 'e' to "exhortation", 'i' to "interrogative",
        'j' to "interjection", 'm' to "demonstrative particle", 'n' to "negative", 'o' to "object marker", 'r' to "relative")
    private val H_SUFFIX = mapOf('d' to "directional ה", 'h' to "paragogic ה", 'n' to "paragogic נ", 'p' to "suffix")

    /** "HC/Td/Ncmsa" -> "Hebrew. conjunction + article + noun, masculine singular absolute". */
    fun hebrew(code: String): String {
        if (code.isEmpty()) return code
        val aramaic = code[0] == 'A'
        val segs = code.substring(1).split('/').filter { it.isNotEmpty() }
        val out = segs.map { s -> segment(s, aramaic) }
        return (if (aramaic) "Aramaic: " else "") + out.joinToString(" + ")
    }

    private fun pgn(s: String, from: Int, per: Boolean): String {
        val o = mutableListOf<String>()
        var i = from
        if (per && i < s.length) { H_PER[s[i]]?.let(o::add); i++ }
        if (i < s.length) { H_GEN[s[i]]?.let(o::add); i++ }
        if (i < s.length) { H_NUM[s[i]]?.let(o::add); i++ }
        if (i < s.length) H_STATE[s[i]]?.let(o::add)
        return o.joinToString(" ")
    }

    private fun segment(s: String, aramaic: Boolean): String {
        fun at(i: Int) = s.getOrNull(i)
        fun with(head: String, rest: String) = if (rest.isEmpty()) head else "$head, $rest"
        return when (s[0]) {
            'V' -> {
                val stem = (if (aramaic) A_STEM else H_STEM)[at(1)] ?: ""
                val asp = H_ASPECT[at(2)] ?: ""
                val rest = when (at(2)) {
                    'r', 's' -> pgn(s, 3, per = false)
                    'a', 'c' -> ""
                    else -> pgn(s, 3, per = true)
                }
                with("verb, ${listOf(stem, asp).filter { it.isNotEmpty() }.joinToString(" ")}", rest)
            }
            'N' -> with(H_NOUN[at(1)] ?: "noun", if (at(1) == 'p') "" else pgn(s, 2, per = false))
            'A' -> with(H_ADJ[at(1)] ?: "adjective", pgn(s, 2, per = false))
            'P' -> with(H_PRON[at(1)] ?: "pronoun", pgn(s, 2, per = at(1) == 'p'))
            'S' -> with(H_SUFFIX[at(1)] ?: "suffix", if (at(1) == 'p') pgn(s, 2, per = true) else "")
            'T' -> H_PART[at(1)]?.let { if (it == "article" || it.endsWith("particle") || it == "interjection") it else "particle ($it)" } ?: "particle"
            'R' -> if (at(1) == 'd') "preposition with article" else "preposition"
            'C' -> "conjunction"
            'D' -> "adverb"
            else -> s
        }
    }
}
