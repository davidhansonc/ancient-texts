package app.anereader.ui

import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable

/** Chat, Search and Lexicon share one top-bar button; these tabs switch between them. */
@Composable
fun StudyTabs(selected: Int, onChat: () -> Unit, onSearch: () -> Unit, onReference: () -> Unit) {
    TabRow(selectedTabIndex = selected) {
        AppTab(selected = selected == 0, onClick = { if (selected != 0) onChat() }, label = "Chat")
        AppTab(selected = selected == 1, onClick = { if (selected != 1) onSearch() }, label = "Search")
        AppTab(selected = selected == 2, onClick = { if (selected != 2) onReference() }, label = "Lexicon")
    }
}
