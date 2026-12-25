"""The old Latin Irenaeus (Adversus haereses) from page transcriptions of Migne, PG 7.

Pages carry two columns, editor's notes, and in places the surviving Greek or
Billius's modern Latin version beside the old Latin. Only the old Latin is kept: a paragraph of
books 1 and 2 must also occur in Harvey's edition, which has no Billius. The text is then
cut into book, chapter and section by the numbers Migne prints (Massuet's,
which the English of the Ante-Nicene Fathers follows too); where a number was
lost, the length of the English section decides which sentence begins it.

    python irenaeus.py TESTE_DIR fathers.sqlite harvey-vol1.txt out.tsv

data/irenaeus-lat.tsv is not this output as it stands. It was gone over once more against Harvey (1857) and Stieren
(1853) from archive.org: passages the columns had thrown out of place were put back, Migne's summaries and notes taken
out, some sixty missing passages filled from those two editions, and the section bounds set again by the English. Edit
that file from here on; running this script again would undo the repair.
"""
import glob
import math
import re
import sqlite3
import sys

BLOCK = re.compile(r'<bloco tipo="(\w+)" script="(\w+)" bbox="([^"]*)">(.*?)</bloco>', re.S)
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
GREEK = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]")
LATIN = re.compile(r"[A-Za-zÆŒæœ]")
GREEK_RUN = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff][\u0370-\u03ff\u1f00-\u1fff\s,.;·’'᾽()\-]*")
SUPERSCRIPT = re.compile(r"[\u00b9\u00b2\u00b3\u2070-\u2079]+")

# (volume folder, first page, last page, book) of the text itself.
PAGES = [
    ("PG007.01", 241, 383, 1),
    ("PG007.01", 384, 451, 2),
    ("PG007.01", 451, 516, 3),
    ("PG007.01", 517, 606, 4),
    ("PG007.02", 11, 66, 5),
]


def roman(s):
    n = 0
    v = [ROMAN[c] for c in s]
    for i, x in enumerate(v):
        n += -x if i + 1 < len(v) and v[i + 1] > x else x
    return n


def mostly_latin(line):
    g, l = len(GREEK.findall(line)), len(LATIN.findall(line))
    return l > 2 * g


def page_lines(path):
    """The main-text lines of one page, headings included, without Greek lines.

    "BILLII" marks where Billius's version begins; it runs to the page foot
    unless a new chapter opens below it.
    """
    out = []
    body = open(path, encoding="utf-8").read()
    body = re.sub(r"\[(\w+)( script=[^\]]*)\]", r'<bloco tipo="\1"\2>', body)
    body = re.sub(r"\[/\w+\]", "</bloco>", body)
    for kind, _, _, text in BLOCK.findall(body):
        heading = " ".join(text.split())
        if kind != "texto_principal" and not heading.startswith(
                ("CAPUT", "LIBER", "PRÆFATIO", "PRAEFATIO", "BILLII", "ANALYSIS")):
            continue
        for line in text.split("\n"):
            line = line.strip()
            if "BILLII INTER" in line:
                out.append("BILLII")
            elif line and mostly_latin(line):
                out.append(line)
        out.append("")
    return out


def pages(root):
    """(book, page name, lines), leaving out pages that were scanned twice."""
    for folder, a, b, book in PAGES:
        files = {int(f.rsplit("-", 1)[1][:-4]): f for f in glob.glob(f"{root}/{folder}/text/*.txt")}
        seen = []
        for n in range(a, b + 1):
            if n not in files:
                continue
            lines = page_lines(files[n])
            words = set(re.findall(r"[a-zæœ]{5,}", " ".join(lines)))
            if any(len(words & w) > 0.7 * max(1, min(len(words), len(w))) for w in seen if len(words) > 40):
                continue
            if len(words) > 40:
                seen.append(words)
            yield book, f"{folder}-{n}", lines


def clean(lines):
    """One paragraph from its printed lines."""
    text = ""
    for line in lines:
        line = line.strip()
        if text.endswith("-") and line[:1].islower():
            text = text[:-1] + line
        else:
            text += " " + line
    text = GREEK_RUN.sub(" ", text)
    text = SUPERSCRIPT.sub("", text)
    text = re.sub(r"\(\s*[\dIl]{1,3}\s*\*?\)|\[ilegivel\]|\*+", " ", text)      # note marks
    text = re.sub(r"(?<![\w])\d{1,3}(?![\w])", " ", text)              # Massuet's page numbers
    text = re.sub(r"(?<=[a-zæœ,.;:]) [ABCD](?= [a-zæœ])", " ", text)   # column letters
    text = re.sub(r"(\w)-\s?(?=[a-zæœ])", r"\1", text) if "- " in text else text
    text = re.sub(r"\s+([,.;:?!»)])", r"\1", text)
    text = re.sub(r"\(\s+|«\s+", lambda m: m.group(0)[0], text)
    return " ".join(text.split())



def words(text):
    text = re.sub(r"[-¬]\s*\n\s*", "", text.lower())
    text = re.sub(r"\(\d+\)|\d+", "", text)
    for a, b in (("æ", "e"), ("œ", "e"), ("ae", "e"), ("oe", "e"), ("j", "i"), ("v", "u")):
        text = text.replace(a, b)
    return re.findall("[a-z]+", text)


def triples(text):
    w = words(text)
    return list(zip(w, w[1:], w[2:]))


BOOK_TITLE = re.compile(r"(CONTRA HÆRESES )?LIBER (PRIMUS|SECUNDUS|TERTIUS|QUARTUS|QUINTUS)\.?$")
CHAPTER = re.compile(r"CAPUT (PRIMUM|[IVXLC]+)\b[^a-zæœ]{0,8}(.*)")
SECTION = re.compile(r"(\d{1,2})\s?\. (?=\D)")


def stream(root, harvey):
    """{book: [(text, chapter mark, section mark)]}, one entry per printed run."""
    books = {b: [] for b in range(1, 6)}
    current, skipping = 0, True
    for b, page, lines in pages(root):
        if b != current and b <= 2:
            current, skipping = b, True
        billius = False
        paragraphs = [p.split("\n") for p in "\n".join(lines).split("\n\n")]
        for lines_ in paragraphs:
            t = triples("\n".join(lines_))
            if b <= 2 and len(t) >= 8 and sum(x in harvey for x in t) < 0.45 * len(t):
                continue                                # Billius, or an editor's summary
            buf, chapter, section = [], None, None

            def flush():
                nonlocal chapter, section
                if not skipping and (buf or chapter):
                    books[current].append(("\n".join(buf), chapter, section))
                buf.clear()
                chapter = section = None

            for line in lines_:
                if re.match(r"\(\d+\) [A-ZÆŒ][^.]{0,60}\. ", line):
                    break                               # an editor's note among the text
                if current == 5 and "FRAGMENTA" in line:
                    skipping = True
                if line.startswith("BILLII"):
                    billius = b > 2
                    continue
                if line.startswith("ANALYSIS"):
                    flush()
                    skipping = True
                    continue
                if BOOK_TITLE.match(line) or re.match(r"PR(Æ|AE)FATIO", line):
                    flush()
                    current, skipping, billius = b, False, False
                    continue
                m = CHAPTER.match(line)
                if m:
                    flush()
                    chapter, billius = 1 if m.group(1) == "PRIMUM" else roman(m.group(1)), False
                    line = m.group(2)
                    if not line:
                        continue
                if billius:
                    continue
                m = SECTION.match(line)
                if m:
                    c, chapter = chapter, None
                    flush()
                    chapter, section = c, int(m.group(1))
                    line = line[m.end():]
                buf.append(line)
            flush()
    return books


def drop_headings(runs):
    """Merge a chapter mark with the "1." that follows its printed summary."""
    out = []
    pending = None
    for text, chapter, section in runs:
        if pending is not None:
            if section == 1 or chapter:
                out.append((text, chapter or pending[1], 1))
                pending = None
                continue
            if len(pending[0]) + len(text) < 450 and section is None:
                pending = (pending[0] + "\n" + text, pending[1])
                continue
            out.append((pending[0], pending[1], 1))
            pending = None
        if chapter and section is None:
            pending = (text, chapter)
        else:
            out.append((text, chapter, section))
    if pending:
        out.append((pending[0], pending[1], 1))
    return out


def cut(runs, expected):
    """Share a book's runs out over the expected (chapter, section, length)."""
    joined, marks = "", {}
    pieces = []
    for text, chapter, section in drop_headings(runs):
        if chapter or section:
            pieces.append(([], chapter, section))
        elif not pieces:
            pieces.append(([], None, None))
        pieces[-1][0].append(text)
    for lines, chapter, section in pieces:
        text = clean("\n".join(lines).split("\n"))
        if not text:
            continue
        if joined:
            joined += " "
        marks[len(joined)] = (chapter, section)
        joined += text
    starts = sorted(set(marks) | {m.end() for m in re.finditer(r"[.?!:;»] (?=[A-ZÆŒ«])", joined)} | {0})
    if expected[-1][:2] == (36, 3):                     # the closing words of the whole work
        last = joined.rfind("imaginem et similitudinem Dei.")
        joined = joined[:last + 30] if last > 0 else joined
    ratio = len(joined) / sum(n for _, _, n in expected)

    def mark_cost(pos, chapter, section):
        c, s = marks.get(pos, (None, None))
        if c is None and s is None:
            return 3.0
        cost = 0.0 if s == section or (s is None and section == 1) else 5.0
        if c is not None:
            cost += 0.0 if c == chapter else 1.0 if section == 1 else 6.0
        elif section == 1 and chapter:
            cost += 1.0
        return cost

    best = {0: (0.0, None)}
    history = []
    done = 0
    for i, (chapter, section, n) in enumerate(expected):
        history.append(best)
        done += n * ratio
        if i + 1 == len(expected):
            break
        nc, ns, _ = expected[i + 1]
        nxt = {}
        for end in starts:
            if abs(end - done) > 9000:
                continue
            m = mark_cost(end, nc, ns)
            for begin, (cost, _) in best.items():
                if end <= begin or end - begin > 6 * n * ratio + 600:
                    continue
                c = cost + m + 5 * abs(math.log((end - begin) / (n * ratio))) ** 1.5
                if end not in nxt or c < nxt[end][0]:
                    nxt[end] = (c, begin)
        best = nxt
    end = min(best, key=lambda p: best[p][0] + 5 * abs(
        math.log((len(joined) - p) / (expected[-1][2] * ratio))) ** 1.5 if p < len(joined) else 1e9)
    bounds = [len(joined)]
    for level in range(len(expected) - 1, -1, -1):
        bounds.append(end)
        end = history[level][end][1]
    bounds.reverse()
    return [(c, s, joined[a:b].strip(), marks.get(a))
            for (c, s, _), a, b in zip(expected, bounds, bounds[1:])]


def sections(root, fathers, harvey):
    """[(book, chapter, section, text, printed mark)]; chapter 0 is a preface."""
    db = sqlite3.connect(fathers)
    expected = {}
    for b, c, s, t in db.execute(
            "SELECT book, chapter, section, text FROM paragraphs p JOIN works w USING (work_id) "
            "WHERE w.slug = 'against-heresies' AND p.kind = 'text' ORDER BY ord"):
        key = (c or 0, s or 1)
        lengths = expected.setdefault(b, {})
        lengths[key] = lengths.get(key, 0) + len(t)
    known = set(triples(open(harvey, encoding="utf-8", errors="replace").read()))
    out = []
    for book, runs in stream(root, known).items():
        for row in cut(runs, [(c, s, n) for (c, s), n in expected[book].items()]):
            out.append((book, *row))
    return out


if __name__ == "__main__":
    root, fathers, harvey, target = sys.argv[1:]
    with open(target, "w", encoding="utf-8") as f:
        for book, chapter, section, text, _ in sections(root, fathers, harvey):
            f.write(f"{book}\t{chapter}\t{section}\t{text}\n")
