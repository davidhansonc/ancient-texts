"""
Hus's Czech works (Mistra Jana Husi Sebrané spisy české, ed. Karel Jaromír Erben, Prague 1865-1868, archive.org sebranespisyesk01husjuoft to
03husjuoft), from the readings of pipeline/scans/cropped.py into data/hus-czech.txt.xz.

    python made/hus_czech.py DIR [WORK]        (DIR holds ITEM.k.tsv.xz; with a WORK it only prints that work's chapters)

Left out: Erben's notes, the letters (they are in Palacký's edition, see hus.py), the Schaffhausen Bible's preface, the alphabet, the
moral sayings, and the short glosses in small type under the Gospel readings of the Postil. The chapters are in
data/hus-czech-chapters.tsv; the edition has no chapter 31 in the Exposition of the faith.
"""
import lzma
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import column_text
from column_text import HERE, scan

WORKS = {"viera": 1, "svatokupectvi": 1, "postilla": 2, "piesnicky": 3, "dcerka": 3, "mensi": 3}


def clean(text):
    """A line without the signs of notes; the edition writes ú, never ů, and the reading often gives both for one letter."""
    text = re.sub(r"[úů][úůu]|ů", "ú", text)
    text = re.sub(r"[ÚŮ][ÚŮ]", "Ú", text)
    text = re.sub(r"(?<=\w)[*^°®™§'‘’“”´`]*\*\)?|(?<=\w)['‘’´`^°®]+(?=[\s,.;:)?!-]|$)", "", text)
    text = re.sub(r"(?<=[^\W\d]{2})\d{1,2}(?=[\s,.;:)]|$)", "", text)
    text = re.sub(r"(?:^|(?<=\s))[*^°®™§|'‘’´`~<>=_\\]+\)?(?=\s|$)", "", text)
    text = re.sub(r"\bs[ée](?=\W|$)", "sě", text)
    return re.sub(r"\s+", " ", text).strip()


def make(folder, only=None):
    rows = column_text.starts("hus-czech-chapters.tsv")
    out, books = [], {}
    for key, volume in WORKS.items():
        if only and key != only:
            continue
        if volume not in books:
            books[volume] = scan.reread(Path(folder) / f"sebranespisyesk0{volume}husjuoft.k.tsv.xz")
        out.append((key, volume, column_text.chapters(books[volume], rows[key], clean, middle=key == "postilla")))
    return out


if __name__ == "__main__":
    works = make(*sys.argv[1:3])
    if len(sys.argv) > 2:
        for title, paragraphs, heading in works[0][2]:
            print(len(" ".join(paragraphs)), len(paragraphs), title, "||", heading, "::", (paragraphs or [""])[0][:70])
    else:
        with lzma.open(HERE / "data/hus-czech.txt.xz", "wt", encoding="utf-8") as f:
            for key, volume, found in works:
                f.write(f"## {key}\tSebrané spisy české, ed. K. J. Erben, vol. {volume}, Prague 1865-1868, archive.org\n")
                for title, paragraphs, _ in found:
                    f.write(f"# {title}\n" + "".join(p + "\n" for p in paragraphs))
