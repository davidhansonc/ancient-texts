package app.anereader.ui

import android.view.ActionMode
import android.view.Menu
import android.view.MenuItem
import android.view.View
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.platform.TextToolbar
import androidx.compose.ui.platform.TextToolbarStatus
import app.anereader.data.AiAction

/**
 * Replaces the standard text-selection menu in the reader with
 * Lexicon / Highlight / Translate / Simplify / Parse / Define / Explain / Copy / Select all.
 *
 * Compose doesn't hand the selected text to a custom toolbar, so for the AI
 * actions we trigger Copy and take the text from the reader's [clipboard]
 * before it reaches the system's (which would also have the reference added).
 * Copying also ends the selection, so the menu can't look at the text beforehand:
 * whether to offer Simplify (Greek only) goes by what is on screen, [hasGreek].
 */
internal class ReaderTextToolbar(
    private val view: View,
    private val clipboard: () -> CitingClipboard?,
    private val onAiAction: (AiAction, String) -> Unit,
    private val onReference: (String) -> Unit = {},
    private val hasGreek: () -> Boolean = { true },
    private val highlights: () -> SelectionHighlights? = { null },
) : TextToolbar {

    private var actionMode: ActionMode? = null
    private var rect: Rect = Rect.Zero
    private var onCopy: (() -> Unit)? = null
    private var onSelectAll: (() -> Unit)? = null

    override var status: TextToolbarStatus = TextToolbarStatus.Hidden
        private set

    override fun showMenu(
        rect: Rect,
        onCopyRequested: (() -> Unit)?,
        onPasteRequested: (() -> Unit)?,
        onCutRequested: (() -> Unit)?,
        onSelectAllRequested: (() -> Unit)?,
    ) {
        this.rect = rect
        onCopy = onCopyRequested
        onSelectAll = onSelectAllRequested
        val mode = actionMode
        if (mode == null) {
            status = TextToolbarStatus.Shown
            actionMode = view.startActionMode(callback, ActionMode.TYPE_FLOATING)
        } else {
            mode.invalidate()
            mode.invalidateContentRect()
        }
    }

    override fun hide() {
        status = TextToolbarStatus.Hidden
        actionMode?.finish()
        actionMode = null
    }

    private fun selectedText(): String {
        val copy = onCopy ?: return ""
        return clipboard()?.selected(copy).orEmpty().replace(Regex("\\s+"), " ").trim()
    }

    private val callback = object : ActionMode.Callback2() {
        override fun onCreateActionMode(mode: ActionMode, menu: Menu): Boolean {
            populate(menu)
            return true
        }

        override fun onPrepareActionMode(mode: ActionMode, menu: Menu): Boolean {
            menu.clear()
            populate(menu)
            return true
        }

        private fun populate(menu: Menu) {
            if (onCopy != null) {
                // Lexicon and Highlight first (no AI needed), then the AI actions.
                menu.add(Menu.NONE, ID_REFERENCE, 0, "Lexicon")
                if (highlights() != null) menu.add(Menu.NONE, ID_HIGHLIGHT, 1, "Highlight")
                val greek = hasGreek()
                AiAction.entries.forEachIndexed { i, a ->
                    if (a != AiAction.Simplify || greek) menu.add(Menu.NONE, i, i + 2, a.label)
                }
                menu.add(Menu.NONE, ID_COPY, 10, android.R.string.copy)
            }
            if (onSelectAll != null) menu.add(Menu.NONE, ID_SELECT_ALL, 11, android.R.string.selectAll)
        }

        override fun onActionItemClicked(mode: ActionMode, item: MenuItem): Boolean {
            when (val id = item.itemId) {
                ID_COPY -> onCopy?.invoke()
                ID_REFERENCE -> {
                    val text = selectedText()
                    if (text.isNotEmpty()) onReference(text)
                }
                ID_HIGHLIGHT -> onCopy?.let { copy -> clipboard()?.selection(copy) }?.let { highlights()?.add?.invoke(it) }
                ID_SELECT_ALL -> {
                    onSelectAll?.invoke()
                    return true      // keep the menu open on the larger selection
                }
                else -> {
                    val action = AiAction.entries.getOrNull(id) ?: return false
                    val text = selectedText()
                    if (text.isNotEmpty()) onAiAction(action, text)
                }
            }
            hide()
            return true
        }

        override fun onDestroyActionMode(mode: ActionMode) {
            actionMode = null
            status = TextToolbarStatus.Hidden
        }

        override fun onGetContentRect(mode: ActionMode, view: View, outRect: android.graphics.Rect) {
            outRect.set(rect.left.toInt(), rect.top.toInt(), rect.right.toInt(), rect.bottom.toInt())
        }
    }

    private companion object {
        const val ID_COPY = 100
        const val ID_SELECT_ALL = 101
        const val ID_REFERENCE = 102
        const val ID_HIGHLIGHT = 103
    }
}
