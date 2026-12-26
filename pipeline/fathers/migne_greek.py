"""Greek Fathers from Migne's Patrologia Graeca: the clement315 OCR text, by work, with Migne's column numbers.

The text is OCR. corrections.py mends what other scans of the same pages and the
dictionary could mend; about one word in thirty is still unknown to it, so each work is
labelled as OCR and is used only where no edited text is at hand.
"""
import bisect
import csv
import math
import re
import unicodedata
from pathlib import Path

from corrections import corrected
from model import Book, Passage, Work, number_refs, roman, split_long

COLUMN = re.compile(r"\[col\. (\d+)\]\s*")
UNITS = {c: i for i, c in enumerate("αβγδε", 1)} | {"ϛ": 6, "ς": 6} | {c: i for i, c in enumerate("ζηθ", 7)}
TENS = {c: 10 * i for i, c in enumerate("ικλμνξοπ", 1)} | {"ϟ": 90}
HUNDREDS = {c: 100 * i for i, c in enumerate("ρστυ", 1)}
NUMERAL = re.compile(r"(?:ΚΕΦΑΛ?\S*\s+)?([Α-Ωα-ωϛϟ]{1,4})[ʹ´΄’'][.:·,]*\s")
WORDS = {"hom": "Homilia", "homiliae": "Homilia", "oratio": "Oratio", "sermo": "Sermo", "epistolae": "Liber"}


# Files that hold a whole series of homilies.
TOGETHER = {"PG029/hexaemeron": "Homilia", "PG033/catecheses_i_xviii": "Catechesis", "PG049/ad_populum_antiochenum": "Homilia",
            "PG049/de_diabolo_tentatore": "Homilia", "PG083/eranistes": "Dialogus"}


def greek_number(s):
    s = unicodedata.normalize("NFC", s.lower())
    total, last = 0, 1000
    for c in s:
        n = HUNDREDS.get(c) or TENS.get(c) or UNITS.get(c)
        if not n or n >= last or (last < 10):
            return None
        total += n
        last = 100 if n >= 100 else 10 if n >= 10 else 1
        if last == 1:
            last = 1.5
    return total


def paragraphs(path):
    """(column, heading?, text) of one file, columns marked where they begin."""
    column = None
    text = corrected(f"{path.parent.parent.name}/{path.stem}", path.read_text(encoding="utf-8"))
    for block in text.split("\n\n")[2:]:
        block = " ".join(block.split())
        if not block or block.startswith("Migne, PG"):
            continue
        heading = block.startswith("### ")
        if heading:
            m = re.search(r"\(PG [\d, _]*?(\d+)\)\s*$", block)
            text = re.sub(r"\s*\((?:PG|PDF)[^)]*\)\s*$", "", block[4:])
            if m:
                column = int(m[1])
            if text and not text.startswith("["):
                yield column, True, text
            continue
        block = block.replace("⟦?⟧", " ")
        first = COLUMN.match(block)
        if first:
            column = int(first[1])
        elif column is None and COLUMN.search(block):
            column = int(COLUMN.search(block)[1]) - 1
        marks = [(m.start(), int(m[1])) for m in COLUMN.finditer(block)]
        yield column, False, block
        if marks:
            column = marks[-1][1]


def pieces(path):
    """[(column, heading, numeral, capital?, text)] in short passages; heading is None in the middle of a paragraph."""
    out = []
    for column, heading, block in paragraphs(path):
        m = NUMERAL.match(COLUMN.sub("", block, count=1) if block.startswith("[col") else block)
        n = greek_number(m[1]) if m else None
        capital = bool(m) and m[1][0].isupper()
        for part in split_long(block):
            marks = COLUMN.findall(part)
            starts = COLUMN.match(part)
            if starts:
                column = int(starts[1])
            text = " ".join(COLUMN.sub(" ", part).split())
            text = re.sub(r"(\w)- (?=[α-ωά-ώἀ-ῷ])", r"\1", text)
            if len(re.findall(r"[\u0370-\u03ff\u1f00-\u1fff]", text)) >= 3:
                out.append((column, heading, n, capital, text))
            n = None
            heading = None                                  # what follows is the rest of the same paragraph
            if marks:
                column = int(marks[-1])
    return out


def as_passages(items):
    return number_refs([Passage(str(c or 0), t, (n,) if n else ()) for c, _, n, _, t in items])


# Letters worth finding whose number the OCR lost: {file: {opening words: number}}
OPENINGS = {"PG037/epistolae": {"Βουλόμεθα μαθεῖν, τίς ἡ καινοτομία": 101, "Ἕοικε τὴν παροῦσαν ζωὴν ἐπιλελοιπέναι": 202}}


def letters(items, openings):
    """A collection of letters cut at its capital numerals; a letter whose number was misread stays with the one before."""
    seq = [next((k for words, k in openings.items() if t.startswith(words)), n if n and (capital or heading) else None)
           for _, heading, n, capital, t in items]
    from model import rising
    keep, last = [], 0
    for i in rising(seq):
        if seq[i] > last and seq[i] - last <= 40:
            keep.append(i)
            last = seq[i]
    if len(keep) < 8:
        return None
    books = []
    bounds = ([0] if keep[0] else []) + keep + [len(items)]
    numbers = ([1] if keep[0] else []) + [seq[i] for i in keep] + [last + 1]
    for (a, b), (n, following) in zip(zip(bounds, bounds[1:]), zip(numbers, numbers[1:])):
        span = tuple(range(n, max(n + 1, following)))
        ref = str(n) if len(span) == 1 else f"{n}-{span[-1]}"
        label = f"Epistola {n}" if len(span) == 1 else f"Epistolae {n}–{span[-1]}"
        books.append(Book(ref, label, as_passages(items[a:b]), span))
    return books


def cut_series(items, starts, lengths, letters=False):
    """The items of a whole series cut into its homilies or letters: {number: items}, or None.

    The English length of each says about where the next begins; the cuts are
    chosen together so that the lengths fit best, and are drawn to the starts of
    files (starts: {item index: number}), to the letters' own numerals, and to
    an \u03b1\u02b9, since Migne's sections start again in every homily.
    """
    numbers = sorted(lengths)
    at = [0]
    for *_, t in items:
        at.append(at[-1] + len(t))
    whole = sum(lengths.values())
    scale = at[-1] / whole
    first_of_file = set(starts.values())

    def pull(i, number):
        _, heading, n, capital, _ = items[i]
        if i in starts:
            cost = -3 if starts[i] == number else 3
        else:
            cost = 3 if number in first_of_file else 0
        if letters:
            if n and (capital or heading):
                cost += -3 if n == number else 1
        elif n == 1:
            cost -= 0.5
        if heading is None:
            cost += 4
        return cost

    layer, back, done = {0: 0.0}, [], 0
    for number, following in zip(numbers, numbers[1:]):
        expected = lengths[number] * scale
        done += expected
        window = max(0.05 * at[-1], 4 * at[-1] / len(numbers))
        reached, origin = {}, {}
        for i, cost in layer.items():
            j = bisect.bisect_left(at, at[i] + 0.3 * expected, i + 1)
            while j < len(items) and (at[j] - at[i] <= 3 * expected or j == i + 1):
                if abs(at[j] - done) < window:
                    c = cost + 4 * math.log((at[j] - at[i]) / expected) ** 2 + pull(j, following)
                    if c < reached.get(j, math.inf):
                        reached[j], origin[j] = c, i
                j += 1
        if not reached:
            return None
        layer = reached
        back.append(origin)
    last = lengths[numbers[-1]] * scale
    end = min(layer, key=lambda i: layer[i] + 4 * math.log((at[-1] - at[i]) / last) ** 2)
    cuts = [len(items), end]
    for origin in reversed(back):
        cuts.append(origin[cuts[-1]])
    cuts.reverse()
    return {n: items[a:b] for n, a, b in zip(numbers, cuts, cuts[1:])}


def family(slug):
    """("hom_in_acta", (29, 33)) for hom_in_acta_29_33"""
    m = re.match(r"(hom)_(\d\d)_[a-z]", slug)
    if m:
        return m[1], (int(m[2]),)
    m = re.match(r"([a-z0-9_]*?[a-z])((?:_\d+)+)$", slug) or re.match(r"([a-z0-9_]+?)_([ivx]+)$", slug)
    if not m:
        return slug, ()
    if m[2].startswith("_"):
        return m[1], tuple(int(x) for x in m[2].strip("_").split("_"))
    return m[1], (roman(m[2]),)


def clean_title(title):
    title = re.sub(r" \((?:I-CCXLIX|the starts|later starts|one file|with |cum |mostly|Migne's|Greek)[^)]*\)?", "", title)
    return title.strip(" ,")


def work_key(author, volume, stem):
    slug = re.sub(r"[^a-z0-9]+", "-", f"{author} {volume} {stem.split('/')[-1]}".lower()).strip("-")
    return f"fathers.pg.{slug}"


def works(root, volumes, author_of, skip, lengths_of):
    """One Work per work or numbered series.

    volumes: {"PG057": default author}; author_of(title, default) -> (author, title);
    skip: {"PG025/de_incarnatione"}; lengths_of(work key) -> {homily: English length}
    """
    root = Path(root) / "texts"
    series, order = {}, []
    for volume in volumes:
        with open(root / volume / "works.tsv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        for r in rows:
            slug = r["slug"]
            if f"{volume}/{slug}" in skip or volume in skip:
                continue
            author, title = author_of(clean_title(r["title"]), volumes[volume])
            stem, numbers = family(slug)
            key = (author, stem if numbers else f"{volume}/{slug}")
            if key not in series:
                series[key] = []
                order.append(key)
            series[key].append((volume, slug, title, numbers))
    for key in order:
        author, stem = key
        members = series[key]
        name = work_key(author, members[0][0], stem)
        expected = lengths_of(name) or {}
        if len(members) == 1:
            volume, slug, title, _ = members[0]
            items = pieces(root / volume / "works" / f"{slug}.md")
            books = None
            word = "Epistola" if slug.startswith("epistolae") else TOGETHER.get(f"{volume}/{slug}")
            if word and len(expected) > 1 and len(expected) >= 0.9 * max(expected):
                parts = cut_series(items, {}, expected, word == "Epistola")
                books = parts and [Book(str(n), f"{word} {n}", as_passages(p), (n,)) for n, p in parts.items()]
            if not books and word == "Epistola":
                books = letters(items, OPENINGS.get(f"{volume}/{slug}", {}))
            books = books or [Book("", "", as_passages(items))]
        else:
            first = members[0][2]
            title = re.sub(r"[ ,:]*(?:liber |tomus |dialogus |oratio |homilia )?\b[IVXLC]+\b(?:-[IVXLC]+)?(?=[ :,(]|$).*", "", first) or first
            if stem == "hom":
                title = "Homiliae diversae"
            elif author == "Gregory of Nazianzus" and stem == "oratio":
                title = "Orationes"
            title = title.replace(" Argumentum", "").strip(" ,:")
            books, series_items, starts = [], [], {}
            word = next((w for k, w in WORDS.items() if stem.split("_")[0] == k), "Pars" if "psalm" not in stem else "Psalmus")
            spans = []
            for volume, slug, heading, numbers in members:
                items = pieces(root / volume / "works" / f"{slug}.md")
                span = tuple(range(numbers[0], numbers[-1] + 1)) if len(numbers) == 2 else numbers
                spans += span
                starts[len(series_items)] = span[0]
                series_items += items
                ref = "-".join(map(str, numbers))
                rest = heading.split(":", 1)[1].strip() if ":" in heading else ""
                if stem == "hom":
                    rest = re.sub(r"^Homilia [IVXLC]+ ", "", heading)
                label = f"{word} {ref.replace('-', '–')}" + (f". {rest[:1].upper() + rest[1:]}" if rest and rest not in title else "")
                books.append(Book(ref, label, as_passages(items), span))
            head = [Book("0", "Argumentum", b.passages, b.numbers) for b in books[:1] if spans[0] == 0]
            if head:
                before = min(i for i in starts if i)
                starts = {i - before: n for i, n in starts.items() if i}
                series_items, spans = series_items[before:], spans[1:]
            if spans == sorted(expected):                           # the English is complete: cut every homily apart
                parts = cut_series(series_items, starts, expected)
                if parts:
                    books = head + [Book(str(n), f"{word} {n}", as_passages(p), (n,)) for n, p in parts.items()]
        books = [b for b in books if b.passages]
        if sum(len(p.text) for b in books for p in b.passages) < 300:
            continue
        number = int(re.match(r"PG(\d+)", members[0][0])[1])
        yield Work(name, author, title, "grc", "Greek · Migne, OCR corrected by machine",
                   f"Migne, Patrologia Graeca {number}, OCR text by clement315 (Patrologiae-Graecae-Patris-Migne)", "MIT",
                   "The numbers are Migne's columns. The Greek was read by machine and corrected by machine against "
                   "other scans of the same pages: expect a wrong letter or accent every few lines.", books)
