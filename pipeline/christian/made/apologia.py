"""
Melanchthon's Apology of the Augsburg Confession in Latin: the Latin of the Concordia Triglotta (St. Louis 1921) as text, from the
PDF at archive.org ConcordiaTriglotta_Latin, into data/melanchthon-apologia.txt.xz. The chapters are those of the English at CCEL.

    pdftotext -layout "CONCORDIA TRIGLOTTA-Latin.pdf" latin.txt
    python made/apologia.py latin.txt
"""
import lzma
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
# how the heading that opens a chapter begins, and the pieces of the English that belong to it
CHAPTERS = [
    ("Philippus Melanchthon Lectori", "Praefatio"), ("Art. I. De Deo", "Art. I. De Deo. II. De peccato originali"), ("Art. III. De Christo", "Art. III. De Christo. IV. De iustificatione"),
    ("Quid Sit Fides", "Quid sit fides iustificans"), ("Quod Fides in", "Quod fides in Christum iustificet"), ("Quod Remissionem", "Quod remissionem peccatorum sola fide in Christum consequamur"),
    ("(Art. III) De Dil", "De dilectione et impletione legis"), ("Responsio ad", "Responsio ad argumenta adversariorum"), ("Art. VII. VIII.", "Art. VII, VIII. De ecclesia"),
    ("[Art. IX.", "Art. IX. De baptismo"), ("[Art. X.", "Art. X. De sacra coena"), ("[Art. XI.", "Art. XI. De confessione"), ("Art. XII. (V.)", "Art. XII. De poenitentia"),
    ("(Art. VI.) De Conf", "De confessione et satisfactione"), ("Art. XIII.", "Art. XIII. De numero et usu sacramentorum"), ("Art. XIV.", "Art. XIV. De ordine ecclesiastico"),
    ("Art. XV.", "Art. XV. De traditionibus humanis in ecclesia"), ("Art. XVI.", "Art. XVI. De ordine politico"), ("Art. XVII.", "Art. XVII. De Christi reditu ad iudicium"),
    ("Art. XVIII.", "Art. XVIII. De libero arbitrio"), ("Art. XIX.", "Art. XIX. De causa peccati"), ("Art. XX ", "Art. XX. De bonis operibus"), ("Art. XXI.", "Art. XXI. De invocatione sanctorum"),
    ("Art. XXII.", "Art. XXII. De utraque specie coenae Domini"), ("Art. XXIII.", "Art. XXIII. De coniugio sacerdotum"), ("Art. XXIV.", "Art. XXIV. De missa"),
    ("Quid Sit Sacr", "Quid sit sacrificium, et quae sint sacrificii species"), ("Quid Patres", "Quid patres de sacrificio senserint"), ("De Usu Sacramenti", "De usu sacramenti et de sacrificio"),
    ("De Vocabulis", "De vocabulis missae"), ("[De Missa pro", "De missa pro defunctis"), ("Art. XXVII.", "Art. XXVII. De votis monasticis"), ("Art. XXVIII.", "Art. XXVIII. De potestate ecclesiastica"),
]


GREEK = re.compile(r"[\u0300-\u03ff\u1f00-\u1fff\u02bc´][\u0300-\u03ff\u1f00-\u1fff\s\u02bc´.,;:]*")
# the file's Greek comes out of its font as "αα διαα φορα": each run of it, and how it is printed
WORDS = dict(row.split("\t") for row in (HERE / "data/apologia-greek.tsv").read_text("utf-8").splitlines())


def greek(run):
    bare = re.sub(r"\s+", " ", run[0]).strip(" .,;:")
    return run[0] if bare not in WORDS else WORDS[bare] + re.search(r"[ .,;:]*$", re.sub(r"\s+", " ", run[0]))[0]


def main(path):
    lines = Path(path).read_text("utf-8").replace("\f", "\n").split("\n")
    start = next(i for i, line in enumerate(lines) if "Philippus Melanchthon Lectori" in line)
    end = next(i for i, line in enumerate(lines) if i > start and line.strip() == "IV." and "ARTICULI SMALC" in lines[i + 1])
    chapters, at, note = [], 0, False
    for line in lines[start:end]:
        text = line.strip()
        indent = len(line) - len(line.lstrip())
        if re.match(r"\d*Lutheran Church\. Missouri", text):       # the electronic edition's own note at the foot of a page
            note = True
        if note:
            note = not re.search(r"Publishing\s+House|^House\.", text)
            continue
        if not text or re.fullmatch(r"[—\W\d]*", text):
            continue
        if at < len(CHAPTERS) and indent > 12 and text.startswith(CHAPTERS[at][0]):
            chapters.append((CHAPTERS[at][1], []))
            at += 1
            continue
        if indent > 12:
            if "APOLOGIA" in text or text == "ΤΕΛΟΣ" or text.startswith("Art. VII. VIII."):
                continue
            chapters[-1][1].append(text)
        elif indent >= 3 or not chapters[-1][1]:
            chapters[-1][1].append(text)
        else:
            chapters[-1][1][-1] += " " + text
    assert at == len(CHAPTERS), CHAPTERS[at]
    out = ["## apologia\tApologia Confessionis Augustanae"]
    for label, paragraphs in chapters:
        out.append(f"# {label}")
        out += [re.sub(r"\s+", " ", GREEK.sub(greek,  re.sub(r"(?<![\w\d])(\d{1,3})\] ?", r"[\1] ", p))).strip().replace("πρὸς· ", "πρὸς ") for p in paragraphs]
    (HERE / "data/melanchthon-apologia.txt.xz").write_bytes(lzma.compress(("\n".join(out) + "\n").encode(), preset=9))


main(sys.argv[1])
