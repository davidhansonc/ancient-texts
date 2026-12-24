package app.anereader.data

import app.anereader.platform.Platform
import app.anereader.platform.SqlDb
import java.io.File
import java.text.Normalizer

/** One of the lexicons in lexicon.db (built by pipeline/build_lexicon.py). */
data class LexiconInfo(
    val id: Long,
    val key: String,
    val name: String,
    val languages: List<String>,   // language codes, as in the pack databases
    val license: String,
    val source: String?,
    val info: String?,
    val entries: Int,
)

data class LexEntry(
    val id: Long,
    val lexicon: LexiconInfo,
    val headword: String,
    val gloss: String?,
    val body: String,              // light HTML: <b>, <i>, <br>
) {
    /** The body as plain text, for the AI and for copying. */
    val plainBody: String
        get() = body.replace("<br>", "\n").replace(Regex("<[^>]+>"), "")
            .replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
}

/** A dictionary form, its parsings of the tapped word, and a short meaning. */
data class GlossLine(val lemma: String, val parsings: List<String>, val meaning: String?, val source: String? = null)
data class WordGloss(val word: String, val lines: List<GlossLine>)

/**
 * The downloaded lexicon databases as one: entries from each, in the order of [Packs.lexicons].
 */
class Lexicon(private val dbs: List<LexiconDb>) {
    val lexicons: List<LexiconInfo> = dbs.flatMap { it.lexicons }

    fun lookup(words: List<String>, languages: Set<String> = emptySet(), limit: Int = 60): List<LexEntry> =
        dbs.flatMap { it.lookup(words, languages, limit) }.take(limit)

    fun searchEnglish(q: String, languages: Set<String> = emptySet(), limit: Int = 80): List<LexEntry> =
        dbs.flatMap { it.searchEnglish(q, languages, limit) }.take(limit)

    /**
     * Paragraph ends (verse refs) in one chapter of [work], from the parsing download (the Hebrew Bible's
     * Masoretic paragraphs, for every version of a Bible book), or null where it has none for this work.
     */
    fun paraEnds(work: String, book: String?): Set<String>? =
        dbs.firstOrNull { it.hasParse }?.paraEnds(work, book ?: "")

    /** True when the parsing download is installed. */
    val canParse: Boolean get() = dbs.any { it.hasParse }

    /** Dictionary forms and parsing of each word of [text] that the parsing tables know (no AI). */
    fun parse(text: String): List<WordParse> {
        val db = dbs.firstOrNull { it.hasParse } ?: return emptyList()
        return Parsing.words(text).mapNotNull { db.parse(it) }
    }

    /**
     * Every form of [word]'s dictionary form(s) that the parsing tables have, or null where they don't know it.
     * [word] may be the dictionary form or another form, with or without accents and points.
     */
    fun wordForms(word: String): WordForms? = dbs.firstOrNull { it.hasParse }?.wordForms(word)

    /** [entries] with those whose headword is one of [lemmas] (or names its Strong's number) first in each lexicon. */
    fun rank(entries: List<LexEntry>, lemmas: List<Analysis>): List<LexEntry> {
        if (lemmas.isEmpty()) return entries
        val refs = lemmas.mapNotNull { it.ref }.toSet()
        fun score(e: LexEntry): Int = when {
            lemmas.any { Parsing.sameWord(e.headword, it.lemma) } -> 0
            refs.any { r -> e.body.contains("$r ") || e.body.contains("$r<") } -> 0
            else -> 1
        }
        return entries.withIndex().sortedWith(compareBy({ lexicons.indexOf(it.value.lexicon) }, { score(it.value) }, { it.index }))
            .map { it.value }
    }

    /**
     * A quick gloss for one tapped word (no AI): its dictionary forms and parsing where the parsing download knows
     * it, and for each dictionary form the short meaning from the first lexicon that has one.
     */
    fun gloss(word: String): WordGloss {
        val p = dbs.firstOrNull { it.hasParse }?.parse(word)
        val hits = p?.hits.orEmpty()
        val lemmas = hits.map { it.lemma }.distinct().take(4)
        val entries = rank(lookup((lemmas + word).distinct(), limit = 30), hits)
        // A short meaning: the lexicon's gloss, else the start of the entry.
        fun meaning(e: LexEntry): String = e.gloss?.takeIf { it.isNotBlank() }
            ?: e.plainBody.replace(Regex("\\s+"), " ").trim().removePrefix(e.headword).trim(' ', ',', '.', ';').take(160)
        fun pick(cands: List<LexEntry>): LexEntry? = cands.firstOrNull { !it.gloss.isNullOrBlank() } ?: cands.firstOrNull()
        // One-line short definitions first (parsing download: Logeion for Greek and Latin, STEPBible for Hebrew).
        val short = dbs.filter { it.hasParse }.flatMap { it.lookup((lemmas + word).distinct(), emptySet(), 20) }
            .filter { it.lexicon.key.startsWith("shortdef-") }
        fun shortFor(l: String, refs: List<String>): LexEntry? =
            short.firstOrNull { x -> refs.any { r -> x.body.contains("$r<") } }
                ?: short.firstOrNull { refs.isEmpty() && Parsing.sameWord(it.headword, l) }
                ?: short.firstOrNull { refs.isEmpty() && fold(it.headword) == fold(l) }
        fun line(lemma: String, parsings: List<String>, e: LexEntry?) =
            GlossLine(lemma, parsings, e?.let(::meaning)?.takeIf { it.isNotBlank() }, e?.lexicon?.let { sourceName(it) })
        val lines = if (lemmas.isNotEmpty()) lemmas.map { l ->
            val a = hits.filter { it.lemma == l }
            val refs = a.mapNotNull { it.ref }
            val e = shortFor(l, refs)
                ?: pick(entries.filter { Parsing.sameWord(it.headword, l) })
                ?: pick(entries.filter { x -> refs.any { r -> x.body.contains("$r ") || x.body.contains("$r<") } })
                ?: pick(entries.filter { fold(it.headword.substringBefore(',').substringBefore(' ')) == fold(l) })
                ?: entries.firstOrNull().takeIf { lemmas.size == 1 }
            line(l, a.map { it.description }.distinct().take(3), e)
        } else (short.take(2) + entries).distinctBy { it.headword to it.gloss }.take(3)
            .map { line(it.headword, emptyList(), it) }
        return WordGloss(word, lines)
    }

    fun close() = dbs.forEach { it.close() }

    /** A short name for a lexicon, for a card's source line: "Logeion", "STEPBible", "LSJ"... */
    private fun sourceName(l: LexiconInfo): String = when {
        l.key == "shortdef-heb" -> "STEPBible"
        l.key.startsWith("shortdef-") -> "Logeion"
        else -> l.name.substringBefore(',').substringBefore(" (")
    }

    companion object {
        fun fold(s: String): String = LexiconDb.fold(s)
    }
}

/**
 * Read-only access to one lexicon database. Its lexicon and entry ids are offset by [index] << 32,
 * so they stay distinct when several databases are open.
 */
class LexiconDb private constructor(private val db: SqlDb, index: Int) {
    private val off = index.toLong() shl 32

    val lexicons: List<LexiconInfo> = db.query(
        "SELECT id, key, name, languages, license, source, info, entries FROM lexicons ORDER BY ord",
    ) { c ->
        LexiconInfo(
            c.getLong(0) + off, c.getString(1), c.getString(2), c.getString(3).split(' ').filter { it.isNotBlank() },
            c.getString(4), c.getStringOrNull(5), c.getStringOrNull(6), c.getInt(7),
        )
    }
    private val byId = lexicons.associateBy { it.id - off }

    /** This file has the parsing tables (parsing.db). */
    val hasParse: Boolean = db.query("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'parse_forms'") { true }.isNotEmpty()
    private val parseCodes: Map<Int, String> by lazy { db.query("SELECT id, code FROM parse_codes") { it.getInt(0) to it.getString(1) }.toMap() }
    private val parseDials: Map<Int, String> by lazy { db.query("SELECT id, dial FROM parse_dial") { it.getInt(0) to it.getString(1) }.toMap() }

    private val hasParaBreaks: Boolean =
        db.query("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'para_breaks'") { true }.isNotEmpty()

    fun paraEnds(work: String, book: String): Set<String>? {
        if (!hasParaBreaks) return null
        val any = db.query("SELECT 1 FROM para_breaks WHERE work = ? LIMIT 1", arrayOf(work)) { true }.isNotEmpty()
        if (!any) return null
        return db.query("SELECT ref FROM para_breaks WHERE work = ? AND book = ?", arrayOf(work, book)) { it.getString(0) }.toSet()
    }

    fun parse(word: String): WordParse? {
        if (!hasParse) return null
        for ((lang, key) in Parsing.keys(word)) {
            val row = db.query("SELECT n, a FROM parse_forms WHERE lang = ? AND form = ?", arrayOf(lang, key)) {
                it.getInt(0) to it.getString(1)
            }.firstOrNull() ?: continue
            val parts = row.second.split(',').mapNotNull { p -> p.split('.').takeIf { it.size == 3 }?.map { it.toInt() } }
            val ids = parts.map { it[0] }.distinct()
            val lemmas = db.query("SELECT id, lemma, ref FROM parse_lemmas WHERE id IN (${ids.joinToString(",")})") {
                it.getInt(0) to (it.getString(1) to it.getStringOrNull(2))
            }.toMap()
            val hits = parts.mapNotNull { (l, c, d) ->
                val lem = lemmas[l] ?: return@mapNotNull null
                Analysis(lem.first, lem.second, parseCodes[c] ?: "", parseDials[d] ?: "", lang)
            }
            if (hits.isNotEmpty()) return WordParse(word, row.first, hits)
        }
        return null
    }

    fun wordForms(word: String): WordForms? {
        if (!hasParse) return null
        val script = Parsing.langOf(word) ?: return null
        val target = OriginalText.fold(word, script)
        if (target.isEmpty()) return null
        val nfc = Normalizer.normalize(word, Normalizer.Form.NFC)
        val marked = Normalizer.normalize(word, Normalizer.Form.NFD).any { Character.getType(it) == Character.NON_SPACING_MARK.toInt() }
        val langs = if (script == "heb") listOf("heb", "heb0") else listOf(script)

        // Its dictionary form(s): [word] itself is one, or the tables parse it, or either does with the accents left out
        fun lemmaIds(vararg spelled: String) = db.query(
            "SELECT id FROM parse_lemmas WHERE lemma IN (${spelled.joinToString(",") { "?" }})", arrayOf(*spelled)) { it.getInt(0) }
        fun parsed() = Parsing.keys(word).firstNotNullOfOrNull { (lang, key) ->
            db.query("SELECT a FROM parse_forms WHERE lang = ? AND form = ?", arrayOf(lang, key)) { analysed(it.getString(0)) }.firstOrNull()
        }.orEmpty()
        fun unmarkedLemmas() = db.query("SELECT id, lemma FROM parse_lemmas") { it.getInt(0) to it.getString(1) }
            .filter { (_, l) -> Parsing.langOf(l) == script && OriginalText.fold(l, script) == target }.map { it.first }
        fun unmarkedForms() = db.query("SELECT form, a FROM parse_forms WHERE lang = ? AND length(form) BETWEEN ${target.length} AND ${target.length + 3}",
            arrayOf(langs.last())) { c ->
            if (OriginalText.fold(c.getString(0), script) == target) analysed(c.getString(1)) else emptyList()
        }.flatten()
        val steps = if (marked) listOf({ lemmaIds(nfc, nfc.lowercase()) }, ::parsed, ::unmarkedLemmas, ::unmarkedForms)
            else listOf(::unmarkedLemmas, ::parsed, ::unmarkedForms)
        val ids = steps.firstNotNullOfOrNull { it().ifEmpty { null } }?.distinct()?.take(24) ?: return null

        // Every form with one of them among its analyses
        val any = ids.joinToString(" OR ") { "instr(',' || a, ',$it.') > 0" }
        val forms = langs.associateWith { lang ->
            db.query("SELECT form FROM parse_forms WHERE lang = ? AND ($any)", arrayOf(lang)) { it.getString(0) }.toHashSet()
        }
        val folded = forms.values.flatten().map { OriginalText.fold(it, script) }.filterTo(HashSet()) { it.isNotEmpty() }
        if (folded.isEmpty()) return null
        val lemmas = db.query("SELECT lemma FROM parse_lemmas WHERE id IN (${ids.joinToString(",")})") { it.getString(0) }.distinct()
        val known = HashMap<String, Boolean>()
        return WordForms(lemmas, if (script == "heb") OriginalText.withParticles(folded) else folded) { raw ->
            // A form the tables know only from other words is not one of these; one they don't know at all may be.
            known.getOrPut(raw) {
                val pointed = raw.any { it in '\u05B0'..'\u05BC' }
                val keys = Parsing.keys(raw).filter { (lang, _) -> script != "heb" || (lang == "heb") == pointed }
                script == "lat" || keys.firstNotNullOfOrNull { (lang, key) ->
                    if (key in forms.getValue(lang)) true
                    else db.query("SELECT 1 FROM parse_forms WHERE lang = ? AND form = ?", arrayOf(lang, key)) { false }.firstOrNull()
                } ?: true
            }
        }
    }

    /** The lemma ids of a parse_forms.a value ("lemma.code.dial,..."). */
    private fun analysed(a: String): List<Int> = a.split(',').mapNotNull { it.substringBefore('.').toIntOrNull() }.distinct()

    fun close() = db.close()

    /**
     * Entries whose headword or a listed form folds to the same key as one of [words]; then, if
     * nothing matched, entries whose key starts with it. Semitic words are also tried without their
     * prefixed particles (ו ה ב כ ל מ ש, ܘ ܕ ܒ ܠ). [languages] (codes) limits the lexicons, empty = all.
     */
    fun lookup(words: List<String>, languages: Set<String> = emptySet(), limit: Int = 60): List<LexEntry> {
        val lex = lexicons.filter { languages.isEmpty() || it.languages.any { l -> l in languages } }
        if (lex.isEmpty()) return emptyList()
        val lexIds = lex.joinToString(",") { (it.id - off).toString() }
        val out = LinkedHashMap<Long, LexEntry>()
        fun exact(key: String) {
            if (key.isEmpty()) return
            query("SELECT e.id, e.lexicon_id, e.headword, e.gloss, e.body FROM forms f JOIN entries e ON e.id = f.entry_id " +
                "WHERE f.key = ? AND e.lexicon_id IN ($lexIds) LIMIT ?", arrayOf(key, limit.toString())).forEach { out.putIfAbsent(it.id, it) }
        }
        val keys = words.map { fold(it) }.filter { it.isNotEmpty() }.distinct()
        keys.forEach { exact(it) }
        if (out.isEmpty()) {
            keys.forEach { k -> withoutPrefixes(k).forEach { exact(it) } }
        }
        // Arabic: strip clitics, inflectional prefixes and suffixes, then try the bare root (e.g. يطمثهن -> طمث).
        if (out.isEmpty()) {
            for (k in keys.filter { isArabic(it) }) {
                for (c in arabicCandidates(k)) {
                    exact(c)
                    if (out.size >= 6) break
                }
            }
        }
        if (out.isEmpty()) {
            keys.filter { it.length >= 2 }.forEach { k ->
                query("SELECT e.id, e.lexicon_id, e.headword, e.gloss, e.body FROM forms f JOIN entries e ON e.id = f.entry_id " +
                    "WHERE f.key >= ? AND f.key < ? AND e.lexicon_id IN ($lexIds) LIMIT ?",
                    arrayOf(k, k + "￿", limit.toString())).forEach { out.putIfAbsent(it.id, it) }
            }
        }
        return out.values.sortedBy { e -> lexicons.indexOf(e.lexicon) }.take(limit)
    }

    /** Entries whose short gloss contains an English word or phrase. */
    fun searchEnglish(q: String, languages: Set<String> = emptySet(), limit: Int = 80): List<LexEntry> {
        val t = q.trim().lowercase()
        if (t.length < 2) return emptyList()
        val lex = lexicons.filter { languages.isEmpty() || it.languages.any { l -> l in languages } }
        if (lex.isEmpty()) return emptyList()
        val like = "%" + t.replace("%", "").replace("_", "") + "%"
        return query("SELECT id, lexicon_id, headword, gloss, body FROM entries WHERE lexicon_id IN (${lex.joinToString(",") { (it.id - off).toString() }}) " +
            "AND lower(gloss) LIKE ? ORDER BY length(gloss) LIMIT ?", arrayOf(like, limit.toString()))
            .sortedBy { e -> lexicons.indexOf(e.lexicon) }
    }

    private fun query(sql: String, args: Array<String>): List<LexEntry> = db.query(sql, args) { c ->
        byId[c.getLong(1)]?.let { lex -> LexEntry(c.getLong(0) + off, lex, c.getString(2), c.getStringOrNull(3), c.getString(4)) }
    }.filterNotNull()

    companion object {
        fun open(file: File, index: Int): LexiconDb =
            LexiconDb(Platform.openDb(file, readOnly = true), index)

        private val FINALS = mapOf('ך' to 'כ', 'ם' to 'מ', 'ן' to 'נ', 'ף' to 'פ', 'ץ' to 'צ', 'ς' to 'σ',
            'ٱ' to 'ا', 'ى' to 'ي', 'ی' to 'ي', 'ک' to 'ك')
        private val DROP = setOf('ـ', 'ۥ', 'ۦ')
        private const val SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉"

        /** Same as fold() in pipeline/build_lexicon.py. */
        fun fold(s: String): String {
            val n = Normalizer.normalize(s, Normalizer.Form.NFD).lowercase()
            val sb = StringBuilder()
            var i = 0
            while (i < n.length) {
                var cp = n.codePointAt(i)
                i += Character.charCount(cp)
                val sub = SUBSCRIPTS.indexOf(cp.toChar())
                if (cp < 0x10000 && sub >= 0) cp = '0'.code + sub
                if (cp == 'ₓ'.code) cp = 'x'.code
                if (cp < 0x10000 && cp.toChar() in DROP) continue
                if (cp < 0x10000) FINALS[cp.toChar()]?.let { cp = it.code }
                if (Character.isLetter(cp) || Character.getType(cp) == Character.DECIMAL_DIGIT_NUMBER.toInt()) sb.appendCodePoint(cp)
            }
            return sb.toString()
        }

        private val HEB_PREFIX = setOf('ו', 'ה', 'ב', 'כ', 'ל', 'מ', 'ש', 'ܘ', 'ܕ', 'ܒ', 'ܠ', 'ܡ')

        private val AR_PREFIX = setOf('و', 'ف', 'ب', 'ل', 'ك')

        private fun isArabic(k: String) = k.isNotEmpty() && k.all { it in '\u0600'..'\u06FF' }

        private val AR_CLITIC = listOf("وال", "فال", "بال", "كال", "لل", "ال", "وب", "ول", "فب", "فل", "وس", "فس", "و", "ف", "ب", "ل", "ك", "س")
        private val AR_IMPERF = listOf("ي", "ت", "ن", "ا")
        private val AR_SUFFIX = listOf(
            "تموهن", "تموها", "تموه", "كموه", "تمو", "هما", "كما", "تما", "تين", "تان", "يات", "هن", "هم", "كم", "كن",
            "نا", "ني", "ها", "ات", "ون", "ين", "ان", "وا", "تم", "تن", "ية", "ه", "ك", "ي", "ة", "ت", "ن", "ا", "و",
        )
        private val AR_DERIV = listOf("است", "مست", "ان", "ات", "ت", "م", "ا")

        /**
         * Possible stems and roots of an Arabic word (folded, no vowels), best first: the word without clitics
         * (و ف ب ل ك س, the article), without imperfect prefixes and pronoun / inflection suffixes, and the
         * three-letter root left when long vowels and derivational prefixes (م ت ا است) are taken out.
         */
        fun arabicCandidates(key: String): List<String> {
            val stems = LinkedHashSet<String>()
            val bases = LinkedHashSet<String>().apply { add(key) }
            for (c in AR_CLITIC) if (key.length - c.length >= 2 && key.startsWith(c)) bases.add(key.substring(c.length))
            for (b in bases.toList()) for (p in AR_IMPERF) if (b.length - 1 >= 3 && b.startsWith(p)) bases.add(b.substring(1))
            for (b in bases) {
                stems.add(b)
                for (sfx in AR_SUFFIX) if (b.length - sfx.length >= 2 && b.endsWith(sfx)) {
                    val st = b.substring(0, b.length - sfx.length)
                    stems.add(st)
                    for (s2 in AR_SUFFIX) if (st.length - s2.length >= 2 && st.endsWith(s2)) stems.add(st.substring(0, st.length - s2.length))
                }
            }
            val roots = LinkedHashSet<String>()
            for (st in stems) {
                val forms = LinkedHashSet<String>().apply { add(st) }
                for (d in AR_DERIV) if (st.length - d.length >= 3 && st.startsWith(d)) forms.add(st.substring(d.length))
                for (f in forms) {
                    val core = f.first() + f.substring(1).filter { it !in "اوىي" }
                    if (core.length == 3) roots.add(core)
                    val noWeak = f.filter { it !in "اوىي" }
                    if (noWeak.length == 3) roots.add(noWeak)
                    if (f.length == 3) roots.add(f)
                    if (f.length == 4 && f[2] == f[3]) roots.add(f.substring(0, 3))   // doubled last radical
                }
            }
            val long = stems.filter { it != key && it.length >= 3 }.sortedByDescending { it.length }
            return (long + roots + stems.filter { it.length == 2 }).distinct().take(80)
        }

        /** Arabic: without و / ف, the article ال and the prepositions ب ل ك (e.g. وبالكتاب -> كتاب). */
        private fun arabicStems(key: String): List<String> {
            val out = ArrayList<String>()
            var k = key
            if (k.length > 2 && k[0] in "وف") { k = k.substring(1); out.add(k) }
            if (k.length > 2 && k[0] in "بلك" ) { k = k.substring(1); out.add(k) }
            if (k.length > 3 && k.startsWith("ال")) { k = k.substring(2); out.add(k) }
            else if (k.length > 2 && k.startsWith("ل") && out.isNotEmpty()) { k = k.substring(1); out.add(k) }
            return out
        }

        private fun withoutPrefixes(key: String): List<String> {
            if (key.isNotEmpty() && (key[0] in AR_PREFIX || key.startsWith("ال"))) return arabicStems(key)
            if (key.isEmpty() || key[0] !in HEB_PREFIX) return emptyList()
            val out = ArrayList<String>()
            var k = key
            while (k.length > 2 && k[0] in HEB_PREFIX && out.size < 3) {
                k = k.substring(1)
                out.add(k)
            }
            return out
        }
    }
}
