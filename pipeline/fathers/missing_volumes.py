"""Greek works from volumes of Migne that the clement315 transcription does not have (34, 39, 65, 66).

data/missing-volumes.txt.xz is made by scans/ from the archive.org scans of those volumes:

    ## key <tab> author <tab> title <tab> volume <tab> what the numbers are (paragraph, saying or column)
    # chapter number <tab> its heading
    number <tab> text of a paragraph
"""
import lzma
from pathlib import Path

from model import Book, Passage, Work, number_refs

FILE = Path(__file__).resolve().parent / "data" / "missing-volumes.txt.xz"
NUMBERS = {
    "paragraph": "The numbers are the paragraphs of each chapter.",
    "saying": "The numbers are the sayings of each father, counted as they stand here; now and then they differ from Migne's.",
    "column": "The numbers are Migne's columns.",
}


def works():
    out = []
    for line in lzma.open(FILE, "rt", encoding="utf-8"):
        first, _, rest = line.rstrip("\n").partition("\t")
        if first.startswith("## "):
            author, title, volume, numbers = rest.split("\t")
            out.append(Work(f"fathers.scan.{first[3:]}", author, title, "grc", "Greek · Migne, OCR corrected by machine",
                            f"Migne, Patrologia Graeca {volume}, OCR of the archive.org scans", "Public domain",
                            f"{NUMBERS[numbers]} The Greek was read from page scans by machine and corrected by machine: expect "
                            "a wrong letter every few lines and now and then a missing word.", []))
        elif first.startswith("# "):
            number = first[2:]
            label = f"Homilia {number}" if rest == "Ὁμιλία" else rest if number in ("", "0") else f"{number}. {rest}"
            out[-1].books.append(Book(number, label, []))
        else:
            out[-1].books[-1].passages.append(Passage(first, rest))
    for work in out:
        for book in work.books:
            book.passages = number_refs(book.passages)
    return out
