package app.anereader.data

/**
 * Anki cards for a tapped word (the word popup's "Anki"): one note for the form as it stands in the text, one for its
 * dictionary form. Both go in the note type "Ancient Texts word" (Front, Back), which the Greek Bible app uses too,
 * so a dictionary card made in one app counts as a duplicate in the other (duplicates: same Front, tags stripped).
 *
 * Android sends them to AnkiDroid through its content provider; the Mac to Anki through the AnkiConnect add-on
 * (127.0.0.1:8765), or into a file for File > Import when Anki isn't open (Platform.ankiAdd).
 */
data class AnkiNote(val front: String, val back: String, val tags: List<String>)

data class AnkiResult(val added: Int, val dup: Int, val error: String? = null, val savedTo: String? = null)

object Anki {
    const val MODEL = "Ancient Texts word"
    const val DECK = "Ancient Texts"
    val FIELDS = listOf("Front", "Back")
    const val TEMPLATE = "Card 1"
    const val QFMT = "{{Front}}"
    const val AFMT = "{{FrontSide}}<hr id=answer>{{Back}}"
    const val CSS = ".card{font-family:\"Gentium Plus\",\"SBL BibLit\",\"Noto Serif\",\"Times New Roman\",serif;font-size:24px;" +
        "text-align:center;color:#111;background:#fff}\n" +
        ".nightMode .card,.card.nightMode{color:#eee;background:#1e1e1e}\n" +
        ".w{font-size:36px}\n" +
        ".ctx{font-size:18px;margin-top:14px;opacity:.75}\n" +
        ".p{font-size:16px;margin-top:10px;opacity:.75}\n" +
        ".src{font-size:14px;margin-top:10px;opacity:.55}\n"

    fun esc(s: String): String = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    /** A field as plain text, for the duplicate check. */
    fun untag(s: String): String = s.replace(Regex("<[^>]*>"), "").replace("&nbsp;", " ").replace(Regex("\\s+"), " ").trim()

    private fun tags(language: String, kind: String): List<String> =
        listOfNotNull("ancient-texts", language.lowercase().replace(Regex("[^\\p{L}\\p{N}]+"), "-").trim('-').takeIf { it.isNotEmpty() }, kind)

    /** Front: the word as written, and its passage with the word in bold. Back: its translation here, parsing, reference. */
    fun formNote(form: String, context: String, translation: String, parsing: String, ref: String, language: String): AnkiNote {
        val ctx = context.trim().takeIf { it.isNotEmpty() }?.let { c ->
            val i = c.indexOf(form)
            if (i < 0) esc(c) else esc(c.substring(0, i)) + "<b>" + esc(form) + "</b>" + esc(c.substring(i + form.length))
        }
        val front = "<div class=\"w\">${esc(form)}</div>" + (ctx?.let { "<div class=\"ctx\" dir=\"auto\">$it</div>" } ?: "")
        val back = esc(translation.trim()) +
            (parsing.trim().takeIf { it.isNotEmpty() }?.let { "<div class=\"p\">${esc(it)}</div>" } ?: "") +
            (ref.trim().takeIf { it.isNotEmpty() }?.let { "<div class=\"src\">${esc(it)}</div>" } ?: "")
        return AnkiNote(front, back, tags(language, "form"))
    }

    /** Front: the dictionary form. Back: its short gloss and the lexicon it comes from. */
    fun lemmaNote(lemma: String, gloss: String, source: String, language: String): AnkiNote {
        val back = esc(gloss.trim()) + (source.trim().takeIf { it.isNotEmpty() }?.let { "<div class=\"src\">${esc(it)}</div>" } ?: "")
        return AnkiNote("<div class=\"w\">${esc(lemma.trim())}</div>", back, tags(language, "lemma"))
    }
}
