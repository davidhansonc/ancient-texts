package app.anereader.ui

import androidx.compose.ui.platform.ClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.buildAnnotatedString
import app.anereader.data.TextWords

/**
 * Copying from the reader adds where the text is from: "— Homer, Iliad 1.1–7".
 *
 * The reader's texts carry invisible annotations saying which passage each stretch of text is, and Compose keeps
 * them when it copies a selection. So what was copied is known exactly, also for one word that is on every page.
 */
internal object CopyMarks {
    /** On a passage's text; the item says which passage (made and read by the reader). */
    const val PASSAGE = "passage"
    /** On the whole of a text that stands on its own lines. */
    const val BLOCK = "block"
    /** On each word of a passage, for highlights; the item is its place among the passage's words ([TextWords]). */
    const val WORD = "word"

    /** The passages that [text] has some words of, in order. */
    fun passages(text: AnnotatedString): List<String> =
        text.getStringAnnotations(PASSAGE, 0, text.length)
            .filter { text.text.substring(it.start, it.end).isNotBlank() }
            .sortedBy { it.start }.map { it.item }.distinct()

    /** The selection's text. Compose joins separate texts with nothing between them; this puts them on lines again. */
    fun lines(text: AnnotatedString): String {
        val blocks = text.getStringAnnotations(BLOCK, 0, text.length).filter { it.end > it.start }.sortedBy { it.start }
        if (blocks.isEmpty()) return text.text
        return buildString {
            var at = 0
            blocks.forEach { b ->
                if (b.start < at) return@forEach
                val label = text.text.substring(at, b.start)      // a passage's number, above its text
                if (label.isNotBlank()) append(label).append(' ')
                append(text.text, b.start, b.end).append('\n')
                at = b.end
            }
            // What is left is only the number of the next passage, whose text was not selected.
        }.replace(SCROLL_COUNT, "").replace(NOTE_MARK, "").trim()
    }

    /** The reader's own mark for how many Dead Sea Scrolls have a verse. */
    private val SCROLL_COUNT = Regex("""\s?◆ ?\d+""")

    /** The reader's own mark for a footnote in [language], "[Gr]", or "[n]" for the author's own notes in English, [READINGS_MARK] for manuscript readings; the thin space tells it from brackets in a text. */
    fun noteMark(language: String): String = if (language == "English") "\u2009[n]" else "\u2009[${language.take(2)}]"
    const val READINGS_MARK = "\u2009[v]"
    private val NOTE_MARK = Regex("\u2009\\[(?:\\p{Lu}\\p{Ll}|n|v)\\]")
}

/** [text] marked as a text of its own that is wholly the passage [mark]. */
internal fun markedPassage(text: AnnotatedString, mark: String?): AnnotatedString = buildAnnotatedString {
    pushStringAnnotation(CopyMarks.BLOCK, "")
    if (mark != null) appendPassage(text, mark) else append(text)
}

/** Adds the text of the passage [mark], with its words counted. */
internal fun AnnotatedString.Builder.appendPassage(text: AnnotatedString, mark: String) {
    val at = length
    pushStringAnnotation(CopyMarks.PASSAGE, mark)
    append(text)
    pop()
    TextWords.of(text.text).forEachIndexed { i, w -> addStringAnnotation(CopyMarks.WORD, i.toString(), at + w.first, at + w.last + 1) }
}

/** The clipboard the reader's selection copies to: [cite] gives the reference for the copied passages, or null. */
internal class CitingClipboard(
    private val base: ClipboardManager,
    private val cite: (List<String>) -> String?,
) : ClipboardManager by base {

    private var capture: ((AnnotatedString) -> Unit)? = null

    override fun setText(annotatedString: AnnotatedString) {
        capture?.let { return it(annotatedString) }
        val text = CopyMarks.lines(annotatedString)
        val ref = CopyMarks.passages(annotatedString).takeIf { it.isNotEmpty() }?.let(cite)
        base.setText(AnnotatedString(withReference(text, ref)))
    }

    /** The selected text by itself, for Translate, Lexicon and so on: what [copy] copies, kept off the clipboard. */
    fun selected(copy: () -> Unit): String = CopyMarks.lines(selection(copy))

    /** The same with the invisible marks that say what is selected. */
    fun selection(copy: () -> Unit): AnnotatedString {
        var out = AnnotatedString("")
        capture = { out = it }
        try { copy() } finally { capture = null }
        return out
    }
}

internal fun withReference(text: String, ref: String?): String = if (ref == null) text else "${text.trim()}\n— $ref"
