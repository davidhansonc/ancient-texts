"""
Arminius's Latin from his Opera theologica (first Leiden 1629; this print Frankfurt 1631, archive.org operatheologica00armi), read
in two columns by pipeline/scans/ocr.py: data/arminius-latin.txt.xz. The nine questions, printed in three columns, are left out.

    python made/arminius.py READINGS WORDS.pkl        (READINGS holds operatheologica00armi.c.tsv.xz; WORDS as in bonaventura.py)
"""
import difflib
import lzma
import pickle
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import latin
import scan

ROMAN = "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII XXIV XXV XXVI XXVII XXVIII XXIX XXX XXXI".split()
ORDINALS = ("PRIMA SECVNDA TERTIA QVARTA QVINTA SEXTA SEPTIMA OCTAVA NONA DECIMA VNDECIMA DVODECIMA DECIMATERTIA DECIMA VICESIMA TRICESIMA QVADRAGESIMA QVINQVAGESIMA GESIMA GESIMAPRIMA GESIMASECVNDA "
            "GESIMATERTIA GESIMASEXTA GESIMASEPTIMA GESIMANONA SEXAGESIMA SEPTVAGESIMA").split()


def columns(p):
    """[(index, line)] of each column, without what stands above it, and the edges of the column."""
    lines = list(enumerate(p.lines))
    cut = next((n for n in range(1, len(lines)) if lines[n][1].left > 0.42 * p.width and statistics.median(x.left for _, x in lines[n:n + 9]) > 0.42 * p.width), len(lines))
    out = []
    for part in (lines[:cut], lines[cut:]):
        if len(part) > 8:
            left, right = statistics.median(x.left for _, x in part), statistics.median(x.right for _, x in part)
            out.append((part, left, right))
        elif part:
            out.append((part, min(x.left for _, x in part), max(x.right for _, x in part)))
    return out


def within(x, left, right, width):
    """The words of a line that stand in the column: the notes in the margin were read with it."""
    text = x.text
    each = (x.right - x.left) / max(1, len(text))
    for over, first in ((left - x.left, True), (x.right - right, False)):
        if over > 0.03 * width:
            n = round(over / each)
            spaces = [m.start() for m in re.finditer(" ", text)] + [0 if first else len(text)]
            at = min(spaces, key=lambda s: abs((s if first else len(text) - s) - n))
            text = text[at:].strip() if first else text[:at].strip()
    return text


def body(book):
    """{(leaf, line): (the line, whether a paragraph starts)} in reading order, heads, signatures and catchwords left out."""
    out = {}
    for p in book:
        for part, left, right in columns(p):
            steps = [b.top - a.top for (_, a), (_, b) in zip(part, part[1:])]
            for n, (k, x) in enumerate(part):
                head = x.top < 0.075 * p.height and n < 3 and (sum(c.isupper() for c in x.text) > 0.4 * max(1, len(re.sub(r"[\W\d]", "", x.text))) or not re.search(r"[a-z]{4}", x.text))
                last = n == len(part) - 1 and len(part) > 20 and x.left > left + 0.18 * p.width
                aside = x.right < left + 0.01 * p.width or x.left > right - 0.01 * p.width
                text = within(x, left, right, p.width)
                stray = len(re.sub(r"[\W\d]", "", text)) < 0.5 * len(text.replace(" ", "")) and not re.match(r"[IVXL]+\W*$", text)
                if not (head or last or aside or stray) and text:
                    after = n and part[n - 1][1].right < right - 0.1 * p.width
                    out[p.leaf, k] = text, x.left > left + 0.018 * p.width and x.left < left + 0.08 * p.width and (after or re.match(r"[\W]*(?:[IVXL]+|\d+)\W", text) or part[n - 1][1].text.rstrip().endswith(".")) or bool(re.match(r"[IVXL]{1,6}\. [A-Z]", text) and after)
    return out


def headings(book, first, last, word, floor=0.7, upper=False):
    out = []
    for p in book[first - 1:last]:
        for k, x in enumerate(p.lines):
            t = re.sub("[^A-Za-zſ ]", "", x.text).strip()
            if len(x.text) < 44 and (not upper or sum(c.isupper() for c in t) >= 0.7 * len(t.replace(" ", ""))):
                if max(difflib.SequenceMatcher(None, re.sub(" ", "", t[i:])[:len(word)].lower(), word.lower()).ratio() for i in (0, 2)) > floor:
                    out.append((p.leaf, k))
    return out


def disputations(book, marks):
    """Each with its number left out of the text, since the label has it."""
    out = []
    for n, (leaf, k) in enumerate(marks, 1):
        skip = 1
        while skip < 3 and (t := re.sub("[^A-Z]", "", book[leaf - 1].lines[k + skip].text.replace("Y", "V"))) and max(difflib.SequenceMatcher(None, t, o).ratio() for o in ORDINALS) > 0.7:
            skip += 1
        out.append((leaf, k, skip, f"Disputatio {n}"))
    return out


def marks(book):
    """[(key, [(leaf, line, lines of heading, label)], where the work ends)]"""
    private = headings(book, 367, 472, "THESIS", upper=True)
    private = sorted({*private, (376, 0), (401, 83)})
    public = [m for m in headings(book, 225, 366, "THESIS", upper=True) if m != (266, 78)]
    articles = [(163, 2, "I & II"), (165, 11, "III"), (166, 59, "IV"), (168, 56, "V"), (170, 23, "VI"), (171, 60, "VII"), (173, 16, "VIII"), (174, 17, "IX"), (176, 26, "X"), (179, 23, "XI"), (181, 0, "XII"),
                (181, 67, "XIII & XIV"), (184, 0, "XV"), (185, 33, "XVI"), (186, 67, "XVII"), (187, 54, "XVIII"), (188, 69, "XIX"), (190, 66, "XX"), (194, 31, "XXII (II)"), (195, 75, "XXIII (III)"),
                (199, 63, "XXIV (IV)"), (201, 35, "XXV (V)"), (203, 29, "XXVI (VI)"), (204, 25, "XXVII (VII)"), (205, 19, "XXVIII (VIII)"), (206, 42, "XXIX (IX)"), (207, 44, "XXX (X)"), (208, 13, "XXXI (XI)")]
    propositions = [(489, 89), (493, 73), (495, 52), (502, 65), (505, 74), (508, 1), (536, 50), (537, 87), (538, 75), (542, 58), (562, 8), (570, 5), (581, 4), (582, 1), (590, 20), (594, 30), (596, 23), (597, 16), None, (604, 6), (613, 78),
                    (625, 54), (626, 35), (630, 2), (631, 45), (633, 18), (637, 64)]
    return [
        ("orationes", [(37, 0, 2, "Oratio de sacerdotio Christi"), (54, 20, 3, "Oratio I: De obiecto theologiae"), (69, 37, 1, "Oratio II: De auctore et fine theologiae"), (84, 0, 1, "Oratio III: De certitudine sacrosanctae theologiae"),
                       (99, 34, 1, "Oratio de componendo dissidio religionis inter Christianos")], (119, 69)),
        ("declaratio", [(119, 69, 0, "")], (161, 57)),
        ("apologia", [(161, 57, 0, "Praefatio"), *((a, k, 1, f"Articulus {n}") for a, k, n in articles)], (212, 0)),
        ("publicae", disputations(book, public), (367, 0)),
        ("privatae", disputations(book, private), (472, 50)),
        ("junius", [(488, 27, 0, "Epistola Arminii"), (489, 1, 0, "Epistola Iunii"), *((*m, 1, f"Propositio {ROMAN[n]}" + (" & XIX" if n == 17 else "")) for n, m in enumerate(propositions) if m), (639, 2, 1, "Appendix: Theses Iunii cum notis Arminii")], (648, 0)),
        ("perkins", [(652, 0, 0, "Pars prior"), (717, 2, 1, "Criminatio I"), (717, 48, 1, "Criminatio II"), (722, 16, 1, "Criminatio III"), (762, 22, 1, "Criminatio IV"), (776, 73, 4, "Pars altera")], (805, 50)),
        ("romanos-9", [(806, 5, 0, "")], (836, 0)),
        ("romanos-7", [(839, 2, 0, "Dedicatio"), (852, 20, 1, "Pars I"), (914, 46, 1, "Pars II"), (930, 69, 1, "Pars III"), (938, 18, 1, "Pars IV"), (945, 68, 1, "Pars V"), (954, 103, 1, "Conclusio")], (961, 0)),
        ("hippolytus", [(961, 4, 0, "")], (973, 36)),
        ("articuli", [(973, 36, 0, "")], (993, 0)),
    ]


def main(root, words):
    book = scan.reread(Path(root) / "operatheologica00armi.c.tsv.xz")
    reader = latin.Latin(*pickle.loads(Path(words).read_bytes()))
    lines = body(book)
    keys = sorted(lines)
    out = []
    for key, starts, end in marks(book):
        out.append(f"## {key}\tOpera theologica, Frankfurt 1631")
        size = 0
        for n, (leaf, k, skip, label) in enumerate(starts):
            stop = starts[n + 1][:2] if n + 1 < len(starts) else end
            paragraphs = [""]
            for at in keys:
                if (leaf, k + skip) <= at < stop:
                    text, new = lines[at]
                    if new and paragraphs[-1]:
                        paragraphs.append("")
                    joined = paragraphs[-1]
                    paragraphs[-1] = re.sub(r"\s?[-=][^\w]*$", "", joined) + text.lstrip(";:.,'\" ") if re.search(r"[a-zſ]\s?[-=][^\w]{0,3}$", joined) else (joined + " " + text).strip()
            paragraphs = [clean(reader.text(re.sub(r"(?<=[a-zſ])(?:[@€©]|[GQ](?=[a-zſ]))", "ct", p.replace("ı", "i")))) for p in paragraphs]
            paragraphs = [p for p in paragraphs if len(re.sub(r"\W", "", p)) > 3]
            size += sum(map(len, paragraphs))
            out += [f"# {label}", *paragraphs]
        print(key, len(starts), size)
    (HERE.parent / "data/arminius-latin.txt.xz").write_bytes(lzma.compress("\n".join(out).encode() + b"\n", preset=9))


def clean(p):
    p = re.sub(r"\s+([,.;:?!])", r"\1", p)
    p = re.sub(r"(?<=[a-z])[,;](?=[a-z])", lambda m: m[0] + " ", p)
    return re.sub(r"\s{2,}", " ", re.sub(r"[‘’“”»«|\\{}\[\]~^`_*°¢$£]+", "", p)).strip()


if __name__ == "__main__":
    main(*sys.argv[1:])
