package app.anereader.data

import kotlin.math.abs

/**
 * The installed packs as one library: what the screens, the chat tools and search use.
 *
 * Each pack is its own database with its own row ids, so every id handed out here carries the pack's
 * [Pack.index] in bits 40 and up (the sign is kept: generated script versions and their passages have
 * negative ids, see data/Scripts.kt). Ids still change with every build of a pack; anything saved is
 * keyed by work key + refs, as before. Lookups by key (work key, Go to, search) ask every pack.
 *
 * With two or more packs, each pack is a top-level group (id = pack index << 40, no row of its own);
 * with one, its own top-level groups are the top level, as in the single-library apps.
 */
class Library private constructor(private val packs: List<Pair<Pack, PackLibrary>>) {

    val installed: List<Pack> get() = packs.map { it.first }

    private val multi = packs.size > 1

    fun close() = packs.forEach { it.second.close() }

    // ---- ids ----

    private fun enc(p: Pack, id: Long): Long =
        if (id >= 0) (p.index.toLong() shl SHIFT) or id else -(((p.index.toLong()) shl SHIFT) or -id)

    private fun enc(p: Pack, id: Long?): Long? = id?.let { enc(p, it) }

    private fun raw(id: Long): Long = if (id >= 0) id and MASK else -((-id) and MASK)

    private fun lib(id: Long): Pair<Pack, PackLibrary>? {
        val index = (abs(id) ushr SHIFT).toInt()
        return packs.firstOrNull { it.first.index == index }
    }

    private inline fun <T> on(id: Long, block: (Pack, PackLibrary, Long) -> T): T? =
        lib(id)?.let { (p, l) -> block(p, l, raw(id)) }

    private fun Group.of(p: Pack) = copy(
        id = enc(p, id),
        parentId = parentId?.let { enc(p, it) } ?: if (multi) enc(p, 0L) else null,
    )
    private fun Work.of(p: Pack) = copy(id = enc(p, id), groupId = enc(p, groupId), firstBookId = enc(p, firstBookId))
    private fun Book.of(p: Pack) = copy(id = enc(p, id), workId = enc(p, workId))
    private fun Version.of(p: Pack) = copy(id = enc(p, id))
    private fun Passage.of(p: Pack) = copy(id = enc(p, id), versionId = enc(p, versionId))
    private fun BookContext.of(p: Pack) = copy(
        book = book.of(p), work = work.of(p), versions = versions.map { it.of(p) },
        prevBookId = enc(p, prevBookId), nextBookId = enc(p, nextBookId),
    )
    private fun TextHit.of(p: Pack) = copy(passageId = enc(p, passageId))

    private fun rootGroup(p: Pack, l: PackLibrary) =
        Group(enc(p, 0L), null, p.name, null, p.blurb, l.workTotal())

    /** The pack a work, book, group or version id belongs to. */
    fun packOf(id: Long): Pack? = lib(id)?.first

    /** The pack that has the work with this key. */
    fun packOfWork(workKey: String): Pack? = packs.firstOrNull { it.second.workByKey(workKey) != null }?.first

    // ---- the PackLibrary API, across packs ----

    fun meta(key: String): String? = packs.firstNotNullOfOrNull { it.second.meta(key) }

    /** [key] from each pack's meta table, for About. */
    fun packMeta(key: String): List<Pair<Pack, String?>> = packs.map { (p, l) -> p to l.meta(key) }

    fun groups(parentId: Long?): List<Group> {
        if (parentId == null) {
            return if (multi) packs.map { (p, l) -> rootGroup(p, l) }
            else packs.flatMap { (p, l) -> l.groups(null).map { it.of(p) } }
        }
        return on(parentId) { p, l, id -> l.groups(id.takeIf { it != 0L }).map { it.of(p) } }.orEmpty()
    }

    fun group(id: Long): Group? = on(id) { p, l, r -> if (r == 0L) rootGroup(p, l) else l.group(r)?.of(p) }

    fun groupPath(id: Long): List<Group> = on(id) { p, l, r ->
        val root = if (multi) listOf(rootGroup(p, l)) else emptyList()
        if (r == 0L) root else root + l.groupPath(r).map { it.of(p) }
    }.orEmpty()

    fun works(groupId: Long, limit: Int = 5000, offset: Int = 0): List<Work> =
        on(groupId) { p, l, r -> if (r == 0L) emptyList() else l.works(r, limit, offset).map { it.of(p) } }.orEmpty()

    fun work(id: Long): Work? = on(id) { p, l, r -> l.work(r)?.of(p) }

    fun workByKey(key: String): Work? = packs.firstNotNullOfOrNull { (p, l) -> l.workByKey(key)?.of(p) }

    fun searchWorks(folded: String, limit: Int = 200): List<Work> =
        packs.flatMap { (p, l) -> l.searchWorks(folded, limit).map { it.of(p) } }
            .sortedWith(compareBy({ it.title.length }, { it.title })).take(limit)

    /** Title search within a group's subtree (a pack's own top group = the whole pack): matching subgroups and works. */
    fun searchIn(groupId: Long, folded: String, limit: Int = 300): Pair<List<Group>, List<Work>> = on(groupId) { p, l, r ->
        val (gs, ws) = l.searchIn(r.takeIf { it != 0L }, folded, limit)
        gs.map { it.of(p) } to ws.map { it.of(p) }
    } ?: (emptyList<Group>() to emptyList())

    fun books(workId: Long): List<Book> = on(workId) { p, l, r -> l.books(r).map { it.of(p) } }.orEmpty()

    fun versions(workId: Long): List<Version> = on(workId) { p, l, r -> l.versions(r).map { it.of(p) } }.orEmpty()

    fun bookContext(bookId: Long): BookContext? = on(bookId) { p, l, r -> l.bookContext(r)?.of(p) }

    fun passages(bookId: Long, versionIds: Collection<Long>): Map<Long, List<Passage>> = on(bookId) { p, l, r ->
        l.passages(r, versionIds.map { raw(it) }).entries.associate { (vid, ps) -> enc(p, vid) to ps.map { it.of(p) } }
    }.orEmpty()

    fun workHasNotes(workId: Long): Boolean = on(workId) { _, l, r -> l.workHasNotes(r) } == true

    fun notes(bookId: Long): List<Note> = on(bookId) { _, l, r -> l.notes(r) }.orEmpty()

    fun figures(bookId: Long): List<Figure> = on(bookId) { _, l, r -> l.figures(r) }.orEmpty()

    fun versionsAt(bookId: Long, ref: String): List<Pair<Version, String>> =
        on(bookId) { p, l, r -> l.versionsAt(r, ref).map { (v, t) -> v.of(p) to t } }.orEmpty()

    fun passageRefs(bookId: Long): List<String> = on(bookId) { _, l, r -> l.passageRefs(r) }.orEmpty()

    fun worksWithKeyPrefix(prefix: String, limit: Int = 2000): List<Work> =
        packs.flatMap { (p, l) -> l.worksWithKeyPrefix(prefix, limit).map { it.of(p) } }.take(limit)

    fun mapVerse(scheme: String, book: String, ch: Int, v: Int): Pair<Int, Int>? =
        packs.firstNotNullOfOrNull { it.second.mapVerse(scheme, book, ch, v) }

    fun unmapVerse(scheme: String, book: String, ch: Int, v: Int): Pair<Int, Int>? =
        packs.firstNotNullOfOrNull { it.second.unmapVerse(scheme, book, ch, v) }

    val hasCrossRefs: Boolean get() = packs.any { it.second.hasCrossRefs }

    fun crossRefs(bookId: Long, ref: String, limit: Int = 200): List<CrossRef> =
        on(bookId) { _, l, r -> l.crossRefs(r, ref, limit) }.orEmpty()

    val hasTextIndex: Boolean get() = packs.any { it.second.hasTextIndex }

    fun searchText(q: String, workPrefix: String? = null, limit: Int = 50): List<TextHit> =
        packs.flatMap { (p, l) -> runCatching { l.searchText(q, workPrefix, limit) }.getOrDefault(emptyList()).map { it.of(p) } }
            .take(limit)

    /** Search in the original-language texts of every pack; see [OriginalSearch.search]. */
    fun searchOriginal(terms: List<OriginalTerm>, language: String?, workPrefix: String?): OriginalHits {
        val found = packs.map { (p, l) -> p to l.searchOriginal(terms, language, workPrefix) }
        return OriginalHits(found.flatMap { (p, r) -> r.hits.map { it.of(p) } }, found.all { it.second.complete },
            notIndexed = originalsNotIndexed())
    }

    /** Installed packs with original-language texts but no index of them (an older download). */
    fun originalsNotIndexed(): List<String> =
        packs.filter { (_, l) -> l.hasOriginals && !l.hasOriginalIndex }.map { it.first.name }

    fun findBook(workKey: String, bookRef: String?): Long? =
        packs.firstNotNullOfOrNull { (p, l) -> l.findBook(workKey, bookRef)?.let { enc(p, it) } }

    companion object {
        private const val SHIFT = 40
        private const val MASK = (1L shl SHIFT) - 1

        /** Join opened packs, in the order of [Packs.all]. */
        fun of(packs: List<Pair<Pack, PackLibrary>>): Library =
            Library(packs.sortedBy { (p, _) -> Packs.all.indexOf(p) })
    }
}
