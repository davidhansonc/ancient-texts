"""Nestorius: the Bazaar of Heracleides in Syriac, and what is left of his letters and sermons in Greek, Latin and Syriac.

The data files are described in scans/README.md. In the Bazaar and the Syriac fragments "¶" divides paragraphs, and "#"
begins a heading.
"""
import lzma
from pathlib import Path

from model import Book, Passage, Work, number_refs, split_long

DATA = Path(__file__).resolve().parent / "data"
AUTHOR = "Nestorius"
DRIVER = "G. R. Driver and L. Hodgson, Nestorius: The Bazaar of Heracleides (Oxford, 1925), transcribed by Roger Pearse"
LOOFS = "F. Loofs, Nestoriana (Halle, 1905), read from the scan at archive.org"

BAZAAR_BOOKS = [("1.1", "Book I, Part I"), ("1.2", "Book I, Part II"), ("1.3", "Book I, Part III"),
                ("2.1", "Book II, Part I"), ("2.2", "Book II, Part II")]
BAZAAR_INFO = (
    "Nestorius wrote this defence in exile, about 450. The Greek is lost; it survives in this Syriac translation of the "
    "sixth century. The numbers are the pages of Bedjan's edition. The Syriac was read from a scan by machine and "
    "checked by samples, so single letters may be wrong. Pages 420 and 421 are missing from the scan and stand here in "
    "English only.")
LOOFS_INFO = (
    "Collected by Friedrich Loofs from the councils and the authors who quote Nestorius, and numbered as in his edition. "
    "“. . .” marks a gap. Read from a scan by machine and then corrected against it.")

# (group in nestorius-works.tsv, key, title, language, what stands in front of the info)
WORKS = [
    ("letters-grc", "letters-greek", "Letters in Greek", "grc", "The letters, or parts of letters, that survive in Greek."),
    ("letters-lat", "letters-latin", "Letters preserved in Latin", "lat",
     "The letters to Pope Celestine and others that survive in Latin."),
    ("sermons-grc", "sermons-greek", "Sermons and fragments in Greek", "grc",
     "The sermons and other pieces that survive, whole or in part, in Greek."),
    ("sermons-lat", "sermons-latin", "Sermons and fragments preserved in Latin", "lat",
     "The sermons and other pieces that survive in Latin, most of them in the translation of Marius Mercator, with the "
     "twelve counter-anathemas against Cyril."),
]


def paragraphs(cell):
    return [p.lstrip("#").strip() for p in cell.split("¶") if p.strip("# ")]


def book_ref(code):
    """"L3" and "S19a" are numbered as they are; the fragments and the other writings keep a letter."""
    return "F" + code[2:] if code.startswith("SF") else code[1:] if code[0] in "LS" else code


def bazaar():
    books = [Book(ref, label, [], (n,)) for n, (ref, label) in enumerate(BAZAAR_BOOKS, 1)]
    with lzma.open(DATA / "nestorius-bazaar.tsv.xz", "rt", encoding="utf-8") as f:
        for line in f:
            part, page, syriac, english = line.rstrip("\n").split("\t")
            books[int(part)].passages.append(
                Passage(page.replace("–", "-"), "\n\n".join(paragraphs(syriac)), english=paragraphs(english)))
    for b in books:
        number_refs(b.passages)
    return Work("fathers.nestorius.bazaar", AUTHOR, "The Bazaar of Heracleides", "syc", "Syriac · Bedjan",
                "P. Bedjan, Nestorius: Le livre d'Héraclide de Damas (Paris and Leipzig, 1910), read from the scan at archive.org",
                "Public domain", BAZAAR_INFO, books, english=("English · Driver and Hodgson", DRIVER, 0.0))


def syriac_fragments():
    books = {}
    for line in open(DATA / "nestorius-syriac-fragments.tsv", encoding="utf-8"):
        number, label, syriac, english = line.rstrip("\n").split("\t")
        ps = books.setdefault(number, Book(number, f"{number}. {label}", [])).passages
        ps.append(Passage(str(len(ps) + 1), syriac, english=paragraphs(english)))
    return Work("fathers.nestorius.syriac-fragments", AUTHOR, "Fragments preserved in Syriac", "syc", "Syriac · Loofs", LOOFS,
                "Public domain", "Pieces of lost letters and sermons, most of them quoted by Severus of Antioch and other "
                "opponents. " + LOOFS_INFO, list(books.values()), english=("English · Driver and Hodgson", DRIVER, 0.0))


def works():
    """The writings of Nestorius."""
    groups = {}
    for line in open(DATA / "nestorius-works.tsv", encoding="utf-8"):
        group, code, label, ref, text, english = line.rstrip("\n").split("\t")
        ref_ = book_ref(code)
        passages = groups.setdefault(group, {}).setdefault(ref_, Book(ref_, label, [])).passages
        pieces = split_long(text) if not english else [text]
        passages += [Passage(ref, t, english=paragraphs(english) if not i else []) for i, t in enumerate(pieces)]
    yield bazaar()
    yield syriac_fragments()
    for group, key, title, language, info in WORKS:
        books = list(groups[group].values())
        for b in books:
            number_refs(b.passages)
        english = ()
        if any(p.english for b in books for p in b.passages):
            english = {"letters-lat": ("English · DelCogliano (letters 3 and 6)", "Mark DelCogliano, released into the public domain", 0.0),
                       "sermons-lat": ("English · NPNF II 14 (the counter-anathemas)", "H. R. Percival, The Seven Ecumenical Councils (1900)", 0.0)}[group]
        yield Work(f"fathers.nestorius.{key}", AUTHOR, title, language, ("Greek" if language == "grc" else "Latin") + " · Loofs", LOOFS,
                   "Public domain", f"{info} {LOOFS_INFO}", books, english=english)
