"""
Writes data/wyclif-english.txt.xz: Wyclif's English sermons and tracts, out of the readings of Thomas Arnold's Select English Works
(Oxford 1869-1871) and F. D. Matthew's English Works of Wyclif Hitherto Unprinted (Early English Text Society, 1880).

    python3 wyclif.py SCANS

The reading takes many a thorn for a p, and the numbers of the sermons for anything: they are told by their order.
"""
import difflib
import lzma
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import catalogue  # noqa: E402
import scan  # noqa: E402
from frequent import Frequent  # noqa: E402

BOOKS = {"Matthew": "MATT MATTH MARTR MAVT NATT NMATT", "Mark": "MARK MAREK MARC", "Luke": "LUC LUK LUKE LUYK LVC LVUE", "John": "JOH JOHN JOAN JOON JOHAN JOBN JON JOUAN"}
LESSONS = {"Matthew": "MATT MATTH", "Mark": "MARK", "Luke": "LUC LUKE", "John": "JOHN JOAN", "Romans": "ROM ROMANS", "1 Corinthians": "1COR", "2 Corinthians": "2COR", "Galatians": "GAL", "Ephesians": "EPH EPHES", "Philippians": "PHIL PHILIPP", "Colossians": "COL COLOSS", "1 Peter": "1PET 1PETER", "James": "JAMES", "Titus": "TIT TITUS",
           "Hebrews": "HEB HEBR", "Isaiah": "IS ISAI", "Acts": "ACTS AOTS", "1 John": "1JOHN", "1 Thessalonians": "1THESS", "Joel": "JOEL", "Apocalypse": "APOC REV"}
ARNOLD = [(29, 2, "Super Cantica Sacra"), (34, 5, "The Prayer of Hezekiah"), (39, 6, "The Song of Hannah"), (44, 1, "The Song of Moses and the Children of Israel"), (50, 0, "?The Prayer of Habakkuk"), (58, 10, "The Song of Moses"), (74, 0, "?The Magnificat"), (78, 0, "?Te Deum laudamus"), (82, 24, "Benedictus"), (87, 0, "?Nunc dimittis"),
          (88, 3, "The Song of the Three Children"), (97, 20, "Quicunque vult"), (108, 1, "The Ten Comaundementis"), (119, 1, "The Pater Noster"), (124, 1, "The Pater Noster (longer)"), (137, 1, "Ave Maria"), (140, 9, "On the Apostles' Creed"), (143, 1, "On the Five Outer Wits"), (143, 20, "On the Five Inner Wits"), (145, 1, "On the Seven Deadly Sins"),
          (194, 1, "Þe Seven Werkys of Mercy Bodyly"), (203, 11, "Þe Seven Werkys of Mercy Gostly"), (209, 1, "Fyve Questions on Love"), (212, 1, "On the Sufficiency of Holy Scripture"), (214, 1, "Of Weddid Men and Wifis and of Here Children Also"), (228, 1, "De stipendiis ministrorum"), (230, 1, "A Schort Reule of Lif"),
          (237, 1, "Simonists and Apostates"), (239, 1, "Church Temporalities"), (245, 1, "De precationibus sacris"), (256, 1, "Lincolniensis"), (259, 1, "Vita sacerdotum"), (268, 1, "De pontificum Romanorum schismate"), (293, 1, "The Grete Sentence of Curs Expouned"), (364, 1, "The Church and Her Members"), (392, 1, "Fifty Heresies and Errors of Friars"),
          (428, 1, "De blasphemia, contra fratres"), (456, 1, "De apostasia cleri"), (467, 1, "Seven Heresies"), (473, 1, "Octo in quibus seducuntur simplices Christiani"), (480, 1, "On the Twenty-five Articles"), (525, 1, "Concerning the Eucharist, first confession"), (527, 1, "Concerning the Eucharist, second confession"), (530, 1, "Letter to Pope Urban"),
          (533, 1, "A Petition to the King and Parliament"), (551, 1, "-")]
MATTHEW = [(69, 2, "Of the Leaven of Pharisees"), (96, 1, "How Men Ought to Obey Prelates"), (107, 1, "The Rule and Testament of St. Francis"), (120, 1, "Of Prelates"), (176, 1, "Speculum de Antichristo"), (182, 1, "Of Clerks Possessioners"), (209, 1, "How the Office of Curates Is Ordained of God"), (232, 1, "The Order of Priesthood"),
           (248, 1, "Three Things Destroy This World"), (255, 1, "Of Feigned Contemplative Life"), (265, 1, "The Paternoster"), (271, 1, "The Ave Maria"), (277, 1, "How Satan and His Children Turn Works of Mercy Upside Down"), (287, 1, "How Religious Men Should Keep Certain Articles"), (294, 1, "Of Servants and Lords"),
           (312, 1, "Why Poor Priests Have No Benefice"), (322, 1, "How Antichrist and His Clerks Travail to Destroy Holy Writ"), (331, 1, "How Satan and His Priests Cast by Three Cursed Heresies to Destroy All Good Living"), (343, 1, "Of Poor Preaching Priests"), (349, 0, "?Augustinus"), (350, 1, "Of Dominion"), (362, 1, "Tractatus de pseudo-freris"),
           (393, 1, "Of Confession"), (414, 1, "Of Faith, Hope and Charity"), (424, 1, "De sacramento altaris"), (427, 1, "The Clergy May Not Hold Property"), (473, 1, "De officio pastorali"), (526, 1, "De Papa"), (551, 0, "-")]


def roman(n):
    out = ""
    for v, s in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def numbered(marks, first, last):
    """The numbers of the headings `marks`, rising from `first` to `last`, by what is left of their numerals."""
    like = [[difflib.SequenceMatcher(None, m, roman(n)).ratio() + (m == roman(n)) for n in range(first, last + 1)] for m in marks]
    size, best = last - first + 1, []
    for i, row in enumerate(like):                              # best[i][n]: the best sum with heading i at number n
        before = best[-1] if best else None
        line, top = [], (-1, None)
        for n in range(size):
            if before and n and before[n - 1][0] > top[0]:
                top = (before[n - 1][0], n - 1)
            line.append((row[n] if not i else top[0] + row[n] if top[1] is not None else -99, top[1]))
        best.append(line)
    n = max(range(size), key=lambda n: best[-1][n][0])
    out = []
    for i in range(len(marks) - 1, -1, -1):
        out.append(first + n)
        n = best[i][n][1]
    return out[::-1]


def place(line):
    """The chapter a sermon is on, out of its first line: "Homo quidam erat dives. — LUC. xvi. [19.]"."""
    m = re.search(r"[—–-]+\W*(\d?)\W*([A-Za-z]{2,8})\W*([ivxlIVXLu1]{1,7})\b", line)
    if not m:
        return ""
    name = m[1] + m[2].upper()
    score, book = max((difflib.SequenceMatcher(None, name, x).ratio(), b) for b, xs in LESSONS.items() for x in xs.split())
    number = re.sub("[1lI]", "i", m[3]).lower().replace("u", "ii")
    chapter = next((n for n in range(1, 30) if roman(n).lower() == number), None)
    return f"{book} {chapter}" if score > 0.7 and chapter else book if score > 0.7 else ""


def sermons(book, leaves, first, last, name, lost=()):
    """Rows of a chapter list for the sermons between the leaves; lost: (leaf, line) of headings that read as nothing."""
    found = []
    for p in book[leaves[0] - 1:leaves[1]]:
        for k, l in enumerate(p.lines):
            t = l.text
            if k and len(t) < 30 and k + 1 < len(p.lines) and not re.search(r"SERMONS\W+(\w{1,3}|\d+|. \w)?\W*\w?$|SERMONS\W.*VOL", t) and ((p.leaf, k) in lost or "SERMON" in t or re.search(r"\b[SF][A-Z]{2,5}[NHYMO]+\b", t) and place(p.lines[k + 1].text)):
                top = k                                         # the day the sermon is for stands over its number
                while top > 1 and sum(c.isupper() for c in p.lines[top - 1].text) > 0.6 * sum(c.isalpha() for c in p.lines[top - 1].text):
                    top -= 1
                found.append((p.leaf, p.lines[top].text, p.lines[k + 1].text, re.sub(r"[^IVXLC]", "", t.rpartition("ON")[2].replace("1", "I"))))
    rows = []
    for (leaf, head, line, _), n in zip(found, numbered([f[3] for f in found], first, last)):
        on = place(line)
        rows += [(leaf, "-", head), (leaf, f"{name} {n}" + (f": {on}" if on else ""), line)]
    return rows


def tracts(book, table):
    """Rows for tracts, each from where the old letters begin: what stands before is the editor's."""
    rows = []
    for (leaf, k, title), after in zip(table, table[1:] + [(9999, 0, "")]):
        lines = [(p.leaf, i, x.text) for p in book[leaf - 1:min(after[0], leaf + 14)] for i, x in enumerate(p.lines) if (p.leaf, i) >= (leaf, k)]
        if title == "-":
            rows.append((leaf, "-", lines[0][2]))
            continue
        old = lambda t: len(re.findall(r"[þÞ]|\bp(?:e|at|is|ei|ai|er|us|an|ou)\b", t))
        at = next(i for i, x in enumerate(lines) if len(x[2]) > 25 and old(x[2]) and sum(old(y[2]) for y in lines[i:i + 8]) >= 7)
        if title[0] == "?" or (leaf, k) != lines[at][:2]:
            rows.append((leaf, "-", lines[0][2]))
        rows.append((lines[at][0], title.strip("?"), lines[at][2]))
    return rows


def tidy(p):
    p = re.sub(r"\bþ1", "þi", p.replace("ı", "i"))
    p = re.sub(r"^(?:\W* )?(?:P|Þ|I|)[il1r]?[s8] (?=gosp|epist|stor)", "Þis ", re.sub(r"^\W*(?:P(?:18|1s|ris|rs|s|S|is|r1s)|IST|ps|lps) (?=gosp|epist|stor)", "Þis ", p))
    for a, b in ((r"\b8(?=[a-zþ])", "s"), (r"\$(?=[a-z0])", "s"), (r"\bs0\b|\$0\b|\b80\b", "so"), (r"\b1([sntf])\b", r"i\1"), (r"(?<=[a-zþ])1(?=[a-zþ])", "i"), (r"(?<=[a-zþ])z(?=t)", "ȝ"), (r"\bz(?=[eioau])", "ȝ"), (r"\b3(?=[a-z])", "ȝ"), (r"\bnyz", "nyȝ"), (r"þÞ|Þþ|þp|pþ", "þ"), (r"(?<=[a-z])Þ", "þ"),
                 (r"(?<=[a-zþȝ]) ?[|*'®°*+]+(?=[ ,.;:])", ""), (r"(?<=[a-zþȝ,.;:])\d(?=[ ,.;:]|$)", ""), (r" [|\\_{}]+(?= )", ""), (r"\bI[xn] (?=[þp]is gosp)", "In ")):
        p = re.sub(a, b, p)
    return p


def main(root):
    root = Path(root)
    parts = [("sermons-1", "selectenglishwor01wycl", "Select English Works 1, ed. Thomas Arnold, Oxford 1869", lambda b: sermons(b, (40, 452), 1, 123, "Sermon", ((71, 18), (188, 1), (419, 11)))),
             ("sermons-2", "selectenglishwor02wycl", "Select English Works 2, ed. Thomas Arnold, Oxford 1871", None),
             ("tracts-1", "selectenglishwor03wycl", "Select English Works 3, ed. Thomas Arnold, Oxford 1871", lambda b: tracts(b, ARNOLD)),
             ("tracts-2", "englishworksofwy00wycl", "The English Works of Wyclif Hitherto Unprinted, ed. F. D. Matthew, London 1880", lambda b: tracts(b, MATTHEW))]
    out = []
    for key, item, edition, rows in parts:
        book = scan.reread(root / f"{item}.tsv.xz")
        if key == "sermons-2":
            listed = sermons(book, *SECOND[0]) + sermons(book, *SECOND[1]) + tracts(book, SECOND[2])
        else:
            listed = rows(book)
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", dir=HERE.parent / "data/chapters", delete=False) as f:
            f.write("".join("\t".join(map(str, r)) + "\n" for r in listed))
        try:
            text = catalogue.Text(item, chapters=Path(f.name).stem, language="lat", reread=True, foot="close", aside=True, file="x")
            chapters = [(c.label, [tidy(p) for p in c.paragraphs]) for c in catalogue.read(text, root)]
        finally:
            Path(f.name).unlink()
        out.append((key, edition, chapters))
    pairs = [("p", "þ"), ("b", "þ"), ("h", "þ"), ("z", "ȝ"), ("3", "ȝ"), ("1", "i"), ("l", "i"), ("I", "l"), ("i", "l"), ("f", "s"), ("n", "u"), ("u", "n"), ("e", "c"), ("c", "e"), ("rn", "m"), ("o", "e"), ("e", "o"), ("t", "f"), ("þþ", "þ"), ("h", "b"), ("b", "h"), ("y", "v")]
    own = Frequent([p for _, _, cs in out for _, ps in cs for p in ps], pairs, str.maketrans("þÞȝ", "pPz"))
    count = own.count

    def thorns(m):
        """A p that is a thorn elsewhere in the same word often enough."""
        w = m[0]
        for i in (x.start() for x in re.finditer("[pP]", w)):
            new = w[:i] + ("Þ" if w[i] == "P" and w[1:2].islower() else "þ") + w[i + 1:]
            if count[new] >= 3 and count[new] * 6 >= count[w] and count[new.lower()] * 6 >= count[w.lower()]:
                w = new
        return w

    def clean(p):
        p = own.text(re.sub(r"[^\W\d_]*[pP][^\W\d_]*", thorns, p))
        p = re.sub(r"\bP(?=(?:e|ei|ere|erfore|es|is|us|at|ou|o|an|anne|er|erof|ese|ise|ridde|orsdai)\b)", "Þ", p)
        p = re.sub(r"\bpts\b|\bpris(?= gosp)", "þis", re.sub(r"\b[PC](?:ris|rs|187|18|15|1s)(?= (?:gosp|epis|stor|less|tell|text))", "Þis", p))
        return re.sub(r"\bz(?=[aeouy])|(?<=\w)[3z]{2}(?=t)|(?<=[aou])z(?=en)|(?<=[a-zþ])3(?=[a-zþ])|(?<=[a-zþ])z(?=[tþ])", "ȝ", p)
    foot = re.compile(r"^(?:\d|.{0,3}\W\d ).{0,160}(?:Vulgate|WYC|\bom\.|, [A-Z]{1,2}[.;])")
    lines = []
    for key, edition, chapters in out:
        lines.append(f"## {key}\t{edition}")
        for label, ps in chapters:
            lines += [f"# {label}", *(q for p in ps if re.search(r"\w{3}", q := clean(p)) and not foot.match(q))]
        print(key, len(chapters), sum(len(p) for _, ps in chapters for p in ps))
    print("words put right:", own.changed)
    (HERE.parent / "data/wyclif-english.txt.xz").write_bytes(lzma.compress("\n".join(lines).encode() + b"\n", preset=9))


SECOND = [((20, 242), 124, 239, "Sermon", ((56, 1), (57, 24), (230, 34))), ((243, 398), 1, 55, "Epistle Sermon", ((268, 31), (350, 7), (376, 1))), [(399, 0, "?The Exposicioun of the Text of Matheu XXIII (Vae octuplex)"), (415, 1, "Of Mynystris in þe Chirche"), (447, 0, "-")]]


if __name__ == "__main__":
    main(*sys.argv[1:])
