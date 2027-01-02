package app.anereader.data

/** One reading row: a ref and the passage each shown version has for it. */
data class AlignedRow(val ref: String, val cells: Map<Long, Passage>)

/**
 * Line up several versions of a book by passage ref. Rows follow the first version's
 * order; a passage another version has but the first lacks is put after the row of
 * that version's previous passage. Repeated refs within one version stay separate rows.
 */
fun align(order: List<Long>, byVersion: Map<Long, List<Passage>>): List<AlignedRow> {
    val rows = ArrayList<Pair<String, MutableMap<Long, Passage>>>()
    val index = HashMap<String, Int>()   // "ref#occurrence" -> row
    fun rebuild() {
        index.clear()
        val seen = HashMap<String, Int>()
        rows.forEachIndexed { i, (ref, _) ->
            val n = seen.merge(ref, 1, Int::plus)!!
            index["$ref#$n"] = i
        }
    }
    for (vid in order) {
        val ps = byVersion[vid] ?: continue
        var last = -1
        val seen = HashMap<String, Int>()
        for (p in ps) {
            val n = seen.merge(p.ref, 1, Int::plus)!!
            val at = index["${p.ref}#$n"]
            if (at != null && vid !in rows[at].second) {
                rows[at].second[vid] = p
                last = at
            } else {
                val pos = (last + 1).coerceAtMost(rows.size)
                rows.add(pos, p.ref to mutableMapOf(vid to p))
                rebuild()
                last = pos
            }
        }
    }
    return rows.map { (ref, cells) -> AlignedRow(ref, cells) }
}

/** About how much is said in [s]: letters without vowel points and accents, a Chinese character counting for several. */
private fun weight(s: String): Int {
    var n = 0
    for (c in s) n += when {
        c in '\u3400'..'\u9fff' -> 4
        c >= '\u0300' && Character.getType(c) == Character.NON_SPACING_MARK.toInt() -> 0
        else -> 1
    }
    return n
}

private fun baseRef(ref: String) = ref.substringBefore(" (")

/**
 * The rows where one version is still in the middle of a passage that began in an earlier row. Versions are often
 * cut differently: Whiston's Josephus has one English passage, at 20.197, for the Greek sections 197 to 203. A row
 * in this set must stay together with the one before it, or the next passage of the longer-cut version would be
 * shown beside it.
 *
 * A passage may also be missing because a version leaves it out (an untranslated verse). Then nothing runs on into
 * the row, so a passage is taken to run on only as far as its length allows, compared with the other version's text.
 * The set goes by identity.
 */
fun continuedRows(rows: List<AlignedRow>, versions: List<Long>): Set<AlignedRow> {
    val out = java.util.Collections.newSetFromMap(java.util.IdentityHashMap<AlignedRow, Boolean>())
    for (v in versions) for (o in versions) {
        if (v == o) continue
        val other = rows.filter { o in it.cells }
        val lacking = other.count { v !in it.cells }
        if (lacking == 0 || lacking == other.size) continue
        // How long the other version is for the same text, from rows that match one to one.
        var ofOther = 0L
        var ofThis = 0L
        var pairs = 0
        for (i in 0 until other.size - 1) if (v in other[i].cells && v in other[i + 1].cells) {
            ofOther += weight(other[i].cells.getValue(o).text)
            ofThis += weight(other[i].cells.getValue(v).text)
            pairs++
        }
        val known = pairs >= 8 && ofThis > 0
        val ratio = if (known) (ofOther.toDouble() / ofThis).coerceIn(0.3, 3.0) else 2.0
        // Cut longer throughout (or too little to tell): be generous. Otherwise a lone gap is probably an omission.
        val coarse = !known || lacking > other.size * 0.2
        var start: AlignedRow? = null
        var long = 0.0              // the running passage's length
        var passed = 0              // the other version's text since it began
        for (r in rows) {
            val cell = r.cells[v]
            if (cell != null) {
                start = r; long = weight(cell.text).toDouble(); passed = 0
            } else {
                val s = start ?: continue
                val sameSection = '(' in r.ref && baseRef(r.ref) == baseRef(s.ref)
                val reach = if (coarse || sameSection) 1.5 * maxOf(ratio, 1.0) else 0.85 * ratio
                if (passed < reach * long) out.add(r) else start = null
            }
            r.cells[o]?.let { passed += weight(it.text) }
        }
    }
    return out
}

/**
 * The passages of [main] that [version] has text for, by id: its own passage, or a longer one still running on
 * ([continuedRows]). A Dead Sea Scroll is cut verse by verse like the Hebrew Bible, so there a gap is always a gap.
 */
fun passagesWith(main: Version, version: Version, byVersion: Map<Long, List<Passage>>): Set<Long> {
    val rows = align(listOf(main.id, version.id), byVersion)
    val running = if (version.key.startsWith("dss.")) emptySet() else continuedRows(rows, listOf(main.id, version.id))
    val out = HashSet<Long>()
    var last: Long? = null
    var early = false       // text before the first passage of the main version
    rows.forEach { r ->
        val cell = r.cells[version.id]
        val has = if (cell != null) cell.text.isNotBlank() else r in running
        val id = r.cells[main.id]?.id
        if (id != null) {
            if (has || early) out.add(id)
            early = false
            last = id
        } else if (has) last.let { if (it != null) out.add(it) else early = true }
    }
    return out
}

/** The refs a passage covers, as a label: "197–203" for a passage at 197 that runs on to 203. */
fun rangeLabel(from: String, label: String, to: String): String {
    if (from == to || baseRef(from) == baseRef(to)) return label
    val a = baseRef(from)
    val b = baseRef(to)
    fun upper(r: String) = r.dropLastWhile { it !in ".:," }
    return label.substringBefore(" (") + "–" + if (upper(a) == upper(b)) b.removePrefix(upper(b)).trim() else b
}

/** The name of [v]'s tab among the [versions] to choose from: its language, or what tells it from others in that language. */
fun versionTab(v: Version, versions: List<Version>): String {
    val tag = versionTag(v)
    return when {
        versions.count { it.languageName == v.languageName } == 1 -> v.languageName
        tag != "Eng" && versions.count { versionTag(it) == tag } == 1 -> tag
        else -> {
            // "English · Samuel Butler (1898)": the translator; with the year only when he has another.
            fun name(o: Version) = o.label.removePrefix("${o.languageName} · ")
            fun short(o: Version) = name(o).substringBefore(" (").ifBlank { name(o) }
            (if (versions.count { short(it) == short(v) } == 1) short(v) else name(v))
                .let { if (it.length > 32) it.take(31).trimEnd() + "…" else it }
        }
    }
}

/** Short tag shown before a parallel version's text. */
fun versionTag(v: Version): String = when {
    v.key == "wlc" -> "MT"
    v.key == "lxx" -> "LXX"
    v.key == "vulgate" -> "Vg"
    v.key == "peshitta" -> "Syr"
    v.key == "onkelos" -> "Tg Onq"
    v.key == "jonathan" -> "Tg Jon"
    v.key == "jerusalem" -> "Tg Yer"
    v.key == "neofiti" -> "Tg Neof"
    v.key == "targum" -> "Tg"
    v.key == "jps1917" -> "JPS"
    v.key == "brenton" -> "Brenton"
    v.key == "douay" -> "D-R"
    v.key == "en-1830" -> "1830"
    v.key == "en-ms1829" -> "MS"
    v.key == "onkelos-en" -> "Etheridge"
    v.key.endsWith("-en") -> "Eng"
    v.key.startsWith("dss.") -> v.label.substringAfter(" · ").substringBefore(" (Dead Sea").ifBlank { v.key.removePrefix("dss.") }
    v.isEnglish -> "Eng"
    else -> v.languageName
}
