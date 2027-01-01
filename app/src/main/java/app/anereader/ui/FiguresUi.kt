package app.anereader.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.anereader.data.AlignedRow
import app.anereader.data.Figure
import app.anereader.platform.decodeImage
import java.util.Base64

/** The rows that [figures] stand after. */
internal fun placeFigures(figures: List<Figure>, rows: List<AlignedRow>): Map<AlignedRow, List<Figure>> {
    if (figures.isEmpty()) return emptyMap()
    val byRef = figures.groupBy { it.ref }
    return rows.mapNotNull { r -> byRef[r.ref]?.let { r to it } }.toMap()
}

/** A picture of the book with its caption, as wide as a phone's page at most. */
@Composable
internal fun FigureBlock(figure: Figure) {
    val image = remember(figure.png) { runCatching { decodeImage(Base64.getDecoder().decode(figure.png)) }.getOrNull() } ?: return
    Column(Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 20.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Image(image, contentDescription = figure.caption, contentScale = ContentScale.FillWidth, modifier = Modifier.widthIn(max = 340.dp).fillMaxWidth())
        Text(figure.caption, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center, modifier = Modifier.padding(top = 6.dp))
    }
}
