"""
Migne's Patrologia as the BibliothecaPatristica project (github.com/Fabio3rs/BibliothecaPatristica, CC0) typed it page by page:
the Latin authors of the Middle Ages.

A work is given by its volume, the page files it runs over, the heading it opens under and the one that ends it. Its chapters are found
by their headings ("CAPUT XII."), and the title under the heading becomes part of the label.
"""
import html
import re
import statistics
from functools import lru_cache

ORDINAL = {"PRIMUM": 1, "PRIMA": 1, "PRIMUS": 1, "SECUNDUM": 2, "SECUNDA": 2, "SECUNDUS": 2, "TERTIUM": 3, "TERTIA": 3, "TERTIUS": 3,
           "QUARTUM": 4, "QUARTA": 4, "QUARTUS": 4, "QUINTUM": 5, "QUINTA": 5, "QUINTUS": 5, "SEXTUM": 6, "SEXTA": 6, "SEXTUS": 6, "UNICUM": 1}
NUMBER = r"(?:[IVXLC1l]+(?:\s[IVXL]+)?(?![a-zæ])|" + "|".join(ORDINAL) + ")"
# Below the text of a page: variant readings and notes, which begin with such a line and run to the end of the block.
APPARATUS = re.compile(r"(?:V\s?A\s?RI\S*\W+(?:LECT|LEC)|(?:\W*\d+\W+)?NOT[ÆA]E?\b|\W*CONSPECTUS|JOANNIS PICARDI|HORSTII|MABILLON|\W*MONITUM\b|PATR[O.]\w*\.? [CLXVI]+)", re.I)


@lru_cache(maxsize=2)
def leaves(folder):
    """{number of the page file: the lines of its text, without running heads, notes and margins}."""
    out = {}
    for path in folder.glob("*.txt"):
        lines = []
        for kind, block in re.findall(r'<bloco[^>]*?tipo="([^"]*)"[^>]*>(.*?)</bloco>', path.read_text("utf-8"), re.S):
            block = html.unescape(re.sub(r"<[^>]+>", "", block)).strip().splitlines()
            if kind == "rodape" and any(re.match(r"\W*(?:\S+ )?(?:SANCTI|CAPUT|LIBER)\b", x) for x in block) and not APPARATUS.match(block[0]):
                kind = "texto_principal"                                  # the text's last lines, taken for the foot of the page
            if kind not in ("texto_principal", "outro", "linha"):
                continue
            for line in block:
                line = " ".join(line.split())
                if APPARATUS.match(line):
                    break
                if line:
                    lines.append(line)
            lines.append("")
        out[int(path.stem.rsplit("-", 1)[1])] = lines
    return out


SIGNS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def clean(p):
    """A paragraph without the calls of the notes, the page numbers of older editions and the letters A to D between the columns."""
    p = re.sub(r"\s*\*+", "", re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+|[†‡•|~^_]|\\", "", p))
    p = re.sub(r"\(\s*(?:\d{1,3}|[a-z])\s*\)", "", p)                         # (12), (a)
    inside, out = 0, []
    for word in p.split():
        bare = re.fullmatch(r"\W*\[?\d{1,4}\]?[-–]?\d*([,.;:?!]?)", word)
        cited = inside or (out and re.search(r"\b[IVXLC]+[,.]$|\bv\.$|\bcap\.$|\d[,-]$|^num\.$|^n\.$", out[-1]))
        if bare and not cited:
            if bare[1] and out and out[-1][-1].isalnum():
                out[-1] += bare[1]
            continue
        inside = max(0, inside + len(re.findall(r"[(\[]", word)) - len(re.findall(r"[)\]]", word)))
        out.append(word)
    p = " ".join(out)
    p = re.sub(r"(?<=[a-zæœ,;.:?!]) [BCD](?= [a-zæœA-Z])(?! ?\.)|^[BCD] (?=[A-Za-zæœ])| [A-D]$", "", p)
    p = re.sub(r"(?<=[a-zæœ,;:]) A(?= [a-zæœ])", "", p)
    return re.sub(r"\s+([,.;:?!])(?=\s|$)", r"\1", re.sub(r"([,;])(?:\s?[,;])+", r"\1", p)).strip()


def paragraphs(lines):
    """Joins the lines; a paragraph ends where a line that ends a sentence is clearly shorter than the others."""
    full = [len(x) for x in lines if x]
    width = statistics.median(full) if full else 0
    out, now = [], ""
    for line in lines:
        line = re.sub(r"\s+[A-D]$", "", line)
        if not line:
            if now and re.search(r"[.?!»\")]\W*$", now) and width > 70:
                out.append(now)
                now = ""
            continue
        broken = re.search(r"[a-zæœ][-¬]$", now) and re.match(r"(?:[A-D] )?[a-zæœ]", line)
        now = (now[:-1] + re.sub(r"^[A-D] ", "", line)) if broken else f"{now} {line}" if now else line
        if re.search(r"[.?!»\"]\W*\d*$", line) and (width > 70 or len(line) < .72 * width):
            out.append(now)
            now = ""
    return [p for p in map(clean, [*out, now]) if re.search(r"\w{2}", p)]


def roman(word):
    word = word.replace(" ", "").replace("1", "I").replace("l", "I")
    if word in ORDINAL:
        return ORDINAL[word]
    values = [{"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}[c] for c in word]
    return sum(-v if any(w > v for w in values[i + 1:i + 2]) else v for i, v in enumerate(values))


def tidy(title):
    title = clean(re.sub(r"[\[(](?:al|ol|olim|alias)\b.*?[\])]", "", title)).strip(" .—-–")
    if sum(c.isupper() for c in title) > .6 * sum(c.isalpha() for c in title):
        title = title.capitalize()
    return title if len(title) < 150 else re.split(r"\W* [—–] |(?<=\w{4})\. ", title)[0][:150].rsplit(" ", 1)[0]


def chapters(folder, first, last, start="", end="", heads="CAPUT", plain=r"PRO[OŒ]E?MIUM|PRÆFATIO|PRAEFATIO|PROLOGUS", parts="", titled=True, whole=""):
    """[(label, paragraphs)] of the pages `first` to `last`.

    start, end: the lines between which the work stands (patterns); heads: the words that open a numbered chapter; plain: headings without a
    number; parts: headings of the books of a work, which only count and go before the chapters' labels; titled: whether a title follows the
    number; whole: the label of what stands before the first heading, or of a work without any.
    """
    pages = leaves(folder)
    lines = [x for n in range(first, last + 1) for x in pages.get(n, [])]
    if start:
        at = next((i for i, x in enumerate(lines) if re.search(start, x)), None)
        if at is None:
            raise SystemExit(f"{folder}: no line with {start!r} on pages {first}-{last}")
        lines = lines[at + 1:]
    if end:
        at = next((i for i, x in enumerate(lines) if i and re.search(end, x)), None)
        if at is None:
            raise SystemExit(f"{folder}: no line with {end!r} on pages {first}-{last}")
        lines = lines[:at]
    numbered = re.compile(rf"\W*(?:\d+\S*\s+)?({heads})\s+({NUMBER})(?=\W|$)(.*)") if heads else None
    unnumbered = re.compile(rf"\W*(?:\d+\S*\s+)?({plain})(?=\W|$)(.*)") if plain else None
    part = re.compile(rf"\W*(?:\d+\S*\s+)?({parts})(?=\W|$)(.*)") if parts else None
    found, now, book, count = [(whole, [])], None, "", 0
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if part and (m := part.match(line)):
            book, count = tidy(m[1]) + " · ", 0
            continue
        m = numbered and numbered.match(line)
        if m:
            number, rest = roman(m[2]), re.sub(r"^\s*[\[(](?:al|ol|olim|alias|cf|fol)\b.*?[\])]", "", m[3]).strip(" .*")
            number = number if number in (count + 1, count + 2) else count + 1          # a numeral misread
            count, label = number, f"{m[1].capitalize()} {number}"
        elif unnumbered and (m := unnumbered.match(line)):
            rest, label = m[2].strip(" .*"), m[1].capitalize()
        else:
            found[-1][1].append(line)
            continue
        title = ""
        if titled and not (unnumbered and unnumbered.match(line)):
            title = [rest] if re.search(r"\w{3}", rest) else []
            while i < len(lines) and len(title) < 7 and not any(r and r.match(lines[i]) for r in (numbered, unnumbered, part)) and not (title and re.search(r"[.?!]\W*\d*\W*$", title[-1])):
                if lines[i] and not re.fullmatch(r"\W*\d*\W*", lines[i]):
                    title.append(lines[i])
                i += 1
            title = re.sub(r"(?<=[a-zæœ])[-¬] (?=[a-zæœ])", "", " ".join(title))
            if len(title) > 420:                  # no title: the chapter's own words
                found.append((book + label, [title]))
                continue
            if tidy(title):
                label += ": " + tidy(title)
        found.append((book + label, [rest] if rest and not title else []))
    return [(label, ps) for label, ps in ((label or "Textus", paragraphs(ls)) for label, ls in found) if ps]
