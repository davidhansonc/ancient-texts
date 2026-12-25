"""Latin Fathers from Migne's Patrologia Latina, in the TEI files of Corpus Corporum (University of Zurich)."""
import re
from pathlib import Path

from lxml import etree

from model import Book, Passage, Work, number_refs, roman, split_long

PARSER = etree.XMLParser(recover=True, huge_tree=True)
ORDINAL = r"(?:PRIM[UAO][SM]?|SECUND[UAO][SM]?|TERTI[UAO][SM]?|QUART[UAO][SM]?|QUINT[UAO][SM]?|SEXT[UAO][SM]?|SEPTIM[UAO][SM]?|OCTAV[UAO][SM]?|NON[UAO][SM]?|DECIM[UAO][SM]?|UNIC[UA]S?M?|DUODECIM[UA][SM]|UNDECIM[UA][SM]|(?:VI[CG]ES|TRI[CG]ES)IM[UA][SM])"
NUMERAL = rf"(?:{ORDINAL}(?: (?:ET )?{ORDINAL})?\b|[IVXLCDM]+\b)"
ORDINALS = ["PRIM", "SECUND", "TERTI", "QUART", "QUINT", "SEXT", "SEPTIM", "OCTAV", "NON", "DECIM"]
BOOK_WORD = (r"LIBER|LIB\.|SERMO|EPISTOLA|EPIST\.|TRACTATUS|PSALM[UI][SM]?|HOMILIA|ENARRATIO|COLLATIO|PARS|ORATIO|"
             r"HYMNUS|DIALOGUS|ACTIO|VISIO|QUAESTIO")
CHAPTER_WORD = r"CAPUT|CAP\.|CAPITULUM"
UNTITLED = {
    "dlt000028": "De rhetorica", "dlt000042": "In Categorias Aristotelis", "dlt000044": "De differentiis topicis",
    "dlt000045": "De divisione", "dlt000055": "De syllogismo categorico",
    "dlt000056": "Introductio ad syllogismos categoricos", "dlt000301": "Chronica",
    "dlt000302": "Dedicatio historiarum ad Sisenandum", "dlt000306": "Historia Gothorum, Vandalorum, Sueborum",
}
PREFACE = re.compile(r"^(PRAEFATIO|PROLOGUS|PROOEMIUM|PROEMIUM|ADMONITIO|MONITUM|ARGUMENTUM)")
LABEL = {"LIB.": "Liber", "EPIST.": "Epistola", "PSALMUS": "Psalmus", "PSALMUM": "Psalmus", "PSALMI": "Psalmus"}
NOTE = re.compile(r"[(\[].{0,60}[)\]]$", re.S)


TENS = {"DECIM": 10, "VICESIM": 20, "VIGESIM": 20, "TRICESIM": 30, "TRIGESIM": 30}


def value(numeral):
    if re.fullmatch(r"[IVXLCDM]+", numeral):
        return roman(numeral)
    total = 0
    for word in numeral.split():
        if word.startswith(("UNIC", "UNDECIM", "DUODECIM")):
            total += {"UNI": 1, "UND": 11, "DUO": 12}[word[:3]]
            continue
        for stem, n in list(TENS.items()) + [(x, i) for i, x in enumerate(ORDINALS, 1)]:
            if word.startswith(stem):
                total += n
                break
    return total


def tidy(text):
    text = " ".join(text.split())
    # the page numbers of older editions, printed inside the line
    text = re.sub(r"(?:(?<=^)|(?<=[a-z,;:.!?] ))\d{1,4}[AB]? (?=[A-Za-z])(?![^(\[]*[)\]])", "", text)
    text = re.sub(r"\s+([,.;:?!)\]])", r"\1", text)
    return re.sub(r"([(\[])\s+", r"\1", text).strip()


def content(el):
    """An element's text without editors' notes; short notes are the Scripture references."""
    out = [el.text or ""]
    for c in el:
        if isinstance(c.tag, str):
            name = etree.QName(c).localname
            if name == "note":
                note = " ".join("".join(c.itertext()).split())
                if 2 < len(note) <= 40:
                    out.append(f" {note} " if NOTE.match(note) else f" ({note}) ")
            elif name not in ("pb", "cb", "milestone", "figure"):
                out.append(content(c) + (" " if name in ("l", "item", "lb", "cell") else ""))
            elif name == "lb":
                out.append(" ")
        out.append(c.tail or "")
    return "".join(out)


def kind(head):
    """("book" | "chapter" | "section" | "preface" | "other", number, word, the rest of the heading)"""
    h = re.sub(r"^[\d\s-]+(?=[A-Z])", "", head)
    h = re.sub(r"^(Sermo|Epistola|Liber|Psalmus|Tractatus|Homilia)(?= +[IVXLC]+\b)", lambda m: m[1].upper(), h)
    m = re.fullmatch(r"\[?§ (\d+)\]?", head.strip())
    if m:
        return "chapter", int(m[1]), "", ""
    if "CLASSIS" in h or re.match(r"[^\[]*\[liber", h) or re.match(r"Liber \d+:", h):
        m = re.search(rf"\b({BOOK_WORD})\s+({NUMERAL}|\d+)[.:,\]]*\s*(.*)", h.upper(), re.S)
        if m:
            return "book", int(m[2]) if m[2].isdigit() else value(m[2]), m[1], m[3]
    m = re.match(r"(\d+)[.,]?\s*$", head)
    if m:
        return "section", int(m[1]), "", ""
    m = re.match(r"([IVXLC]+)[.,]?\s*$", h)
    if m:
        return "section", roman(m[1]), "", ""
    m = re.match(rf"({CHAPTER_WORD})\s*({NUMERAL})?[.,]?\s*(.*)", h, re.S)
    if m:
        return "chapter", value(m[2]) if m[2] else None, m[1], m[3]
    m = re.match(rf"(?:IN )?({BOOK_WORD})\s+({NUMERAL})[.,]?\s*(.*)", h, re.S)
    if m:
        return "book", value(m[2]), m[1], m[3]
    m = re.match(rf"({NUMERAL})\s+({BOOK_WORD})[.,]?\s*(.*)", h, re.S)
    if m and not re.fullmatch("[IVXLCDM]", m[1]):
        return "book", value(m[1]), m[2], m[3]
    if PREFACE.match(h):
        return "preface", None, "", h
    m = re.match(r"([IVXLCDM]+)\.\s+(.+)", h, re.S)
    if m:
        return "chapter", roman(m[1]), "", m[2]
    return "other", None, "", h


def head_of(div):
    return " ".join(" ".join(content(h).split()) for h in div if isinstance(h.tag, str) and etree.QName(h).localname == "head")


def divisions(el):
    return [c for c in el if isinstance(c.tag, str) and etree.QName(c).localname.startswith("div")]


def open_up(divs):
    """Look inside a "Prima classis" and inside a lone wrapper for the real divisions."""
    out = []
    for d in divs:
        inner = divisions(d)
        head = head_of(d)
        if inner and (("CLASSIS" in head and kind(head)[0] != "book") or (not head and len(inner) > 1) or (len(divs) == 1 and kind(head)[0] != "book")
                      or (len(divs) == 1 and any(kind(head_of(x))[0] == "book" for x in inner))):
            out += open_up(inner)
        else:
            out.append(d)
    return out


def shorten(text, limit=90):
    text = re.sub(r"^\d+[ .]+", "", " ".join(re.sub(r"\[.*?\]|\(.*?\)", "", text).split())).strip(" .,")
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def sentence_case(text):
    return text[:1].upper() + text[1:].lower() if text.isupper() else text


BLOCKS = ("p", "l", "lg", "ab", "item", "list", "table", "row", "head", "quote", "sp", "body")


def passages_of(div, top=True):
    """[Passage] of one book."""
    out = []
    state = {"chapter": None, "section": None}
    line = []                    # running text that is not inside a paragraph element
    verse = []

    def add(text):
        text = tidy(text) if "\n" not in text or not verse else text
        if not re.search(r"[^\W\d]{2}", text) or text in ("SYNOPSIS.",) or re.fullmatch(r"\[\s*vers[^\]]*\]", text):
            return
        if len(text) > 80 and len(re.findall(r"[\u0370-\u03ff\u1f00-\u1fff]", text)) > 0.4 * len(text):
            return                                       # an old Greek version printed under the Latin
        nums = tuple(x for x in (state["chapter"], state["section"]) if x is not None)
        for piece in split_long(text):
            out.append(Passage(".".join(map(str, nums)) or "pr", piece, nums))

    def flush():
        if line:
            add("".join(line))
            line.clear()
        if verse:
            add("\n".join(verse))
            verse.clear()

    def is_block(el):
        name = etree.QName(el).localname
        return name in BLOCKS or name.startswith("div")

    def walk(el, outermost):
        line.append(el.text or "")
        for c in el:
            if not isinstance(c.tag, str):
                line.append(c.tail or "")
                continue
            name = etree.QName(c).localname
            if name == "head":
                flush()
                if not outermost:
                    k, n, _, rest = kind(" ".join(content(c).split()))
                    if k in ("chapter", "book") and n is not None:
                        state["chapter"], state["section"] = n, None
                    elif k == "section":
                        state["section"] = n
                    if rest and k != "section":
                        add(sentence_case(rest))
            elif name.startswith("div"):
                flush()
                if not re.fullmatch(r"COMMENTARIUS[. ]*", head_of(c)):
                    walk(c, False)
                flush()
            elif name == "l":
                if line and "".join(line).strip():
                    flush()
                line.clear()
                verse.append(" ".join(content(c).split()))
                if len(verse) >= 8:
                    flush()
            elif name == "milestone" and c.get("unit") == "section" and (c.get("n") or "").isdigit():
                flush()
                state["section"] = int(c.get("n"))
            elif is_block(c) or any(isinstance(x.tag, str) and is_block(x) for x in c.iterdescendants()):
                flush()
                walk(c, False)
                flush()
            elif name == "note":
                note = " ".join("".join(c.itertext()).split())
                if 2 < len(note) <= 40:
                    line.append(f" {note} " if NOTE.match(note) else f" ({note}) ")
            elif name in ("lb", "pb", "cb"):
                line.append(" ")
            else:
                line.append(content(c))
            line.append(c.tail or "")
    walk(div, top)
    flush()
    return number_refs(out)


# Notes by Migne's editors, and passages of the Retractations printed before the work they speak of.
EDITORIAL = re.compile(r"(?i)§|.*\bseq(uentem|\.)? .*\badmonitio\b|.*\bsubsequentem admonitio\b"
                       r"|de (duabus )?(proxime )?((sub)?sequente|epistol(a|is))( proxime)? (epistol|(sub)?sequent)")


def hidden_number(head):
    """The number in "AD INQUISITIONES JANUARII LIBER PRIMUS, SEU EPISTOLA LIV" or "Pars prima... LIBER PRIMUS"."""
    h = head.upper()
    m = re.search(r"\bSEU EPISTOLA ([IVXLC]+)\b", h)
    if m:
        return roman(m[1]), "EPISTOLA"
    m = re.search(rf"(?:^PARS .*|^[\d, ]+)\bLIBER ({NUMERAL})", h)
    return (value(m[1]), "LIBER") if m else (None, "")


def read_books(paths):
    books, taken = [], set()
    for path in paths:
        root = etree.parse(str(path), PARSER).getroot()
        body = next((e for e in root.iter() if isinstance(e.tag, str) and etree.QName(e).localname == "body"), None)
        if body is None:
            continue
        divs = open_up(divisions(body))
        kinds = [kind(head_of(d))[0] for d in divs]
        in_books = sum(k == "book" for k in kinds)
        chapters = sum(k in ("chapter", "section") for k in kinds)
        if not divs or in_books == 0 and chapters >= 0.4 * len(divs) or (len(divs) == 1 and in_books == 0):
            whole = passages_of(body, top=False)
            if whole:
                books.append(Book(str(len(books) + 1), "" if len(paths) == 1 else path.stem.split("_")[-1].replace("-", " "), whole))
            continue
        for d in divs:
            head = head_of(d)
            k, n, word, rest = kind(head)
            if in_books and n is None:
                n, word = hidden_number(head)
                k = "book" if n else k
            found = passages_of(d)
            if not found or EDITORIAL.match(head):
                continue
            if books and books[-1].label.startswith("Psalmus") and word in ("ENARRATIO", "SERMO"):
                k = "other"                                  # a second sermon on the same psalm
            # In a collection of letters, a part without a number of its own goes with the letter before it.
            if in_books > 20 and k != "book" and books and books[-1].numbers and books[-1].label.startswith(("Epistola", "Sermo", "Enarratio", "Psalmus")):
                books[-1].passages = number_refs(
                    [Passage(re.sub(r" \(\d+\)$", "", p.ref), p.text, p.nums) for p in books[-1].passages + found])
                continue
            if k in ("book", "chapter") and n is not None:
                name = LABEL.get(word, word.capitalize() or "Caput")
                ref, label = str(n), f"{name} {n}" + (f". {shorten(sentence_case(rest))}" if rest else "")
            else:
                ref, label = "pr" if not books else f"a{len(books)}", shorten(sentence_case(head)) or "Praefatio"
            base, i = ref, 1
            while ref in taken:
                i += 1
                ref = f"{base}{'abcdefghijklmnopqrstuvwxyz'[(i - 1) % 26]}{(i - 1) // 26 or ''}"
            taken.add(ref)
            books.append(Book(ref, label, found, (n,) if k == "book" and base == ref else ()))
    if len(books) == 1:
        books[0].ref = ""
    return books


def works(root, authors, skip, merge):
    """One Work per file (or merged set) under data/CFnnn."""
    root = Path(root)
    merged = {name: title for title, names in merge.items() for name in names}
    titles = {}
    for path in sorted(root.glob("data/CF*/*.xml")):
        stem = path.stem
        if re.match(r"(tlg|stoa|pta)\d", stem) or skip.search(stem):
            continue
        folder = path.parent.name
        if folder not in authors:
            continue
        name = re.sub(r"^\d+_", "", stem)
        title = merged.get(stem) or UNTITLED.get(stem)
        if not title:
            title = name.split("_")[-1].replace("-", " ") if "_" in name else name
            if "_-" in name:                             # a translator's or uncertain author's name follows the author's
                people = [x.strip("-").replace("-", " ") for x in name.split("_")[1:-1]]
                title += f" ({', '.join(p for p in people if p)})"
        titles.setdefault((folder, title, stem in merged), []).append(path)
    for (folder, title, joined), paths in titles.items():
        slug = re.sub(r"[^a-z0-9]+", "-", f"{authors[folder]} {title}".lower()).strip("-")
        order = merge.get(title)
        if joined:
            paths.sort(key=lambda p: order.index(p.stem))
        volume = re.match(r"(\d{3})_", paths[0].stem)
        title = re.sub(r" \((?:Ambrosii|Cypriani)\)$", "", title)
        books = read_books(paths)
        for b in books:
            b.label = re.sub(r"[ .]*\bSYNOPSIS\.?$", "", b.label, flags=re.I)
        if sum(len(p.text) for b in books for p in b.passages) < 300:
            continue
        yield Work(f"fathers.pl.{slug}", authors[folder], title, "lat",
                   "Latin · Migne" if volume else "Latin",
                   (f"Migne, Patrologia Latina {int(volume[1])}, " if volume else "") + "digital text of Corpus Corporum (University of Zurich)",
                   "Public domain text", books=books)
