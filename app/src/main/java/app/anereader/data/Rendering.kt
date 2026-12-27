package app.anereader.data

/** How closely an English AI translation keeps to the original's wording. */
enum class Style(val code: String, val label: String) {
    Literal("literal", "Literal"),
    Readable("readable", "Readable"),
    ;

    companion object {
        fun of(code: String?): Style? = entries.firstOrNull { it.code == code }
    }
}

/**
 * Which of a passage's saved translations one is: its language, its [style] (null for Koine, for your own
 * translations and for English ones saved before there were styles) and its number, since a passage may have
 * several of the same kind. [code] is what the database, the export file and copy marks hold: "en",
 * "en-literal", "en-readable-2", "grc". The codes of older saved translations ("en", "grc") mean what they did.
 */
data class Rendering(val target: Target, val style: Style? = null, val n: Int = 1) : Comparable<Rendering> {
    val code: String get() = listOfNotNull(target.code, style?.code, n.takeIf { it > 1 }?.toString()).joinToString("-")

    /** The same language and style, whatever the number. */
    val kind: Rendering get() = copy(n = 1)

    private val number: String get() = if (n > 1) " $n" else ""
    val label: String get() = target.label + (style?.let { ", ${it.label.lowercase()}" } ?: "") + number
    val short: String get() = target.short + (style?.let { " ${it.label.lowercase()}" } ?: "") + number

    /** For running text: "literal English". */
    val phrase: String get() = (style?.let { "${it.label.lowercase()} " } ?: "") + target.label

    override fun compareTo(other: Rendering): Int =
        compareValuesBy(this, other, { it.target.ordinal }, { it.style?.ordinal ?: Style.entries.size }, { it.n })

    /** This kind with the lowest number not in [taken], so that nothing saved is written over. */
    fun free(taken: Collection<Rendering>): Rendering {
        var k = 1
        while (copy(n = k) in taken) k++
        return copy(n = k)
    }

    companion object {
        /** What the AI can be asked for. */
        val KINDS = listOf(Rendering(Target.English, Style.Literal), Rendering(Target.English, Style.Readable), Rendering(Target.Koine))

        fun of(code: String): Rendering? {
            val parts = code.split('-').toMutableList()
            val target = Target.of(parts.removeAt(0)) ?: return null
            val style = Style.of(parts.firstOrNull())?.also { parts.removeAt(0) }
            val n = if (parts.isEmpty()) 1 else parts.removeAt(0).toIntOrNull()?.takeIf { it > 1 } ?: return null
            return if (parts.isEmpty()) Rendering(target, style, n) else null
        }
    }
}
