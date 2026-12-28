"""Calvin's Latin commentaries on the Old Testament and the Gospel harmony, from scans of the standard edition of his works
(Ioannis Calvini opera quae supersunt omnia, ed. Baum, Cunitz, Reuss, Brunswick 1863-1900; Corpus Reformatorum 51-73).

    python calvini.py FOLDER MODEL       # FOLDER: the DjVu XML of the archive.org items named in BOOKS; MODEL: see `Reader`

writes data/calvini-opera.txt.xz in the form greek.py describes, which the build reads ("kept:calvini-opera:KEY").

The pages have two columns with a running head, a number over each column and the editors' notes at the foot, "1) ...", which
are left out. The scan's own reading takes c for e and, in italics, u for w throughout; `Reader` puts words right that no Latin
author uses, by the words of the Latin and Fathers packs.
"""
import lzma
import multiprocessing
import pickle
import re
import statistics
import sys
import unicodedata
from collections import Counter
from functools import lru_cache
from math import log
from pathlib import Path

import scan

# key, the leaves it stands on: (archive.org item, first, last), how many chapters, what comes before the first: (leaf, label)
OPERA = "operaquaesupersu00%dcalv"
BOOKS = [
    ("genesis", [(OPERA % 51, 35, 339)], 50, [(31, "Argumentum")]),
    ("psalmi", [(OPERA % 59, 31, 433), (OPERA % 60, 13, 233)], 150, [(19, "Praefatio")]),          # the preface stands beside its French
    ("iosue", [(OPERA % 53, 227, 299)], 24, [(223, "Argumentum")]),
    ("isaias", [(OPERA % 64, 25, 348), (OPERA % 65, 13, 239)], 66, [(22, "Praefatio")]),
    ("ieremias", [(OPERA % 65, 247, 369), (OPERA % 66, 11, 358), (OPERA % 67, 11, 264)], 52, []),
    ("lamentationes", [(OPERA % 67, 266, 335)], 5, [(265, "Praefatio")]),
    ("ezechiel", [(OPERA % 68, 23, 270)], 20, []),
    ("hosea", [(OPERA % 70, 112, 269)], 14, [(111, "Praefatio")]),
    ("ioel", [(OPERA % 70, 270, 312)], 3, []),
    ("amos", [(OPERA % 71, 13, 102)], 9, []),
    ("abdias", [(OPERA % 71, 103, 114)], 1, []),
    ("ionas", [(OPERA % 71, 115, 154)], 4, []),
    ("michaeas", [(OPERA % 71, 155, 231)], 7, []),
    ("nahum", [(OPERA % 71, 232, 260)], 3, []),
    ("habacuc", [(OPERA % 71, 261, 310)], 3, []),
    ("sophonias", [(OPERA % 72, 13, 51)], 3, []),
    ("haggaeus", [(OPERA % 72, 52, 74)], 2, []),
    ("zacharias", [(OPERA % 72, 75, 208)], 14, []),
    ("malachias", [(OPERA % 72, 209, 261)], 4, []),
    ("daniel", [(OPERA % 68, 279, 377), (OPERA % 69, 13, 163)], 12, [(277, "Praefatio")]),
]
# the harmonies, whose parts open with the places of the Bible they treat
HARMONIES = [
    ("lex", [(OPERA % 52, 15, 372), (OPERA % 53, 14, 213)], [(13, "Praefatio")]),
    ("evangelia", [("ioanniscalviniop0045vari", 23, 439)], [(22, "Argumentum")]),
]
PLACE = {"EXODI": "Exodi", "LEVIT": "Levitici", "NUMER": "Numerorum", "NUM": "Numerorum", "DEUTER": "Deuteronomii", "DEUT": "Deuteronomii", "DRUT": "Deuteronomii", "MATTH": "Matthaeus", "MARC": "Marcus", "LUC": "Lucas"}
LAW = re.compile(rf"\W*(?:EX\W+)*({'|'.join(PLACE)})\b\W*(?:CAP\w*\W+)*([IVXLYTH1l]+)\b|\W*EX\W+(?:EO|EXO)DEM CAPITE|\W*(?:EXODI )?CAPUT ([IVXLY]+)\W*$")
GOSPEL = re.compile(r"\W*(MATTH|MARC|LUC)\W+([IVXLHYilO]+)\W+(\d+)\W+(?=[A-Z])")
# chapters whose heading the scan lost or misread: {(key, chapter): (leaf, how a line of it begins)}
LOST = {
    ("genesis", 49): (323, "1. Postea vocavit"), ("genesis", 50): (334, "1. Et iactavit se Ioseph super"),
    ("hosea", 9): (203, "1. Ne laeteris"), ("amos", 8): (85, "1. Sic ostendit mihi"), ("abdias", 1): (103, "1. Visio Obadiae"),
    ("isaias", 41): (28, "1. Tacete mihi insulae"), ("ioel", 3): (302, "CAPUT"), ("michaeas", 2): (164, "CAPUT"), ("michaeas", 3): (173, "CAPUT"), ("habacuc", 3): (296, "CAPUT"), ("sophonias", 2): (26, "CAPUT"), ("sophonias", 3): (35, "CAPUT"),
    ("ionas", 2): (132, "1. Et oravit"), ("malachias", 2): (226, "1. JE nunc ad vos"),
    ("ezechiel", 14): (162, "l. Ef venerunt ad me viri"),
    ("iosue", 2): (231, "1. Miserat autem"), ("iosue", 4): (238, "1. Et fuit"), ("iosue", 6): (245, "1. lericho autem"),
}
HEADING = re.compile(r"\W*C\W?A\W?[PF]\W?[UV]?\W?T?\W+([A-Z ]{5,24}|[\w. ]{1,10})\W*$|\W*PSALMUS\W+(\w+)\W*$")
ORDINALS = dict(PRIM=1, SECUND=2, TERTI=3, QUART=4, QUINT=5, SEXT=6, SEPTIM=7, OCTAV=8, NON=9, DECIM=10, UNDECIM=11, DUODECIM=12, VIGESIM=20, TRIGESIM=30, QUADRAGESIM=40, QUINQUAGESIM=50)

FILE = Path(__file__).resolve().parent / "data" / "calvini-opera.txt.xz"
WORD = re.compile(r"[^\W\d_]+")
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
# what the reading takes for one another in this print: (read, printed, how unlikely)
SHAPES = [("e", "c", 1), ("c", "e", 1.2), ("w", "u", .5), ("o", "c", 2), ("c", "o", 2), ("m", "n", 1.7), ("n", "m", 2), ("n", "u", 1.8), ("u", "n", 1.8), ("mm", "mn", 1), ("i", "l", 1.8), ("i", "t", 1.8), ("l", "i", 1.5), ("t", "l", 2),
          ("l", "t", 2), ("f", "s", 2), ("s", "f", 2.2), ("in", "m", 1.6), ("m", "in", 1.6), ("ni", "m", 2), ("rn", "m", 1.8), ("m", "rn", 2.2), ("h", "b", 2), ("b", "h", 2), ("li", "h", 2.2), ("il", "ti", 2.2), ("eb", "et", 1),
          ("j", "i", 1), ("ii", "u", 2), ("ti", "u", 2.2), ("u", "ti", 2.4), ("o", "e", 2.2), ("e", "o", 2.2), ("a", "u", 2.6), ("d", "cl", 2.2), ("cl", "d", 2), ("0", "o", 1), ("r", "t", 2.4), ("q", "g", 2), ("g", "q", 2),
          ("ee", "ec", .8), ("ee", "ce", .8), ("ee", "cc", 1.2), ("sst", "st", 2), ("v", "r", 2.4), ("y", "v", 2)]


def norm(w):
    w = "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn")
    return w.replace("æ", "ae").replace("œ", "oe").replace("v", "u").replace("j", "i")


# short words of the italics, in which the Bible is printed, that the reading of whole words cannot help
SHORT = {"ek": "et", "eb": "et", "ei.": "et", "mon": "non", "eus": "eius", "ews": "eius", "cius": "eius", "fius": "filius", "fiius": "filius", "fii": "filii", "fiios": "filios", "filis": "filiis", "fiis": "filiis", "ilis": "illis", "ilum": "illum",
         "ilam": "illam", "ilud": "illud", "ili": "illi", "ile": "ille", "ila": "illa", "swwm": "suum", "tw": "tu", "twus": "tuus", "two": "tuo", "swo": "suo", "4n": "in", "im": "in", "1n": "in", "wt": "ut", "ub": "ut", "ul": "ut", "vub": "ut",
         "hio": "hic", "hoo": "hoc", "bic": "hic", "nihi": "mihi", "mhi": "mihi", "mili": "mihi", "tili": "tibi"}
NAME = re.compile(r"\bl(?=oann|udae|uda[ms]?\b|esai|osep|acob|erusal|erem|esu|osue|ehov|onas|onam|ordan|erich|saac|srael|oab|onath|ob\b)")


def in_order(p):
    """The numbers of the verses in a passage of the Bible, "1. ... 92. ... 83. ...", as they must have run."""
    now = None

    def verse(m):
        nonlocal now
        n = int(m[1])
        if now is None:
            now = n if m.start() == 0 else None
        elif n == now + 1 or str(now + 1) in m[1] or len(m[1]) == len(str(now + 1)) and sum(a != b for a, b in zip(m[1], str(now + 1))) == 1 and n not in range(now, now + 4):
            now += 1
            return f"{now}. "
        return m[0]
    return re.sub(r"(?:(?<=^)|(?<=[.:;,?!] ))(\d{1,3})\. (?=[A-Z])", verse, p)


OPENS = re.compile(r"(\W{0,2})(\d{1,3})(?=[.,] )")
MISTAKEN = {"8": "3", "9": "23", "5": "3", "7": "1", "1": "7", "0": "8", "3": "8", "6": "5"}


def in_rows(paragraphs):
    """The numbers of the verses with which the paragraphs of a chapter open, "1. 9. 8. 4. 183.", as they must have run: up, and
    anew where the exposition follows the passage."""
    rows = []
    for i, p in enumerate(paragraphs):
        if not (m := OPENS.match(p)):
            continue
        n = m[2]
        can = {int(n): 0} | {None: 1.4}
        for j, c in enumerate(n):
            for x in ([n[:j] + d + n[j + 1:] for d in MISTAKEN.get(c, "")] + ([n[:j] + n[j + 1:]] if len(n) == 3 else [])):
                can.setdefault(int(x), 1)
        last = max([int(x) for x in re.findall(r"(?<=[.:;,?!] )(\d{1,2})\. (?=[A-Z])", p) if int(x) < int(n) + 40] or [0])
        rows.append((i, m, can, last))
    best = {(0, 0): (0, ())}                                # {(the number before, the highest inside that paragraph): (cost, choices)}
    for i, m, can, last in rows:
        now = {}
        for (v, inner), (cost, chosen) in best.items():
            for w, price in can.items():
                if w is None:
                    key, more = (v, inner), price
                else:
                    top = max(v, inner)
                    ahead = 0.04 * min(w - top - 1, 15) if w > top else 0.1 if v and w == v else 0.6 if w <= 2 else 0.8 if inner >= w > v - 1 else 1.1
                    key, more = (w, last if w < last else 0), price + ahead
                if key not in now or now[key][0] > cost + more:
                    now[key] = (cost + more, (chosen, w))
        best = now
    chosen, out = min(best.values(), key=lambda x: x[0])[1], list(paragraphs)
    for i, m, _, _ in reversed(rows):
        chosen, w = chosen
        if w is not None and w != int(m[2]):
            out[i] = f"{m[1]}{w}{out[i][m.end():]}"
    return out


class Reader:
    """Puts misread words right. The model is a pickle of (how often each word stands in the Latin and Fathers packs, words that
    differ by e and c only: {read: printed}, how often two words stand side by side where one of them is such a word)."""

    def __init__(self, model, texts):
        self.known, self.swaps, self.pairs = pickle.load(open(model, "rb"))
        self.here = Counter(norm(w) for t in texts for w in WORD.findall(t))
        self.names = Counter(w for t in texts for w in re.findall(r"(?<=[a-z,;] )[A-Z][a-z]{2,}", t))
        self.changed, self.cost = Counter(), {}

    @lru_cache(None)
    def weight(self, w):
        """How common the word is in Latin, a little more if this book uses it."""
        n = self.known[w] + (self.here[w] / 20 if self.known[w] else 0)
        return log(n) if n >= 2 else 1.5 if self.here[w] > 5 else 0

    @lru_cache(None)
    def better(self, w):
        """The word meant by a word in lower case that nobody uses, or None."""
        found = {}
        layer = {w: 0.0}
        for _ in range(3):                                # up to three of the usual misreadings
            following = {}
            for x, cost in layer.items():
                for bad, good, price in SHAPES:
                    at = x.find(bad)
                    while at >= 0:
                        y = x[:at] + good + x[at + len(bad):]
                        if cost + price < min(following.get(y, 9), found.get(y, 9), 5.2):
                            following[y] = cost + price
                        at = x.find(bad, at + 1)
            for y, cost in following.items():
                if self.weight(norm(y)):
                    found[y] = min(cost, found.get(y, 9))
            layer = dict(sorted(following.items(), key=lambda a: a[1])[:400])
        if len(w) > 4:                                    # or any one letter
            for i in range(len(w) + 1):
                for c in "abcdefghilmnopqrstuvxy":
                    for y, cost in ((w[:i] + c + w[i + 1:], 3.4), (w[:i] + c + w[i:], 3.4)):
                        if self.weight(norm(y)) > 3 and found.get(y, 9) > cost:
                            found[y] = cost
                y = w[:i] + w[i + 1:]
                if self.weight(norm(y)) > 3 and found.get(y, 9) > 3.2:
                    found[y] = 3.2
            for x, cost in [(w[:i] + good + w[i + 1:], price) for bad, good, price in SHAPES[:3] for i, c in enumerate(w) if c == bad]:
                for i in range(len(x) + 1):               # and one of the most usual besides
                    for y in (x[:i] + x[i + 1:], *(x[:i] + c + x[i:] for c in "ilrtnu")):
                        if self.weight(norm(y)) > 4 and found.get(y, 9) > cost + 3:
                            found[y] = cost + 3
        if not found:
            return None
        best = max(found, key=lambda y: self.weight(norm(y)) - 2.2 * found[y])
        self.cost[w] = found[best]
        return best if self.weight(norm(best)) - 1.3 * found[best] > (0 if len(w) > 5 else 2) else None

    @lru_cache(None)
    def parted(self, w):
        """Two common words that were run together."""
        cuts = [(min(self.weight(norm(w[:i])), self.weight(norm(w[i:]))), i) for i in range(2, len(w) - 1)]
        n, i = max(cuts, default=(0, 0))
        return f"{w[:i]} {w[i:]}" if n > (5.5 if min(i, len(w) - i) > 2 else 8.5) else None

    def word(self, w, before, after):
        low, small = norm(w), w.lower()
        if w.lower() in SHORT:
            return SHORT[w.lower()].capitalize() if w[0].isupper() else SHORT[w.lower()]
        if low == "el":
            return "Et" if w[0] == "E" else "et"
        if low in self.swaps and (len(low) > 2 or low == "ae"):       # both are words: which stands between these two?
            other = self.swaps[low]
            fits = lambda x: log(self.pairs[before, x] + self.known[x] / 2000) + log(self.pairs[x, after] + self.known[x] / 2000) - log(self.known[x])
            if self.known[other] > 20 * self.known[low] or fits(other) + 1.2 > fits(low):
                small = next(y for i, c in enumerate(small) if c == "e" and norm(y := small[:i] + "c" + small[i + 1:]) == other)
                return small.capitalize() if w[0].isupper() else small
            return w
        if self.known[low] > 1 and not (self.known[low] < 60 and "e" in low and any(self.known[low[:i] + "c" + low[i + 1:]] > 12 * self.known[low] for i, c in enumerate(low) if c == "e")):
            return w
        if len(w) < 2 or w.isupper():
            return w
        if self.names[w] > 2 and w[0].isupper() and not (b := self.better(small)):
            return w
        new = self.better(small)
        if new and self.here[low] > 4 and self.cost[w.lower()] > 2.5:                     # Calvin's own word or spelling
            return w
        if (not new or self.weight(norm(new)) < 5) and len(w) > 5 and (two := self.parted(small)):
            new = two
        if not new and w[0].islower() and w[1:].lower() != w[1:]:
            new = small
        return (new.capitalize() if w[0].isupper() else new) if new else w

    def text(self, p):
        p = "".join(c for c in unicodedata.normalize("NFD", p.replace("ü", "ii").replace("ÿ", "ii")) if unicodedata.category(c) != "Mn")
        p = re.sub(r"\b[4é](?=[nm]\b|[a-z]{2})", "i", re.sub(r"(?<!\w)[\]\['‘’`\"]+(?=\w)|(?<=\w)['‘’`\"\]](?=[\w ])", "", p))
        p = NAME.sub("I", re.sub(r"(?<=\w[.,]) ?[\"?]\)|(?<=\w)[\"?]\)", "", re.sub(r"\b[41]n\b", "in", re.sub(r"\b[ec][£&€](?!\w)", "et", p))))
        tokens = re.split(r"([^\W\d_]+)", p)
        words = [norm(t) for t in tokens[1::2]]
        for i, w in enumerate(tokens[1::2]):
            new = self.word(w, words[i - 1] if i else "", words[i + 1] if i + 1 < len(words) else "")
            if new != w:
                self.changed[w, new] += 1
                tokens[2 * i + 1], words[i] = new, norm(new.split()[-1])
        p = re.sub(r"\bi(?=(?:ehov|osue|acob|osep|saac|erusal|uda[eis]|ordan|erem|erich|erob|oan|esu[ms]?\b|onath|srael|sai|erich|erob|epht|uda\b))", "I", "".join(tokens))
        return re.sub(r"(^|[.?!] )([a-z])(?=\w* [a-z])", lambda m: m[1] + m[2].upper() if m[2] == "i" else m[0], p)


def columns(p, sides=(False, True)):
    """The lines of a page in reading order without its running head, the numbers over the columns and the notes at the foot; each
    line with True if it opens a paragraph. A heading in the middle of a page of one column stays in its place."""
    lines = [l for l in p.lines if re.search(r"\w", l.text)]
    tokens = [t for l in lines for t in l.text.split()]
    if len(lines) < 4 or sum(len(re.sub(r"[\W\d_]", "", t)) > 2 for t in tokens) < 0.5 * len(tokens):      # empty, or the other side showing through
        return []
    middle, across = p.width / 2, 0.55 * p.width
    wide = sum(l.right - l.left > across for l in lines) > len(lines) / 2
    top = min(l.top for l in lines)
    body = min((l.top for l in lines if l.right - l.left > 0.3 * p.width), default=0)
    lines = [l for l in lines if l.top > body - 12 and HEADING.match(l.text) and not l.text[-1].isdigit() or not (l.top < top + 0.035 * p.height and (l.text.upper() == l.text or l.right - l.left < 0.08 * p.width))]
    out = []
    for side in [lines] if wide else [[l for l in lines if ((l.left + l.right) / 2 > middle) == right] for right in sides]:
        side.sort(key=lambda l: l.top)
        if len(side) < 2:
            continue
        full = [l for l in side if l.right - l.left > 0.8 * max(x.right - x.left for x in side)]
        left, right = statistics.median(l.left for l in full), statistics.median(l.right for l in full)
        size = right - left
        foot = next((i for i, l in enumerate(side) if i > 1 and l.top > 0.45 * p.height and re.match(r"\W?[1Il]\) ?\S|\W{0,2}\*\W{0,2}\) ?\S", l.text)), len(side))
        last = None
        for l in side[:foot]:
            if re.search(r"Calvini [Oo]pera\W+V|^\W*\d{1,2}\W?$", l.text) or re.fullmatch(r"PAN|\W?\w{1,2}\*\W?", l.text):
                continue
            line = min(full, key=lambda x: abs(x.top - l.top)).left       # the margin leans with the page
            opens = 0.025 * size < l.left - line < 0.4 * size or last is not None and right - last.right > 0.2 * size
            heading = l.left - line > 0.2 * size and right - l.right > 0.2 * size
            out.append((l.text, opens or heading, heading, p.leaf))
            last = l
    return out


def paragraphs(lines):
    """The lines, (text, whether it opens a paragraph, ...), as paragraphs."""
    out = []
    for text, opens, *_ in lines:
        text = re.sub(r"\s*\*+\s?\)|\s*[|»«„“”\\_~^*]+\s*|(?<=\w)\s?\d\)(?=[\s.,;:])", " ", text).strip()
        if not text or re.match(r"IN CAPUT [A-Z]+\W*$|\W*\w?\W*PSALMUS\b[^a-z]*$", text):
            continue
        broken = out and re.search(r"\w[-¬]+$", out[-1])
        if not out or opens and not broken and not (text[0].islower() and re.search(r"[\w,]$", out[-1])):
            out.append(text)
        elif broken:
            out[-1] = out[-1].rstrip("-¬") + (text if text[0].islower() else "-" + text)
        else:
            out[-1] += " " + text
    return [re.sub(r"\s+([.,;:?!])", r"\1", re.sub(r"\s+", " ", re.sub(r"^\W*[1lI]{1,2}\W{1,3}(?=[A-Z])", "1. ", p))) for p in out]


def number(s):
    """Of a chapter: "XIV", "DECIMUM QUARTUM"."""
    if parts := re.findall(r"([A-Z]+?)(?:[UA]M|O)(?=\W|$|[A-Z])", s.upper().replace("Q[LU]*ART", "QUART")):
        values = [ORDINALS.get(x) for x in parts]
        if None not in values:
            return sum(values)
    s = re.sub(r"[^IVXLC]", "", s.replace("l", "I").upper().replace("Y", "V").replace("1", "I").replace("T", "I").replace("H", "II"))
    values = [ROMAN[c] for c in s] + [0]
    return sum(-a if a < b else a for a, b in zip(values, values[1:]))


def lines_of(folder, item, first, last, sides=(False, True)):
    if item not in SCANS:
        SCANS[item] = scan.pages(folder / f"{item}_djvu.xml")
    return [line for p in SCANS[item][first - 1:last] for line in columns(p, sides)]


SCANS = {}


def chapters(key, lines, count):
    """{chapter: where it begins}: by the numbers of the headings where they go up, by their order between those."""
    if key == "psalmi":                      # each opens with its argument, whose word is read better than the number
        opening = re.compile(r"\W{0,4}ARG(?:UMENTUM)?\b|\W*\w?\W*(?:PSALMUS [LXVICY ]+|T Laudate lehovam ommes gentes.*)\W*$")
        found = [i for i, (text, *_) in enumerate(lines) if opening.match(text) and not any(opening.match(x[0]) for x in lines[i + 1:i + 4])]
        if len(found) != count:
            sys.exit(f"{len(found)} arguments for {count} psalms: {[(lines[i][3], lines[i][0][:40]) for i in found if 'ARG' not in lines[i][0]]}")
        return dict(enumerate(found, 1))
    found = [(i, number(m[1] or m[2])) for i, (text, *_) in enumerate(lines) if (m := HEADING.match(text))]
    lost = {}
    for (k, n), (leaf, words) in LOST.items():
        if k == key:
            there = [i for i, x in enumerate(lines) if x[3] == leaf and scan.letters(x[0]).startswith(scan.letters(words))]
            if not there:
                sys.exit(f"{key} {n}: nothing on leaf {leaf} begins {words!r}")
            lost[n] = there[0]
    found = sorted([(i, v) for i, v in found if i not in lost.values()] + [(i, n) for n, i in lost.items()])
    # the longest row of rising numbers, each no higher than the headings before it could reach
    best = [(1, None)] * len(found)
    for a, (_, v) in enumerate(found):
        if 0 < v <= count:
            best[a] = max([(1, None)] + [(best[b][0] + 1, b) for b in range(a) if 0 < found[b][1] < v], key=lambda x: x[0])
        else:
            best[a] = (0, None)
    at, a = {}, max(range(len(found)), key=lambda a: best[a][0])
    while a is not None:
        at[found[a][1]] = a
        a = best[a][1]
    for n in range(1, count + 1):
        if n not in at and (n - 1 in at or n == 1):
            here = at.get(n - 1, -1) + 1
            after = min((m for m in at if m > n), default=count + 1)
            if at.get(after, len(found)) - here == after - n:
                at[n] = here
    missing = [n for n in range(1, count + 1) if n not in at]
    if missing:
        print(key, "missing", missing, [(lines[i][3], lines[i][0]) for i, v in found if i not in {found[a][0] for a in at.values()}])
    return {n: found[a][0] for n, a in sorted(at.items())}


def divided(folder, key, places, count, before):
    """[(label, paragraphs)] of a book."""
    out = []
    for (leaf, label), end in zip(before, [b[0] for b in before[1:]] + [places[0][1]]):
        out.append((label, paragraphs([x for x in lines_of(folder, places[0][0], leaf, end - 1, (False,) if key == "psalmi" else (False, True)) if not x[0].startswith(label.upper())])))
    lines = [x for place in places for x in lines_of(folder, *place)]
    at = chapters(key, lines, count)
    if (first := min(at.values())) > 3:
        out = [("Praefatio", [p for _, ps in out for p in ps] + paragraphs(lines[:first]))]
    ends = sorted(at.values())[1:] + [len(lines)]
    for (n, i), end in zip(sorted(at.items()), ends):
        out.append((f"Caput {n}", paragraphs(lines[i + bool(HEADING.match(lines[i][0])):end])))
    return out


def harmony(folder, key, places, before):
    """[(label, paragraphs)] of a harmony: "Exodi 20, 3 · Deuteronomii 5, 7"."""
    out = [(label, paragraphs(lines_of(folder, places[0][0], leaf, places[0][1] - 1))) for leaf, label in before]
    parts, book, chapter = [], "Exodi", 1
    for line in (x for place in places for x in lines_of(folder, *place)):
        text = line[0]
        if key == "evangelia":
            if re.match(r"\W*(?:MATTH|MARC|LUC)[^a-z]*$", text):
                continue
            if m := GOSPEL.match(text):
                parts.append((PLACE[m[1]], number(m[2].replace("O", "")), [(f"{m[3]}. {text[m.end():]}", True, *line[2:])]))
                continue
        elif len(text) < 60 and not re.search(r"[a-z]{3}", text):
            if m := LAW.match(text):
                if m[1]:
                    book, chapter = PLACE[m[1]], number(m[2])
                elif m[3]:
                    book, chapter = "Exodi", number(m[3])
                if parts and not parts[-1][2]:
                    parts.pop()
                parts.append((book, chapter, []))
                continue
            if len(re.findall(r"[A-Z]", text)) > 6:         # the title of a precept
                continue
        if parts:
            parts[-1][2].append(line)
    label, told = [], []
    for n, (book, chapter, lines) in enumerate(parts):
        found = paragraphs(lines)
        verse = found and re.match(r"\W*(\d+)", found[0])
        label.append(f"{book} {chapter}, {verse[1]}" if verse else f"{book} {chapter}")
        told += found
        if len(found) > 1 or n == len(parts) - 1:           # one paragraph alone is a text whose exposition comes after its parallel
            out.append((" · ".join(dict.fromkeys(label)), told))
            label, told = [], []
    return out


def main():
    folder, books = Path(sys.argv[1]), {}
    for book in BOOKS:
        books[book[0]] = divided(folder, *book)
    for book in HARMONIES:
        books[book[0]] = harmony(folder, *book)
    reader = Reader(sys.argv[2], [p for b in books.values() for _, ps in b for p in ps])
    from catalogue import calmed
    global mend
    mend = lambda p: in_order(calmed(reader.text(p)))
    with lzma.open(FILE, "wt", encoding="utf-8", preset=9) as f, multiprocessing.get_context("fork").Pool() as pool:
        for key, parts in books.items():
            print(f"## {key}\tCalvini opera", file=f)
            told = iter(pool.map(mended, [p for _, ps in parts for p in ps], 200))
            for label, ps in parts:
                print(f"# {label}", *in_rows([next(told) for _ in ps]), sep="\n", file=f)
            print(key, len(parts), sum(len(p) for _, ps in parts for p in ps) // 1000, "K", flush=True)


def mended(p):
    return mend(p)


if __name__ == "__main__":
    main()
