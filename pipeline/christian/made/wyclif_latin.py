"""
Wyclif's Latin works from the readings of pipeline/scans/cropped.py into data/wyclif-latin.txt.xz.

    python made/wyclif_latin.py DIR [WORK]       (DIR holds ITEM.k.tsv.xz; with a WORK it only prints that work's chapters)

Trialogus cum Supplemento, ed. Gotthard Lechler, Oxford 1869; De ecclesia, ed. Johann Loserth, Wyclif Society 1886; De eucharistia et
De confessione (De poenitentia), ed. Loserth, 1892; De officio regis, ed. A. W. Pollard and Charles Sayle, 1887. The editors' readings of the
manuscripts at the foot and their notes in the margin are left out. The chapters are in data/wyclif-latin-chapters.tsv.
"""
import lzma
import re
import statistics
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import column_text
from column_text import HERE, scan

WORKS = {"trialogus": ("trialoguscumsupp00wycluoft", "ed. Gotthard Lechler, Oxford 1869, archive.org"),
         "ecclesia": ("iohanniswycliftr04wycl", "ed. Johann Loserth, Wyclif Society, London 1886, archive.org"),
         "eucharistia": ("iohanniswyclifde12wycl", "ed. Johann Loserth, Wyclif Society, London 1892, archive.org"),
         "confessione": ("iohanniswyclifde12wycl", "ed. Johann Loserth, Wyclif Society, London 1892, archive.org"),
         "officio": ("iohanniswycliftr08wycl", "ed. A. W. Pollard and Charles Sayle, Wyclif Society, London 1887, archive.org")}


# lines of the editors' notes: readings of the manuscripts A, B, C.., what stands in their margins, places in the canon law
NOTE = re.compile(r"^\W*[\dSIlogr]{1,2}[.,] ?(?:[ABCDEP]{1,2}[,1]? ?[:;]|[ABCDEP][, ]{1,2}[ABCDEP]|Cf|Comp)|\b[Cc]od[ei]|\bcodd|\bDecr?[.]|\bOpp[.]|"
                  r"in marg|Migne|\bl\. ?c\.|\bdeest\b|\bCorrexi\b|\b[AB]{1,2} ?: [a-z]")


def trim(lines):
    """A page's lines up to the notes, which a wider space parts from the text."""
    if len(lines) < 8:
        return lines
    steps = [0] + [b.top - a.top for a, b in zip(lines, lines[1:])]
    step = statistics.median(steps[1:])
    for k, l in enumerate(lines):
        if k > 0.35 * len(lines) and NOTE.search(l.text):
            gap = max(range(k - 4, k + 1), key=lambda j: steps[j])
            if steps[gap] > 1.15 * step:
                return lines[:gap]
            if re.match(r"\W*\d{1,2}\. ?[AB]{1,2}", l.text):
                return lines[:k]
    return lines


def clean(text):
    """A line without the signs of notes."""
    text = text.replace("ſ", "s").replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ß", "ss").replace("ð", "d")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    text = re.sub(r"(?<=[a-z])C(?=[a-z])", "c", text)
    text = re.sub(r"(?<=[^\W\d])[*^°®™§\"'‘’“”´`]+(?=[\s,.;:)?!-]|$)", "", text)
    text = re.sub(r"(?<=[^\W\d]{2})\d{1,2}(?=[\s,.;:)]|$)", "", text)
    text = re.sub(r"(?<=[^\W\d])[?!](?= [a-z])", "", text)
    text = re.sub(r"(?:^|(?<=\s))[*^°®™§|!?'‘’´`~<>=_—\\]+(?=\s|$)", "", text)
    text = re.sub(r"(?<=\b[IVXL])[?*^°»]+(?=\W|$)|(?<=\b[IVXL][IVXL])[?*^°»]+(?=\W|$)", "", text)
    text = re.sub(r"(?<=[a-z]{2}) [1-9](?= [a-z]{2})", "", text)
    return re.sub(r"\s+", " ", text).strip()


OPENINGS = [tuple(x.split("=")) for x in """HaBriro=Habito;RzsraAT=Restat;T zRcro=Tercio;E notum=notum""".split(";")]      # first words in small capitals


def opened(paragraphs):
    """The first word of a chapter, printed in capitals, in common letters."""
    if paragraphs:
        first = paragraphs[0]
        for old, new in OPENINGS:
            if first.startswith(old):
                first = new + first[len(old):]
        paragraphs[0] = re.sub(r"^\W*([^\W\d_]+)", lambda m: m[1].capitalize() if re.search(r"[A-Z]{2}|[a-z][A-Z]", m[1]) else m[1], first, count=1)
    return paragraphs


def make(folder, only=None):
    rows = column_text.starts("wyclif-latin-chapters.tsv")
    out, books = [], {}
    for key, (item, edition) in WORKS.items():
        if only and key != only:
            continue
        if item not in books:
            books[item] = scan.reread(Path(folder) / f"{item}.k.tsv.xz")
        out.append((key, edition, [(t, opened(ps), h) for t, ps, h in column_text.chapters(books[item], rows[key], clean, trim=trim)]))
    return out


if __name__ == "__main__":
    works = make(*sys.argv[1:3])
    if len(sys.argv) > 2:
        for title, paragraphs, heading in works[0][2]:
            print(len(" ".join(paragraphs)), len(paragraphs), title, "||", heading, "::", (paragraphs or [""])[0][:70])
    else:
        with lzma.open(HERE / "data/wyclif-latin.txt.xz", "wt", encoding="utf-8") as f:
            for key, edition, found in works:
                f.write(f"## {key}\t{edition}\n")
                for title, paragraphs, _ in found:
                    f.write(f"# {title}\n" + "".join(p + "\n" for p in paragraphs))
