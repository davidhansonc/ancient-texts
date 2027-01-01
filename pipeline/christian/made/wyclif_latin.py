"""
Wyclif's Latin works from the readings of pipeline/scans/cropped.py into data/wyclif-latin.txt.xz.

    python made/wyclif_latin.py DIR [WORK]       (DIR holds ITEM.k.tsv.xz; with a WORK it only prints that work's chapters)

Trialogus cum Supplemento, ed. Gotthard Lechler, Oxford 1869; De ecclesia, ed. Johann Loserth, Wyclif Society 1886; De eucharistia et
De confessione (De poenitentia), ed. Loserth, 1892; De officio regis, ed. A. W. Pollard and Charles Sayle, 1887. The editors' readings of the
manuscripts at the foot and their notes in the margin are left out. The chapters are in data/wyclif-latin-chapters.tsv.
"""
import lzma
import difflib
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
                  r"in marg|Migne|\bl\. ?c\.|\bdeest\b|\bCorrexi\b|\b[AB]{1,2} ?: [a-z]|\w, [ABCD]\.(?: |$)")


def trim(lines):
    """A page's lines up to the notes, which a wider space parts from the text."""
    head = next((i for i, l in enumerate(lines[:5], 1) if re.search(r"TRIALOG ?US\b|JOANNIS WICLIF", l.text) and len(l.text) < 60), 0)
    lines = lines[head:]
    if len(lines) < 8:
        return lines
    steps = [0] + [b.top - a.top for a, b in zip(lines, lines[1:])]
    step = statistics.median(steps[1:])
    for k, l in enumerate(lines):
        if k > 0.35 * len(lines) and NOTE.search(l.text):
            near = k > len(lines) - 3 and re.match(r"\W*[!?\d*]", l.text)                   # one or two lines of notes
            gap = next((j for j in range(k, k - 5, -1) if steps[j] > (1.05 if near and j == k else 1.15) * step), None)
            if gap and not (near and gap < k - 1):
                last = lines[gap]                                                          # a paragraph's short last line belongs to the text
                return lines[:gap + (gap < k and last.right < 1450 and not NOTE.search(last.text) and not re.match(r"\W*\d|[^\w]{2}", last.text)
                                     and bool(re.match(r"\W*[\dlI*!?^]{1,2}\W", lines[gap + 1].text)))]
            if re.match(r"\W*\d{1,2}\. ?[AB]{1,2}", l.text) or k > len(lines) - 3 and re.search(r"\w, [ABCD]\.(?: |$)", l.text):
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


OPENINGS = [tuple(x.split("=")) for x in """HaBriro=Habito;RzsraAT=Restat;T zRcro=Tercio;E notum=notum;Rzsrat=Restat;Covrra=Contra;Covtra=Contra;Pno maiori=Pro maiori;Trncrio=Tercio;Umruw clerus=Utrum clerus;UmRUw=Utrum""".split(";")]      # first words in small capitals


def opened(paragraphs):
    """The first word of a chapter, printed in capitals, in common letters."""
    if paragraphs:
        fix = lambda text: next((new + text[len(old):] for old, new in OPENINGS if text.startswith(old)), text)
        paragraphs[0] = fix(re.sub(r"^\W*([^\W\d_]+)", lambda m: m[1].capitalize() if re.search(r"[A-Z]{2}|[a-z][A-Z]", m[1]) else m[1], fix(paragraphs[0]), count=1))
    return paragraphs


SPEAKER = [(r"(?:A[lihtfð?]{1,5}i?[aes]{1,3}|Alithia)", "Alithia"), (r"[JI]?Ps[e]?u[sc]\w{2,5}", "Pseustis"), (r"(?:Phr\w{3,6}|\w{1,5}nesis)", "Phronesis")]


def dialogue(title, paragraphs):
    """A chapter of the Trialogus without what is left of its heading, and with its speakers' names, which are printed in italics, set right."""
    name = title.split(". ", 2)[-1]
    while paragraphs:
        first = paragraphs[0]
        if any(re.match(r"\W*" + pattern + r"\b", first) for pattern, _ in SPEAKER):
            break
        ratio = lambda n: difflib.SequenceMatcher(None, first[:n].lower(), name.lower()).ratio()
        best = max(range(max(1, len(name) - 6), len(name) + 14), key=lambda n: (round(ratio(n), 3), first[n - 1:n] == "."))
        if ratio(best) < 0.75:
            break
        rest = re.sub(r"^[^ ]{0,3}?[.\W]+", "", first[best:])
        paragraphs = ([rest] if re.search(r"\w{2}", rest) else []) + paragraphs[1:]
    out = []
    for n, p in enumerate(paragraphs):
        for pattern, speaker in SPEAKER:
            m = re.match((r"^.{0,24}?\b" if n == 0 else r"^\W*") + pattern + r"[.,]? (?=[A-Z])", p)
            if m and not title.startswith("Supplementum"):
                p = f"{speaker}. {p[m.end():]}"
                break
        p = re.sub(r"[. ]?\b4?[47]7\w*/\w*/\w*/?e[s£]\b", " Aristoteles", p)
        out.append(re.sub(r"(?:CAP\. \S{1,3}\. )?\bTRIALOGUS[.,]? ?|^(\w+\. )ln\b", lambda m: m[1] + "In" if m[1] else "", p))
    return out


def make(folder, only=None):
    rows = column_text.starts("wyclif-latin-chapters.tsv")
    out, books = [], {}
    for key, (item, edition) in WORKS.items():
        if only and key != only:
            continue
        if item not in books:
            books[item] = scan.reread(Path(folder) / f"{item}.k.tsv.xz")
        out.append((key, edition, [(t, dialogue(t, opened(ps)) if key == "trialogus" else opened(ps), h) for t, ps, h in column_text.chapters(books[item], rows[key], clean, trim=trim) if t != "-"]))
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
